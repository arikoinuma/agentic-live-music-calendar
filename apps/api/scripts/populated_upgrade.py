"""Upgrade a populated database to this branch's head and check nothing was lost ([Beta1-D10: The populated-database job], [Req-OPS-5: CI upgrades a populated database]).

Run, from the repository root:   make upgrade-check
or from apps/api:                uv run python -m scripts.populated_upgrade

WHAT IT IS: an empty database always migrates cleanly, so CI never saw a migration meet data. This builds a database the way
PRODUCTION'S OWN CODE builds it (a worktree of `origin/production` runs its `python -m app.testing.e2e_database`: migrated to
production's head and loaded with the sample world), counts the rows of every table, then runs THIS branch's `alembic upgrade
head` on the same database and asserts three things: the upgrade succeeds; the database ends at this branch's head; and no
table that existed has fewer rows. A migration that adds a `NOT NULL` column with no default to a populated table fails the
first; one that deletes rows fails the third ([Beta-PR1-7: CI seeds the wrong revision] is why the base is production's
revision, not "the previous one": a drop is a chain).

WHAT IT DOES NOT PROVE: the data is the sample world, not production's, and three tables hold no rows in it (`agent_run`, `audit_log`, `event`), so a bad
`NOT NULL` or a row loss there passes; those are the worker's tables, which hold real rows in production ([Beta1-CR1-11: the populated upgrade leaves tables empty]). The Neon rehearsal (`make rehearse-migration`) is the
check on real rows, and a lock on a large table or a slow `UPDATE` shows in neither.

THE GUARD: this process drops a database. It refuses any name but `calendar_e2e` (the production worktree path, as
`app/testing/e2e_database.py` does) or `calendar_upgrade_test` (the pytest path), and any host that is not this machine.
The names are constants, not settings, so a mistyped variable cannot redirect it.

EXIT STATUS: 0 the upgrade held; 1 it did not (the output names the table, or the failing statement's database message);
2 it could not run (an unsafe database, git or uv failed).

HOW THIS FILE IS ORGANISED: the pure comparison (`count_problems`), the database steps (`table_counts`, `current_revision`,
`upgrade_to_head`), `check_upgrade` (those three around one database, used by the tests with a base built from this checkout),
then the production-worktree path (`build_base_in_production_worktree`, `run`, `main`) that CI and `make upgrade-check` call.

docs/dev/implementations/beta/beta1-release-tooling.md, Beta1-D10, [Beta1-T11: The populated upgrade].
"""

import asyncio
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from alembic import command
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.engine.base import Connection
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from app.local_hosts import is_local_host
from app.testing.db import alembic_config
from scripts.gitio import API_DIR, Git, run_git
from scripts.migration_graph import VERSIONS_DIR, GraphError, Migration, load_directory, load_ref, single_head

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_COULD_NOT_RUN = 2

# The only databases this module will ever touch. Constants, not settings (see the module docstring).
E2E_DB_NAME = "calendar_e2e"
UPGRADE_TEST_DB_NAME = "calendar_upgrade_test"
ALLOWED_DB_NAMES = {E2E_DB_NAME, UPGRADE_TEST_DB_NAME}

# Postgres's bookkeeping table for Alembic: not data, and it changes on every upgrade, so it is never compared.
IGNORED_TABLES = {"alembic_version"}

# Variables copied from the caller's shell into the child, because `uv sync` must reach PyPI: a proxy and its certificate
# authority (the cloud sandbox and some company networks need them) and uv's own switches. Nothing about the app, the
# database or a feature flag is on this list, so a stray `DATABASE_URL` or `FLAG_*` in the shell cannot reach production's
# loader (which `DROP DATABASE`s what it is given).
PASSTHROUGH_ENV = (
    "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "no_proxy", "all_proxy",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
    "UV_NATIVE_TLS", "UV_SYSTEM_CERTS", "UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR", "UV_PYTHON",
)  # fmt: skip

# Placeholder for `Settings()`, which must resolve in the child that builds production's database; the child never calls a model.
CHILD_MODEL_NAME = "ci-placeholder"


class UnsafeUpgradeDatabaseError(RuntimeError):
    """The database URL points somewhere this script must not drop or migrate."""


class UpgradeFailedError(RuntimeError):
    """The branch's `alembic upgrade head` raised; the message is the database's own, never a connection string."""


def check_upgrade_database_url(url: URL) -> None:
    """Raise unless `url` is `calendar_e2e` or `calendar_upgrade_test` on this machine."""
    if url.database not in ALLOWED_DB_NAMES:
        raise UnsafeUpgradeDatabaseError(
            f"Refusing to use database {url.database!r}; it must be one of {sorted(ALLOWED_DB_NAMES)}."
        )
    if not is_local_host(url.host):
        raise UnsafeUpgradeDatabaseError(f"Refusing to use {url.database!r} on host {url.host!r}: it must be local.")


# ---------------------------------------------------------------------------
# Comparing row counts before and after the upgrade (no database needed)
# ---------------------------------------------------------------------------


def count_problems(before: Mapping[str, int], after: Mapping[str, int]) -> list[str]:
    """What the upgrade lost: a table with fewer rows, or one that vanished. A table that is new, or larger, is fine."""
    problems: list[str] = []
    for table, was in sorted(before.items()):
        if table not in after:
            problems.append(f"table {table} no longer exists ({was} rows before)")
        elif after[table] < was:
            problems.append(f"table {table} has {after[table]} rows after the upgrade, {was} before")
    return problems


@dataclass
class UpgradeReport:
    """What one run found: the revisions either side, the counts, and every reason it failed."""

    before_revision: str | None
    after_revision: str | None
    expected_head: str
    applied: list[str]  # revisions between the two, oldest first, when the chain can be read
    before_counts: dict[str, int]
    after_counts: dict[str, int]
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when nothing went wrong: the upgrade reached this branch's head and no table lost rows."""
        return not self.problems


# ---------------------------------------------------------------------------
# The database steps: upgrading and counting rows on a real PostgreSQL
# ---------------------------------------------------------------------------


async def table_counts(engine: AsyncEngine) -> dict[str, int]:
    """Row count of every ordinary table in `public` except Alembic's bookkeeping table."""
    async with engine.connect() as conn:
        names = (
            (await conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))).scalars().all()
        )
        counts: dict[str, int] = {}
        for name in sorted(names):
            if name in IGNORED_TABLES:
                continue
            # The name comes from the database's own catalog, never from user input; quoted for safety all the same.
            quoted = '"' + name.replace('"', '""') + '"'
            counts[name] = (await conn.execute(text(f"SELECT count(*) FROM {quoted}"))).scalar_one()  # noqa: S608
        return counts


async def current_revision(engine: AsyncEngine) -> str | None:
    """The revision in `alembic_version`, or None when the table is missing or empty."""
    async with engine.connect() as conn:
        exists = (await conn.execute(text("SELECT to_regclass('public.alembic_version')"))).scalar_one()
        if exists is None:
            return None
        return (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar_one_or_none()


def branch_config(extra_version_dirs: Sequence[Path] = ()):  # type: ignore[no-untyped-def]  # alembic's Config, untyped here on purpose
    """This checkout's Alembic `Config`, with any extra migration directories added to the real one (tests only)."""
    cfg = alembic_config()
    if extra_version_dirs:
        locations = [str(API_DIR / "migrations" / "versions"), *map(str, extra_version_dirs)]
        cfg.set_main_option("version_path_separator", "os")
        cfg.set_main_option("version_locations", os.pathsep.join(locations))
    return cfg


async def upgrade_to_head(engine: AsyncEngine, extra_version_dirs: Sequence[Path] = ()) -> None:
    """Run this branch's `alembic upgrade head` on a connection we own, like `app.testing.db.run_alembic`.

    The same hand-off as `run_alembic` (`config.attributes["connection"]`, so `migrations/env.py` skips its own URL and its
    `asyncio.run`), but built here because `run_alembic` accepts no extra version directories. Raises `UpgradeFailedError`
    with the database's own message (its first line) when a migration fails.
    """
    cfg = branch_config(extra_version_dirs)

    def _run(sync_conn: Connection) -> None:
        """The synchronous half of the upgrade: Alembic cannot await, so `run_sync` hands it this connection to run
        `upgrade head` on.
        """
        cfg.attributes["connection"] = sync_conn
        command.upgrade(cfg, "head")

    try:
        async with engine.connect() as conn:
            await conn.run_sync(_run)
            await conn.commit()
    except DBAPIError as exc:
        # asyncpg's wrapper prints "<class 'asyncpg...Error'>: the message"; the message is the part worth reading.
        first_line = str(exc.orig).splitlines()[0].split(">: ", 1)[-1] if exc.orig is not None else type(exc).__name__
        raise UpgradeFailedError(first_line) from exc


async def check_upgrade(engine: AsyncEngine, *, extra_version_dirs: Sequence[Path] = ()) -> UpgradeReport:
    """Count rows, upgrade to this branch's head, count again and report. `engine` already holds the populated base."""
    all_migrations: list[Migration] = load_directory(API_DIR / "migrations" / "versions")
    for directory in extra_version_dirs:
        all_migrations += load_directory(directory)
    expected_head = single_head(all_migrations)

    before_revision = await current_revision(engine)
    before_counts = await table_counts(engine)
    problems: list[str] = []
    try:
        await upgrade_to_head(engine, extra_version_dirs)
    except UpgradeFailedError as exc:
        problems.append(f"alembic upgrade head failed: {exc}")
    after_revision = await current_revision(engine)
    after_counts = await table_counts(engine)
    if not problems:
        if after_revision != expected_head:
            problems.append(f"database is at {after_revision} after the upgrade, expected the head {expected_head}")
        problems += count_problems(before_counts, after_counts)

    # The revisions this upgrade applied, oldest first, from the migration chain we already read.
    by_rev = {m.revision: m for m in all_migrations}
    chain: list[str] = []
    cursor: str | None = after_revision if after_revision in by_rev else expected_head
    while cursor is not None and cursor != before_revision and cursor in by_rev:
        chain.append(cursor)
        parents = by_rev[cursor].down_revisions
        cursor = parents[0] if parents else None
    applied = list(reversed(chain)) if before_revision is None or cursor == before_revision else []
    return UpgradeReport(before_revision, after_revision, expected_head, applied, before_counts, after_counts, problems)


def format_report(report: UpgradeReport, *, production_head: str | None = None) -> list[str]:
    """The lines to print: both revisions, the migrations applied, the counts and the verdict."""
    lines: list[str] = []
    if production_head is not None:
        lines.append(f"origin/production's head: {production_head}")
    lines.append(
        f"database before: {report.before_revision}; after: {report.after_revision}; this branch's head: {report.expected_head}"
    )
    if report.before_revision == report.expected_head:
        lines.append("no new migrations: nothing to upgrade, the database already sits at this branch's head")
    else:
        lines.append(f"migrations applied: {', '.join(report.applied) if report.applied else 'none read'}")
    for table in sorted(set(report.before_counts) | set(report.after_counts)):
        lines.append(f"  {table}: {report.before_counts.get(table, '-')} -> {report.after_counts.get(table, '-')}")
    for problem in report.problems:
        lines.append(f"FAIL {problem}")
    lines.append("populated upgrade OK" if report.ok else "populated upgrade FAILED")
    return lines


# ---------------------------------------------------------------------------
# Building production's database from production's own code
# ---------------------------------------------------------------------------


class Runner:
    """Starts a child process: argv, an explicit environment, a working directory; returns its exit status."""

    def __call__(self, argv: list[str], *, env: dict[str, str], cwd: Path) -> int:
        """Run one command as a child process in `cwd` with `env`, and return its exit status. The real runner; tests
        pass a fake that records the call.
        """
        return subprocess.run(argv, env=env, cwd=cwd, check=False).returncode  # noqa: S603 - a list, no shell


@contextmanager
def production_worktree(git: Git, ref: str, parent: Path) -> Iterator[Path]:
    """A detached worktree of `ref` under `parent` (outside the checkout), always removed afterwards, even on failure."""
    path = parent / "production"
    added = git(["worktree", "add", "--detach", str(path), ref])
    if added.returncode != 0:
        raise GraphError(f"git cannot make a worktree of {ref}")
    try:
        yield path
    finally:
        git(["worktree", "remove", "--force", str(path)])


def build_base_in_production_worktree(
    *,
    git: Git,
    run: Callable[..., int],
    database_url: URL,
    ref: str,
    environ: Mapping[str, str],
    say: Callable[[str], None],
) -> None:
    """Build and fill the database with `ref`'s own code: `uv sync --locked`, then its `app.testing.e2e_database`."""
    with (
        tempfile.TemporaryDirectory(prefix="populated-upgrade-") as parent,
        production_worktree(git, ref, Path(parent)) as tree,
    ):
        api = tree / "apps" / "api"
        # A minimal environment: PATH, HOME, the network variables on PASSTHROUGH_ENV and the two variables `Settings()`
        # needs. Nothing else from a developer's shell or `.env` reaches the child, as in `scripts/hosted_worker.py`.
        env = {name: environ[name] for name in PASSTHROUGH_ENV if name in environ}
        env |= {
            "PATH": environ.get("PATH", ""),
            "HOME": environ.get("HOME", ""),
            "DATABASE_URL": database_url.render_as_string(hide_password=False),
            "MODEL_NAME": CHILD_MODEL_NAME,
        }
        say(f"Building the base database with {ref}'s own code (uv sync, then app.testing.e2e_database) ...")
        if run(["uv", "sync", "--locked"], env=env, cwd=api) != 0:
            raise GraphError(f"`uv sync --locked` failed in the {ref} worktree")
        if run(["uv", "run", "python", "-m", "app.testing.e2e_database"], env=env, cwd=api) != 0:
            raise GraphError(f"{ref}'s app.testing.e2e_database failed")


async def _check_on(database_url: URL) -> UpgradeReport:
    """Open an engine on `database_url`, run `check_upgrade` on it and always close the engine afterwards, so the
    command does not leave a connection to the shared test database open.
    """
    engine = create_async_engine(database_url, poolclass=NullPool)
    try:
        return await check_upgrade(engine)
    finally:
        await engine.dispose()


def run(
    *,
    ref: str,
    database_url: URL,
    git: Git,
    runner: Callable[..., int],
    say: Callable[[str], None],
    environ: Mapping[str, str],
) -> int:
    """Build production's database from `ref`, upgrade it with this branch and print the result; return the exit status."""
    try:
        check_upgrade_database_url(database_url)
        production_head = single_head(load_ref(git, ref, VERSIONS_DIR))
        build_base_in_production_worktree(
            git=git, run=runner, database_url=database_url, ref=ref, environ=environ, say=say
        )
        report = asyncio.run(_check_on(database_url))
    except (UnsafeUpgradeDatabaseError, GraphError) as exc:
        say(f"Could not run: {exc}")
        return EXIT_COULD_NOT_RUN
    for line in format_report(report, production_head=production_head):
        say(line)
    return EXIT_OK if report.ok else EXIT_FAILED


def main(argv: list[str], environ: Mapping[str, str] | None = None) -> int:
    """Command line for `make upgrade-check`: needs `DATABASE_URL` pointing at the local throwaway database and `uv` on
    the path, takes an optional git ref (default `origin/production`) and returns the exit status (0 held, 1 did not,
    2 could not run).
    """
    environ = os.environ if environ is None else environ
    raw = environ.get("DATABASE_URL")
    if not raw:
        print(f"Could not run: DATABASE_URL is not set; point it at a local database named {E2E_DB_NAME}.")
        return EXIT_COULD_NOT_RUN
    if shutil.which("uv") is None:
        print("Could not run: `uv` was not found on PATH.")
        return EXIT_COULD_NOT_RUN
    ref = argv[0] if argv else "origin/production"
    return run(
        ref=ref,
        database_url=make_url(raw),
        git=run_git,
        runner=Runner(),
        say=print,
        environ=environ,
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
