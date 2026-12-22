"""The `make promote` switches take only the value 1 ([Beta1-CR1-3: a 0 turns a switch on]).

WHAT THIS COVERS
  `make promote HOTFIX=0 RUN_CHECKED=0` used to turn both options ON, because the Makefile tested whether the variable was non-empty. An operator who writes `RUN_CHECKED=0`
  to be strict would have switched off the rule that an unreadable run state refuses. Now only `1` switches an option on and any other non-empty value is refused before
  anything runs. The test runs the real Makefile (`make` is a build prerequisite of this repository), with a recipe that stops before the command can touch git or GitHub.

WHERE THE EXPECTED VALUES COME FROM
  The exit status 2 is the one the Makefile's own SHA check uses; the flag spellings are the ones `scripts/promote.py`'s argument parser defines.
"""

import subprocess

import pytest

from scripts.gitio import REPO_ROOT


def make(*args: str) -> subprocess.CompletedProcess[str]:
    """Run `make` with these arguments in the repository root and return its result (a fixed argument list, no shell)."""
    return subprocess.run(["make", "-C", str(REPO_ROOT), *args], capture_output=True, text=True, check=False)  # noqa: S607 - fixed argv, no shell


@pytest.mark.parametrize("variable", ["HOTFIX", "RUN_CHECKED", "DRY_RUN"])
@pytest.mark.parametrize("value", ["0", "true", "yes"])
def test_a_switch_that_is_not_1_is_refused_before_anything_runs(variable: str, value: str) -> None:
    """Proves: `HOTFIX`, `DRY_RUN` and `RUN_CHECKED` accept only `1`. Any other non-empty value (including the `0` an operator writes to mean off) exits 2 with a message, and
    the promote command never starts (no git, no GitHub call)."""
    done = make("promote", "SHA=" + "a" * 40, f"{variable}={value}")
    assert done.returncode == 2, done.stdout + done.stderr
    assert variable in done.stdout + done.stderr
    assert "Watching" not in done.stdout


def test_a_switch_of_1_adds_exactly_its_flag() -> None:
    """Proves: with `-n` (print the recipe, run nothing) `RUN_CHECKED=1` adds `--run-checked` and no other flag, and an unset switch adds none: the printed command is the one the
    operator means."""
    printed = make("-n", "promote", "SHA=" + "a" * 40, "RUN_CHECKED=1").stdout
    assert "--run-checked" in printed
    assert "--hotfix" not in printed
    assert "--dry-run" not in printed
