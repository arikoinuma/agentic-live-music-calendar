"""The one way the release-tooling scripts run git, so each can be tested with a fake ([Beta1-D1: House pattern for the commands]).

HOW TO READ IT: `GitResult` is what a git command left behind (its exit status and what it printed), `Git` is the shape of a
function that runs `git <args>` and returns one, and `run_git` is the real one. `scripts/migration_graph.py`,
`scripts/check_migrations.py`, `scripts/populated_upgrade.py` and `scripts/promote.py` take a `Git` as an argument and never
call `subprocess` themselves, so their tests run with no repository state. `scripts/hosted_worker.py` has its own copy of
the same three pieces (it predates this file and is left as it is).

The repository root is found from this file's own location, so the commands behave the same whatever directory `make`
started them in.
"""

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

# apps/api, and the repository root, whatever directory the script was started from.
API_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = API_DIR.parents[1]


@dataclass(frozen=True)
class GitResult:
    """What a git command left behind: its exit status and what it printed."""

    returncode: int
    stdout: str
    # What git wrote to stderr: the reason a push or fetch failed ([Beta1-CR1-2: a failed push loses git's reason]). Defaulted so a fake that scripts only the exit status and stdout still builds one.
    stderr: str = ""


class Git(Protocol):
    """Runs `git <args>` in the repository and returns the result."""

    # One git command in this repository, as a list of arguments (no shell); returns what it printed and how it exited.
    def __call__(self, args: list[str]) -> GitResult: ...


def run_git(args: list[str]) -> GitResult:
    """Run a real git command in the repository (a list, no shell)."""
    git = shutil.which("git") or "git"
    done = subprocess.run(  # noqa: S603 - argv is a fixed list built by the caller, run without a shell
        [git, "-C", str(REPO_ROOT), *args], capture_output=True, text=True, check=False
    )
    return GitResult(done.returncode, done.stdout, done.stderr)
