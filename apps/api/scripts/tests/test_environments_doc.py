"""The "Releasing" section of `docs/dev/environments.md` names every `make` target Beta1 added ([Beta1-T14: The docs agree with the commands], [Req-OPS-3: environment proof script]).

WHAT THIS COVERS
  The release commands are only useful if the runbook says how to use them, and a runbook drifts when a target is added without a line. The expected targets are NOT
  written here: they are read from the `Makefile`, where each Beta1 target sits under a comment block that starts `# Beta1`, so a target added by this milestone (or one
  added later under the same marker) without a mention in the "Releasing" section fails this test. It reads a document, so `Makefile` lists it in `DOC_TESTS`
  and `make check-docs` runs it.
"""

import re
from pathlib import Path

from scripts.gitio import REPO_ROOT

DOC = REPO_ROOT / "docs" / "dev" / "environments.md"
MAKEFILE = Path(REPO_ROOT / "Makefile")


def beta1_targets() -> list[str]:
    """The first target defined after each `# Beta1` comment block in the Makefile."""
    lines = MAKEFILE.read_text(encoding="utf-8").splitlines()
    targets: list[str] = []
    for index, line in enumerate(lines):
        if not line.startswith("# Beta1"):
            continue
        for following in lines[index + 1 :]:
            match = re.match(r"^([a-z][a-z-]*):", following)
            if match:
                targets.append(match.group(1))
                break
    return targets


def releasing_section() -> str:
    """The text of environments.md's Releasing section, and a failure if the section has been renamed away."""
    text = DOC.read_text(encoding="utf-8")
    assert "\n## Releasing (Beta1)\n" in text, "environments.md has lost its Releasing section"
    return text.split("\n## Releasing (Beta1)\n", 1)[1].split("\n## ", 1)[0]


def test_the_makefile_has_the_four_beta1_targets() -> None:
    """Proves: the target reader finds the four release targets, so the check below is not an empty loop that passes for nothing."""
    assert sorted(beta1_targets()) == ["migration-check", "promote", "upgrade-check", "verify-env"]


def test_the_releasing_section_names_every_beta1_target() -> None:
    """Proves: every `make` target this milestone added appears in the Releasing section as `make <target>`, so a command added without a runbook line fails the build."""
    section = releasing_section()
    missing = [target for target in beta1_targets() if f"make {target}" not in section]
    assert missing == []


def test_the_hotfix_lane_says_it_needs_beta1_in_production_first() -> None:
    """Proves ([Beta1-CR1-4: the hotfix lane needs Beta1 in production]): the runbook states that the hotfix lane refuses until production's own `ci.yml` has the `Migrations` job (the first promotion that carries Beta1), and what to do for an
    urgent fix before then. Without it the first urgent fix meets a refusal the runbook contradicts (it said the seven jobs run on a hotfix pull request)."""
    section = releasing_section()
    assert "only once production contains Beta1" in section
    assert "no `Migrations` job" in section


def test_the_releasing_section_names_what_the_migration_checks_do_not_read() -> None:
    """Proves ([Beta1-CR1-5: the drop check misses some spellings], [Beta1-CR1-11: the populated upgrade leaves tables empty]): the runbook lists the known blind spots of the drop check (a helper, SQL in a constant) and of the populated upgrade (three empty worker tables), so a green check is not read as covering them."""
    section = releasing_section()
    assert "helper function" in section
    assert "`agent_run`, `audit_log` and `event`" in section
