"""The populated upgrade: a migration must survive meeting data ([Beta1-T11: The populated upgrade], [Beta1-D10: The populated-database job], [Req-OPS-5: CI upgrades a populated database]).

WHAT THIS COVERS
  `scripts/populated_upgrade.py` upgrades a database that already holds rows to this branch's head and fails when the
  upgrade raises, ends at the wrong revision, or leaves a table with fewer rows. CI and `make upgrade-check` build the
  starting database from `origin/production`'s own code in a git worktree; THIS file never touches a git ref (CI's
  `Python (apps/api)` job has a shallow checkout), so the end-to-end cases build the starting database from THIS checkout
  (migrate to the current head, load the sample world with this tree's loader) and then attach one extra migration
  directory through the script's own Alembic `Config`. The production-worktree path is exercised by the CI job and by
  `make upgrade-check`, not here.

WHERE THE EXPECTED VALUES COME FROM
  The row-count cases are tables written in this file. The end-to-end cases write two deliberately bad migrations (one
  deletes rows, one adds a NOT NULL column with no default to a table that has rows) and expect a failure that names the
  table or the column, because Postgres itself says so ("contains null values"); nothing is computed by the code under
  test. Database tests use the shared fixtures, so they SKIP when Postgres is down locally and FAIL under CI or
  `REQUIRE_DB=1` (`make test`), never silently green.
"""

from collections.abc import AsyncIterator
from pathlib import Path

import asyncpg  # type: ignore[import-untyped]  # ships no stubs or py.typed
import pytest
import pytest_asyncio
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.testing.db import run_alembic
from app.testing.sample_data import load_sample_data
from scripts import populated_upgrade
from scripts.gitio import API_DIR, GitResult
from scripts.migration_graph import load_directory, single_head
from scripts.populated_upgrade import (
    EXIT_COULD_NOT_RUN,
    EXIT_OK,
    UnsafeUpgradeDatabaseError,
    UpgradeReport,
    check_upgrade,
    check_upgrade_database_url,
    count_problems,
    format_report,
)

REAL_HEAD = single_head(load_directory(API_DIR / "migrations" / "versions"))


# ---------------------------------------------------------------------------
# The row-count comparison (pure)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ({"show": 5, "venue": 3}, {"show": 5, "venue": 3}, []),
        ({"show": 5}, {"show": 9}, []),  # more rows is fine
        ({"show": 5}, {"show": 5, "new_table": 2}, []),  # a new table is fine
        ({"show": 5, "venue": 3}, {"show": 4, "venue": 3}, ["show"]),
        ({"show": 5}, {}, ["show"]),  # a vanished table is a loss too
        ({"a": 1, "b": 2}, {"a": 0, "b": 1}, ["a", "b"]),
    ],
    ids=["equal", "more", "new table", "fewer", "vanished", "two lost"],
)
def test_count_problems(before: dict[str, int], after: dict[str, int], expected: list[str]) -> None:
    """Proves: fewer rows in any pre-existing table, or a table that vanished, is reported with the table's name; equal or
    larger counts and brand-new tables are not. The rule is "nothing that existed may shrink"; expected values here are
    written by hand from that rule."""
    problems = count_problems(before, after)
    assert [name for name in expected if any(f"table {name} " in p for p in problems)] == expected
    assert len(problems) == len(expected)


def test_the_guard_allows_only_the_two_names_on_this_machine() -> None:
    """Proves: the script will drop `calendar_e2e` or `calendar_upgrade_test` on localhost and nothing else, because it
    issues `DROP DATABASE` (through production's loader) and a laptop's `.env` has pointed at a hosted database before.
    The names and the host are checked separately."""
    for name in ("calendar_e2e", "calendar_upgrade_test"):
        check_upgrade_database_url(make_url(f"postgresql+asyncpg://u:p@localhost:5432/{name}"))
    for bad in (
        "postgresql+asyncpg://u:p@localhost:5432/calendar_dev",
        "postgresql+asyncpg://u:p@localhost:5432/neondb",
        "postgresql+asyncpg://u:p@db.example.neon.tech:5432/calendar_e2e",
    ):
        with pytest.raises(UnsafeUpgradeDatabaseError):
            check_upgrade_database_url(make_url(bad))


def test_format_report_says_no_new_migrations_and_prints_counts() -> None:
    """Proves: with no new migrations the output says so and still ends OK (the state of today's branch, and what
    `make upgrade-check` must print), and each table's before and after count is shown."""
    report = UpgradeReport("h1", "h1", "h1", [], {"show": 3}, {"show": 3})
    lines = format_report(report, production_head="h1")
    assert any("no new migrations" in line for line in lines)
    assert any("show: 3 -> 3" in line for line in lines)
    assert lines[-1] == "populated upgrade OK"
    assert "FAILED" in format_report(UpgradeReport("a", "a", "b", [], {}, {}, ["boom"]))[-1]


# ---------------------------------------------------------------------------
# The orchestration, on fakes
# ---------------------------------------------------------------------------


class FakeGit:
    """Serves production's migration listing for the head read, and records the worktree add and remove."""

    def __init__(self) -> None:
        """Start with no recorded commands."""
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> GitResult:
        """Answer the three git commands the command uses (list a tree, show a file, and the worktree commands) with a
        one-migration history, and remember each call.
        """
        self.calls.append(list(args))
        if args[0] == "ls-tree":
            return GitResult(0, "apps/api/migrations/versions/a1_x.py\n")
        if args[0] == "show":
            return GitResult(0, 'revision = "a1"\ndown_revision = None\n')
        return GitResult(0, "")


class FakeRunner:
    """Records each child process (argv, environment, directory) and exits with a chosen status."""

    def __init__(self, statuses: list[int] | None = None) -> None:
        """`statuses` are the exit statuses to return call by call (0 after they run out); `calls` records each command,
        its environment and its directory.
        """
        self.calls: list[tuple[list[str], dict[str, str], Path]] = []
        self.statuses = statuses or []

    def __call__(self, argv: list[str], *, env: dict[str, str], cwd: Path) -> int:
        """Record the command and return the next scripted exit status instead of running anything."""
        self.calls.append((argv, dict(env), cwd))
        return self.statuses[len(self.calls) - 1] if len(self.calls) <= len(self.statuses) else 0


def run_with_fakes(
    monkeypatch: pytest.MonkeyPatch,
    *,
    url: str = "postgresql+asyncpg://u:secretpw@localhost:5432/calendar_e2e",
    statuses: list[int] | None = None,
    environ: dict[str, str] | None = None,
) -> tuple[int, FakeGit, FakeRunner, list[str]]:
    """Run `populated_upgrade.run` with a fake git and runner and a canned report instead of a real database."""

    async def canned(_url: URL) -> UpgradeReport:
        """A finished report that says the upgrade held, so the test does not need a database."""
        return UpgradeReport("a1", "a1", "a1", [], {"show": 1}, {"show": 1})

    monkeypatch.setattr(populated_upgrade, "_check_on", canned)
    git, runner = FakeGit(), FakeRunner(statuses)
    lines: list[str] = []
    status = populated_upgrade.run(
        ref="origin/production",
        database_url=make_url(url),
        git=git,
        runner=runner,
        say=lines.append,
        environ=environ or {"PATH": "/usr/bin", "HOME": "/home/x"},
    )
    return status, git, runner, lines


def test_run_builds_the_base_with_productions_code_and_removes_the_worktree(monkeypatch: pytest.MonkeyPatch) -> None:
    """Proves: the base database is built by `uv sync --locked` and `python -m app.testing.e2e_database` run inside a
    detached worktree of `origin/production`, in an environment holding exactly PATH, HOME, DATABASE_URL and MODEL_NAME (no
    stray variable from a developer's shell), and the worktree is removed afterwards. Expected argv are written from [Beta1-D10: The populated-database job]."""
    status, git, runner, lines = run_with_fakes(monkeypatch)
    assert status == EXIT_OK
    assert [argv for argv, _env, _cwd in runner.calls] == [
        ["uv", "sync", "--locked"],
        ["uv", "run", "python", "-m", "app.testing.e2e_database"],
    ]
    for _argv, env, cwd in runner.calls:
        assert set(env) == {"PATH", "HOME", "DATABASE_URL", "MODEL_NAME"}
        assert cwd.parts[-3:] == ("production", "apps", "api")
    add = [c for c in git.calls if c[:2] == ["worktree", "add"]]
    remove = [c for c in git.calls if c[:2] == ["worktree", "remove"]]
    assert len(add) == 1 and add[0][2] == "--detach" and add[0][-1] == "origin/production"
    assert len(remove) == 1
    assert any("origin/production's head: a1" in line for line in lines)


def test_run_removes_the_worktree_even_when_the_build_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """Proves: a failing `uv sync` in the worktree exits 2 with a message AND the worktree is still removed, so a failed
    CI step cannot leave a worktree registered in the repository."""
    status, git, _runner, lines = run_with_fakes(monkeypatch, statuses=[1])
    assert status == EXIT_COULD_NOT_RUN
    assert any(c[:2] == ["worktree", "remove"] for c in git.calls)
    assert any("uv sync" in line for line in lines)


def test_run_refuses_an_unsafe_database_before_any_git_or_child_call(monkeypatch: pytest.MonkeyPatch) -> None:
    """Proves: a database that is not `calendar_e2e` on localhost is refused with exit 2 before git is touched and before
    anything is started, and the message never shows the password in the URL."""
    status, git, runner, lines = run_with_fakes(
        monkeypatch, url="postgresql+asyncpg://u:secretpw@db.neon.tech:5432/neondb"
    )
    assert status == EXIT_COULD_NOT_RUN
    assert git.calls == [] and runner.calls == []
    assert not any("secretpw" in line for line in lines)


# ---------------------------------------------------------------------------
# End to end, on a real database (the base is built from this checkout)
# ---------------------------------------------------------------------------


async def _recreate(url: URL) -> None:
    """Drop and create the scratch database `calendar_upgrade_test` on the same server as the test database."""
    dsn = url.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    admin = await asyncpg.connect(dsn, timeout=5)
    try:
        await admin.execute('DROP DATABASE IF EXISTS "calendar_upgrade_test" WITH (FORCE)')
        await admin.execute('CREATE DATABASE "calendar_upgrade_test"')
    finally:
        await admin.close()


@pytest_asyncio.fixture(loop_scope="session")
async def populated_engine(database_url_for_tests: URL) -> AsyncIterator[AsyncEngine]:
    """A database at this checkout's head, holding the sample world: the starting point for an upgrade."""
    url = database_url_for_tests.set(database="calendar_upgrade_test")
    check_upgrade_database_url(url)
    await _recreate(url)
    engine = create_async_engine(url, poolclass=NullPool)
    await run_alembic(engine, "upgrade", "head")
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await load_sample_data(session)
        await session.commit()
    yield engine
    await engine.dispose()


def write_migration(directory: Path, name: str, upgrade_body: str) -> Path:
    """Write one extra migration that follows the repository's real head, and return the directory."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.py").write_text(
        f'''"""A deliberately bad migration for the populated-upgrade test."""

import sqlalchemy as sa
from alembic import op

revision = "{name}"
down_revision = "{REAL_HEAD}"


def upgrade() -> None:
{upgrade_body}


def downgrade() -> None:
    pass
''',
        encoding="utf-8",
    )
    return directory


async def test_no_new_migrations_passes_and_counts_are_equal(populated_engine: AsyncEngine) -> None:
    """Proves: with nothing to apply the script passes, reports the database already at the head, and finds the sample
    world's rows (so the other cases compare against a populated database, not an empty one)."""
    report = await check_upgrade(populated_engine)
    assert report.ok, report.problems
    assert report.before_revision == report.after_revision == REAL_HEAD
    assert sum(report.before_counts.values()) > 0
    assert report.before_counts == report.after_counts


async def test_a_migration_that_deletes_rows_fails_and_names_the_table(
    populated_engine: AsyncEngine, tmp_path: Path
) -> None:
    """Proves: the row-count comparison catches a migration that succeeds but loses data (the failure a populated
    upgrade exists for; mutation check M9 removes the comparison and this test must then fail). `show_artist` is a table the
    sample world fills (36 rows) and nothing references, so the delete succeeds and the only thing left to notice it is the
    comparison; deleting from `show` would fail on a foreign key instead, which a different check catches."""
    extra = write_migration(tmp_path / "bad", "delete_rows", '    op.execute("DELETE FROM show_artist")')
    report = await check_upgrade(populated_engine, extra_version_dirs=[extra])
    assert not report.ok
    assert any("table show_artist has 0 rows" in p for p in report.problems), report.problems


async def test_a_not_null_column_without_a_default_fails_and_names_the_column(
    populated_engine: AsyncEngine, tmp_path: Path
) -> None:
    """Proves: a `NOT NULL` column added with no default to a table that has rows makes the upgrade fail, and the
    report carries Postgres's own message, which names the column and the table. On an empty database this migration
    would pass, which is why CI never saw it."""
    extra = write_migration(
        tmp_path / "bad2",
        "not_null_no_default",
        '    op.add_column("show", sa.Column("needed", sa.String(), nullable=False))',
    )
    report = await check_upgrade(populated_engine, extra_version_dirs=[extra])
    assert not report.ok
    assert any("needed" in p and "show" in p for p in report.problems), report.problems


async def test_an_additive_migration_passes_and_is_listed_as_applied(
    populated_engine: AsyncEngine, tmp_path: Path
) -> None:
    """Proves: a harmless added migration passes, the database ends at the new head, and the report lists it as
    applied. Without this a script that always failed would pass the two cases above."""
    extra = write_migration(
        tmp_path / "good", "add_nullable", '    op.add_column("show", sa.Column("note_x", sa.String(), nullable=True))'
    )
    report = await check_upgrade(populated_engine, extra_version_dirs=[extra])
    assert report.ok, report.problems
    assert report.after_revision == "add_nullable"
    assert report.applied == ["add_nullable"]


def test_the_child_environment_passes_the_network_variables_and_nothing_about_the_app(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Proves: the child that builds production's database gets PATH, HOME, DATABASE_URL, MODEL_NAME and the proxy and
    certificate variables `uv sync` needs to reach PyPI, and does NOT get a stray `DATABASE_URL`-like or `FLAG_*` variable
    from the caller's shell. (The first real run of this script failed with an untrusted-certificate error in a sandbox
    that needs `SSL_CERT_FILE` and a proxy: a fully empty environment is too empty.) Expected sets are written here."""
    shell = {
        "PATH": "/usr/bin",
        "HOME": "/home/x",
        "HTTPS_PROXY": "http://proxy:3128",
        "SSL_CERT_FILE": "/etc/ca.pem",
        "FLAG_WORKER_SCHEDULED_RUNS": "true",
        "TEST_DATABASE_URL": "postgresql://elsewhere/db",
        "API_SHARED_SECRET": "must-not-leak",
    }
    _status, _git, runner, _lines = run_with_fakes(monkeypatch, environ=shell)
    for _argv, env, _cwd in runner.calls:
        assert set(env) == {"PATH", "HOME", "HTTPS_PROXY", "SSL_CERT_FILE", "DATABASE_URL", "MODEL_NAME"}
        assert env["DATABASE_URL"].endswith("/calendar_e2e")
