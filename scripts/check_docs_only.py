#!/usr/bin/env python3
"""Fail unless every file this branch changed is a Markdown document.

Why this exists: `make check-docs` is the light check for a change that touches documentation only. It is only
honest if the change really is documentation only. Without a guard, someone could run the light check on a diff that
also edits `app/schemas.py` and call it done. This script is that guard, and it is the first step of
`make check-docs` (the Makefile's "Checks" section says what the rest of the target runs and why).

    python3 scripts/check_docs_only.py <base-ref>      (or, as part of: make check-docs BASE=<base-ref>)

`base-ref` has the same meaning as for `scripts/check_designations.py`: the commit before the work began. With none
given it falls back to the merge-base with `origin/main`, which is right only when the branch is one piece of work.
It looks at committed, uncommitted (staged or not) and new untracked files, so a file you have not added yet still
counts.

What counts as documentation: a file whose name ends in `.md`, anywhere in the repository. That is deliberately
narrower than "under docs/": `docs/dev/eval-baselines/` holds JSON that tooling reads, and `.claude/` skills and agent
files are Markdown that steer agents but run no code, so the extension is the clean line. A `.md` file can still be
read by a test (`docs/dev/environments.md` is read by three), which is why the light check also runs those tests
rather than skipping all of pytest.

Exit status 0 when every changed file is Markdown (or nothing changed), 1 otherwise, with the offending paths listed.
"""

import subprocess
import sys

DOC_SUFFIX = ".md"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False).stdout


def base_ref() -> str:
    """The commit the branch left main at: the argument if given, else the merge-base with origin/main or main."""
    if len(sys.argv) > 1 and sys.argv[1]:
        return sys.argv[1]
    for candidate in ("origin/main", "main"):
        merged = git("merge-base", "HEAD", candidate).strip()
        if merged:
            return merged
    return "HEAD"


def changed_files(base: str) -> set[str]:
    """Every path changed since `base`: committed, uncommitted, and untracked-but-not-ignored.

    `--name-only` with a deleted file lists it, which is what we want: deleting a code file is not a docs-only change.
    `-z` keeps a path with spaces or unusual characters in one piece.
    """
    tracked = git("diff", "--name-only", "-z", base, "--").split("\0")
    untracked = git("ls-files", "-z", "--others", "--exclude-standard").split("\0")
    return {path for path in tracked + untracked if path}


def main() -> int:
    files = changed_files(base_ref())
    if not files:
        print("No changes since the base, so nothing to check.")
        return 0
    not_docs = sorted(path for path in files if not path.endswith(DOC_SUFFIX))
    if not_docs:
        print("This change is not documentation only, so `make check-docs` does not apply. Run `make check`.", file=sys.stderr)
        for path in not_docs:
            print(f"  {path}", file=sys.stderr)
        return 1
    print(f"Documentation only: {len(files)} Markdown file(s) changed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
