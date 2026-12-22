"""What the migration files say about themselves: their revision chain, and whether an edit changed their code ([Beta1-D8: Migration policy in `make promote`], [Beta1-F1: An exact "no edit to applied migrations" rule refuses today's drop]).

Used by `scripts/check_migrations.py` (the drop check, CI), `scripts/populated_upgrade.py` (which revision production is
at) and `scripts/promote.py` (what a drop adds, edits or deletes), so the three never disagree about "what is a migration".

HOW TO READ IT, top to bottom:
  1. `Migration` and `parse_migration`: one file's revision id, its parent(s) and its source, read from the syntax tree
     (the file is never imported, so reading a migration from a git ref needs no database and runs no code).
  2. `load_directory` and `load_ref`: the same list of `Migration`, from a directory on disk or from a commit (`git show`).
  3. `find_heads`, `single_head`: the graph. More than one head, or a parent that is missing, is an error.
  4. `same_syntax`: "did this edit change the code?" Compares syntax trees with comments (the tokenizer drops them) and
     docstrings removed. An exact text comparison would refuse the first real promotion: five applied migrations differ
     between `origin/production` and `origin/main` only in docstrings and comments (Beta1-F1).
  5. `compare`: base against head, sorted into added, deleted, renamed, changed (the code changed) and cosmetic (only
     comments or docstrings changed).
  6. `scaffold_changed`: `migrations/env.py` and `script.py.mako` are not migrations but change how every migration runs.

The filename's date prefix is never used: the first migration has none ([Beta1-T10: The migration graph]).
"""

import ast
from dataclasses import dataclass
from pathlib import Path

from scripts.gitio import Git

# Where the migrations live, relative to the repository root. `env.py` and `script.py.mako` sit one level up.
VERSIONS_DIR = "apps/api/migrations/versions"
SCAFFOLD_FILES = ("apps/api/migrations/env.py", "apps/api/migrations/script.py.mako")


class GraphError(Exception):
    """The migrations cannot be read as one chain: unreadable file, two heads, or a parent that is missing."""


@dataclass(frozen=True)
class Migration:
    """One migration file: where it is, which revision it creates, which it follows, and its text."""

    path: str
    revision: str
    down_revisions: tuple[str, ...]  # empty for the first migration; two or more for a merge
    source: str


# ---------------------------------------------------------------------------
# Reading one migration file: its revision ids and what it assigns
# ---------------------------------------------------------------------------


def _assigned_value(tree: ast.Module, name: str) -> object:
    """The literal assigned to a module-level `name` (plain or annotated assignment), or raise KeyError."""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets, value = [node.target.id], node.value  # type: ignore[assignment]
        else:
            continue
        if name in targets and value is not None:
            return ast.literal_eval(value)
    raise KeyError(name)


def parse_migration(path: str, source: str) -> Migration:
    """Read `revision` and `down_revision` out of a migration's source without running it."""
    try:
        tree = ast.parse(source)
        revision = _assigned_value(tree, "revision")
        down = _assigned_value(tree, "down_revision")
    except (SyntaxError, KeyError, ValueError) as exc:
        raise GraphError(f"{path}: cannot read its revision ({type(exc).__name__}: {exc})") from exc
    if not isinstance(revision, str) or not revision:
        raise GraphError(f"{path}: `revision` is not a non-empty string")
    if down is None:
        parents: tuple[str, ...] = ()
    elif isinstance(down, str):
        parents = (down,)
    elif isinstance(down, (tuple, list)) and all(isinstance(p, str) for p in down):
        parents = tuple(down)
    else:
        raise GraphError(f"{path}: `down_revision` is not None, a string or a tuple of strings")
    return Migration(path=path, revision=revision, down_revisions=parents, source=source)


# ---------------------------------------------------------------------------
# Reading many migration files, from a directory on disk or from a git commit
# ---------------------------------------------------------------------------


def load_directory(directory: Path) -> list[Migration]:
    """Every `*.py` migration in a directory on disk, sorted by path (`__init__.py` and caches are not migrations)."""
    migrations: list[Migration] = []
    for file in sorted(directory.glob("*.py")):
        if file.name.startswith("__"):
            continue
        migrations.append(parse_migration(file.name, file.read_text(encoding="utf-8")))
    return migrations


def load_ref(git: Git, ref: str, versions_dir: str = VERSIONS_DIR) -> list[Migration]:
    """Every migration as it exists at a git ref (`origin/production`, a SHA), read with `git ls-tree` and `git show`."""
    listing = git(["ls-tree", "-r", "--name-only", ref, "--", versions_dir + "/"])
    if listing.returncode != 0:
        raise GraphError(f"git cannot list {versions_dir} at {ref}")
    migrations: list[Migration] = []
    for path in sorted(line for line in listing.stdout.splitlines() if line.endswith(".py")):
        if Path(path).name.startswith("__"):
            continue
        shown = git(["show", f"{ref}:{path}"])
        if shown.returncode != 0:
            raise GraphError(f"git cannot read {path} at {ref}")
        migrations.append(parse_migration(path, shown.stdout))
    return migrations


# ---------------------------------------------------------------------------
# The chain of revisions: its heads, and whether it is a single line
# ---------------------------------------------------------------------------


def find_heads(migrations: list[Migration]) -> list[str]:
    """The revisions nothing else follows. A healthy chain has exactly one; an empty list is returned for no files."""
    revisions = {m.revision for m in migrations}
    parents = {p for m in migrations for p in m.down_revisions}
    return sorted(revisions - parents)


def single_head(migrations: list[Migration]) -> str:
    """The one head, or a `GraphError` that says what is wrong (no files, two heads, a parent nobody defines)."""
    if not migrations:
        raise GraphError("no migrations found")
    known = {m.revision for m in migrations}
    if len(known) != len(migrations):
        # The graph is keyed by revision, so a copied file that kept its id would silently replace the other one ([Beta1-CR1-6: duplicate revision ids hide a file]).
        revisions = [m.revision for m in migrations]
        duplicates = sorted({r for r in revisions if revisions.count(r) > 1})
        raise GraphError(f"two migration files share the revision id {', '.join(duplicates)}")
    for m in migrations:
        for parent in m.down_revisions:
            if parent not in known:
                raise GraphError(f"{m.path}: its parent {parent!r} is not among the migrations")
    heads = find_heads(migrations)
    if len(heads) != 1:
        raise GraphError(f"expected one head, found {len(heads)}: {', '.join(heads)}")
    return heads[0]


# ---------------------------------------------------------------------------
# Did an edit change the code, or only comments and docstrings?
# ---------------------------------------------------------------------------


def _without_docstrings(tree: ast.AST) -> ast.AST:
    """Remove the docstring of the module and of every class and function, in place, and return the tree."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            first = body[0] if body else None
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                node.body = body[1:]
    return tree


def syntax_signature(source: str) -> str:
    """A string that is equal for two sources exactly when they have the same code, ignoring comments and docstrings.

    `ast.parse` never sees a comment, and `ast.dump` leaves out line and column numbers by default, so a reflowed or
    re-commented file compares equal; a changed statement, name, string value or argument does not.
    """
    return ast.dump(_without_docstrings(ast.parse(source)))


def same_syntax(a_source: str, b_source: str) -> bool:
    """True when two migration sources have the same syntax tree, comments and docstrings aside ([Beta1-F1: An exact "no edit to applied migrations" rule refuses today's drop])."""
    return syntax_signature(a_source) == syntax_signature(b_source)


# ---------------------------------------------------------------------------
# Comparing production's migrations (the base) with this commit's (the head)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MigrationDiff:
    """How a head's migrations differ from a base's, by revision id."""

    added: list[Migration]  # in the head, not in the base
    deleted: list[Migration]  # in the base, not in the head
    renamed: list[tuple[Migration, Migration]]  # same revision, a different path: (base, head)
    changed: list[tuple[Migration, Migration]]  # same revision, the code differs: (base, head)
    cosmetic: list[tuple[Migration, Migration]]  # same revision, text differs but the code does not: (base, head)


def compare(base: list[Migration], head: list[Migration]) -> MigrationDiff:
    """Sort every difference between two sets of migrations into the buckets `promote` and `check_migrations` act on."""
    base_by = {m.revision: m for m in base}
    head_by = {m.revision: m for m in head}
    added = [m for r, m in head_by.items() if r not in base_by]
    deleted = [m for r, m in base_by.items() if r not in head_by]
    renamed: list[tuple[Migration, Migration]] = []
    changed: list[tuple[Migration, Migration]] = []
    cosmetic: list[tuple[Migration, Migration]] = []
    for revision, old in base_by.items():
        new = head_by.get(revision)
        if new is None:
            continue
        if Path(old.path).name != Path(new.path).name:
            renamed.append((old, new))
        if old.source == new.source:
            continue
        if old.down_revisions != new.down_revisions or not same_syntax(old.source, new.source):
            changed.append((old, new))
        else:
            cosmetic.append((old, new))
    return MigrationDiff(added=added, deleted=deleted, renamed=renamed, changed=changed, cosmetic=cosmetic)


def scaffold_changed(git: Git, base_ref: str, head_ref: str) -> list[str]:
    """The migration scaffold files (`env.py`, `script.py.mako`) whose code differs between two refs ([Beta1-D8: Migration policy in `make promote`]).

    `env.py` is compared by syntax tree, like a migration. `script.py.mako` is a template, not Python, so any text
    change counts. A file missing on one side counts as changed.
    """
    changed: list[str] = []
    for path in SCAFFOLD_FILES:
        old = git(["show", f"{base_ref}:{path}"])
        new = git(["show", f"{head_ref}:{path}"])
        if old.returncode != 0 or new.returncode != 0:
            changed.append(path)
        elif path.endswith(".py"):
            if not same_syntax(old.stdout, new.stdout):
                changed.append(path)
        elif old.stdout != new.stdout:
            changed.append(path)
    return changed
