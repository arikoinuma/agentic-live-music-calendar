"""The migration graph and the "did this edit change the code?" comparison ([Beta1-T10: The migration graph], [Beta1-D8: Migration policy in `make promote`], Beta1-F1).

WHAT THIS COVERS
  `scripts/migration_graph.py` reads each migration's revision and parent from its syntax tree, finds the head, and decides
  whether an edit to an applied migration changed its code. `make promote` and the drop check both rely on it, so a
  mistake here would either refuse today's real promotion (an exact text comparison does, because five applied
  migrations differ between `origin/production` and `origin/main` in docstrings and comments only: [Beta1-F1: An exact "no edit to applied migrations" rule refuses today's drop]) or let a
  real edit to applied code through.

WHERE THE EXPECTED VALUES COME FROM
  Nothing is read from the module under test. The head-finding cases use a small fixture directory written by the test
  itself (so a later milestone's new migration never edits this test); the real directory is only asked for "exactly one
  head". The comparison cases use two real before-and-after pairs checked in under `scripts/tests/data/` as plain text,
  read once with `git show` on December 21, 2026 (so the test needs no git ref: CI's `Python (apps/api)` job has a
  shallow checkout), plus tiny sources written inline.
"""

from pathlib import Path

import pytest

from scripts.gitio import GitResult
from scripts.migration_graph import (
    GraphError,
    Migration,
    compare,
    find_heads,
    load_directory,
    load_ref,
    parse_migration,
    same_syntax,
    scaffold_changed,
    single_head,
)

DATA = Path(__file__).parent / "data"
REAL_VERSIONS = Path(__file__).resolve().parents[2] / "migrations" / "versions"


def migration_source(revision: str, down: str | None, body: str = "pass") -> str:
    """A minimal migration file: its identifiers and one function, in the form Alembic writes them."""
    down_literal = "None" if down is None else repr(down)
    return (
        f'"""A test migration."""\n\nrevision = {revision!r}\ndown_revision = {down_literal}\n\n\n'
        f"def upgrade() -> None:\n    {body}\n"
    )


def write_chain(directory: Path, chain: list[tuple[str, str | None]]) -> None:
    """Write one migration file per (revision, parent) pair into `directory`."""
    for revision, down in chain:
        (directory / f"{revision}_test.py").write_text(migration_source(revision, down), encoding="utf-8")


# ---------------------------------------------------------------------------
# Reading one file
# ---------------------------------------------------------------------------


def test_parse_reads_plain_and_annotated_identifiers() -> None:
    """Proves: both forms Alembic writes are understood (the first migration uses plain assignments, the rest annotate
    them), a tuple parent is a merge, and `None` is the first migration. A reader that only knew one form would see a
    chain with no head."""
    plain = parse_migration("a.py", 'revision = "a1"\ndown_revision = None\n')
    annotated = parse_migration("b.py", 'revision: str = "b2"\ndown_revision: str | Sequence[str] | None = "a1"\n')
    merge = parse_migration("c.py", 'revision = "c3"\ndown_revision = ("a1", "b2")\n')
    assert (plain.revision, plain.down_revisions) == ("a1", ())
    assert (annotated.revision, annotated.down_revisions) == ("b2", ("a1",))
    assert merge.down_revisions == ("a1", "b2")


@pytest.mark.parametrize(
    "source",
    [
        "def (:\n",
        "down_revision = None\n",
        "revision = 5\ndown_revision = None\n",
        'revision = "a"\ndown_revision = 5\n',
    ],
    ids=["syntax error", "no revision", "revision not a string", "parent not a string"],
)
def test_parse_refuses_what_it_cannot_read(source: str) -> None:
    """Proves: a migration that cannot be read raises `GraphError` naming the file, rather than being skipped. A skipped
    file would silently drop a migration out of "what this drop adds"."""
    with pytest.raises(GraphError, match=r"x\.py"):
        parse_migration("x.py", source)


# ---------------------------------------------------------------------------
# The graph
# ---------------------------------------------------------------------------


def test_head_of_a_fixture_chain(tmp_path: Path) -> None:
    """Proves: the head is the one revision nothing follows, found from the files' own identifiers. The filename's date
    prefix plays no part (the first real migration has none), so the names here deliberately carry none."""
    write_chain(tmp_path, [("a1", None), ("b2", "a1"), ("c3", "b2")])
    migrations = load_directory(tmp_path)
    assert find_heads(migrations) == ["c3"]
    assert single_head(migrations) == "c3"


def test_two_heads_is_an_error(tmp_path: Path) -> None:
    """Proves: a branch in the chain (two migrations both following `a1`) is refused and both heads are named. Two heads
    would make `alembic upgrade head` fail on the deploy, which is the moment this check exists to prevent."""
    write_chain(tmp_path, [("a1", None), ("b2", "a1"), ("c3", "a1")])
    with pytest.raises(GraphError, match="b2, c3"):
        single_head(load_directory(tmp_path))


def test_two_files_with_the_same_revision_id_are_an_error(tmp_path: Path) -> None:
    """Proves ([Beta1-CR1-6: duplicate revision ids hide a file]): a copied migration that kept its old revision id is refused by name. The graph is keyed by revision, so the later file would silently
    replace the earlier one and a drop in either would escape both the drop check and the edited-migration refusal."""
    write_chain(tmp_path, [("a1", None), ("b2", "a1")])
    (tmp_path / "copy_of_b2.py").write_text(
        migration_source("b2", "a1", body="op.drop_table('show')"), encoding="utf-8"
    )
    with pytest.raises(GraphError, match="b2"):
        single_head(load_directory(tmp_path))


def test_a_missing_parent_is_an_error(tmp_path: Path) -> None:
    """Proves: a migration that follows a revision no file defines is refused by name. This is what a deleted or
    renamed applied migration looks like to the graph."""
    write_chain(tmp_path, [("b2", "a1")])
    with pytest.raises(GraphError, match="a1"):
        single_head(load_directory(tmp_path))


def test_no_migrations_is_an_error(tmp_path: Path) -> None:
    """Proves: an empty directory is an error, not "no heads, fine"; a typo in the path must not pass the check."""
    with pytest.raises(GraphError, match="no migrations"):
        single_head(load_directory(tmp_path))


def test_the_real_migrations_have_exactly_one_head() -> None:
    """Proves: the repository's own migrations form one chain. Only "exactly one head" is asserted, never which one, so
    the first milestone that adds a migration does not have to edit this test (plan review row 14)."""
    assert len(find_heads(load_directory(REAL_VERSIONS))) == 1
    single_head(load_directory(REAL_VERSIONS))  # also checks every parent exists


# ---------------------------------------------------------------------------
# Did an edit change the code?
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["audit_log_detail", "metro_slug"])
def test_real_comment_and_docstring_edits_compare_equal(name: str) -> None:
    """Proves: two of the five real edits that production's last promotion left behind (docstring and comment rewording,
    [Beta1-F1: An exact "no edit to applied migrations" rule refuses today's drop]) compare equal as syntax trees. If this failed, `make promote` would refuse the first real promotion
    because of a plan link in a docstring. The files are checked-in text, so the test does not need `origin/production`."""
    before = (DATA / f"{name}_production.py.txt").read_text(encoding="utf-8")
    after = (DATA / f"{name}_main.py.txt").read_text(encoding="utf-8")
    assert before != after  # the pair really differs as text, so equal syntax is a real finding
    assert same_syntax(before, after)


def test_a_changed_parent_compares_unequal() -> None:
    """Proves: editing `down_revision` (the one string that rewires the chain) is a real change, even though it is a
    one-token edit. Taken from a real migration, so the failure it would catch is a plausible one."""
    before = (DATA / "metro_slug_main.py.txt").read_text(encoding="utf-8")
    after = before.replace('"829af2c3f26f"', '"000000000000"')
    assert before != after
    assert not same_syntax(before, after)


def test_comment_only_and_docstring_only_edits_compare_equal() -> None:
    """Proves: each cosmetic edit alone is ignored: a new comment line, a changed module docstring, and a changed function
    docstring, while a changed statement is not."""
    base = 'def f():\n    """Old."""\n    return 1  # a note\n'
    assert same_syntax(base, base.replace("# a note", "# another note, longer"))
    assert same_syntax(base, base.replace("Old.", "New words."))
    assert same_syntax('"""M1."""\nx = 1\n', '"""M2, different."""\nx = 1\n')
    assert not same_syntax(base, base.replace("return 1", "return 2"))


def test_text_comparison_would_have_refused_the_real_pair() -> None:
    """Proves: the reason the syntax comparison exists. Plain text equality (the rule [Beta1-D8: Migration policy in `make promote`] rejected) calls the real
    pair different, so a rule built on it would refuse an unchanged-in-effect migration. (Mutation check M4 replaces
    `same_syntax` with exactly this comparison and the real-pair test above must then fail.)"""
    before = (DATA / "metro_slug_production.py.txt").read_text(encoding="utf-8")
    after = (DATA / "metro_slug_main.py.txt").read_text(encoding="utf-8")
    assert before != after


# ---------------------------------------------------------------------------
# Base against head
# ---------------------------------------------------------------------------


def mig(revision: str, down: str | None, path: str | None = None, body: str = "pass") -> Migration:
    """A `Migration` built from inline source."""
    return parse_migration(path or f"{revision}_x.py", migration_source(revision, down, body))


def test_compare_sorts_every_kind_of_difference() -> None:
    """Proves: added, deleted, renamed, changed and cosmetic are told apart by revision id, which is what `make promote`
    needs to refuse a deleted or renamed applied migration, refuse a code edit, allow a comment edit and rehearse a new
    one."""
    base = [mig("a1", None), mig("b2", "a1"), mig("c3", "b2"), mig("d4", "c3")]
    head = [
        mig("a1", None),  # unchanged
        mig("b2", "a1", body="return None"),  # code changed
        mig("c3", "b2", path="c3_renamed.py"),  # renamed
        mig("e5", "c3"),  # added (d4 is deleted)
    ]
    head[0] = parse_migration("a1_x.py", migration_source("a1", None) + "# a new comment\n")  # cosmetic
    diff = compare(base, head)
    assert [m.revision for m in diff.added] == ["e5"]
    assert [m.revision for m in diff.deleted] == ["d4"]
    assert [new.path for _old, new in diff.renamed] == ["c3_renamed.py"]
    assert [new.revision for _old, new in diff.changed] == ["b2"]
    assert [new.revision for _old, new in diff.cosmetic] == ["a1"]


# ---------------------------------------------------------------------------
# Reading from a commit
# ---------------------------------------------------------------------------


class FakeGit:
    """A git that serves a fixed tree: `ls-tree` lists paths and `show` returns the file at that path for any ref."""

    def __init__(self, files: dict[str, str]) -> None:
        """`files` maps a path to its text at each ref; `calls` records every command so a test can see what was asked."""
        self.files = files
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> GitResult:
        """Answer `git ls-tree` and `git show` from `files`, and remember the command."""
        self.calls.append(list(args))
        if args[0] == "ls-tree":
            return GitResult(0, "\n".join(self.files) + "\n")
        if args[0] == "show":
            _ref, _, path = args[1].partition(":")
            return GitResult(0, self.files[path]) if path in self.files else GitResult(128, "")
        raise AssertionError(f"unscripted git call: {args}")


def test_load_ref_reads_each_migration_with_git_show() -> None:
    """Proves: a migration at a commit is read through `git ls-tree` and `git show <ref>:<path>`, `__init__.py` is not a
    migration, and files outside the versions directory are not listed (the listing is scoped to it)."""
    versions = "apps/api/migrations/versions"
    git = FakeGit(
        {
            f"{versions}/a1_x.py": migration_source("a1", None),
            f"{versions}/__init__.py": "",
            f"{versions}/b2_x.py": migration_source("b2", "a1"),
        }
    )
    migrations = load_ref(git, "origin/production")
    assert [m.revision for m in migrations] == ["a1", "b2"]
    assert git.calls[0] == ["ls-tree", "-r", "--name-only", "origin/production", "--", f"{versions}/"]


def test_scaffold_changed_compares_env_py_by_syntax_and_the_template_by_text() -> None:
    """Proves: `migrations/env.py` and `script.py.mako` (not migrations, but they change how every migration runs, and
    C11 Step 4(a) found a real edit to one) are reported when they change, `env.py` only when its code changes, and a
    file that cannot be read on one side counts as changed."""
    ok = {"apps/api/migrations/env.py": "x = 1  # old\n", "apps/api/migrations/script.py.mako": "T1\n"}
    git_same = FakeGit(ok)
    assert scaffold_changed(git_same, "base", "head") == []

    class Differing(FakeGit):
        """A git whose head copy differs from the base only in a comment and a name."""

        def __call__(self, args: list[str]) -> GitResult:
            """Show the head's text with the comment and the name changed, and everything else as the base has it."""
            result = super().__call__(args)
            if args[0] == "show" and args[1].startswith("head:"):
                text = result.stdout.replace("# old", "# new").replace("T1", "T2")
                return GitResult(result.returncode, text)
            return result

    # env.py only gained a different comment (same code); the template text changed.
    assert scaffold_changed(Differing(ok), "base", "head") == ["apps/api/migrations/script.py.mako"]
    # a changed statement in env.py is reported.
    changed_code = {"apps/api/migrations/env.py": "x = 1\n", "apps/api/migrations/script.py.mako": "T1\n"}

    class CodeEdit(FakeGit):
        """A git whose head `env.py` has a different line of code."""

        def __call__(self, args: list[str]) -> GitResult:
            """Show the head's `env.py` as one different statement, and everything else as the base has it."""
            result = super().__call__(args)
            if args[0] == "show" and args[1].startswith("head:") and "env.py" in args[1]:
                return GitResult(0, "x = 2\n")
            return result

    assert scaffold_changed(CodeEdit(changed_code), "base", "head") == ["apps/api/migrations/env.py"]
    # a file missing at one ref
    assert scaffold_changed(FakeGit({"apps/api/migrations/env.py": "x = 1\n"}), "base", "head") == [
        "apps/api/migrations/script.py.mako"
    ]
