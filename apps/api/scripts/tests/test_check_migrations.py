"""The drop check: which migrations take something away ([Beta1-T9: The drop check], Beta1-D9, [Beta1-F2: The drop check must read `upgrade()` only], [Req-OPS-7: non-additive migrations are flagged]).

WHAT THIS COVERS
  `scripts/check_migrations.py` reads the `upgrade()` function of each migration a branch adds and reports a dropped
  column or table, a rename, and a removed enum value, unless the migration carries a reviewed marker. The rule itself,
  `non_additive_findings`, is [Beta1-K2: what counts as non-additive]. The marker handling, the notices, the exit statuses and `--no-new-migrations` are
  written around it and are tested apart from it.

WHERE THE EXPECTED VALUES COME FROM
  Each case is a migration source written in this file, with the verdict written next to it from what Req-OPS-7 and
  [Beta1-D9: The drop check] say, not computed by the rule. The one test that reads real files reads the repository's own migrations: all of
  them must pass, so a rule that flags `c4a1e5b7d903`'s `UPDATE metro SET slug ...` (a false positive) fails here.
"""

import ast
import re
from pathlib import Path

import pytest

from scripts.check_migrations import (
    EXIT_FINDINGS,
    EXIT_OK,
    EXIT_UNREADABLE,
    SQL_PATTERNS,
    Finding,
    check_migration,
    narrowing_notices,
    reviewed_marker,
    run,
    upgrade_function,
)
from scripts.gitio import GitResult
from scripts.migration_graph import Migration, load_directory, parse_migration

REAL_VERSIONS = Path(__file__).resolve().parents[2] / "migrations" / "versions"
HEADER = 'revision = "r1"\ndown_revision = "r0"\n\nimport sqlalchemy as sa\nfrom alembic import op\nfrom sqlalchemy.dialects import postgresql\n\n'


def migration(upgrade_body: str, downgrade_body: str = "pass", extra: str = "") -> Migration:
    """A migration whose `upgrade()` and `downgrade()` have the given bodies, optionally with module-level extras."""
    indent = lambda text: "\n".join("    " + line for line in text.splitlines())  # noqa: E731 - a one-line test helper
    source = (
        HEADER
        + extra
        + f"\ndef upgrade() -> None:\n{indent(upgrade_body)}\n\n\ndef downgrade() -> None:\n{indent(downgrade_body)}\n"
    )
    return parse_migration("r1_test.py", source)


# ---------------------------------------------------------------------------
# The rule ([Beta1-K2: what counts as non-additive])
# ---------------------------------------------------------------------------

ADDITIVE = {
    "add_column": 'op.add_column("show", sa.Column("note", sa.String(), nullable=True))',
    "create_table": 'op.create_table("thing", sa.Column("id", sa.Integer(), primary_key=True))',
    "create_index": 'op.create_index("ix_show_date", "show", ["date"])',
    "update through execute": "op.execute(\"UPDATE metro SET slug = 'msp' WHERE name = 'x'\")",
}


@pytest.mark.parametrize("body", ADDITIVE.values(), ids=ADDITIVE.keys())
def test_additive_operations_pass(body: str) -> None:
    """Proves: adding a column, a table or an index, and a data `UPDATE` through `op.execute`, are not findings. A rule
    that flagged them would make every migration need a reviewed marker, which is the same as no rule."""
    verdict = check_migration(migration(body))
    assert verdict.findings == []
    assert not verdict.failed


NON_ADDITIVE = {
    "drop_column": 'op.drop_column("show", "note")',
    "drop_table": 'op.drop_table("thing")',
    "rename_table": 'op.rename_table("a", "b")',
    "rename a column": 'op.alter_column("show", "a", new_column_name="b")',
    "raw DROP COLUMN": 'op.execute("ALTER TABLE show DROP COLUMN note")',
    "raw RENAME": 'op.execute("ALTER TABLE show RENAME TO shows")',
    "raw DROP TYPE (enum value removed)": 'op.execute("DROP TYPE old_status")',
    "drop through text()": 'op.execute(sa.text("alter table show drop column note"))',
    "batch_op.drop_column": 'with op.batch_alter_table("show") as batch_op:\n    batch_op.drop_column("note")',
    "enum dropped by a type object": 'postgresql.ENUM("a", "b", name="status").drop(op.get_bind())',
}


@pytest.mark.parametrize("body", NON_ADDITIVE.values(), ids=NON_ADDITIVE.keys())
def test_non_additive_operations_are_flagged(body: str) -> None:
    """Proves: each way [Req-OPS-7: non-additive migrations are flagged] names (a dropped column or table, a rename, a removed enum value, whether by a typed
    call, raw SQL, a batch operation or a type object's `.drop(...)`) is a finding in `upgrade()`. The batch and `.drop`
    cases are the likeliest to be missed by a rule that matches `op.` only."""
    verdict = check_migration(migration(body))
    assert verdict.findings, "expected at least one finding"
    assert verdict.failed  # no marker, so it fails


def test_the_same_calls_in_downgrade_only_pass() -> None:
    """Proves: `downgrade()` is never read ([Beta1-F2: The drop check must read `upgrade()` only]). Every `downgrade()` here drops what its `upgrade()` added, by
    design, so a scan of the whole file would flag every migration ever written."""
    verdict = check_migration(
        migration(ADDITIVE["add_column"], 'op.drop_column("show", "note")\nop.drop_table("thing")')
    )
    assert verdict.findings == []
    assert not verdict.failed


def test_every_real_migration_passes() -> None:
    """Proves: none of the repository's own migrations is a false positive, in particular `c4a1e5b7d903`, whose `UPDATE
    metro SET slug ...` and `alter_column(nullable=False)` must be allowed (the latter only as a notice). Expected: all
    six pass, read from the files, not from a list in this test."""
    migrations = load_directory(REAL_VERSIONS)
    assert len(migrations) >= 6
    for m in migrations:
        verdict = check_migration(m)
        assert not verdict.failed, f"{m.path}: {verdict.problems}"


# ---------------------------------------------------------------------------
# The marker, the notices and the exit statuses (written around the rule)
# ---------------------------------------------------------------------------


def test_a_non_empty_marker_passes_and_is_reported() -> None:
    """Proves: a migration with a finding and `NON_ADDITIVE_REVIEWED = "<why>"` does not fail, and carries its reason so
    `make promote` can show it and ask for the revision id. The marker is the one escape and is read from the syntax
    tree, so the edit rule (which compares syntax) sees it."""
    verdict = check_migration(
        migration('op.drop_column("show", "note")', extra='NON_ADDITIVE_REVIEWED = "the column was never read"\n')
    )
    assert not verdict.failed
    assert verdict.reviewed
    assert verdict.reviewed_reason == "the column was never read"


@pytest.mark.parametrize("marker", ['""', '"   "'], ids=["empty", "blank"])
def test_an_empty_marker_fails(marker: str) -> None:
    """Proves: a blank reason is not a review. An empty or whitespace-only marker fails the migration, even when there is
    nothing else wrong with it, so the marker cannot be pasted in as a habit."""
    verdict = check_migration(migration(ADDITIVE["add_column"], extra=f"NON_ADDITIVE_REVIEWED = {marker}\n"))
    assert verdict.failed
    assert any("empty" in p for p in verdict.problems)


def test_narrowing_is_a_notice_not_a_failure() -> None:
    """Proves: `alter_column(nullable=False)` and a type change are printed as notices and do not fail ([Req-OPS-7:
    non-additive migrations are flagged] names only drops, renames and enum removals, and `c4a1e5b7d903` narrows safely
    after a backfill). This test calls the notice function alone, so it does not depend on the rule."""
    source = migration('op.alter_column("show", "a", nullable=False)\nop.alter_column("show", "b", type_=sa.Text())')
    tree = ast.parse(source.source)
    fn = upgrade_function(tree)
    assert fn is not None
    messages = [n.message for n in narrowing_notices(fn)]
    assert any("NOT NULL" in m for m in messages)
    assert any("type" in m for m in messages)


@pytest.mark.parametrize(
    "sql",
    [
        "ALTER TABLE show DROP notes",
        "alter table show drop if exists notes",
        "ALTER TABLE show\n  DROP\n  notes",
        "ALTER TABLE show DROP COLUMN notes",
        "ALTER TABLE show ADD COLUMN x int, DROP notes",
        "DROP TABLE show",
        "DROP TYPE show_status",
        "ALTER TABLE show RENAME COLUMN a TO b",
    ],
)
def test_the_sql_patterns_see_every_spelling_of_a_drop(sql: str) -> None:
    """Proves ([Beta1-CR1-5: the drop check misses some spellings]): the raw-SQL patterns match a column drop written without the optional word COLUMN (`ALTER TABLE x DROP y`, which Postgres accepts),
    across newlines and in any case. Written from the Postgres grammar, not from the patterns. This does not need the [Beta1-K2: what counts as non-additive] rule: the patterns are a constant it reads."""
    assert any(re.search(pattern, sql, re.IGNORECASE) for pattern in SQL_PATTERNS.values()), sql


@pytest.mark.parametrize(
    "sql",
    [
        "ALTER TABLE show DROP CONSTRAINT ck_show_price",
        "ALTER TABLE show ALTER COLUMN notes DROP DEFAULT",
        "ALTER TABLE show ALTER COLUMN notes DROP NOT NULL",
        "ALTER TABLE show ADD COLUMN notes text",
        "CREATE INDEX ix_show_date ON show (date)",
    ],
)
def test_the_sql_patterns_leave_additive_statements_alone(sql: str) -> None:
    """Proves ([Beta1-CR1-5: the drop check misses some spellings]): loosening a column (DROP NOT NULL, DROP DEFAULT) or dropping a constraint is not a drop of data, so the wider drop pattern must not flag it."""
    assert not any(re.search(pattern, sql, re.IGNORECASE) for pattern in SQL_PATTERNS.values()), sql


def test_sql_held_in_a_constant_is_a_notice_not_a_silent_pass() -> None:
    """Proves ([Beta1-CR1-5: the drop check misses some spellings]): an `op.execute` whose argument has no string constant to read (SQL kept in a module constant or built by a helper) is printed as a
    notice, so the check never reports "additive" for SQL it could not read. A readable `op.execute("...")` gives no such notice. Calls the notice function alone, so it
    does not depend on the [Beta1-K2: what counts as non-additive] rule."""
    unreadable = ast.parse(migration("op.execute(SQL)", extra='SQL = "ALTER TABLE show DROP notes"').source)
    fn = upgrade_function(unreadable)
    assert fn is not None
    assert any("cannot read" in n.message for n in narrowing_notices(fn))
    readable = ast.parse(migration("op.execute(\"UPDATE show SET notes = ''\")").source)
    fn = upgrade_function(readable)
    assert fn is not None
    assert not any("cannot read" in n.message for n in narrowing_notices(fn))


def test_reviewed_marker_is_read_from_the_syntax_tree() -> None:
    """Proves: the marker is found as a plain or annotated module-level string, is None when absent, and a non-string
    value reads as empty (so it fails rather than hiding). Independent of the rule."""
    assert reviewed_marker(ast.parse('NON_ADDITIVE_REVIEWED = "why"\n')) == "why"
    assert reviewed_marker(ast.parse('NON_ADDITIVE_REVIEWED: str = "why"\n')) == "why"
    assert reviewed_marker(ast.parse("x = 1\n")) is None
    assert reviewed_marker(ast.parse("NON_ADDITIVE_REVIEWED = make_reason()\n")) == ""


# A fake rule for the exit-status tests, so they test the command's exit statuses and not the rule.
def fake_rule(fn: ast.FunctionDef) -> list[Finding]:
    """Flags any `upgrade()` that calls `drop_column`; a stand-in for the real rule."""
    return [
        Finding(n.lineno, "drop_column drops existing data")
        for n in ast.walk(fn)
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "drop_column"
    ]


class TreeGit:
    """A git whose `ls-tree` and `show` serve one fixed base tree."""

    def __init__(self, files: dict[str, str]) -> None:
        """`files` maps a migration's path to its source text."""
        self.files = files

    def __call__(self, args: list[str]) -> GitResult:
        """Answer `git ls-tree` with the paths and `git show` with the source; any other command is a mistake in the
        test.
        """
        if args[0] == "ls-tree":
            return GitResult(0, "\n".join(self.files) + "\n")
        if args[0] == "show":
            return GitResult(0, self.files[args[1].partition(":")[2]])
        raise AssertionError(args)


def head_dir_with(tmp_path: Path, *bodies: str) -> Path:
    """A head directory holding the base migration plus one added migration per body."""
    base = 'revision = "r0"\ndown_revision = None\n\ndef upgrade() -> None:\n    pass\n'
    (tmp_path / "r0_base.py").write_text(base, encoding="utf-8")
    previous = "r0"
    for index, body in enumerate(bodies, start=1):
        text = f'revision = "n{index}"\ndown_revision = "{previous}"\n\ndef upgrade() -> None:\n    {body}\n'
        (tmp_path / f"n{index}_added.py").write_text(text, encoding="utf-8")
        previous = f"n{index}"
    return tmp_path


BASE_TREE = {"v/r0_base.py": 'revision = "r0"\ndown_revision = None\n\ndef upgrade() -> None:\n    pass\n'}


def run_check(tmp_path: Path, *bodies: str, no_new: bool = False) -> tuple[int, list[str]]:
    """Run the command over a head directory with the given added migrations; return (exit status, printed lines)."""
    lines: list[str] = []
    status = run(
        base="origin/production",
        head_dir=head_dir_with(tmp_path, *bodies),
        versions_dir="v",
        git=TreeGit(BASE_TREE),
        say=lines.append,
        no_new_migrations=no_new,
        findings_fn=fake_rule,
    )
    return status, lines


def test_no_new_migrations_exits_zero(tmp_path: Path) -> None:
    """Proves: a branch that adds nothing passes and says so (the state of `make migration-check` on today's branch)."""
    status, lines = run_check(tmp_path)
    assert status == EXIT_OK
    assert "No new migrations" in lines[0]


def test_an_additive_migration_exits_zero(tmp_path: Path) -> None:
    """Proves: an added migration with no finding passes and is labelled additive."""
    status, lines = run_check(tmp_path, "pass")
    assert status == EXIT_OK
    assert any("additive" in line for line in lines)


def test_an_unreviewed_finding_exits_one(tmp_path: Path) -> None:
    """Proves: a finding with no marker fails with exit 1, names the line, and says how to review it."""
    status, lines = run_check(tmp_path, 'op.drop_column("a", "b")')
    assert status == EXIT_FINDINGS
    assert any("FAIL" in line and "drop_column" in line for line in lines)
    assert any("NON_ADDITIVE_REVIEWED" in line for line in lines)


def test_no_new_migrations_flag_fails_when_one_is_added(tmp_path: Path) -> None:
    """Proves: `--no-new-migrations` (the hotfix lane, [Beta1-D11: The hotfix lane]) fails with exit 1 when the branch adds any migration,
    even a harmless one, and names it, and passes when it adds none."""
    status, lines = run_check(tmp_path, "pass", no_new=True)
    assert status == EXIT_FINDINGS
    assert "n1" in lines[0]
    (tmp_path / "empty").mkdir()
    assert run_check(tmp_path / "empty", no_new=True)[0] == EXIT_OK


def test_an_unreadable_migration_exits_two(tmp_path: Path) -> None:
    """Proves: a migration that cannot be parsed ends with exit 2 and a message, not a crash and not a pass."""
    head = head_dir_with(tmp_path)
    (head / "n1_broken.py").write_text("def (:\n", encoding="utf-8")
    lines: list[str] = []
    status = run(
        base="origin/production",
        head_dir=head,
        versions_dir="v",
        git=TreeGit(BASE_TREE),
        say=lines.append,
        no_new_migrations=False,
        findings_fn=fake_rule,
    )
    assert status == EXIT_UNREADABLE
    assert "Cannot read" in lines[0]
