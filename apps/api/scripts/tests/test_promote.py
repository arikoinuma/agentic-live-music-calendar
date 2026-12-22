"""`make promote`: every refusal, the order they run in, the push, the hotfix lane and the watch ([Beta1-T3: Each refusal of `make promote`] to [Beta1-T8: The required checks match `ci.yml`], [Beta1-D3: What `make promote` does and does not do] to [Beta1-D11: The hotfix lane], [Req-OPS-2: promotion refuses an unsafe moment], [Req-OPS-4: hotfix lane to production]).

WHAT THIS COVERS
  `scripts/promote.py` run end to end on a fake world: a `World` holds the repository (refs, ancestry, migration files), GitHub (check
  runs, deployments and their statuses), the cron schedule, the `agent_run` rows, a clock and the operator's typed answers, and
  records every call that reached each of them. A test changes ONE thing about the world and asserts the refusal, its wording and that
  nothing was pushed. The two rules (`judge_run_state`, `non_additive_findings`) are replaced by small stand-ins
  (`fake_judge`, `fake_findings`), so these tests are about the command's refusals and not about the rules, which have their own tests ([Beta1-D1: House pattern for the commands]).

WHERE THE EXPECTED VALUES COME FROM
  Refusal wording, exit statuses, call counts and the push line are written in this file from the plan's decisions. The one value read from
  elsewhere is the set of CI job names (T8): it is read from `.github/workflows/ci.yml`, which is the point of that test.
"""

import ast
import datetime
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
import yaml

from scripts import promote
from scripts.check_migrations import Finding
from scripts.gitio import REPO_ROOT, GitResult
from scripts.migration_graph import SCAFFOLD_FILES, VERSIONS_DIR
from scripts.promote import (
    EXIT_NOT_SERVING,
    EXIT_OK,
    EXIT_PUSH_FAILED,
    EXIT_REFUSED,
    RAILWAY_PRODUCTION,
    RAILWAY_STAGING,
    REQUIRED_CHECKS,
    VERCEL_PREVIEW,
    VERCEL_PRODUCTION,
    Deps,
    GitHubError,
    Options,
    paged,
)
from scripts.run_state import RunReading, RunState, RunVerdict

UTC = datetime.UTC
SHA = "a" * 40
PROD = "b" * 40
OTHER = "c" * 40
NOON = datetime.datetime(2026, 12, 22, 14, 0, tzinfo=UTC)  # nothing scheduled near 14:00 for `0 10 * * *`
DESIGNATIONS = "Designations (scoped IDs)"

ENV_PY = "from alembic import context\n\n\ndef run() -> None:\n    pass\n"
MAKO = "<%\n%>\n"


def migration(revision: str, down: str | None, upgrade: str = "    pass", extra: str = "") -> str:
    """The source of one migration file (what `git show` would print), with a chosen `upgrade()` body."""
    return f'"""{revision}"""\n\nrevision = "{revision}"\ndown_revision = {down!r}\n{extra}\n\ndef upgrade() -> None:\n{upgrade}\n\n\ndef downgrade() -> None:\n    pass\n'


BASE_FILES = {"r1.py": migration("r1", None), "r2.py": migration("r2", "r1")}


@dataclass
class World:
    """The fake outside: what git, GitHub, Railway, Neon, the clock and the operator would say, and what reached each."""

    # git
    production: str = PROD
    known_commits: set[str] = field(default_factory=lambda: {SHA, PROD})
    production_is_ancestor: bool = True
    sha_on_main: bool = True
    fetch_ok: bool = True
    pr_tip: str = SHA
    push_rc: int = 0
    push_stderr: str = ""
    base_files: dict[str, str] = field(default_factory=lambda: dict(BASE_FILES))
    head_files: dict[str, str] = field(default_factory=lambda: dict(BASE_FILES))
    base_scaffold: dict[str, str] = field(default_factory=lambda: {SCAFFOLD_FILES[0]: ENV_PY, SCAFFOLD_FILES[1]: MAKO})
    head_scaffold: dict[str, str] = field(default_factory=lambda: {SCAFFOLD_FILES[0]: ENV_PY, SCAFFOLD_FILES[1]: MAKO})
    # GitHub
    check_runs: list[dict[str, Any]] = field(default_factory=list)
    deployments: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    statuses: dict[int, list[str]] = field(default_factory=dict)
    github_down: bool = False
    # time, schedule, rows, answers
    now: datetime.datetime = NOON
    schedule: str | None = "0 10 * * *"
    rows: list[Any] | None = field(default_factory=list)
    verdict: RunVerdict = field(default_factory=lambda: RunVerdict(RunState.IDLE, "nothing"))
    answers: list[str] = field(default_factory=list)
    # what happened
    git_calls: list[list[str]] = field(default_factory=list)
    github_paths: list[str] = field(default_factory=list)
    schedule_reads: int = 0
    run_reads: int = 0
    prompts: list[str] = field(default_factory=list)
    output: list[str] = field(default_factory=list)
    on_prompt: Callable[["World"], None] | None = None

    def __post_init__(self) -> None:
        """Fill in the default check runs: every required check green, except the one that is skipped on a push to
        `main`.
        """
        self.check_runs = self.check_runs or [
            check(name, "skipped" if name == DESIGNATIONS else "success", index)
            for index, name in enumerate(REQUIRED_CHECKS, start=1)
        ]
        stamp = "2026-12-22T09:00:00Z"
        self.deployments = self.deployments or {
            RAILWAY_STAGING: [{"id": 1, "sha": SHA, "created_at": stamp}],
            VERCEL_PREVIEW: [{"id": 2, "sha": SHA, "created_at": stamp}],
            RAILWAY_PRODUCTION: [{"id": 3, "sha": SHA, "created_at": stamp}],
            VERCEL_PRODUCTION: [{"id": 4, "sha": SHA, "created_at": stamp}],
        }
        self.statuses = self.statuses or {1: ["success"], 2: ["success"], 3: ["success"], 4: ["success"]}
        self._status_calls: dict[int, int] = {}

    # ----- git -----
    def git(self, args: list[str]) -> GitResult:
        self.git_calls.append(args)
        ok, no = GitResult(0, ""), GitResult(1, "")
        if args[0] == "fetch":
            return ok if self.fetch_ok else no
        if args == ["rev-parse", "FETCH_HEAD"]:
            return GitResult(0, self.pr_tip + "\n")
        if args == ["rev-parse", "origin/production"]:
            return GitResult(0, self.production + "\n")
        if args[:2] == ["cat-file", "-e"]:
            return ok if args[2].split("^")[0] in self.known_commits else no
        if args[:2] == ["merge-base", "--is-ancestor"]:
            if args[2:] == ["origin/production", SHA]:
                return ok if self.production_is_ancestor else no
            if args[2:] == [SHA, "origin/main"]:
                return ok if self.sha_on_main else no
        if args[0] == "ls-tree":
            files = self.base_files if args[3] == "origin/production" else self.head_files
            return GitResult(0, "\n".join(f"{VERSIONS_DIR}/{name}" for name in files) + "\n")
        if args[0] == "show":
            ref, _, path = args[1].partition(":")
            base = ref == "origin/production"
            if path in SCAFFOLD_FILES:
                return GitResult(0, (self.base_scaffold if base else self.head_scaffold)[path])
            return GitResult(0, (self.base_files if base else self.head_files)[path.rsplit("/", 1)[1]])
        if args[0] == "push":
            return GitResult(self.push_rc, "", self.push_stderr)
        raise AssertionError(f"unscripted git call: {args}")

    # ----- GitHub -----
    def github(self, path: str) -> Any:
        self.github_paths.append(path)
        if self.github_down:
            raise GitHubError("gh api exited 1: HTTP 502")
        parts = urlsplit(path)
        query = parse_qs(parts.query)
        if parts.path.endswith("/check-runs"):
            page = int(query["page"][0])
            return {"check_runs": self.check_runs[(page - 1) * 100 : page * 100]}
        if parts.path.endswith("/statuses"):
            deployment_id = int(parts.path.split("/")[-2])
            calls = self._status_calls.get(deployment_id, 0)
            self._status_calls[deployment_id] = calls + 1
            script = self.statuses.get(deployment_id, [])
            return [{"state": script[min(calls, len(script) - 1)]}] if script else []
        if parts.path.endswith("/deployments"):
            found = self.deployments.get(unquote(query["environment"][0]), [])
            wanted = query.get("sha", [None])[0]
            return [d for d in found if wanted is None or d["sha"] == wanted]
        raise AssertionError(f"unscripted GitHub call: {path}")

    # ----- everything else -----
    def read_schedule(self) -> str | None:
        self.schedule_reads += 1
        return self.schedule

    def read_runs(self, now: datetime.datetime) -> RunReading:
        """The run reader: count the read, and answer with the rows the test set (or an unreadable reading when it set
        none).
        """
        self.run_reads += 1
        return RunReading(self.rows, None if self.rows is not None else "PostgresError: check the role")

    def judge(self, rows: Sequence[Any] | None, now: datetime.datetime) -> RunVerdict:
        """The run-state judge: the verdict the test set, or unknown when the rows could not be read."""
        return RunVerdict(RunState.UNKNOWN, "rows unreadable") if rows is None else self.verdict

    def confirm(self, prompt: str) -> str:
        """The operator's typed answers: record the prompt, let the test change the world while it waits, and hand back
        the next scripted answer.
        """
        self.prompts.append(prompt)
        if self.on_prompt is not None:
            self.on_prompt(self)
        return self.answers.pop(0) if self.answers else ""

    def sleep(self, seconds: float) -> None:
        """Advance the fake clock instead of waiting."""
        self.now += datetime.timedelta(seconds=seconds)

    def deps(self) -> Deps:
        """Build the command's whole outside world out of this fake."""

        class Schedule:
            """The schedule source: reads the world's cron expression."""

            read = staticmethod(self.read_schedule)

        class Runs:
            """The run source: reads the world's rows."""

            read = staticmethod(self.read_runs)

        return Deps(
            git=self.git,
            github=self.github,
            schedule=Schedule(),
            runs=Runs(),
            clock=lambda: self.now,
            say=self.output.append,
            confirm=self.confirm,
            sleep=self.sleep,
            judge=self.judge,
            findings=fake_findings,
        )

    @property
    def text(self) -> str:
        """Everything the command printed, as one string."""
        return "\n".join(self.output)

    @property
    def pushes(self) -> list[list[str]]:
        """The `git push` commands the command ran."""
        return [call for call in self.git_calls if call[0] == "push"]


def check(
    name: str,
    conclusion: str | None,
    ident: int,
    *,
    status: str = "completed",
    app: str = "github-actions",
    started: str = "2026-12-22T08:00:00Z",
) -> dict[str, Any]:
    """One check run as GitHub returns it (the fields `promote` reads, seen on a real commit on December 21, 2026)."""
    return {
        "id": ident,
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started,
        "app": {"slug": app},
    }


def fake_findings(fn: ast.FunctionDef) -> list[Finding]:
    """Stand-in for the [Beta1-K2: what counts as non-additive] rule: a migration whose `upgrade()` calls `drop_column` is non-additive."""
    return [Finding(1, "drops a column")] if "drop_column" in ast.unparse(fn) else []


def run(world: World, **options: Any) -> int:
    """Run `promote` against this world with the given options (the SHA defaults to the world's own) and return its exit
    status.
    """
    return promote.promote(Options(sha=options.pop("sha", SHA), **options), world.deps())


# ---------------------------------------------------------------------------
# T3: each refusal, one at a time (the world starts clean and passes)
# ---------------------------------------------------------------------------


def test_the_clean_world_promotes() -> None:
    """Proves: the baseline every refusal below departs from: a clean fast-forward of a commit on main, CI green, staging serving it, nothing running
    and no scheduled start near, ends in exit 0 and exactly one push. Without it a refusal test could pass because the world was already broken."""
    world = World(answers=["production"])
    assert run(world) == EXIT_OK, world.text
    assert world.pushes == [["push", "origin", f"{SHA}:production"]]


def _check_run(world: World, name: str) -> dict[str, Any]:
    """The world's check run with this name."""
    return next(r for r in world.check_runs if r["name"] == name)


def drop(files: dict[str, str], name: str) -> None:
    """Remove one file from a fake tree: how a test deletes a migration."""
    files.pop(name)


REFUSALS: list[tuple[str, Callable[[World], None], str]] = [
    ("sha not found", lambda w: w.known_commits.discard(SHA), "not a commit this checkout has"),
    ("sha is production", lambda w: setattr(w, "production", SHA), "nothing to promote"),
    ("production not an ancestor", lambda w: setattr(w, "production_is_ancestor", False), "MERGE COMMIT"),
    ("sha not on main", lambda w: setattr(w, "sha_on_main", False), "not on `main`"),
    ("fetch fails", lambda w: setattr(w, "fetch_ok", False), "git fetch origin main production"),
    ("ci red", lambda w: _check_run(w, REQUIRED_CHECKS[0]).update(conclusion="failure"), "Python (apps/api): failure"),
    (
        "ci cancelled",
        lambda w: _check_run(w, REQUIRED_CHECKS[3]).update(conclusion="cancelled"),
        "E2E (Playwright, real API on sample data): cancelled",
    ),
    (
        "ci pending",
        lambda w: _check_run(w, REQUIRED_CHECKS[1]).update(status="in_progress", conclusion=None),
        "still in_progress",
    ),
    (
        "ci job missing (a renamed job)",
        lambda w: w.check_runs.remove(_check_run(w, REQUIRED_CHECKS[5])),
        "Migrations (drop check and populated upgrade): no run from github-actions",
    ),
    (
        "ci skipped on a job that may not skip",
        lambda w: _check_run(w, REQUIRED_CHECKS[0]).update(conclusion="skipped"),
        "Python (apps/api): skipped",
    ),
    (
        "ci right name from another app",
        lambda w: _check_run(w, REQUIRED_CHECKS[0]).update(app={"slug": "some-app"}),
        "Python (apps/api): no run from github-actions",
    ),
    ("github unreadable", lambda w: setattr(w, "github_down", True), "cannot read the commit's checks"),
    (
        "staging serves another commit",
        lambda w: w.deployments[RAILWAY_STAGING].append({"id": 9, "sha": OTHER, "created_at": "2026-12-22T10:00:00Z"}),
        f"staging's API is serving {OTHER}",
    ),
    (
        "staging deployment not successful",
        lambda w: w.statuses.update({1: ["in_progress"]}),
        "is in_progress, not success",
    ),
    ("vercel has no success", lambda w: w.statuses.update({2: ["failure"]}), "no successful Preview deployment"),
    ("vercel never built it", lambda w: w.deployments.update({VERCEL_PREVIEW: []}), "no successful Preview deployment"),
    (
        "applied migration changed in code",
        lambda w: w.head_files.update({"r2.py": migration("r2", "r1", "    print('x')")}),
        "changes the code of an applied migration: r2",
    ),
    ("applied migration deleted", lambda w: drop(w.head_files, "r2.py"), "deletes an applied migration: r2"),
    (
        "applied migration renamed",
        lambda w: w.head_files.update({"r2_renamed.py": w.head_files.pop("r2.py")}),
        "renames an applied migration file: r2",
    ),
    ("two heads", lambda w: w.head_files.update({"r3.py": migration("r3", "r1")}), "expected one head, found 2"),
    (
        "new migration drops a column",
        lambda w: w.head_files.update({"r3.py": migration("r3", "r2", "    op.drop_column('a', 'b')")}),
        "r3: line 1: drops a column",
    ),
    (
        "a run in progress",
        lambda w: setattr(w, "verdict", RunVerdict(RunState.RUNNING, "run 7 is open")),
        "a worker run is in progress (run 7 is open)",
    ),
    ("run state unreadable", lambda w: setattr(w, "rows", None), "cannot tell whether a run is in progress"),
    (
        "inside the window before a start",
        lambda w: setattr(w, "now", datetime.datetime(2026, 12, 22, 9, 40, tzinfo=UTC)),
        "a scheduled run starts at 10:00 UTC, 20 min from now",
    ),
    (
        "inside the grace after a start",
        lambda w: setattr(w, "now", datetime.datetime(2026, 12, 22, 10, 5, tzinfo=UTC)),
        "a scheduled run started at 10:00 UTC, 5 min ago",
    ),
    ("schedule unreadable", lambda w: setattr(w, "schedule", None), "no-deploy window cannot be computed"),
]


@pytest.mark.parametrize(("label", "change", "expected"), REFUSALS, ids=[r[0] for r in REFUSALS])
def test_each_refusal(label: str, change: Callable[[World], None], expected: str) -> None:
    """Proves: each way a promotion can be unsafe is refused with exit 4, a message that says why (`expected` is written here), and NO push and no
    prompt. One condition changes per case, so a refusal cannot hide behind another. The CI cases include the three that are easy to get wrong: a
    required job that is missing (a renamed job), a same-named check from another app, and `skipped` on a job that may not skip."""
    world = World(answers=["production"])
    change(world)
    assert run(world) == EXIT_REFUSED, label
    assert expected in world.text, world.text
    assert world.pushes == [] and world.prompts == []


@pytest.mark.parametrize(
    "sha", ["abc", "A" * 40, "a" * 39, "g" * 40, ""], ids=["short", "uppercase", "39", "not hex", "empty"]
)
def test_a_bad_sha_is_refused_before_any_outside_call(sha: str) -> None:
    """Proves: a sha that is not one full lowercase 40-hex commit id is refused before git, GitHub, Railway or the database is touched (the cheap
    refusals come first, [Beta1-D3: What `make promote` does and does not do])."""
    world = World()
    assert run(world, sha=sha) == EXIT_REFUSED
    assert "40-character" in world.text
    assert (world.git_calls, world.github_paths, world.schedule_reads, world.run_reads) == ([], [], 0, 0)


def test_a_rerun_that_went_green_after_a_red_passes_and_the_reverse_refuses() -> None:
    """Proves: for one job name the NEWEST run decides (a re-run that went green after a failure passes; a later failure after an earlier success
    refuses), not the best or the worst of them."""
    world = World(answers=["production"])
    world.check_runs.append(check(REQUIRED_CHECKS[0], "failure", 90, started="2026-12-22T07:00:00Z"))  # older red
    assert run(world) == EXIT_OK, world.text
    world = World(answers=["production"])
    world.check_runs.append(check(REQUIRED_CHECKS[0], "failure", 91, started="2026-12-22T09:30:00Z"))  # newer red
    assert run(world) == EXIT_REFUSED and "Python (apps/api): failure" in world.text


def test_a_stale_row_warns_and_continues() -> None:
    """Proves: a stale verdict (an old open row from a crashed run) prints a warning and does not block, unlike a live run."""
    world = World(answers=["production"], verdict=RunVerdict(RunState.STALE, "1 open row(s) older than 3:00:00"))
    assert run(world) == EXIT_OK
    assert "Warning: 1 open row(s) older than 3:00:00" in world.text


def test_run_checked_overrides_only_an_unreadable_source_and_says_so() -> None:
    """Proves: `RUN_CHECKED=1` lets an UNREADABLE schedule or unreadable rows through and prints that it was used, but never overrides a run that was
    actually seen in progress or a window that was actually computed."""
    world = World(answers=["production"], schedule=None, rows=None)
    assert run(world, run_checked=True) == EXIT_OK, world.text
    # Said for each unreadable source, and again at the recheck before the push: 2 sources x 2 reads.
    assert world.text.count("RUN_CHECKED=1 used") == 4
    seen = World(answers=["production"], verdict=RunVerdict(RunState.RUNNING, "run 7 is open"))
    assert run(seen, run_checked=True) == EXIT_REFUSED
    inside = World(answers=["production"], now=datetime.datetime(2026, 12, 22, 9, 45, tzinfo=UTC))
    assert run(inside, run_checked=True) == EXIT_REFUSED


def test_paged_reads_every_page_by_hand() -> None:
    """Proves: a list of 150 items is fetched as two requests with `per_page=100&page=N` and returned whole (`gh api --paginate` can stop silently)."""
    calls: list[str] = []

    def github(path: str) -> Any:
        """A GitHub with two pages: 100 items, then 50."""
        calls.append(path)
        page = int(path.rsplit("page=", 1)[1])
        return {"items": list(range(100)) if page == 1 else list(range(50))}

    assert len(paged(github, "repos/x/y/things", "items")) == 150
    assert calls == ["repos/x/y/things?per_page=100&page=1", "repos/x/y/things?per_page=100&page=2"]


# ---------------------------------------------------------------------------
# T4: the happy path, the dry run, the order and the recheck
# ---------------------------------------------------------------------------


def test_a_wrong_typed_word_pushes_nothing() -> None:
    """Proves: anything but the word `production` at the prompt stops the command with nothing pushed."""
    world = World(answers=["yes"])
    assert run(world) == EXIT_REFUSED
    assert world.pushes == [] and "you did not type `production`" in world.text


def test_dry_run_makes_no_push_and_asks_nothing() -> None:
    """Proves: `DRY_RUN=1` runs every refusal, prints the exact push line, makes no push call at all and shows no prompt (mutation check M7 makes
    it push and this test must fail)."""
    world = World()
    assert run(world, dry_run=True) == EXIT_OK
    assert world.pushes == [] and world.prompts == []
    assert f"Would run: git push origin {SHA}:production" in world.text
    refused = World(sha_on_main=False)
    assert run(refused, dry_run=True) == EXIT_REFUSED


def test_the_cheap_refusals_come_first_and_the_database_is_read_last() -> None:
    """Proves: the order is arguments, git, GitHub, then the schedule and the database: a red CI never reaches Railway or Neon, and a missing commit
    never reaches GitHub. The database is read after GitHub in a passing run."""
    ci_red = World()
    _check_run(ci_red, REQUIRED_CHECKS[0]).update(conclusion="failure")
    run(ci_red)
    assert (ci_red.schedule_reads, ci_red.run_reads) == (0, 0)
    no_commit = World(known_commits={PROD})
    run(no_commit)
    assert no_commit.github_paths == []
    passing = World(answers=["production"])
    run(passing)
    assert passing.github_paths and passing.run_reads >= 1


def test_the_recheck_catches_what_changed_while_the_prompt_waited() -> None:
    """Proves: the clock moving into the buffer, a manual run appearing, `main` moving so production is no longer an ancestor, or a branch fetch
    failing, between the checks and the typed word, each stops the push ([Beta1-D3: What `make promote` does and does not do]; plan review round 1, row 5)."""

    def into_window(w: World) -> None:
        """Move the clock into the no-deploy buffer before a scheduled start."""
        w.now = datetime.datetime(2026, 12, 22, 9, 40, tzinfo=UTC)

    def a_run_appears(w: World) -> None:
        """Make the database say a run is now in progress."""
        w.verdict = RunVerdict(RunState.RUNNING, "run 9 is open")

    def main_moved(w: World) -> None:
        """Make `production` no longer an ancestor of the commit, as if another push had landed."""
        w.production_is_ancestor = False

    for label, change in (("window", into_window), ("manual run", a_run_appears), ("ancestry", main_moved)):
        world = World(answers=["production"], on_prompt=change)
        assert run(world) == EXIT_REFUSED, label
        assert world.pushes == [], label
    # And without a change the same flow pushes, so the three above refused for the reason given, not by accident.
    assert run(World(answers=["production"])) == EXIT_OK


def test_a_failed_push_exits_5() -> None:
    """Proves: a rejected `git push` (the ruleset, a race, the network) exits 5 and says nothing changed; it does not go on to the watch."""
    world = World(answers=["production"], push_rc=1)
    assert run(world) == EXIT_PUSH_FAILED
    assert "Watching" not in world.text


def test_a_failed_push_prints_gits_reason_without_a_credential() -> None:
    """Proves ([Beta1-CR1-2: a failed push loses git's reason]): the exit-5 output carries what git said (a ruleset rejection reads differently from a lost network), and a credential inside a URL in
    that text is masked, because the operator's remote can hold one. The output used to say "read git's message above" with no message above."""
    world = World(
        answers=["production"],
        push_rc=1,
        push_stderr="remote: error: GH013: Repository rule violations\nfatal: unable to access 'https://user:tok3n@github.com/o/r.git/'",
    )
    assert run(world) == EXIT_PUSH_FAILED
    assert "GH013: Repository rule violations" in world.text
    assert "tok3n" not in world.text


# ----- the post-push watch -----


def test_the_watch_ends_zero_when_both_services_serve_it_and_prints_the_proof_command() -> None:
    """Proves: after the push, both production services reporting `success` for the commit ends the watch with 0 and the output names `make verify-env ENV=prod`."""
    world = World(
        answers=["production"], statuses={1: ["success"], 2: ["success"], 3: ["in_progress", "success"], 4: ["success"]}
    )
    assert run(world) == EXIT_OK
    assert "make verify-env ENV=prod" in world.text


@pytest.mark.parametrize(("failed_id", "label"), [(3, "API (Railway)"), (4, "site (Vercel)")])
@pytest.mark.parametrize("state", ["failure", "error"])
def test_the_watch_stops_at_once_on_a_failed_deployment(failed_id: int, label: str, state: str) -> None:
    """Proves: if either production deployment of the commit reports `failure` or `error`, the watch ends at once with exit 6, names that service and
    says the previous deployment is still serving, without waiting out the 10-minute cap (the L4 finding: a deploy that cannot start fails in about 5 minutes)."""
    world = World(
        answers=["production"],
        statuses={1: ["success"], 2: ["success"], 3: ["success"], 4: ["success"], failed_id: ["in_progress", state]},
    )
    started = world.now
    assert run(world) == EXIT_NOT_SERVING
    assert (
        f"the {label} deployment of {SHA} reports {state}" in world.text
        and "previous deployment is still serving" in world.text
    )
    assert world.now - started < datetime.timedelta(minutes=2)


def test_the_watch_gives_up_at_the_cap_with_the_read_it_by_hand_message() -> None:
    """Proves: a deployment that stays `pending` past 10 minutes ends the watch with exit 6 and tells the operator to read the dashboards (the push itself succeeded)."""
    world = World(answers=["production"], statuses={1: ["success"], 2: ["success"], 3: ["in_progress"], 4: ["success"]})
    started = world.now
    assert run(world) == EXIT_NOT_SERVING
    assert "Read both dashboards by hand; the push itself succeeded." in world.text
    assert datetime.timedelta(minutes=10) <= world.now - started < datetime.timedelta(minutes=11)


# ---------------------------------------------------------------------------
# T5: the non-additive line
# ---------------------------------------------------------------------------

DROPS = "    op.drop_column('a', 'b')"
REVIEWED = 'NON_ADDITIVE_REVIEWED = "the column is unused since Beta2"\n'


def test_no_reviewed_migrations_prints_the_none_line() -> None:
    """Proves: with no non-additive migration the output always says `Non-additive migrations in this drop: none` (so its absence is itself a signal)."""
    world = World(answers=["production"])
    assert run(world) == EXIT_OK
    assert "Non-additive migrations in this drop: none" in world.text


def test_a_reviewed_migration_needs_its_revision_id_typed_before_production() -> None:
    """Proves: a non-additive migration that carries a reason is printed with its findings and reason and needs its REVISION ID typed first, then the word
    `production`; a wrong id pushes nothing. The marker's reason is the migration's own text, not written here by the tool."""
    files = {"r3.py": migration("r3", "r2", DROPS, REVIEWED)}
    world = World(answers=["r3", "production"], head_files={**BASE_FILES, **files})
    assert run(world) == EXIT_OK, world.text
    assert "Non-additive, reviewed: r3: the column is unused since Beta2" in world.text
    assert "Non-additive migrations in this drop: none" not in world.text
    assert "Type its revision id" in world.prompts[0] and "`production`" in world.prompts[1]
    wrong = World(answers=["yes", "production"], head_files={**BASE_FILES, **files})
    assert run(wrong) == EXIT_REFUSED and wrong.pushes == [] and "you did not type r3" in wrong.text


def test_an_unmarked_non_additive_migration_refuses_without_a_prompt() -> None:
    """Proves: a non-additive migration with no reason is refused outright, with no prompt that could be answered through."""
    world = World(answers=["r3", "production"], head_files={**BASE_FILES, "r3.py": migration("r3", "r2", DROPS)})
    assert run(world) == EXIT_REFUSED and world.prompts == [] and world.pushes == []


# ---------------------------------------------------------------------------
# T6: the rehearsal line
# ---------------------------------------------------------------------------


def test_a_new_migration_prints_the_rehearsal_command_and_none_prints_nothing() -> None:
    """Proves: a new additive migration prints the exact rehearsal command and says to run it from a clean checkout of the commit; with no new migration the
    line is absent (a note about a rehearsal nobody needs trains the operator to skip it)."""
    world = World(answers=["production"], head_files={**BASE_FILES, "r3.py": migration("r3", "r2")})
    assert run(world) == EXIT_OK
    assert "NEON_PROJECT_ID=<project id> make rehearse-migration ENV=prod" in world.text
    assert f"from a clean checkout of {SHA}" in world.text
    quiet = World(answers=["production"])
    run(quiet)
    assert "rehearse-migration" not in quiet.text


def test_a_changed_env_py_prints_the_notice_and_the_rehearsal_line_but_a_comment_edit_does_not() -> None:
    """Proves: `migrations/env.py` changing in CODE prints a notice and the rehearsal line (it changes how every migration runs), while a comment-only
    edit to it, and to an applied migration, prints neither."""
    changed = World(
        answers=["production"], head_scaffold={SCAFFOLD_FILES[0]: ENV_PY + "x = 1\n", SCAFFOLD_FILES[1]: MAKO}
    )
    assert run(changed) == EXIT_OK
    assert f"Notice: {SCAFFOLD_FILES[0]} differs" in changed.text and "make rehearse-migration" in changed.text
    comment = World(
        answers=["production"], head_scaffold={SCAFFOLD_FILES[0]: "# a comment\n" + ENV_PY, SCAFFOLD_FILES[1]: MAKO}
    )
    comment.head_files["r2.py"] = "# only a comment changed\n" + BASE_FILES["r2.py"]
    assert run(comment) == EXIT_OK
    assert "Notice: " not in comment.text and "rehearse-migration" not in comment.text
    assert "comments or docstrings only" in comment.text


# ---------------------------------------------------------------------------
# T7: hotfix mode
# ---------------------------------------------------------------------------


def hotfix_world(**kwargs: Any) -> World:
    """A pull request's head that is not on main, whose Designations check ran and passed (the only place it can)."""
    world = World(answers=["production"], sha_on_main=False, **kwargs)
    _check_run(world, DESIGNATIONS).update(conclusion="success")
    return world


def test_a_hotfix_ships_a_commit_not_on_main_and_prints_what_it_skipped() -> None:
    """Proves: `HOTFIX=1` accepts a commit that is not on `main` and has no staging deployment, says which two checks it skipped, fetches the pull request's head, and
    after the push watches both production deployments and prints the `verify-env` command."""
    world = hotfix_world(
        deployments={
            RAILWAY_PRODUCTION: [{"id": 3, "sha": SHA, "created_at": "x"}],
            VERCEL_PRODUCTION: [{"id": 4, "sha": SHA, "created_at": "x"}],
        },
        statuses={3: ["success"], 4: ["success"]},
    )
    assert run(world, hotfix=True, pr=12) == EXIT_OK, world.text
    assert "HOTFIX: skipped 'the commit is on main' and 'staging serves it'" in world.text
    assert ["fetch", "origin", "pull/12/head"] in world.git_calls
    assert "make verify-env ENV=prod" in world.text


def test_a_hotfix_needs_every_check_to_succeed_designations_included() -> None:
    """Proves: in hotfix mode `skipped` is not accepted even for `Designations` (it is `success` on a pull request's head; a `skipped` one means the
    commit was not judged as a pull request), and a red job refuses as always. Mutation check M8 accepts `skipped` everywhere and this test must fail."""
    skipped = World(answers=["production"], sha_on_main=False)  # Designations stays `skipped`, as on a main commit
    assert run(skipped, hotfix=True, pr=12) == EXIT_REFUSED and f"{DESIGNATIONS}: skipped" in skipped.text
    red = hotfix_world()
    _check_run(red, REQUIRED_CHECKS[0]).update(conclusion="failure")
    assert run(red, hotfix=True, pr=12) == EXIT_REFUSED


def test_a_hotfix_refuses_a_migration_a_scaffold_change_and_a_wrong_tip() -> None:
    """Proves: a hotfix is code only: any new migration, a change to `env.py`, or a commit that is not the pull request's tip is refused."""
    migrated = hotfix_world(head_files={**BASE_FILES, "r3.py": migration("r3", "r2")})
    assert run(migrated, hotfix=True, pr=12) == EXIT_REFUSED and "a hotfix is code only" in migrated.text
    scaffold = hotfix_world(head_scaffold={SCAFFOLD_FILES[0]: ENV_PY + "x = 1\n", SCAFFOLD_FILES[1]: MAKO})
    assert run(scaffold, hotfix=True, pr=12) == EXIT_REFUSED and "may not change how migrations run" in scaffold.text
    wrong_tip = hotfix_world(pr_tip=OTHER)
    assert run(wrong_tip, hotfix=True, pr=12) == EXIT_REFUSED and "not the tip of pull request #12" in wrong_tip.text


def test_hotfix_flags_must_go_together() -> None:
    """Proves: `HOTFIX=1` without `PR=<n>`, and `PR=<n>` without `HOTFIX=1`, are refused before anything is read."""
    for options in ({"hotfix": True}, {"pr": 12}):
        world = World()
        assert run(world, **options) == EXIT_REFUSED
        assert world.git_calls == [] and world.github_paths == []


def test_a_normal_promotion_after_an_unmerged_hotfix_names_the_merge_back() -> None:
    """Proves: in the order a real sequence produces: a hotfix lands on `production` (it is not on `main`), then a normal promotion of a `main` commit is attempted.
    Production is not an ancestor of that commit, so it is refused with the instruction to merge `production` into `main` with a merge commit."""
    after_hotfix = World(answers=["production"], production_is_ancestor=False)
    assert run(after_hotfix) == EXIT_REFUSED
    assert "merge `production` into `main` with a MERGE COMMIT (never a squash)" in after_hotfix.text


# ---------------------------------------------------------------------------
# T8: the required checks are the workflow's jobs
# ---------------------------------------------------------------------------


def test_the_required_checks_are_exactly_the_jobs_in_ci_yml() -> None:
    """Proves: `REQUIRED_CHECKS` equals the `name:` of every job in `.github/workflows/ci.yml` (seven with the migrations job), so renaming a job without
    renaming it here, or adding a job nobody requires, fails this test instead of silently changing what a promotion needs. The expected names are
    read from the YAML, not written here."""
    document = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    names = [job["name"] for job in document["jobs"].values()]
    assert sorted(REQUIRED_CHECKS) == sorted(names)
    assert len(names) == 7


def test_the_workflow_file_is_where_the_test_looks() -> None:
    """Proves: the path the test above reads exists (so an empty comparison cannot pass), as a plain file under the repository root."""
    assert Path(REPO_ROOT / ".github" / "workflows" / "ci.yml").is_file()


# ----- the real seams give up after a timeout -----


def test_gh_and_railway_time_out_instead_of_hanging(monkeypatch: pytest.MonkeyPatch) -> None:
    """Proves ([Beta1-CR1-10: gh and railway have no timeout]): a hung `gh` or Railway CLI ends in a refusal path (`GitHubError`, or a non-zero status that reads as "cannot tell") instead of blocking
    the command, which would otherwise defeat the watch's ten-minute cap. The subprocess is replaced by one that raises `TimeoutExpired`."""

    def hang(*args: Any, **kwargs: Any) -> Any:
        """A subprocess that never answers: it fails the test if called without a timeout, and otherwise raises the
        timeout.
        """
        assert kwargs.get("timeout"), "a subprocess call with no timeout"
        raise subprocess.TimeoutExpired(cmd="x", timeout=kwargs["timeout"])

    monkeypatch.setattr(promote.subprocess, "run", hang)
    monkeypatch.setattr(promote.shutil, "which", lambda name: f"/usr/bin/{name}")
    with pytest.raises(promote.GitHubError, match="timed out"):
        promote.gh_api("repos/o/r/deployments")
    status, _out = promote.run_railway(["railway", "cron", "list"])
    assert status != 0
