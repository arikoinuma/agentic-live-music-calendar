"""The drop check: does a migration this branch adds take anything away? ([Beta1-D9: The drop check], [Req-OPS-7: non-additive migrations are flagged])

Run, from the repository root:   make migration-check [MIGRATION_BASE=origin/production]
or from apps/api:                uv run python -m scripts.check_migrations --base origin/production [--no-new-migrations]

WHAT IT IS: every migration in a Beta drop is meant to be additive ([Beta-D1: migrations in a drop are additive, and a
script says so]), because the previous release must still run on the new database for as long as a rollback might be
needed. This is the tripwire for that rule: it reads the `upgrade()` function of each migration added since a base and
reports a dropped column or table, a rename, and a removed enum value. It is a tripwire, not a proof: it cannot see a
`NOT NULL` added with no backfill or an `UPDATE` that rewrites many rows (the populated upgrade and the Neon rehearsal
are the other checks). It reads `upgrade()` itself: a drop inside a helper function that `upgrade()` calls is not seen, and SQL kept in a
constant is printed as a notice rather than read ([Beta1-CR1-5: the drop check misses some spellings]).

THE ESCAPE: a migration may carry a module-level constant
    NON_ADDITIVE_REVIEWED = "why this is safe, in a sentence"
It is then reported but not failed, and `make promote` asks the operator to type its revision id before it goes on. It is
a constant, not a comment, so the syntax-tree comparison of `scripts/migration_graph.py` sees it. An EMPTY marker fails
(a blank reason is not a review). Narrowing (`alter_column` with `nullable=False` or a new type) is printed as a NOTICE
and does not fail: [Req-OPS-7: non-additive migrations are flagged] names only drops, renames and enum removals, and
`c4a1e5b7d903` narrows safely after a backfill.

EXIT STATUS: 0 clean, or every finding is reviewed; 1 a finding without a reviewed marker, or `--no-new-migrations` and
one was added; 2 a migration that cannot be read.

HOW THIS FILE IS ORGANISED: `non_additive_findings` is the rule ([Beta1-K2: what counts as non-additive], the one decision in the file); `check_migration` applies it to one file's source and honours the marker; `check_added` runs it over what a branch
adds; `run` and `main` are the command. `scripts/promote.py` imports `check_migration`, so CI and the operator see one
verdict.

docs/dev/implementations/beta/beta1-release-tooling.md, Beta1-D9, [Beta1-F2: The drop check must read `upgrade()` only], Beta1-K2, [Beta1-T9: The drop check].
"""

import argparse
import ast
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from scripts.gitio import API_DIR, Git, run_git
from scripts.migration_graph import VERSIONS_DIR, GraphError, Migration, compare, load_directory, load_ref

# Exit statuses (see the module docstring).
EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_UNREADABLE = 2

# What raw SQL in `op.execute(...)` may say that takes something away. Applied only to string constants inside an
# `execute` call (so the word RENAME in an ordinary string elsewhere never matches). Postgres cannot remove an enum
# value in place, so removing one shows as a dropped type or a renamed column, and as these statements.
SQL_PATTERNS = {
    "DROP COLUMN": r"\bDROP\s+COLUMN\b",
    # Postgres makes the word COLUMN optional: `ALTER TABLE show DROP notes` drops one. Loosening a column (DROP NOT NULL, DROP DEFAULT) or dropping a
    # constraint or identity is not a loss of data, so those are excluded ([Beta1-CR1-5: the drop check misses some spellings]).
    "DROP (column, written without COLUMN)": r"\bALTER\s+TABLE\b[^;]*?\bDROP\s+(?!COLUMN\b|CONSTRAINT\b|DEFAULT\b|NOT\s+NULL\b|IDENTITY\b|EXPRESSION\b)\w",
    "DROP TABLE": r"\bDROP\s+TABLE\b",
    "RENAME": r"\bRENAME\b",
    "DROP TYPE": r"\bDROP\s+TYPE\b",
}


@dataclass(frozen=True)
class Finding:
    """One thing a migration does that the drop rule forbids (or, for a notice, merely mentions): its line and the reason."""

    line: int
    message: str


def string_constants(node: ast.AST) -> list[str]:
    """Every string constant anywhere inside `node` (so `op.execute(sa.text("..."))` is read as well as `op.execute("...")`)."""
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def upgrade_function(tree: ast.Module) -> ast.FunctionDef | None:
    """The module-level `upgrade` function, or None when the file has none."""
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "upgrade":
            return node
    return None


def non_additive_findings(upgrade_fn: ast.FunctionDef) -> list[Finding]:
    """Everything in this `upgrade()` that drops, renames or removes ([Beta1-K2: what counts as non-additive])."""
    # The rule is about `upgrade()` only (a `downgrade()` drops by design, [Beta1-F2: The drop check must read `upgrade()` only]), and "non-additive" means the three things
    # [Req-OPS-7: non-additive migrations are flagged] names: a column or table dropped, a column or table renamed, an enum value removed. Alembic has no "drop enum
    # value", so that last one shows as a dropped or renamed TYPE (Postgres cannot remove a value in place: the migration makes
    # a new type, moves the column and drops the old one), and as raw SQL through `op.execute`. This is a tripwire for the drop
    # rule (Beta-D1), so a false alarm costs one reviewed marker and a miss costs a broken rollback: err towards flagging.
    # The calls are matched by attribute name, not by `op.` specifically, so `batch_op.drop_column` is seen too, and the raw SQL
    # is searched only inside `op.execute` (so the word RENAME in an ordinary string never matches).
    findings: list[Finding] = []
    for node in ast.walk(upgrade_fn):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.attr if isinstance(node.func, ast.Attribute) else None
        if name in {"drop_column", "drop_table"}:
            findings.append(Finding(node.lineno, f"{name} drops existing data"))
        elif name == "rename_table" or (
            name == "alter_column" and any(k.arg == "new_column_name" for k in node.keywords)
        ):
            findings.append(Finding(node.lineno, "renames a column or table"))
        elif (
            name == "drop"
        ):  # any `.drop(...)` call: `postgresql.ENUM(...).drop(...)` removes the old enum type; flagged
            findings.append(
                Finding(node.lineno, "drops an object (an enum type, when a value was removed)")
            )  # whatever its receiver
        # (every `.drop(...)` in `upgrade()` is flagged on purpose: an additive migration has no use for one)
        elif name == "execute":
            for text in string_constants(node):
                for label, pattern in SQL_PATTERNS.items():  # DROP COLUMN, DROP TABLE, RENAME, DROP TYPE
                    if re.search(pattern, text, re.IGNORECASE):
                        findings.append(Finding(node.lineno, f"raw SQL: {label}"))
    return findings


def narrowing_notices(upgrade_fn: ast.FunctionDef) -> list[Finding]:
    """What is printed but never failed ([Beta1-D9: The drop check]): `alter_column` calls that make a column stricter (`nullable=False`) or change its type, and
    `op.execute` calls whose SQL this check cannot read (it is in a constant or built by a helper), so "additive" is never said about SQL nobody read ([Beta1-CR1-5: the drop check misses some spellings])."""
    notices: list[Finding] = []
    for node in ast.walk(upgrade_fn):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "execute"
            and not string_constants(node)
        ):
            notices.append(Finding(node.lineno, "op.execute(...) with SQL this check cannot read: read it by hand"))
        if not (
            isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "alter_column"
        ):
            continue
        for keyword in node.keywords:
            if keyword.arg == "nullable" and isinstance(keyword.value, ast.Constant) and keyword.value.value is False:
                notices.append(Finding(node.lineno, "makes a column NOT NULL (safe only after a backfill)"))
            elif keyword.arg == "type_":
                notices.append(Finding(node.lineno, "changes a column's type"))
    return notices


def reviewed_marker(tree: ast.Module) -> str | None:
    """The text of a module-level `NON_ADDITIVE_REVIEWED = "..."`, or None when there is no such constant.

    Read from the syntax tree, never by importing the file. A marker that is not a plain string reads as an empty one,
    which `check_migration` then fails: a non-literal reason cannot be shown to a reviewer.
    """
    for node in tree.body:
        targets: list[str] = []
        value: ast.expr | None = None
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets, value = [node.target.id], node.value
        if "NON_ADDITIVE_REVIEWED" in targets:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                return value.value
            return ""
    return None


@dataclass
class MigrationVerdict:
    """What the drop check says about one migration."""

    revision: str
    path: str
    findings: list[Finding] = field(default_factory=list)  # forbidden things found
    notices: list[Finding] = field(default_factory=list)  # narrowing, printed only
    reviewed_reason: str | None = None  # the marker's text, when the migration carries a non-empty one
    problems: list[str] = field(default_factory=list)  # why it FAILS (an unreviewed finding, an empty marker)

    @property
    def failed(self) -> bool:
        """True when the migration fails the check: `problems` is not empty (a forbidden change nobody marked as
        reviewed, or a reviewed marker with no reason in it).
        """
        return bool(self.problems)

    @property
    def reviewed(self) -> bool:
        """True when it has findings that a non-empty marker accepts (so `make promote` asks for the revision id)."""
        return bool(self.findings) and self.reviewed_reason is not None and not self.problems


def check_migration(
    migration: Migration,
    findings_fn: Callable[[ast.FunctionDef], list[Finding]] = non_additive_findings,
) -> MigrationVerdict:
    """Apply the drop rule to one migration and honour its marker. `findings_fn` is the rule (injected so `promote`'s
    tests can run on fakes while the real rule is still a gap)."""
    tree = ast.parse(migration.source)
    fn = upgrade_function(tree)
    if fn is None:
        raise GraphError(f"{migration.path}: has no module-level upgrade() function")
    verdict = MigrationVerdict(revision=migration.revision, path=migration.path)
    verdict.findings = findings_fn(fn)
    verdict.notices = narrowing_notices(fn)
    marker = reviewed_marker(tree)
    if marker is not None and not marker.strip():
        verdict.problems.append("NON_ADDITIVE_REVIEWED is empty: say why this migration is safe")
    elif marker is not None:
        verdict.reviewed_reason = marker.strip()
    if verdict.findings and verdict.reviewed_reason is None and not verdict.problems:
        for f in verdict.findings:
            verdict.problems.append(f"line {f.line}: {f.message}")
        verdict.problems.append('add NON_ADDITIVE_REVIEWED = "<why this is safe>" if the migration is meant to do this')
    return verdict


def check_added(
    added: list[Migration],
    findings_fn: Callable[[ast.FunctionDef], list[Finding]] = non_additive_findings,
) -> list[MigrationVerdict]:
    """The verdict of each migration a branch adds, in order."""
    return [check_migration(m, findings_fn) for m in added]


def run(
    *,
    base: str,
    head_dir: Path | None,
    versions_dir: str,
    git: Git,
    say: Callable[[str], None],
    no_new_migrations: bool,
    findings_fn: Callable[[ast.FunctionDef], list[Finding]] = non_additive_findings,
) -> int:
    """Check what the working tree (or `head_dir`) adds over `base`, print the result and return the exit status."""
    try:
        base_migrations = load_ref(git, base, versions_dir)
        head_migrations = load_directory(head_dir if head_dir is not None else API_DIR / "migrations" / "versions")
        diff = compare(base_migrations, head_migrations)
        verdicts = check_added(diff.added, findings_fn)
    except (GraphError, SyntaxError) as exc:
        say(f"Cannot read the migrations: {exc}")
        return EXIT_UNREADABLE

    if not diff.added:
        say(f"No new migrations since {base}.")
        return EXIT_OK
    if no_new_migrations:
        say(
            f"Refused: this change may not add a migration (a hotfix is code only), but it adds: {', '.join(m.revision for m in diff.added)}."
        )
        return EXIT_FINDINGS

    failed = False
    for v in verdicts:
        say(f"{v.revision} ({v.path}):")
        for n in v.notices:
            say(f"  notice, line {n.line}: {n.message}")
        if v.reviewed:
            say(f"  reviewed non-additive: {v.reviewed_reason}")
            for f in v.findings:
                say(f"  line {f.line}: {f.message}")
        elif v.failed:
            failed = True
            for p in v.problems:
                say(f"  FAIL {p}")
        else:
            say("  additive")
    return EXIT_FINDINGS if failed else EXIT_OK


def main(argv: list[str]) -> int:
    """Command line for `make migration-check`: compares this branch's migrations with `--base` (default
    `origin/production`), prints what it found and returns the exit status (0 clean or reviewed, 1 a finding, 2
    unreadable).
    """
    parser = argparse.ArgumentParser(
        description="Fail if a migration this branch adds drops, renames or removes something."
    )
    parser.add_argument(
        "--base",
        default="origin/production",
        help="the git ref the branch is compared with (default origin/production)",
    )
    parser.add_argument(
        "--no-new-migrations", action="store_true", help="fail if the branch adds any migration (a hotfix)"
    )
    args = parser.parse_args(argv)
    return run(
        base=args.base,
        head_dir=None,
        versions_dir=VERSIONS_DIR,
        git=run_git,
        say=print,
        no_new_migrations=args.no_new_migrations,
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
