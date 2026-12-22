"""Move production to one commit, after every check that can be made from a laptop ([Beta1-D3: What `make promote` does and does not do], [Req-OPS-2: promotion refuses an unsafe moment], [Req-OPS-4: hotfix lane to production]).

Run, from the repository root:   make promote SHA=<40-hex commit> [DRY_RUN=1] [RUN_CHECKED=1]
                                 make promote SHA=<the pull request's head> HOTFIX=1 PR=<n> [DRY_RUN=1]
or from apps/api:                uv run python -m scripts.promote --sha <sha> [--hotfix --pr <n>] [--dry-run] [--run-checked]

WHAT IT IS: production moves when the `production` branch is fast-forwarded to a commit ([Beta-D9: a drop is one pinned fast-forward of production]):
Railway and Vercel deploy what lands there. This command is the one way that happens. It pins one full commit, runs every
refusal in a fixed order (cheap local ones first, GitHub next, the database last, the prompt at the end), prints exactly what
it would push, and after the operator types `production` repeats the time-sensitive checks and runs one
`git push origin <sha>:production`. It never merges, never edits a file and never runs unattended: the push stays Ari's act (`AGENTS.md`, "Current phase").

THE ORDER (each step stops at the first refusal and says why):
  1. the arguments and the SHA's shape;
  2. `git fetch origin main production` (and, for a hotfix, the pull request's head), and the SHA exists;
  3. ancestry: production is an ancestor of the SHA, and (normal mode) the SHA is on `main`;
  4. migrations ([Beta1-D8: Migration policy in `make promote`], [Beta1-D9: The drop check]): an edited, deleted or renamed applied migration, two heads, a non-additive new
     one, and in a hotfix any new one; a new migration prints the rehearsal command;
  5. GitHub: every required check succeeded on the commit ([Beta1-D4: CI evidence]), then (normal mode) staging serves it ([Beta1-D5: "Staging serves this commit"]);
  6. the clock: not within 30 minutes before or 10 minutes after a scheduled start, read live from Railway ([Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold], [Beta1-D16: Where `make promote` gets the cron schedule]);
     then the database: no run in progress ([Beta1-D6: Source of "a run is in progress"], `scripts/run_state.py`);
  7. the confirmations: the revision id of each reviewed non-additive migration, then the word `production`;
  8. the recheck of 2, 3 and 6 with fresh reads, because a prompt can sit for any length of time, then the push;
  9. the watch: poll GitHub's production deployments until both services serve the commit (10-minute cap), stopping at once on a failure.
`DRY_RUN=1` runs steps 1 to 6 and prints the push line instead of asking and pushing: no prompt, no push.

"CANNOT TELL" IS A REFUSAL, never a pass: an unreadable GitHub, an unreadable schedule and an unreadable `agent_run` each refuse.
The last two can be overridden with `RUN_CHECKED=1` (the operator says "I looked at the Railway dashboard and at the runs myself"), and
the output says when it was used.

EXIT STATUS: 0 pushed and both services serve it (or a dry run finished); 4 refused; 5 the push failed; 6 pushed, but production did not
report the commit within the cap, or a deployment failed (the output says which, and that the previous deployment still serves).

HOW THIS FILE IS ORGANISED: everything outside the process is an argument (`Deps`: git, GitHub, the schedule and row sources, the clock, `say`, `confirm`, `sleep`),
so `scripts/tests/test_promote.py` runs every refusal on fakes. `main()` at the bottom supplies the real ones. The two rules
(`judge_run_state`, `non_additive_findings`) arrive as the `judge` and `findings` arguments.

docs/dev/implementations/beta/beta1-release-tooling.md, [Beta1-D1: House pattern for the commands], Beta1-D3 to [Beta1-D11: The hotfix lane], Beta1-D16, [Beta1-T3: Each refusal of `make promote`] to [Beta1-T8: The required checks match `ci.yml`].
"""

import argparse
import ast
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import quote

from scripts.check_migrations import Finding, MigrationVerdict, check_added, non_additive_findings
from scripts.environments import ENVIRONMENTS
from scripts.gitio import Git, GitResult, run_git
from scripts.migration_graph import VERSIONS_DIR, GraphError, compare, load_ref, scaffold_changed, single_head
from scripts.run_state import (
    DatabaseRuns,
    FirstSchedule,
    RailwayApiSchedule,
    RailwayCliSchedule,
    RunReading,
    RunSource,
    RunState,
    RunVerdict,
    ScheduleSource,
    WindowState,
    judge_run_state,
    near_scheduled_run,
)

EXIT_OK = 0
EXIT_REFUSED = 4  # as `scripts/hosted_worker.py`: no worker or tool this repo runs exits 4 by itself
EXIT_PUSH_FAILED = 5
EXIT_NOT_SERVING = 6

REPO = "arikoinuma/agentic-live-music-calendar"
SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")

# The jobs a commit must have passed ([Beta1-D4: CI evidence]): the `main` ruleset's six plus the migrations job. `test_promote.py` reads
# `ci.yml` and fails if this list and the workflow's job names drift, because a renamed job would otherwise stop being
# required without anyone noticing: it would be "missing", and missing refuses, but only if the name here is the old one.
REQUIRED_CHECKS = (
    "Python (apps/api)",
    "JS (turbo lint + check-types + test)",
    "Contract (schemas.py -> TypeScript)",
    "E2E (Playwright, real API on sample data)",
    "Worker image (docker build and run)",
    "Migrations (drop check and populated upgrade)",
    "Designations (scoped IDs)",
)
# `Designations` is pull-request-only, so a commit on `main` shows it as `skipped` ([Beta1-F4: `Designations (scoped IDs)` shows as `skipped` on a push to `main`]). Accepted for that job in normal
# mode only; a hotfix is judged on its pull request, where it runs.
SKIPPABLE_CHECKS = frozenset({"Designations (scoped IDs)"})
# The `main` ruleset pins each required check to GitHub Actions' integration ([Beta1-U9: GitHub's check-run `app.slug` for Actions is `github-actions` on every run]); a same-named check from another app does not count.
CHECK_APP = "github-actions"

# GitHub Deployments written by the two hosts ([Beta1-F3: GitHub already says what staging and production serve]).
# The names themselves live in `scripts/environments.py` ([Beta1-D17: One table of environment facts]).
RAILWAY_STAGING = ENVIRONMENTS["staging"].api_deployment
RAILWAY_PRODUCTION = ENVIRONMENTS["prod"].api_deployment
VERCEL_PREVIEW = ENVIRONMENTS["staging"].site_deployment
VERCEL_PRODUCTION = ENVIRONMENTS["prod"].site_deployment

WATCH_CAP = datetime.timedelta(minutes=10)
WATCH_INTERVAL_SECONDS = 15.0
CONFIRM_WORD = "production"


class RefusalError(Exception):
    """A check said no; the message is what the operator reads."""


class GitHubError(Exception):
    """GitHub could not be read; `promote` turns it into a refusal ("cannot tell" never passes)."""


class GitHub(Protocol):
    """Reads GitHub's REST API: a path such as `repos/<repo>/deployments?...`; returns the parsed JSON or raises `GitHubError`."""

    # One REST read: the path after `https://api.github.com/` (the real one runs `gh api`), returned as parsed JSON.
    def __call__(self, path: str) -> Any: ...


@dataclass(frozen=True)
class Options:
    """What the operator asked for, as one record the checks all read: the commit to promote, the hotfix lane and its
    pull request, a dry run that pushes nothing, and the override that says the operator checked the schedule and the
    runs by hand.
    """

    sha: str
    hotfix: bool = False
    pr: int | None = None
    dry_run: bool = False
    run_checked: bool = False
    repo: str = REPO


@dataclass
class Deps:
    """Everything outside the process. `judge` and `findings` are the two rules, injected so tests of this file do not depend on them."""

    git: Git
    github: GitHub
    schedule: ScheduleSource
    runs: RunSource
    clock: Callable[[], datetime.datetime]
    say: Callable[[str], None]
    confirm: Callable[[str], str]
    sleep: Callable[[float], None]
    judge: Callable[[Sequence[Any] | None, datetime.datetime], RunVerdict] = judge_run_state
    findings: Callable[[ast.FunctionDef], list[Finding]] = non_additive_findings


# ---------------------------------------------------------------------------
# Steps 1 to 3: check the request, fetch both branches, check the push would be a fast-forward
# ---------------------------------------------------------------------------


def check_arguments(opts: Options) -> None:
    """Refuse a malformed request before anything is read from the network: the SHA is not a full 40-character lowercase
    commit id, or `HOTFIX` and `PR` do not go together.
    """
    if not SHA_PATTERN.match(opts.sha):
        raise RefusalError(
            f"SHA must be one full 40-character lowercase hex commit id, not {opts.sha!r}. Pin the commit, then paste it whole."
        )
    if opts.hotfix and opts.pr is None:
        raise RefusalError("HOTFIX=1 needs PR=<number>: the hotfix lane ships a pull request's head into production.")
    if opts.pr is not None and not opts.hotfix:
        raise RefusalError("PR=<number> only goes with HOTFIX=1.")


# A credential embedded in a URL (`https://user:token@host/...`), which git can print in an error about an unreachable remote.
URL_CREDENTIAL = re.compile(r"(://)[^/@\s]+@")


def git_says(result: GitResult) -> str:
    """What git wrote to stderr, as a line to append to a message: its last few lines, with any credential in a URL masked ([Beta1-CR1-2: a failed push loses git's reason]).

    The operator's remote can carry a token, and the whole point of the command's output is that it is safe to paste into a chat or a PR.
    """
    lines = [URL_CREDENTIAL.sub(r"\1***@", line) for line in result.stderr.strip().splitlines() if line.strip()]
    return " Git said: " + " | ".join(lines[-4:]) if lines else ""


def fetch_and_resolve(opts: Options, deps: Deps) -> str:
    """Fetch the branches (and the pull request's head), confirm the SHA exists, and return production's current commit."""
    fetched = deps.git(["fetch", "origin", "main", "production"])
    if fetched.returncode != 0:
        raise RefusalError(
            f"`git fetch origin main production` failed: cannot compare with what production serves.{git_says(fetched)}"
        )
    if opts.hotfix:
        if deps.git(["fetch", "origin", f"pull/{opts.pr}/head"]).returncode != 0:
            raise RefusalError(f"cannot fetch pull request #{opts.pr}'s head.")
        tip = deps.git(["rev-parse", "FETCH_HEAD"])
        if tip.returncode != 0 or tip.stdout.strip() != opts.sha:
            raise RefusalError(
                f"{opts.sha} is not the tip of pull request #{opts.pr} ({tip.stdout.strip() or 'unreadable'}). A hotfix ships exactly the reviewed head."
            )
    if deps.git(["cat-file", "-e", f"{opts.sha}^{{commit}}"]).returncode != 0:
        raise RefusalError(f"{opts.sha} is not a commit this checkout has (after a fetch).")
    production = deps.git(["rev-parse", "origin/production"])
    if production.returncode != 0:
        raise RefusalError("cannot read origin/production.")
    current = production.stdout.strip()
    if current == opts.sha:
        raise RefusalError(f"production already serves {opts.sha}: nothing to promote.")
    return current


def check_ancestry(opts: Options, deps: Deps) -> None:
    """Refuse unless pushing this commit to `production` is a fast-forward: `origin/production` must be an ancestor of
    it and, outside the hotfix lane, the commit must already be on `origin/main` (so staging has had it).
    """
    if deps.git(["merge-base", "--is-ancestor", "origin/production", opts.sha]).returncode != 0:
        raise RefusalError(
            "origin/production is not an ancestor of this commit, so the push would not be a fast-forward. Usually a hotfix has not been "
            "merged back: merge `production` into `main` with a MERGE COMMIT (never a squash), let it deploy to staging, then promote again."
        )
    if not opts.hotfix and deps.git(["merge-base", "--is-ancestor", opts.sha, "origin/main"]).returncode != 0:
        raise RefusalError(
            "this commit is not on `main`: production only takes what staging has served. (For a hotfix: HOTFIX=1 PR=<n>.)"
        )


# ---------------------------------------------------------------------------
# Step 4: check what the migrations would do to production's database
# ---------------------------------------------------------------------------


@dataclass
class MigrationReport:
    """What the migration check hands to the later steps: the non-additive migrations whose author gave a reason (each
    one needs its revision id typed) and whether to print the rehearsal command.
    """

    reviewed: list[MigrationVerdict]  # non-additive migrations carrying a reason: each needs its revision id typed
    rehearsal: bool  # a new migration, or a changed env.py / script.py.mako: print the rehearsal command


def check_migrations(opts: Options, deps: Deps) -> MigrationReport:
    """Compare `origin/production`'s migrations with this commit's and refuse anything that would rewrite production's
    history: a deleted or renamed applied migration, a code change to one (a comment or docstring edit passes), a
    second head, a drop with no reviewed reason, or any new migration in the hotfix lane. A migration that cannot be
    read is a refusal, never a pass. Returns what the confirmations need.
    """
    say = deps.say
    try:
        base = load_ref(deps.git, "origin/production", VERSIONS_DIR)
        head = load_ref(deps.git, opts.sha, VERSIONS_DIR)
        single_head(head)
        diff = compare(base, head)
        scaffold = scaffold_changed(deps.git, "origin/production", opts.sha)
        verdicts = check_added(diff.added, deps.findings)
    except (GraphError, SyntaxError) as exc:
        raise RefusalError(f"cannot read the migrations: {exc}") from exc
    if diff.deleted:
        raise RefusalError(
            "this commit deletes an applied migration: "
            + ", ".join(m.revision for m in diff.deleted)
            + ". Production's history must stay."
        )
    if diff.renamed:
        raise RefusalError(
            "this commit renames an applied migration file: "
            + ", ".join(new.revision for _old, new in diff.renamed)
            + "."
        )
    if diff.changed:
        raise RefusalError(
            "this commit changes the code of an applied migration: "
            + ", ".join(new.revision for _old, new in diff.changed)
            + ". Add a new migration instead; a comment or docstring edit is fine."
        )
    if diff.cosmetic:
        say(
            f"Applied migrations edited in comments or docstrings only (no code change): {', '.join(new.revision for _old, new in diff.cosmetic)}."
        )
    if opts.hotfix and diff.added:
        raise RefusalError(
            "a hotfix is code only, but this commit adds migration(s): "
            + ", ".join(m.revision for m in diff.added)
            + ". Ship it as a normal promotion."
        )
    if opts.hotfix and scaffold:
        raise RefusalError(
            f"a hotfix may not change how migrations run: {', '.join(scaffold)} differs from production's."
        )
    for path in scaffold:
        say(
            f"Notice: {path} differs from production's. It is not a migration, but it changes how every migration runs and the pre-deploy uses it."
        )
    reviewed: list[MigrationVerdict] = []
    failures: list[str] = []
    for verdict in verdicts:
        for notice in verdict.notices:
            say(f"Notice, {verdict.revision} line {notice.line}: {notice.message}")
        if verdict.reviewed:
            reviewed.append(verdict)
        elif verdict.failed:
            failures += [f"{verdict.revision}: {problem}" for problem in verdict.problems]
    if failures:
        raise RefusalError("a new migration is not additive:\n  " + "\n  ".join(failures))
    if not reviewed:
        say("Non-additive migrations in this drop: none")
    for verdict in reviewed:
        say(f"Non-additive, reviewed: {verdict.revision}: {verdict.reviewed_reason}")
        for finding in verdict.findings:
            say(f"  line {finding.line}: {finding.message}")
    rehearsal = bool(diff.added) or bool(scaffold)
    if rehearsal:
        say(
            f"Rehearse it first, from a clean checkout of {opts.sha}:\n  NEON_PROJECT_ID=<project id> make rehearse-migration ENV=prod"
        )
    return MigrationReport(reviewed, rehearsal)


# ---------------------------------------------------------------------------
# Step 5: ask GitHub whether CI passed on this commit and whether staging serves it
# ---------------------------------------------------------------------------


def paged(github: GitHub, path: str, key: str | None = None) -> list[Any]:
    """Every item of a list endpoint, paged by hand with `per_page=100&page=N` (`--paginate` can stop silently)."""
    items: list[Any] = []
    separator = "&" if "?" in path else "?"
    for page in range(1, 51):
        body = github(f"{path}{separator}per_page=100&page={page}")
        batch = body[key] if key else body
        if not isinstance(batch, list):
            raise GitHubError(f"unexpected shape from {path}")
        items += batch
        if len(batch) < 100:
            return items
    raise GitHubError(f"{path} has more than 50 pages")


def check_ci(opts: Options, deps: Deps) -> None:
    """Refuse unless every required check has finished and succeeded on this exact commit, from GitHub Actions (a same-
    named check from another app does not count). The newest run of a name wins, so a re-run replaces a failure;
    `skipped` is accepted only for the checks that are skipped on a push to `main`, and never in the hotfix lane.
    """
    try:
        runs = paged(deps.github, f"repos/{opts.repo}/commits/{opts.sha}/check-runs", "check_runs")
    except (GitHubError, KeyError, TypeError) as exc:
        raise RefusalError(f"cannot read the commit's checks from GitHub ({exc}).") from exc
    problems: list[str] = []
    for name in REQUIRED_CHECKS:
        own = [r for r in runs if r.get("name") == name and (r.get("app") or {}).get("slug") == CHECK_APP]
        if not own:
            problems.append(f"{name}: no run from {CHECK_APP} on this commit")
            continue
        newest = max(own, key=lambda r: (r.get("started_at") or "", r.get("id") or 0))
        if newest.get("status") != "completed":
            problems.append(f"{name}: still {newest.get('status')}")
        else:
            conclusion = newest.get("conclusion")
            skipped_ok = conclusion == "skipped" and name in SKIPPABLE_CHECKS and not opts.hotfix
            if conclusion != "success" and not skipped_ok:
                problems.append(f"{name}: {conclusion}")
    if problems:
        raise RefusalError("this commit has not passed CI:\n  " + "\n  ".join(problems))


def newest_status(github: GitHub, repo: str, deployment_id: int) -> str | None:
    """The newest status of one GitHub Deployment (`success`, `failure`, `in_progress`, ...), or None when it has none
    yet. GitHub lists a deployment's statuses newest first, so one is enough.
    """
    statuses = github(f"repos/{repo}/deployments/{deployment_id}/statuses?per_page=1")
    if not isinstance(statuses, list):
        raise GitHubError("unexpected deployment statuses shape")
    return statuses[0].get("state") if statuses else None


def deployment_state(github: GitHub, repo: str, environment: str, sha: str | None) -> tuple[str | None, str | None]:
    """The newest deployment of `environment` (of `sha` when given) as `(its commit, its newest status)`; `(None, None)` when there is none."""
    query = f"repos/{repo}/deployments?environment={quote(environment)}&per_page=100"
    if sha is not None:
        query += f"&sha={sha}"
    deployments = github(query)
    if not isinstance(deployments, list):
        raise GitHubError("unexpected deployments shape")
    if not deployments:
        return None, None
    newest = max(deployments, key=lambda d: d.get("created_at") or "")
    return newest.get("sha"), newest_status(github, repo, newest["id"])


def check_staging_serves(opts: Options, deps: Deps) -> None:
    """[Beta1-D5: "Staging serves this commit"]: Railway's newest staging deployment is this commit and succeeded, and Vercel built it as a Preview."""
    try:
        sha, state = deployment_state(deps.github, opts.repo, RAILWAY_STAGING, None)
        _vercel_sha, vercel_state = deployment_state(deps.github, opts.repo, VERCEL_PREVIEW, opts.sha)
    except (GitHubError, KeyError, TypeError) as exc:
        raise RefusalError(f"cannot read the deployments from GitHub ({exc}).") from exc
    if sha != opts.sha:
        raise RefusalError(
            f"staging's API is serving {sha or 'nothing recorded'}, not {opts.sha}: let this commit deploy to staging and prove it there first."
        )
    if state != "success":
        raise RefusalError(f"staging's API deployment of this commit is {state or 'unrecorded'}, not success.")
    if vercel_state != "success":
        raise RefusalError(
            f"the site has no successful Preview deployment of this commit (newest: {vercel_state or 'none'})."
        )


# ---------------------------------------------------------------------------
# Step 6: is it a safe moment? The clock against the cron schedule, then the database's view of any worker run
# ---------------------------------------------------------------------------


def check_moment(opts: Options, deps: Deps) -> None:
    """Refuse near a scheduled start or while a run is in progress. Reads the schedule and the rows afresh on every call (the recheck relies on that)."""
    now = deps.clock()
    window = near_scheduled_run(now, deps.schedule.read())
    if window.state is WindowState.BLOCKED:
        raise RefusalError(window.reason + ". Wait until it clears.")
    if window.state is WindowState.UNKNOWN:
        if not opts.run_checked:
            raise RefusalError(
                f"{window.reason}, so the no-deploy window cannot be computed. Look at the worker's schedule in Railway yourself, then RUN_CHECKED=1."
            )
        deps.say(f"RUN_CHECKED=1 used: {window.reason}; the operator checked the schedule by hand.")
    else:
        deps.say(window.reason + ".")
    reading: RunReading = deps.runs.read(now)
    verdict = deps.judge(reading.rows, now)
    if verdict.state is RunState.RUNNING:
        raise RefusalError(f"a worker run is in progress ({verdict.reason}). Wait for it to finish.")
    if verdict.state is RunState.UNKNOWN:
        if not opts.run_checked:
            raise RefusalError(
                f"cannot tell whether a run is in progress ({reading.problem or verdict.reason}). Check the runs yourself, then RUN_CHECKED=1."
            )
        deps.say(
            f"RUN_CHECKED=1 used: the run state is unknown ({reading.problem or verdict.reason}); the operator checked by hand."
        )
    elif verdict.state is RunState.STALE:
        deps.say(f"Warning: {verdict.reason}. That is a crashed run left open, not a live one; it does not block.")
    else:
        deps.say("No worker run in progress.")


# ---------------------------------------------------------------------------
# Steps 7 to 9: ask for the typed confirmations, push, then watch both production deployments
# ---------------------------------------------------------------------------


def confirmations(report: MigrationReport, deps: Deps) -> None:
    """The last step before the push: type the revision id of each non-additive migration to accept it, then the word
    `production`. Any other answer stops the command with nothing pushed.
    """
    for verdict in report.reviewed:
        typed = deps.confirm(
            f"Migration {verdict.revision} is non-additive ({verdict.reviewed_reason}). Type its revision id to accept it: "
        )
        if typed.strip() != verdict.revision:
            raise RefusalError(f"you did not type {verdict.revision}; nothing was pushed.")
    typed = deps.confirm(f"Type `{CONFIRM_WORD}` to push to the production branch: ")
    if typed.strip() != CONFIRM_WORD:
        raise RefusalError("you did not type `production`; nothing was pushed.")


def watch(opts: Options, deps: Deps) -> int:
    """Poll GitHub until both production deployments of the commit succeed, one fails, or the cap passes."""
    services = {"API (Railway)": RAILWAY_PRODUCTION, "site (Vercel)": VERCEL_PRODUCTION}
    deadline = deps.clock() + WATCH_CAP
    deps.say(
        f"Pushed. Watching production's deployments of {opts.sha} (up to {int(WATCH_CAP.total_seconds() // 60)} minutes) ..."
    )
    while True:
        states: dict[str, str | None] = {}
        for label, environment in services.items():
            try:
                _sha, states[label] = deployment_state(deps.github, opts.repo, environment, opts.sha)
            except (GitHubError, KeyError, TypeError):
                states[label] = None  # unreadable now: keep waiting until the cap
        for label, state in states.items():
            if state in ("failure", "error"):
                deps.say(
                    f"FAILED: the {label} deployment of {opts.sha} reports {state}. The previous deployment is still serving. "
                    "Read the deploy log in the host's dashboard; this command has changed nothing else."
                )
                return EXIT_NOT_SERVING
        if all(state == "success" for state in states.values()):
            deps.say("Both services report the commit deployed.")
            deps.say("Now prove the environment:  make verify-env ENV=prod")
            return EXIT_OK
        if deps.clock() >= deadline:
            pending = ", ".join(f"{label}: {state or 'no deployment yet'}" for label, state in states.items())
            deps.say(
                f"Production did not report {opts.sha} within {int(WATCH_CAP.total_seconds() // 60)} minutes ({pending}). "
                "Read both dashboards by hand; the push itself succeeded."
            )
            return EXIT_NOT_SERVING
        deps.sleep(WATCH_INTERVAL_SECONDS)


def promote(opts: Options, deps: Deps) -> int:
    """Run the whole sequence; return the exit status (see the module docstring)."""
    say = deps.say
    try:
        check_arguments(opts)
        say(
            f"Promoting {opts.sha}{' (HOTFIX lane, pull request #' + str(opts.pr) + ')' if opts.hotfix else ''}{' [DRY RUN]' if opts.dry_run else ''}"
        )
        current = fetch_and_resolve(opts, deps)
        check_ancestry(opts, deps)
        say(f"production is at {current}; this is a fast-forward.")
        report = check_migrations(opts, deps)
        check_ci(opts, deps)
        say("CI: every required check passed on this commit.")
        if opts.hotfix:
            say(
                "HOTFIX: skipped 'the commit is on main' and 'staging serves it'. CI on the pull request stands in for both."
            )
        else:
            check_staging_serves(opts, deps)
            say("Staging serves this commit (API and site).")
        check_moment(opts, deps)
        push_line = f"git push origin {opts.sha}:production"
        if opts.dry_run:
            say(f"Would ask for each reviewed migration's revision id, then for `{CONFIRM_WORD}`.")
            say(f"DRY RUN: every check passed. Would run: {push_line}")
            return EXIT_OK
        say(f"About to run: {push_line}")
        confirmations(report, deps)
        # The prompt can sit for any length of time: read everything that can change again, immediately before pushing.
        fetch_and_resolve(opts, deps)
        check_ancestry(opts, deps)
        check_moment(opts, deps)
    except RefusalError as refusal:
        say(f"Refused: {refusal}")
        return EXIT_REFUSED
    except GitHubError as exc:
        say(f"Refused: cannot read GitHub ({exc}).")
        return EXIT_REFUSED
    pushed = deps.git(["push", "origin", f"{opts.sha}:production"])
    if pushed.returncode != 0:
        say(
            "The push failed (production's ruleset, a network error or a race). Nothing is changed."
            f"{git_says(pushed) or ' (git printed no reason)'}"
        )
        return EXIT_PUSH_FAILED
    return watch(opts, deps)


# ---------------------------------------------------------------------------
# Connecting the command to the real services
# ---------------------------------------------------------------------------
# Everything above receives git, GitHub, Railway, the database, the clock and the terminal as arguments, so a test can hand it a
# fake of each. This section holds the real ones this file owns (the `gh` and `railway` command-line calls) and `real_deps`, which
# puts them together, and `main`, which is what `make promote` runs. Tests reach it only by faking `subprocess.run`, so a dry
# run by a person (`make promote SHA=<commit> DRY_RUN=1`) is what proves it against the real services.


# How long a `gh` or `railway` call may take before it counts as a failure ([Beta1-CR1-10: gh and railway have no timeout]). A hung CLI would otherwise block the command, and during the
# watch it would defeat the ten-minute cap.
CLI_TIMEOUT_SECONDS = 60


def gh_api(path: str) -> Any:
    """`gh api <path>` (REST only), parsed. GraphQL and `gh pr` are not used anywhere here."""
    gh = shutil.which("gh")
    if gh is None:
        raise GitHubError("the `gh` CLI is not installed or not on PATH")
    try:
        done = subprocess.run(  # noqa: S603 - a fixed list, no shell
            [gh, "api", path], capture_output=True, text=True, check=False, timeout=CLI_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired as exc:
        raise GitHubError(f"gh api timed out after {CLI_TIMEOUT_SECONDS} seconds") from exc
    if done.returncode != 0:
        raise GitHubError(
            f"gh api exited {done.returncode}: {done.stderr.strip().splitlines()[-1] if done.stderr.strip() else 'no message'}"
        )
    try:
        return json.loads(done.stdout)
    except ValueError as exc:
        raise GitHubError("gh api did not return JSON") from exc


def run_railway(argv: list[str]) -> tuple[int, str]:
    """Run the Railway CLI and return `(exit status, what it printed)`; 127 when it is not installed."""
    railway = shutil.which(argv[0])
    if railway is None:
        return 127, ""
    try:
        done = subprocess.run(  # noqa: S603 - a fixed list, no shell
            [railway, *argv[1:]], capture_output=True, text=True, check=False, timeout=CLI_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired:
        return 124, ""  # the status `timeout(1)` uses; the caller reads any non-zero status as "cannot tell"
    return done.returncode, done.stdout


def real_deps(environ: Mapping[str, str]) -> Deps:
    """Connect the command to the real world: git, `gh api`, the Railway CLI (with the Railway API as a second source
    for the cron schedule), the read-only run reader, the clock, the terminal and `time.sleep`. Tests build the same
    record out of fakes.
    """
    return Deps(
        git=run_git,
        github=gh_api,
        schedule=FirstSchedule(
            RailwayCliSchedule(run_railway),
            RailwayApiSchedule(environ.get("PROMOTE_RAILWAY_TOKEN"), environ.get("RAILWAY_PROJECT_ID")),
        ),
        runs=DatabaseRuns(environ.get("PROMOTE_RUNS_DATABASE_URL")),
        clock=lambda: datetime.datetime.now(datetime.UTC),
        say=print,
        confirm=input,
        sleep=time.sleep,
    )


def main(argv: list[str], environ: Mapping[str, str] | None = None) -> int:
    """Command line for `make promote`: turns the arguments into `Options`, connects the real dependencies and returns
    the exit status of `promote`.
    """
    parser = argparse.ArgumentParser(description="Move the production branch to one commit, after the checks.")
    parser.add_argument("--sha", required=True)
    parser.add_argument("--env", default="prod", choices=["prod"], help="only production for now")
    parser.add_argument("--hotfix", action="store_true")
    parser.add_argument("--pr", type=int)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--run-checked", action="store_true", help="the operator checked the schedule and the runs by hand"
    )
    args = parser.parse_args(argv)
    environ = os.environ if environ is None else environ
    opts = Options(
        sha=args.sha.strip(), hotfix=args.hotfix, pr=args.pr, dry_run=args.dry_run, run_checked=args.run_checked
    )
    return promote(opts, real_deps(environ))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
