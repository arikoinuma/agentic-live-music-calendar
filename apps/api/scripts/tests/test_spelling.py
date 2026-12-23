"""The repository spells it "labeled", one L, and this test keeps it that way ([Beta2-D9: a guard for the spelling]).

The old two-L spelling is what a model trained on older text writes by default, so a one-off search would not hold. The test
reads every tracked file and reports each line that uses the old spelling and is not on the allow list below.

How to read it: what is allowed, then the scan, then the two tests (the repository itself, and controls that show the scan
can fail).
"""

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]

# Any letter case, so capitalized identifiers are caught. `labelledby` is a real web attribute (`aria-labelledby`).
OLD_SPELLING = re.compile(r"labell(?!edby)", re.IGNORECASE)

# Whole files: saved measurement data, the plan of the rename itself, and this test.
ALLOWED_PATHS = (
    "docs/dev/eval-baselines/",
    "docs/dev/implementations/beta/beta2-code-quality.md",
    "apps/api/scripts/tests/test_spelling.py",
)

# Single lines elsewhere that are about the old spelling, or that must name the old stored key: file -> text on the line.
ALLOWED_LINES: dict[str, tuple[str, ...]] = {
    "docs/dev/beta-build-plan.md": (
        "**Where it stands.**",
        "**Step C, everything:**",
        "**Baselines and their readers",
        "**Not everything named",
        "**Reopens when** a re-baseline",
        "| 1 | DEF-54 step B",
        "| 2 | DEF-54 step C",
        "1. No `labelled` remains",
        "**How it was checked.**",
        "**Claims about the code that are wrong:**",
        "| Beta-PR1-15 |",
    ),
    "apps/api/agent_worker/model_eval/scoring.py": ("LEGACY_KEYS = ",),
    "apps/api/agent_worker/tests/model_eval/test_eval_harness.py": ("OLD_KEY = ",),
    "apps/api/agent_worker/tests/model_eval/test_run_labeled_pages.py": ("OLD_KEY = ",),
    "docs/dev/implementations/alpha/c5.1-model-eval-layout.md": (
        "after first agreeing to",
        "The spelling `labelled` appears",
        "the spelling was first `labelled`",
        "Ari reversed the spelling",
        "On the wider spelling question",
    ),
    "docs/dev/implementations/alpha/c7-pipeline-eval.md": ('New prose uses "labelled"',),
}


def offending_lines(path: str, text: str) -> list[str]:
    """The `path:line` of every use of the old spelling in one file that the allow list does not cover."""
    if path.startswith(ALLOWED_PATHS):
        return []
    allowed = ALLOWED_LINES.get(path, ())
    return [
        f"{path}:{number}"
        for number, line in enumerate(text.splitlines(), 1)
        if OLD_SPELLING.search(line) and not any(marker in line for marker in allowed)
    ]


def _tracked_files() -> list[str]:
    """Every file git tracks, relative to the repository root."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, text=True, check=True)  # noqa: S607
    return [name for name in out.stdout.split("\0") if name]


def test_no_tracked_file_uses_the_old_spelling() -> None:
    # Proves ([Beta2-T3: old spelling stays out]): no code, comment or document brings the two-L spelling back.
    found: list[str] = []
    for name in _tracked_files():
        file = REPO / name
        if file.is_file():
            found += offending_lines(name, file.read_text(errors="ignore"))
    assert not found, "spell it 'labeled':\n" + "\n".join(found)


def test_the_scan_reports_a_planted_use_and_lets_the_web_attribute_through() -> None:
    # Proves ([Beta2-T3: old spelling stays out]): the scan can fail. Without this, a broken pattern would pass the test above on any repository.
    assert offending_lines("a.py", "x = 1\n# a labelled page\n") == ["a.py:2"]
    assert offending_lines("a.py", "class LabelledShow: ...") == ["a.py:1"]
    assert offending_lines("a.tsx", '<div aria-labelledby="title">') == []
    assert offending_lines("docs/dev/eval-baselines/x.json", '"labelled": 1') == []
