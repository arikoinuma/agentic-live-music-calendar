# Beta Build Plan — from a live alpha to production use

**Status:** Plan review: findings open (round 1, December 14, 2026; 15 rows resolved, 18 waiting on Ari's decisions, see "Resolution of round 1"). The scope is grouped into milestones, each milestone carries the detail of the deferred items it covers, and the cross-workstream dependencies are listed; no `Beta-D` decisions, test approach or step lists yet (§7).

**Date:** December 14, 2026 (first drafted December 3, 2026; build order and production drops decided December 12, 2026, see §5; read-through decisions December 14, 2026)

**Author model:** Claude Sonnet 5.5

**Reviewer model:** Claude Opus 5.5 (plan review round 1, December 14, 2026)

**Version:** v0.2 (Beta). The alpha was v0.1 (`alpha-build-plan.md`, `alpha-deployment-plan.md`).

**Designations:** the plan's own IDs (decisions, deferred items) use the scope `Beta` (`Beta-D1`, `Beta-DF1`), as `Dep` does for the deployment plan. Each milestone, when planned, gets its own scope `Beta<n>` (`Beta6-D2`, `Beta8-K1`); the hyphen tells the two apart. Bare IDs appear only inside the document that defines them. See `conventions.md`.

**Requirements:** Beta's requirement changes are recorded in `docs/arch/requirements-master.md` (the one current requirements document, with `Req-` IDs and a change log), not in this plan. A milestone here cites the requirement it builds as `Req-<AREA>-<n>` with a gloss, and does not restate it. `requirements-initial.md` is frozen.

**Purpose:** The alpha is live at `msp.pebblebeats.com` and its worker runs daily. Beta adds the functionality that makes the application ready to start production usage.

Read `alpha-deployment-plan.md` §2 ("Outcome at sign-off") for what the alpha left open, and `deferred.md` for the register this scope was chosen from.

## 1. How the scope was chosen

- On December 3, 2026 Ari went through the deferred register and marked 25 rows as Beta. On December 4 the two dated chores ([DEF-60: Reading the first scheduled fetch's cron run], the December 4 cron read, and [DEF-64: Re-reading Neon's compute hours in mid-December], the mid-December Neon re-read) were taken back out: nothing in Beta depends on them, and they stay managed on the register's Dated list.
- The plan groups the 26 rows into **milestones**, one per piece of work that hangs together. A milestone cites every `DEF-<n>` it covers. The register row stays the index entry; this plan now carries the working detail, **copied from the documents that first recorded each item** so that nobody has to open them to plan or build. The copies are not kept in sync with the originals: where the two disagree after today, this plan is the one to correct, and each item names its source in case a reader wants the surrounding context. Where one register row spans two milestones, the row is split here and the text says so ([DEF-51: Review findings that belong before anonymous users]).
- **The strategy (Ari, December 4, 2026, changed December 8, 2026):** accuracy is a major theme through Beta6 to Beta8. Beta6 adds fields and closes the known gaps. Beta7 adds the metro's venues, building only the readers those sites need. Beta8 then measures and improves accuracy across all the fields and all the venues at once. On December 4 the order was accuracy before venues; Ari swapped them because every added venue needs its own accuracy work, so it is cheaper to do that once, at the end. What cannot be perfected in extraction is covered by what Beta5 and Beta9 add: visitor corrections to shows let visitors fix what the pipeline gets wrong, and teach the extractor so it stops getting it wrong.
- **The order changed on December 12, 2026 (Ari).** The guardrails come first (release tooling, code quality, analytics, run health, hardening), then the risky milestones (richer listings, venue coverage, extraction accuracy) as one production drop, then show corrections. §5 has the order and the drops. The `Beta<n>` numbers follow the build order (renumbered on December 12, 2026 in one mechanical commit), and §2's "Formerly" column records what each was called before, for anyone who meets an old number in a record.
- New features the app does not have yet are still to be added (Ari's note, December 3, 2026).

## 2. Workstreams and milestones

A **workstream** is an area of the code and the services around it. The six workstreams (Pipeline, Product, Platform, Operations, Admin, Quality), what each one is and where it lives are defined in `conventions.md` ("Terms"), because they outlast Beta and other documents use them. This plan assigns each milestone to the workstream where most of its work lands, with a secondary one where it reaches into another. Milestones in different workstreams can run in parallel, except where §4 says they can't.

A workstream is not a requirement **capability** (`requirements-master.md`, "Capabilities"): a capability says what the app must do, a workstream says where the work happens, and one requirement can span workstreams. A requirement never records its workstream, because its ID is permanent while the code that builds it can be reorganized; follow its `Built by` milestone to the table below.

| Milestone | Formerly | Name | Workstream | Covers |
|---|---|---|---|---|
| Beta1 | Beta7 | Release and environment tooling | Operations | [DEF-8: Automating the promotion and its proofs], [DEF-1: Lifespan startup failure on a Railway deploy (unverified)] |
| Beta2 | Beta8 | Code quality and conventions | Quality | DEF-51 (the rest), [DEF-54: American spelling: labeled] |
| Beta3 | Beta9 | Usage analytics and Core Web Vitals | Operations | None from the deferred register: new features (Ari, December 8 and 11, 2026) |
| Beta4 | Beta6 | Run health and review queues | Admin | [DEF-20: The MCP admin server, and the purpose of apps/admin], [DEF-21: Production run-health monitoring in the admin app], [DEF-23: needs_review queue for reconcile's flagged decisions] |
| Beta5 | Beta4 | Hardening for anonymous users | Platform | [DEF-5: Rate limiting, and the unused dependencies], [DEF-52: PQR1-5's id-list length cap], [DEF-51: Review findings that belong before anonymous users] (part: [PQR1-20: List endpoints are unpaginated and sorted in Python], [PQR1-21: The fetch trusts venue.calendar_url completely], [PQR1-22: Prompt injection is accepted by design, with one edge remaining]) |
| Beta6 | Beta1 | Richer listings | Product, with Pipeline | [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing], [DEF-39: The detail-page fetch], [DEF-16: The display_artists field: artist text as written], [DEF-33: Per-act start times on the title-split route], [DEF-10: Showing cancelled and postponed shows with their status] |
| Beta7 | Beta2 | Venue coverage | Pipeline, with Operations | [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader], [DEF-31: Browser fetching, and a sanctioned route for Midway], [DEF-29: Image-based show listings, a third route], [DEF-71: A reader for DICE venue pages], [DEF-72: Calendar pages that overrun the model's output limit] |
| Beta8 | Beta3 | Extraction accuracy | Pipeline | [DEF-67: The accuracy standard is not met], [DEF-61: The labeled accuracy sample, and the snapshot sampler], [DEF-38: Revisiting confidence-based routing], [DEF-35: A2.1's remaining explorations] |
| Beta9 | Beta5 | Show corrections from visitors | Product, with Platform | [DEF-11: Visitor corrections to shows, with Turnstile], [DEF-48: Authenticating /docs: identity, sessions and CSRF], [DEF-22: Review flag and surface for uncertain act splits] |

**Numbering.** The milestones are numbered in build order (December 12, 2026). "Formerly" is the number each had from its first draft until then: `Beta6` was `Beta1` and so on. Any record or commit message dated before December 12, 2026 that names a Beta milestone, outside the files this renumber touched, uses the old number. The files it touched (this plan, the requirements, the deferred register and the other documents that cited a milestone) were rewritten to the new numbers, including their dated decisions, so a dated sentence there reads in the new numbers.

## 3. Milestones

Each item gives what it is, the detail copied from its source, and what reopens it. "Source" names where it was first written down, for provenance.

### Beta1 — Release and environment tooling (Operations)

The tools that make a production drop repeatable, built before the risky drop (§5). Ari went through the scope on December 14, 2026: it keeps [DEF-8: Automating the promotion and its proofs] (trimmed) and [DEF-1: Lifespan startup failure on a Railway deploy (unverified)], and two items left it ([DEF-7: Resetting staging's data from production] and [DEF-46: Running B6's end-to-end suite against a deployed staging]).

**Done means (December 14, 2026).** (1) The promotion command is tested against fakes for git, CI, the host and the run check: it refuses on each condition of [Req-OPS-2: promotion refuses an unsafe moment] (red CI, staging not serving the commit, a run in progress, a run about to start, **cannot tell whether a run is in progress**, an edited applied migration), prints the rehearsal command when a migration is new, and in its dry-run mode pushes nothing. (2) The environment proof ([Req-OPS-3: environment proof script]) passes against staging, prints no secret in any outcome (a test checks that), and includes a small post-deploy smoke check (the health page answers, the home page renders). (3) The CI job upgrades a database seeded at the previous revision, and fails on a migration built to break over a populated table ([Req-OPS-5: CI upgrades a populated database]). (4) The hotfix lane is written, and the `production` branch's rules were checked to allow it ([Req-OPS-4: hotfix lane to production]). (5) The Railway check of DEF-1 was run once and recorded in `docs/dev/environments.md`.

#### DEF-8 — Automating the promotion and its proofs (C11-DF3)

**Built first, and trimmed (December 12, 2026; confirmed December 14).** This milestone now precedes the risky drop. Build the items with proven value first: the CI job that upgrades a populated database (part 3, which protects the largest migration chain) and `make promote` (part 1), then the environment proof script (part 2). Part 4 is **replaced by Beta4's dashboard** (below) and part 5 stays out. The first promotion was done by hand on December 3, so the steps that cost time are known from the C11 log, which is the basis for the trim. The same milestone defines the **hotfix lane** (§5).

**Gloss:** Automating the promotion and its proofs
*Source: `c11-go-live.md` ("Deferred", [C11-DF3: automating promotion deferred]).*

- **The five parts, in order of value for effort:**
  1. `make promote SHA=…`: pin the SHA, check CI is green on it and that staging serves it, run the migration-diff check, refuse an unsafe moment ([Req-OPS-2: promotion refuses an unsafe moment]), print the rehearsal command when a migration is new, push `<sha>:production`. **In Beta1.**
  2. `make verify-env ENV=<staging or prod>`: Steps 4(d) and 9(e)'s proof lines as one script that reads the secret from the environment and never prints it, run on every staging deploy so it does not rot ([Req-OPS-3: environment proof script]). Beta1 builds it to read a list of the secrets a drop needs. **Beta4 adds the admin secret and the basic-auth credential to that list, and Beta9 adds Turnstile's keys**, each in its own plan, so a drop's "new secrets staged" checklist item is a command and not a memory. **In Beta1**, with a small post-deploy smoke check.
  3. A CI job that upgrades a Postgres seeded at **production's current revision** (read from `origin/production`) through every migration the branch adds, so a migration over a populated table (as `c4a1e5b7d903` is) is exercised without Neon credentials ([Req-OPS-5: CI upgrades a populated database]). **In Beta1.**
  4. A `make burnin-check` for Step 8's morning reads (needed a read-only database credential). **Replaced (December 14, 2026):** Beta4's dashboard and its stop checks ([Req-ADM-10: the admin app shows the drop stop checks]) read the same things through the admin endpoints, with no database credential.
  5. A `workflow_dispatch` promotion workflow behind a GitHub Environment that needs Ari's approval. **Out** ([Req-OPS-6: promotion workflow with approval], deferred).
- **Not automated:** secrets, dashboard settings (Railway has no config file), DNS, billing, and the rehearsal in CI (it would put a database role password into GitHub secrets).
- **Who runs `make promote` (December 14, 2026).** Ari, from his machine, never unattended. The command refuses unsafe moments and prints what it would push, but the push to `production` stays Ari's act (`AGENTS.md`, "Current phase"). A dry-run mode prints the push without making it, which is how the command is tested without touching production.
- **What "an unsafe moment" means (Ari asked whether it is only the time of day, December 14, 2026).** It is **not** only a time window. A time rule cannot see a run started by hand (`make worker-hosted`) at any hour, and the harm it guards against is that **a redeploy ends a run in progress** on Railway (`docs/dev/environments.md`, "The worker on Railway (C8)"). With about 31 venues and detail pages, a run is much longer than the alpha's few minutes. So the command asks the system whether a run is in progress, and keeps a time window as a backstop:
  - **The signal.** An `agent_run` row with no `finished_at` is a run in progress ([`data-model-initial.md`, `agent_run`]; the saved query `unfinished_runs` in `docs/dev/audit-queries.sql` lists them). A manual run writes the same rows, so it is seen too. **A crashed run also leaves an open row**, so a row open longer than a threshold (hours, set in the milestone's plan) is reported as stale and does not block, and the operator decides.
  - **How the command reads it.** Three ways, none verified yet: (a) the production database through a **read-only role**, with the connection given by a one-command environment override and never by editing `apps/api/.env` or pasting it anywhere (Ari's call whether to create the role); (b) Railway's own view of the scheduled run (`railway cron list -s worker-prod -e production` shows a run's status and duration, and whether it shows "running" is to be checked); (c) once Beta4 exists, `GET /admin/runs` with the admin secret, which needs no database credential, and the command moves to it. Ari decided on December 14, 2026 to check (b) first. It needs Ari's machine, since the cloud sandbox has no Railway CLI and no route to Railway; the check runs `railway cron list` while a daily run is in progress and notes whether a "running" state appears. The command ships with whichever of (a) or (b) works, and (a) is created only if (b) shows no running state.
  - **It fails closed.** If it cannot tell, it refuses unless the operator passes an explicit flag saying that they checked by hand.
  - **The time window stays** as a backstop, because a run that is about to start (10:00 UTC) leaves no row yet. Its size comes from the measured duration of a run at the new venue count, not an assumption.
  - **"Staging serves this commit"** needs a way to read the deployed commit. `/health` reports the environment and no commit (none found in `apps/api/app/main.py`), so the command either asks the hosts' deployment status or `/health` gains a commit field (additive). The milestone plan chooses.
- **Why it waited.** C11 was a runbook and the first run was done by hand (Ari's call, November 24, 2026); nothing was known about which steps repeat or cost time.
- **Reopens when:** after the first promotion, decide from the Implementation log's record of which steps were manual and slow, and open one `/resolve-issue` record per item chosen. (The first promotion has happened, December 3, 2026; the items chosen are above.)

#### The hotfix lane (Ari, December 12, 2026; [Req-OPS-4: hotfix lane to production])

A branch cut from `production`, fast-forwarded into `production`, then merged back into `main`, so a production bug or a security patch does not wait for the next drop. Dependabot still merges to `main` and reaches production at the next drop. Until this milestone builds the tooling it is done by hand. The first task is to confirm that the `production` branch's ruleset accepts the push (it accepted a fast-forward from `main` on December 3, [C11-U1: fast-forward push accepted by ruleset]); a branch whose commits are not on `main` is a different case, and not verified. `make promote` takes a hotfix mode that applies the same refusals and then asks for the merge back into `main`.

#### DEF-7 — Resetting staging's data from production (C11-DF2)

**Moved out of Beta (Ari, December 14, 2026), back to the untriaged list.** The rehearsal on a Neon copy of production's data (C11 Step 3, and every drop's checklist) already gives a production-like database for the one job a reset would do, so staging does not need production's data. It reopens when staging's data has drifted from production's enough to matter for a rehearsal.

**Gloss:** Resetting staging's data from production
*Source: `c11-go-live.md` ("Deferred", [C11-DF2: staging reset from production deferred]; [Dep-D16: One venue list for every environment, production's], [C3-D10: lower environments get data differently]).*

- **What.** "Reset from parent once production holds real data": staging holds the seed, and production's data has only just arrived.
- **The cost.** A reset drops the staging role and needs C3's whole "Neon roles" sequence after it.

#### DEF-46 — Run B6's end-to-end suite against a deployed staging

**Moved out of Beta (Ari, December 14, 2026), back to the untriaged list.** The suite relies on deterministic sample data, which a deployed staging does not hold, so running it there would need a seeded copy of its own. The environment proof's smoke check ([Req-OPS-3: environment proof script]) covers a broken deploy for a fraction of the cost. It reopens when a deployed-only fault gets past that check.

**Gloss:** Running B6's end-to-end suite against a deployed staging
*Source: `alpha-deployment-plan.md` §8; `b6-accessibility-and-e2e.md` ("Follow-ups").*

- **What.** The hosted phase "may want the same suite against a deployed preview". The harness takes `E2E_BASE_URL`-style configuration, but B6 built it for the local stack only: the real FastAPI app serving `sample_data.py`, started by Playwright's `webServer` on dedicated ports (API 8101, proxy 8102, Next 3100), with a pinned test clock.

#### DEF-1 — C10-U3: a lifespan startup failure on Railway

**Gloss:** Lifespan startup failure on a Railway deploy (unverified)
*Source: `c10-wiring-and-guard-rails.md` ([C10-U3: lifespan failure keeps old deployment]); `environments.md`.*

- **The check.** Delete `API_SHARED_SECRET` on staging and watch the redeploy fail while the old deploy keeps serving. Run once in this milestone (Ari, December 14, 2026) and recorded in `environments.md`: Drop A adds required secrets (the admin secret and the basic-auth credential), so what a failed deploy does is worth knowing before they exist.
- **State.** Not run. The lifespan refusal is covered locally by `test_api_guard.py` ([C10-T6: lifespan refuses hosted start without secret]); the Railway half stays unverified until Beta1 runs it. It is Ari's action on staging.

**Open points for the milestone plan.** The age after which an open run row counts as stale; the window's size around 10:00 UTC; whether Ari creates a read-only database role (a) or the Railway view (b) is used; how the command learns which commit staging serves; the hotfix mode's exact refusals; and which of the refusal rules, if any, are `TODO(Ari)` gaps (the candidates are the stale-versus-running rule and the fail-closed rule, where the design decision lives).

### Beta2 — Code quality and conventions (Quality)

#### DEF-51 (the rest) — Open Python review findings

**Gloss:** Review findings that belong before anonymous users
*Source: `review/2026-11-06-python-code-quality-review.md` §8 (the tracker). [PQR1-8: Declared but unused runtime dependencies] is with [DEF-5: Rate limiting, and the unused dependencies] (Beta5); [PQR1-20: List endpoints are unpaginated and sorted in Python], [PQR1-21: The fetch trusts venue.calendar_url completely] and [PQR1-22: Prompt injection is accepted by design, with one edge remaining] are in Beta5.*

| Finding | Gloss | Severity, size | What and where | Suggested fix |
| --- | --- | --- | --- | --- |
| PQR1-6 | Four modules break the every-module-has-a-docstring rule | Medium, S | Four modules break the repo's own "every module opens with a docstring" rule: `app/main.py`, `agent_worker/graph.py`, `agent_worker/state.py`, `agent_worker/constants.py`. `constants.py` also has oddly indented docstrings with trailing whitespace and "Same as above". | Add the docstrings; rewrite the `constants.py` docstrings in PEP 257 form. |
| PQR1-9 | Small duplications of one concept | Medium, S | Small duplications of one concept: `metro_today` exists twice with different signatures (`app/clock.py:19`, `agent_worker/nodes.py:75`); the local-host set `("localhost", "127.0.0.1", "::1")` appears five times; `state.fetched_on or metro_today(state.metro_timezone)` repeats in `nodes.py` (twice) and `trace.py`. | Have the worker call `app.clock.metro_today(datetime.now(UTC), tz)` or share one helper; one `LOCAL_HOSTS` constant with an `is_local_host()` helper; one `effective_fetch_date(state)`. |
| PQR1-10 | Comment density and internal plan IDs make the code hard to read | Medium, S | **Decided by Ari, December 14, 2026: existing comments are not touched.** Comment density and internal plan IDs make the code hard to read for someone outside the project, and `AGENTS.md` deliberately chose comment density for a learning project. Instead of a pass over about 1,260 plan references, the instructions for **future** comments change, so the problem stops growing (see "How Beta2 is built"). Older files keep what they have. | Edit the comment rules in `AGENTS.md` and the two style guides: keep every *why* sentence, cite one scoped ID at the decision it explains, and leave history narration ("this used to be…") and runs of IDs to the plan files. No code or comment in existing files changes. |
| PQR1-13 | No lifespan hook, and import-time side effects | Low, S | No lifespan hook and import-time side effects (`Settings()`, the engine, the OpenAI clients and the compiled graph are created at import). C10 added a lifespan holding only the start-up check and left engine disposal for its own change ([C10-PR1-11: engine disposal excluded from scope]), because disposing the process-wide engine on exit adds a database side effect to every test that enters the lifespan. | `FastAPI(lifespan=…)` that runs `await engine.dispose()` on shutdown. Keep the import-time settings (they fail fast, deliberately, [C3-D4: refuse versus warn on mismatch]). |
| PQR1-14 | Model-call timeout and retries are implicit | Medium, S | Model-call timeout and retries are implicit: the OpenAI client has no `timeout=` (SDK default 10 minutes) or `max_retries=` (SDK default 2), and instructor adds its own `max_retries=1` (`agent_worker/llm.py`). On a hosted per-token provider, a hung or retried call costs money and time unseen. | Pass `timeout=` and `max_retries=` from `Settings`, and document how the retry layers stack (tenacity for fetch, the SDK, instructor, `policy.py` attempts). **Decided December 14, 2026:** make both explicit settings with today's SDK values as the defaults (the review gives 10 minutes and 2 retries; check them against the installed SDK version), so behavior does not change, and write down how the retry layers stack. Tuning waits for Beta8's measurements. |
| PQR1-16 | The first migration's filename has no date prefix | Low, S | The first migration's filename has no date prefix (`migrations/versions/db2aedec0bb9_create_metro_and_venue_tables.py`). | Leave it alone (applied history) or rename the file only (Alembic keys on the revision id); mention it in `notes.md` if left. **Decided December 14, 2026:** leave the file alone and add a line to `notes.md`. |
| PQR1-18 | Single-letter l as a variable name | Low, S | Single-letter `l` as a variable name, 13 times, in `agent_worker/reconcile.py` (ruff E741). <!-- designation-ok --> | Rename to `listing`. |
| PQR1-19 | Graph nodes mutate the state in place and return the whole object | Low, M | Graph nodes mutate the state in place and return the whole object (`agent_worker/nodes.py`; `trace.py` runs them in a thread and rebinds `state`). LangGraph's idiom is a partial update dict. Safe today because runs are sequential. | Not urgent: if nodes are touched again, return `{"field": value}` updates or `state.model_copy(update=…)`. **Decided December 14, 2026:** not in Beta2. It stays deferred and reopens when Beta6 changes the nodes for detail pages. |

#### DEF-54 — American spelling `labeled`

**Gloss:** American spelling: labeled
*Source: `arch-initial.md` §11 (added November 5, 2026, Ari; deferred out of C5.1, which spells only the names it introduced `labeled`).*

- **Where it stands.** The rest of the repository still writes `labelled` (558 times in 57 files outside the frontend). The `AGENTS.md` rule is that new text uses "labeled".
- **Step B, prose and comments:** docstrings, comments, documents and test names, leaving every stored name alone. Low risk, no stored data touched, though the codebase would still mix both spellings in a few identifiers.
- **Step C, everything:** B plus `PageScore.labelled`, the key `"labelled"` in the four committed baselines (`docs/dev/eval-baselines/c5-*.json`, 165 occurrences) and in every raw results file on Ari's laptop, and `labels.py`.
- **The cost of C is a re-baseline.** `labels_sha` is the SHA-256 of the whole of `labels.py` and is recorded in those baselines, so any edit to that file, a comment included, makes the next run look incomparable with them (`notes.md`). If C is ever done, do it **together with a deliberate re-baseline** (new baselines on the same model, recorded as such), or make the readers accept both keys; do not do it quietly.
- **Done whole, early (Ari, December 12, 2026).** Steps B and C both run in this milestone, while the codebase is smaller (558 occurrences in 57 files today, and it grows with every milestone). No re-baseline run is made for it: the old baselines stop being comparable at Beta6's prompt change anyway (§4, dependency 3).
- **Baselines and their readers (Ari, December 14, 2026).** The code that reads a results file (`aggregate_scores.py`, `markdown_report.py`) accepts both the `labeled` key and the old `labelled` key. The committed baselines in `docs/dev/eval-baselines/` stay exactly as saved, as frozen history, and the raw results files on Ari's laptop need no migration. The old key is named in one documented place in the readers.
- **The rename check (Ari, December 14, 2026).** One local eval run before and after the rename, on the gated pages with the same model, is the proof that behavior did not change (a syntax-tree comparison cannot prove an identifier rename). Compare page scores, not `labels_sha`, which changes with the rename. It is the one local task in this milestone.
- **Not everything named `labelled` is a spelling.** `labelledby`, the HTML accessibility attribute, stays as it is. Frozen records keep their wording.
- **Reopens when** a re-baseline is happening anyway, or the remaining `labelled` bothers a reader more than the cost of B. Ari reopened it into Beta2 whole on December 12, 2026.

#### How Beta2 is built (decided by Ari, December 14, 2026)

**Marked [written].** No line in this milestone carries a design decision that reading finished code would not, so it has no `TODO(Ari)` gaps (`AGENTS.md`, "Picking the gaps").

**One branch, four commits in this order, each green on `make check`:**

| # | Commit | How it is proven |
|---|---|---|
| 1 | DEF-54 step B: `labelled` becomes `labeled` in prose, docstrings, comments and documents | A comment-only pass, so a syntax-tree comparison before and after shows no code changed, as `AGENTS.md` ("Conventions") requires. It goes first for that reason. |
| 2 | DEF-54 step C: the identifiers (`LabelledShow`, `PageScore.labelled`, the test names and the rest), with the readers accepting both keys | The test suite, then the local rename check. |
| 3 | The Python review findings: [PQR1-6: Four modules break the every-module-has-a-docstring rule], [PQR1-9: Small duplications of one concept], [PQR1-13: No lifespan hook, and import-time side effects], [PQR1-14: Model-call timeout and retries are implicit], [PQR1-18: Single-letter l as a variable name] | A failing test or check first where the finding is testable (for example a check that every module has a docstring), then the fix. |
| 4 | The comment instruction ([PQR1-10: Comment density and internal plan IDs make the code hard to read]): the rules for future comments in `AGENTS.md` and the style guides | Read by Ari. No code changes. |

**Left out on purpose:** the comment pass over existing files (PQR1-10, see its row above), [PQR1-16: The first migration's filename has no date prefix] (a line in `notes.md`) and [PQR1-19: Graph nodes mutate the state in place and return the whole object] (reopens in Beta6). Because there is no comment pass, `labels.py` changes only through the rename.

**Where it runs.** Everything except the rename check can run in a cloud session. The rename check calls the model, so it runs on Ari's laptop, before commit 2 (the "before" run) and after it. The PR says so.

**Prerequisites.** The documentation pull request (#156) is merged, and Ari's outstanding local work is pushed, before this branch starts (§4, dependency 11).

**Open for the plan:** how the lifespan test avoids the database side effect the review warns about ([C10-PR1-11: engine disposal excluded from scope]), and the exact wording of the comment rules.

**Done means:**

1. No `labelled` remains in code, tests or live documents, apart from `labelledby`, the frozen records and the one documented place where the readers accept the old key.
2. The syntax-tree comparison for commit 1 shows no code change, and the rename check shows the same page scores before and after.
3. [PQR1-6: Four modules break the every-module-has-a-docstring rule], 9, 13, 14 and 18 are closed in the review's tracker, with PQR1-14's defaults unchanged from today's.
4. `AGENTS.md` and both style guides state the comment rules, and no existing comment was edited for that.
5. `make check` and `make designation-check` pass.

### Beta3 — Usage analytics and Core Web Vitals (Operations)

A new feature, not from the deferred register (Ari, December 8, 2026, the first of the "new features the app does not have yet" in §1). **Moved early on December 12, 2026:** it is built before the risky milestones, so it measures the alpha app first and gives a baseline (posters, 31 venues and the edit mode can then be judged against it). The original reason for going last, to measure the finished Beta app, is superseded. The scope below was settled with Ari on December 14, 2026, in the read-through.

- **What Ari wants.** Standard analytics, picked as a service and implemented. It must track granularly: every clickable element on screen, and which venues and artists are getting hit.
- **Requirements.** [Req-ANL-1: visitor usage measured], [Req-ANL-2: every clickable element tracked], [Req-ANL-3: venue and artist attention counted], [Req-ANL-4: analytics privacy stance], whose wording is drafted and awaits Ari's confirmation, and [Req-ANL-5: Core Web Vitals measured].

#### Decided on December 14, 2026

| Question | Decision |
|---|---|
| **Privacy stance** ([Req-ANL-4: analytics privacy stance]) | **Counts only.** No cookies, no personal data about a visitor, no following of one visitor across visits or sites, and no consent banner. A service that cannot meet this is not used. The draft wording is in the requirement and is Ari's to confirm once the service is chosen. |
| **Which service** | **Decided during the milestone, not now.** Ari is not committed to Vercel long-term, so Vercel's own analytics is not the lean. **Front-runners: Umami** (self-hosted or its hosted plan) **and Cloudflare Web Analytics.** Also weighed: Plausible, PostHog and Google Analytics 4, the fallback, which uses cookies by default and so would need a privacy notice and goes against the stance above. |
| **Core Web Vitals** ([Req-ANL-5: Core Web Vitals measured]) | **Measured apart from the analytics service**, with Google's free tools: the Search Console report built from real Chrome visitors (field data) and PageSpeed Insights or Lighthouse (lab data). That is Ari's belief and the writer's recollection, **not checked in this session**: the first task confirms it, including that a wildcard-subdomain site can be verified and how much traffic the report needs before it shows anything. If it cannot deliver, the chosen analytics service's own report is the fallback (Cloudflare's docs say it measures the three Core Web Vitals). |
| **How every click is tracked** | **One function, `track()`, is the only code that knows which service is used**, so changing service later changes one file (this is what keeps Ari from being tied to a platform). Elements are marked with `data-track` attributes (for example `data-track="venue-link"` and the venue's id), and **one listener** at the top of the page catches every click (event delegation), so almost no page has to become a client component (today only `filter-header`, `scroll-row` and `error` are). |
| **Enforcement** | A rule in `apps/calendar/AGENTS.md` that every interactive element is tracked, **and a test that fails when a link, button or form has no `data-track`.** The rule alone cannot catch a forgotten element, and Beta6's and Beta9's new UI is covered by the same test. |
| **What an event carries** | The kind of element, the type of page, and a venue or artist id. **Nothing about the visitor.** |
| **What is counted** | Production only (the gated staging hosts and local runs are left out), and known crawlers are filtered out, so the numbers mean visitors. |
| **The baseline** | A **lab** reading of the Core Web Vitals on the home, day, venue, artist and show pages, taken on the alpha app at the end of this milestone and recorded in a document before Beta6 starts. **Field** data builds up behind it. Beta6's poster work is judged against it (a poster gets a fixed box, [Req-SHW-19: poster shown within a size limit], and `RemoteImage` reserves no space today, so layout shift is the measure to watch). |
| **Marking** | **[fill-in]**, with one candidate `TODO(Ari)` gap: the **event vocabulary** (the event names and the data each carries), because that is where the design weight sits. The rest is [written]. |

#### What the milestone has to check first

- **The service's own documentation**, for each front-runner and for the fallback: custom events with properties, plan limits and price, whether it sets cookies, where the data lives, and what self-hosting would add to run (a service and a database, so an operations decision of Ari's). The first search was a first pass over vendor and comparison sites, and none of its numbers are verified.
- **A test event** sent from the staging app and read back, before the service is chosen.
- **The Hobby plan and the host ([DEF-62: Moving the frontend off Vercel's Hobby plan]).** Analytics is not a commercial feature, so DEF-62 is unchanged, and a service that is not Vercel's leaves no data tied to the host.
- **The proxy and the headers.** The proxy that handles the metro subdomains and the gate must not block the analytics script or its requests, and Beta5's security headers (referrer policy and image-source rule) must allow them. Beta5 comes after this milestone, so its plan reads this one.

#### Done means

1. The chosen service counts page views, referrers and device types in production only, with bots filtered, and sets no cookie ([Req-ANL-1: visitor usage measured], [Req-ANL-4: analytics privacy stance]).
2. Every link, button and form in `apps/calendar` carries `data-track`, and a test fails if one does not ([Req-ANL-2: every clickable element tracked]).
3. Clicks and views can be read per venue and per artist ([Req-ANL-3: venue and artist attention counted]).
4. The Core Web Vitals lab baseline is recorded, and the field report is switched on ([Req-ANL-5: Core Web Vitals measured]).
5. `track()` is the only code that names the service, and the frontend guide carries the rule.
6. `make check` passes.

#### Notes kept from earlier

- **Tracking must cover UI that does not exist yet (December 12, 2026).** Beta6's and Beta9's new buttons and forms are covered without rework, by the same marking and test.
- **What tracking every clickable costs.** A `data-track` on each link and control in `apps/calendar/` (about 40 places today). The service and its setup are Operations, but most of the code lands in the public calendar's components, which the Product workstream owns.

### Beta4 — Run health and review queues (Admin)

Ari decided on December 4, 2026 that the admin surface starts with **a simple gate**, not real sessions. The scope below was settled with Ari on December 14, 2026, in the read-through.

**What gets built (Ari, December 14, 2026).** A **read-only dashboard** in `apps/admin` that shows how the daily runs are going and what they change. It does not edit anything: if something is wrong, the operator fixes it in the production database for now, and editing records from the admin app is deferred ([Req-ADM-12: admin can edit records], [DEF-77: Direct edits of venues and artists]). It is built in three steps, and only the first is certain:

| Step | What | Status |
|---|---|---|
| 1 | The admin app, built so that it can be deployed from its first day (password in the proxy file, `proxy.ts`, which is Next.js 16's name for middleware; data through read-only API endpoints that use their own secret). It runs on the operator's machine first. It needs only the API's address and the admin secret, not the local development stack. | Certain |
| 2 | Served at `admin.pebblebeats.com` ([Req-ADM-13: the admin app is served at its own address]). The permanent home, because the operator is not always at a development machine. A **feasibility check comes first** (see "Hosting the deployed app"), and the step is dropped from Beta if it is hard or changes the hosted architecture. Ari does not want the frontend moved off Vercel in Beta. | Conditional |
| 3 | A read-only MCP server so Claude can ask questions of the same data, with the tools listed below ([Req-ADM-14: an MCP server answers admin questions]). It runs where the person who uses it runs it, so on the operator's laptop, and needs no development stack either. A hosted, authenticated MCP server is a larger piece of work and is not planned. | Optional, last |

**The password ([Req-ADM-3: admin pages need a password]).** HTTP basic auth in the admin app's proxy file (`proxy.ts`, Next.js 16's name for middleware), with the credential in an environment variable (Ari, December 14, 2026). There are no accounts and no sessions, so it does not wait on Beta9's identity work ([DEF-48: Authenticating /docs: identity, sessions and CSRF]).

**The admin app fetches only from its server (CORS, Ari's question, December 14, 2026).** CORS is a rule browsers enforce when page JavaScript calls another address. The calendar already avoids it: `apps/calendar/lib/api.ts` is `server-only`, so the Next.js server calls the API and the browser never does, and the API has no CORS setup. The admin app follows the same rule, so running it on the operator's machine against the production API raises no CORS problem, and it needs only the API's address and the admin secret, not the local development stack. The rule also keeps the admin secret out of any browser bundle. A client component that called the API directly would be refused by the browser, correctly, and the frontend guide for `apps/admin` says not to write one.

**The data ([Req-ADM-4: admin data comes from read-only admin endpoints]).** New `GET` endpoints under `/admin/` return the dashboard's data. They need a secret of their own, separate from the one the public site sends, so a leak from the public site does not expose the audit trail. They are bounded from the first day ([Req-SEC-4: list endpoints are bounded]). Beta5 (the next milestone in the same drop) adds the rate limit, so staging has them without a limit for a short time, behind the secret.

**What the dashboard shows.**

| Piece | What the operator sees | Requirement |
|---|---|---|
| Daily run chart | One bar per day, stacked: shows found, added, updated, cancelled, postponed, removed | [Req-ADM-5: the admin app shows each day's run result] |
| Venue table | Per venue, its latest run, and a flag for a run that failed, never finished or found no shows | [Req-ADM-6: the admin app shows each venue's latest run] |
| **Change list** | Every change a run made to a show, newest first: addition, update, cancellation, postponement, removal. Each has a colour **and a word**, since a colour alone is not enough for a person who cannot tell the colours apart (the frontend has keyboard and accessibility tests, and the admin app follows the same bar). A show that was removed and came back appears as two entries, so the pair is easy to spot (Ari: "we saw one venue where one show was removed one day and came back the next day") | [Req-ADM-7: the admin app lists every change to a show] |
| Attention flags | Runs that did not finish, writes that failed, removals the guard held back, decisions marked for review | [Req-ADM-8: the admin app flags runs and venues that need attention] |
| **Run page and show page** | One run: each step it took (fetch, extract, validate, reconcile, commit) with its details. One show: every change ever made to it. They explain a flag without opening the database, which a stop check needs (below) | [Req-ADM-15: the admin app shows a run's and a show's history] |
| Review list | Items for a person to look at (below) | [Req-ADM-9: the admin app lists items that need review] |
| Drop stop checks | Pass or fail for each check (below) | [Req-ADM-10: the admin app shows the drop stop checks] |
| Visitor suggestions (Beta9 adds it) | Each suggestion with its show, venue and outcome, and the share confirmed per venue. It doubles as a label-free accuracy signal, with a limit: visitors only report what they notice | [Req-ADM-11: the admin app lists visitor suggestions] |

- **The data already exists, which was checked.** Every show write is an audit row that records the reconcile decision's action and its reason. Reconcile's reasons today are: `new show` (an addition), `details changed` (an update), `reappeared` (a removed show came back), `cancelled` and `postponed` (a listing the page marks cancelled or postponed; each becomes a removal, [A5-D6: cancelled or postponed shows stored as removed]), and a removal for a show the page no longer lists. So the change list's categories come from what is recorded today (`agent_worker/reconcile.py`, `plan_for_listing` and `removed_by_absence`), and nothing new has to be recorded. The milestone plan confirms how the removal-by-absence reason is worded.
- **Cancelled and postponed are removals until Beta6 is built.** Today a cancelled or postponed show is stored as `removed`, and the audit reason says which. Once [Req-SHW-1: cancelled shows displayed with status] is built in Beta6, such a show stays on the calendar with its status, and the change is an update of the status column. Beta6's plan must keep the change list's categories working (the extension rule below).
- **Not in this milestone:** a weekly digest, push alerts, and any edit from the dashboard.

**Drop stop checks ([Req-ADM-10: the admin app shows the drop stop checks]).** A **stop check** is a number agreed beforehand that, if crossed, tells the operator to pause and decide. Drop B is the first run of about 31 venues, so its checks are what the burn-in watches (§5 says what stopping means). Draft checks, with the numbers to be set in this milestone's plan and approved by Ari:

A stop check says that a drop **might** have gone wrong, not what went wrong. The operator's decision is a triage, written out in §5 ("What stopping a drop means"): re-run once for a transient failure, pause one venue, roll back the code, or restore the data. It is about the health of a run, not the accuracy of a single show: a wrong time or artist is found through the corrections list (Beta9), spot checks and Beta8.

1. A run did not finish.
2. A venue that had shows in its previous runs returned none.
3. A venue's show count fell to under half of its own recent median.
4. The removal guard held back removals for more than a few venues in one run.

**The MCP server's tools (a proposal for the milestone plan, December 14, 2026).** Eight read-only tools, one for each dashboard piece plus the two history pages. The server runs on the operator's machine and calls the same `/admin/` endpoints with the admin secret, so it is a thin layer.

| Tool | Returns |
|---|---|
| `get_daily_results` | Found, added, updated, cancelled, postponed and removed per day, for a date range |
| `get_venue_status` | Each venue's latest run and its flags |
| `list_show_changes` | Changes to shows, filterable by venue, kind and date |
| `list_attention_flags` | Unfinished runs, failed writes, withheld removals and `needs_review` decisions |
| `list_review_items` | The review list |
| `get_stop_checks` | Pass or fail for each stop check |
| `get_run_audit` | One run's steps with their details |
| `get_show_history` | Every change ever made to one show |

It cannot trigger a run (that stays a command, [Req-ADM-1: admin can trigger a full run]), write or edit anything ([Req-ADM-12: admin can edit records]), or read the public calendar. What it adds to the dashboard is **questions nobody drew a chart for** ("which venues lost shows after the prompt change?"), answered with reasoning over the same data. Everything else is a convenience, and a local Claude session can already read production through a one-command `DATABASE_URL=…` override. So **step 3 is decided after the dashboard exists**, by whether the operator misses it.

**The review list ([Req-ADM-9: the admin app lists items that need review]).** One table of "things a person should look at", each with a `kind` and a status (`open`, `seen`, `dismissed`). Beta4 fills it from only one source: the decisions reconcile marks `needs_review` ([DEF-23: needs_review queue for reconcile's flagged decisions]). Later milestones add kinds to the same table (§4, dependency 8): suggestions the validation agent cannot settle, hints waiting for approval, and uncertain act splits ([DEF-22: Review flag and surface for uncertain act splits]). The list displays and nothing more in Beta4: an item's status is changed in the database. It needs one new table, planned in `data-model-initial.md` ("Beta4 additions").

**Hosting the deployed app (step 2; open, to be checked first).** Ari's constraint: no moving the UI off Vercel in Beta, and no change to the hosted architecture. These are the options, with what is **not yet verified**:

| Option | What it is | What to verify |
|---|---|---|
| A. A second Vercel project | `apps/admin` as its own project, with the project's root directory set to it | Whether Hobby allows it (the plan's limits and its non-commercial terms, [DEF-62: Moving the frontend off Vercel's Hobby plan]). Whether `admin.pebblebeats.com` can go to this project while the calendar project holds the wildcard metro subdomains; the calendar's host routing must also treat `admin` as reserved and not as a metro. |
| B. Railway | The admin app runs as one more Railway service beside the API, with a custom domain | Cost and the extra service. It leaves the calendar on Vercel. |
| C. Not deployed | Step 1 only, on the operator's machine | Nothing. It is the fallback, and the dashboard is the same either way. |

Option A is the first to check. Whichever is chosen, a feasibility check comes before any work, and a "no" leaves the milestone complete without it.

**Extending run health (the rule for later milestones).** Each later milestone's plan says which signals it adds and the change list's categories it affects: Beta6 (the status column and the new fields, and how many detail pages were followed and how many model calls were skipped as unchanged), Beta7 (reader failures and time per reader), Beta8 (shows held back by the weekday check, [Req-VAL-9: a weekday that disagrees with its date holds the show back], and the stability measure) and Beta9 (suggestions and hints).

**Done means (December 14, 2026).** (1) Each dashboard piece above renders from the audit data of the sample world in an automated test, with the colour-and-word rule checked. (2) The admin endpoints refuse a request with no admin secret or the public site's secret, and cannot write. (3) The page refuses a request with no password. (4) The stop checks are computed from a run, and a run built to cross each one is caught. (5) The review list is filled from reconcile's `needs_review` decisions, **one item per show while it is open** (a show that already has an open item is not filed again the next night; `data-model-initial.md`, "Beta4 additions"). (6) The run page and the show page render a run's steps and a show's changes from the sample world. (7) Pointed at the production API from the operator's machine, the dashboard shows the last real daily runs, which Ari looks at before sign-off (a local session, since the hosted API is out of the cloud's reach).

**Tooling the admin app does not have yet (plan review, December 14, 2026).** The password check is written in `proxy.ts`. A frontend guide for `apps/admin` is written first (`apps/admin/AGENTS.md` does not exist, and the guide the plan cites is the calendar's). `make types` writes only the calendar's generated types, so the admin app either gets its own generated types or reads the same file. `apps/admin` has no test setup, and done-means (1) and (6) need one. The milestone plan counts this cost.

**Open points for the milestone plan.** The admin secret's name and where it is set; whether a storage line (bytes of snapshots stored this month against the free 10 GB) is an attention flag, since [DEF-63: Automated purge of old page snapshots] and [DEF-2: Circuit breaker for R2 failures] have triggers the venue rollout meets and are in no milestone; how the review list avoids filing the same show again every night; the stop checks' numbers; whether the host can notify on a failed cron run, which decides how a run-finished notice works (the channel is not decided; email is not planned in Beta); the hosting check above; and whether step 3 is built at all.

#### DEF-20 — The MCP admin server, and the purpose of apps/admin

**Gloss:** The MCP admin server, and the purpose of apps/admin
*Source: `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8 ("Not doing"); `arch-initial.md` §7 ("Manual triggering").*

- **Today.** `apps/admin` is an untouched template with no v1 role (`arch-initial.md` §7), and the MCP admin server is not built. `arch-initial.md` §7 describes the server as a thin layer over the existing API that triggers runs, lists runs and retrieves an audit trail, over the same service-to-service auth, so that no admin frontend is needed first. The alpha left both out because they are interfaces onto a pipeline that should be finished first (`v0.1-G22` in `alpha-build-plan.md` §8).
- **Decided December 14, 2026 (Ari).** The purpose of `apps/admin` is the read-only run-health dashboard above. The MCP server is an optional last step, and a read-only one: triggering runs stays the command it is today ([Req-ADM-1: admin can trigger a full run]). Serving the app at its own address is conditional on the hosting check.
- **Reopens when** the pipeline is finished and an operational interface is wanted. It is wanted, so it is in Beta4. The deployed address and the MCP server go back to the register as untriaged if they do not fit.

#### DEF-21 — Production run-health monitoring in the admin app

**Gloss:** Production run-health monitoring in the admin app
*Source: `arch-initial.md` §11 (added November 5, 2026, Ari; deferred out of C5, the on-demand evaluation harness, which does not watch production).*

- **Today.** A scheduled run leaves evidence and flags nothing: the audit trail (`agent_run`, `audit_log`, the MongoDB staging documents) and six saved queries in `docs/dev/audit-queries.sql` (run history, escalated runs, unfinished runs, failed commits, artist-match decisions, show history), plus a log line per venue run. Nothing is pushed and there is no dashboard.
- **Signals with no query at all:** the removal guard holding back a mass removal (`withheld`), reconcile's `needs_review` flags, and **run-to-run instability of the model**, which should appear as churn (shows removed and re-inserted, reason `reappeared`, high update counts on an unchanged page) but is read by no query. ([DEF-67: The accuracy standard is not met]'s lineup flips are exactly this.)
- **The intended surface** is `apps/admin`, which had no v1 role (`arch-initial.md` §7): a dashboard of possible issues per venue and per run. Its role is settled above (December 14, 2026).
- **Candidate signals, all computable without labels:** escalations and their reasons, retry rate, confidence trend per venue, churn per venue, withheld removals, `needs_review` counts, runs that never finished, `all_failed` commits.
- **The smallest first step** was a few more saved queries over the audit data; a weekly digest and push alerts come after. Ari chose a dashboard (December 14, 2026), and the saved queries stay as the way to check one by hand. The digest and the alerts are not in Beta4.
- **Built before the risky milestones (December 12, 2026).** It watches today's four venues first, then the rollout to about 31. Each later milestone adds its own signals and its plan says which: reader failures and time per reader (Beta7), shows held back by the weekday check ([Req-VAL-9: a weekday that disagrees with its date holds the show back]) and the stability measure (Beta8), and unsettled suggestions and proposed hints (Beta9).
- **What C5 contributes:** the aggregate's definitions of retry rate and escalation (`model_eval/saved_run_reports/aggregate_scores.py`) can be reused, but its accuracy numbers need hand-written labels and cannot run in production, so production monitoring relies on label-free signals.
- **Reopens when** the hosted alpha has run on a schedule for about a week of real runs. It has.

#### DEF-23 — A `needs_review` queue for reconcile's flagged decisions

**Gloss:** needs_review queue for reconcile's flagged decisions
*Source: `a5-reconcile.md` and `a6-commit.md` ("Not doing"; "Settled details").*

- **Today.** `needs_review` is set only where a guess was involved (for example, null times in the unmatched leftovers on a date, or a tie settled by tie-break), and it lives in the audit row only. A6 writes it to the audit row; no review queue exists.
- **What it needs.** A review UI or queue, "a later feature". Beta4 builds a display-only list (December 14, 2026), and a reviewer's actions are not part of it. It shares a surface with [DEF-21: Production run-health monitoring in the admin app] (the counts) and [DEF-22: Review flag and surface for uncertain act splits] (uncertain splits); Beta9's suggestions that cannot be settled, and its hints waiting for approval, may feed the same queue (§4).

### Beta5 — Hardening for anonymous users (Platform)

What the API and the app need before the first anonymous write exists. It is a prerequisite for Beta9, **and since December 12, 2026 it is built before Beta6 to Beta8**, because what it adds (the shared fetch gate, the http or https check on extracted URLs, the referrer policy for hotlinked posters, the rate limit) is what the new readers and fields need in place first.

**Nothing in Beta5 has a user interface (Ari, December 12, 2026).** So what needs a form or a table waits for Beta9 and is built with them: Cloudflare Turnstile ([Req-SEC-7: anonymous writes need a human check]), anonymous identity, sessions and CSRF ([Req-SEC-8: anonymous identity without an account]; DEF-48 moved to Beta9), and the limit on validation runs, which needs suggestions to validate ([Req-SEC-6: validation runs are limited per show]). Beta5 is the part that can be built and tested through the API alone: [Req-SEC-1: the API limits requests per client], [Req-SEC-2: fetches go only to public web addresses], [Req-SEC-3: every extracted URL is checked as http or https], [Req-SEC-4: list endpoints are bounded] and [Req-SEC-5: the site discloses little to the third-party hosts it links to].

**Done means** (Ari, December 12, 2026): one automated test per abuse case. A request over the limit gets "too many requests"; a private address or a file path is refused by every reader; a `javascript:` URL in any extracted field is rejected; an oversized list parameter is rejected.

**What Beta5 first means for Beta6 and Beta7 (December 12, 2026).** Beta6's new URL fields and Beta7's new readers are built through the gate and the URL check, so neither needs a stopgap. Beta6's detail-page fetch still follows only same-host links ([Req-EXT-21: a listing's detail page followed for richer fields], [Req-LOG-7: the detail-page fetch follows only same-host links]), a cheap rule that does not depend on the gate. A reader that names an outside host on purpose, such as the DICE reader for Cloudland, Zhora Darling and Underground, is the exception, and its plan says so.

**One shared fetch gate.** [PQR1-21: The fetch trusts venue.calendar_url completely]'s fix is one gate that every reader passes through, including Beta7's iCal, DICE and browser readers, not a copy in each. It is also needed for the scan of a suggested venue ([Req-VEN-6: suggestion fetched and checked for the operator]), which fetches an address a stranger typed, before any venue edit endpoint exists. The browser reader runs a venue's own JavaScript, so the milestone plan has to say how that browser is contained. The reasons are in Beta7's DEF-31 section.

**Security headers (new, Ari, December 12, 2026).** Posters are hotlinked, so a visitor's browser asks the venue's host for each image and sends its address and, by default, a referrer. A referrer policy and an image-source rule in a Content-Security-Policy limit that ([Req-SEC-5: the site discloses little to the third-party hosts it links to]). It also bears on [Req-ANL-4: analytics privacy stance], whose wording is open.

#### DEF-5 — Rate limiting, and the unused dependencies

**Gloss:** Rate limiting, and the unused dependencies
*Source: `c10-wiring-and-guard-rails.md` ("Deferred", [C10-DF2: rate limiting deferred]); the [PQR1-8: Declared but unused runtime dependencies] row in the Python code review's tracker.*

- **Rate limiting** with `slowapi` (`arch-initial.md` §5). Reopened by the first anonymous endpoint: the show-correction route. Beta5 builds the general limit on the API ([Req-SEC-1: the API limits requests per client]); the limit on validation runs per show needs suggestions to validate, so it is Beta9's ([Req-SEC-6: validation runs are limited per show]).
- **The PQR1-8 decision.** (Beta7's browser reader may use Python `playwright`, so that one cannot be settled as "remove" until Beta7's design is known.) `resend`, `slowapi` and `playwright` (Python) are in `[project.dependencies]` but imported nowhere (a grep across `app`, `agent_worker`, `scripts` and `migrations`). `boto3` is **not** unused: `agent_worker/snapshots.py` imports it for the Cloudflare R2 snapshots, so it stays (corrected December 14, 2026, from the plan review). C10 left it open: the `slowapi` and `resend` decision waits for the first anonymous endpoint.
- **How rate limiting is meant to work for runs a visitor can cause** (`arch-initial.md` §7): a run is a different risk tier (real inference cost, a real request to the venue's own site), so it is rate-limited **per record**, not per user, since per-user limits don't stop distributed anonymous abuse, with a global daily cap on total runs underneath. In Beta9 the run is a suggestion's validation, limited per show ([Req-SEC-6: validation runs are limited per show]). The Resend send action's limit goes with the deferred email identity ([DEF-76: Email identity, verification and contribution history]).

#### DEF-52 — PQR1-5's id-list length cap

**Gloss:** PQR1-5's id-list length cap
*Source: `issues/pqr1-5-id-bounds-and-error-shape.md` (PQR1-5-D2); the review tracker.*

- **What was fixed.** The out-of-range id bug: a value above 2,147,483,647 passed validation and came back as a 500 from asyncpg. The fix keeps ids inside int32 range and answers a 4xx.
- **What was deliberately not done.** The `/shows` list parameters (`venue_id`, `artist_id` as `list[int]`) have **no length cap**. The review says "a list of 5,000 `venue_id` values was accepted" (taken from the review, not reproduced in the issue). Ari decided not to cap it (PQR1-5-D2).
- **Why it joins hardening.** A cap is cheap abuse protection once anonymous users arrive.

#### DEF-51 (part) — Review findings that belong before anonymous users

**Gloss:** Review findings that belong before anonymous users
*Source: `review/2026-11-06-python-code-quality-review.md` §8.*

- **[PQR1-21: The fetch trusts venue.calendar_url completely], the fetch trusts `venue.calendar_url` completely** (rated Medium; **High before community edits**; size M). A value that doesn't start with `http` is read as a **local file path** (`Path(state.calendar_url).read_text()`), and an `http` URL can point anywhere, including private addresses and cloud metadata endpoints (`agent_worker/nodes.py`, the file read in `fetch_calendar`). Today only the seed writes venues. Once a public user can edit a venue, this becomes arbitrary file read plus SSRF (OWASP API7:2023). **A second trigger (December 12, 2026):** the scan of a suggested venue ([Req-VEN-6: suggestion fetched and checked for the operator]) fetches an address a stranger typed, so it needs the fix too. **The fix, before any venue edit endpoint or venue suggestion ships:** production fetch accepts only `https?` URLs; refuse private, loopback and link-local addresses after DNS resolution; cap the response size; move the local-file mode behind an explicit test or local flag (for example `fetch_strategy == FILE`, refused when `app_env != "local"`).
- **[PQR1-22: Prompt injection is accepted by design, with one edge remaining], prompt injection is accepted by design, and mitigated well; one edge remains** (Low; size M). The venue's HTML goes to the model (OWASP LLM01); the model has no tools and its output is schema-validated, which limits the damage to "wrong listings". `image_url` must appear verbatim on the page, but its *scheme* isn't checked in Python (`agent_worker/validation.py:316-347`; `agent_worker/schemas.py:176`, `image_url: str`; the frontend guards `original_url` with `httpUrlOrNull`). **Widened (December 12, 2026):** the check covers every URL extracted from a venue page, by any reader, including the ticket and poster links Beta6 adds and the addresses the iCal and DICE readers take from structured data ([Req-SEC-3: every extracted URL is checked as http or https]). Whether the rule that a URL must appear verbatim on the page also covers the new links is a check for the milestone plan. **The fix:** validate extracted URLs as `http`/`https` in the extraction schema (Pydantic `HttpUrl`, or a validator), so the guarantee doesn't depend on the frontend. Ari added it to Beta5 on December 4, 2026, because venue HTML becomes less trusted once venues are community-submitted.
- **[PQR1-20: List endpoints are unpaginated and sorted in Python], list endpoints are unpaginated and sorted in Python** (Low; size L). `queries.list_artists` loads every artist row; ordering in Python is deliberate (collation, documented in the module docstring). Fine at tens or hundreds of rows, already acknowledged in the route docstring. **The fix, when artists reach the thousands:** keyset pagination in the existing envelope, plus an explicit `COLLATE "C"` or ICU collation if sorting moves to SQL. Ari added it to Beta5 on December 4, 2026. (`api-contract.md` §2 currently says no pagination; the contract changes with it.)

### Beta6 — Richer listings (Product, with Pipeline)

Several things Ari wants shown to visitors (a ticket link, door time, a description, the room, the full pricing) are mostly **not on the calendar page**: they are on each show's detail page. Hook & Ladder is the second venue where that is so, after First Avenue's 7th St Entry ([A2.1-E9: First Avenue detail pages for times]), and both are platform sites, so one reader may serve several venues. The Beta7 venue survey (December 8, 2026) found it is not two venues: the First Avenue family (four venues counting 7th St Entry) has no times without detail pages, Cedar's door time and seating and Dakota's and Ginkgo's prices are there too, and Amsterdam, Icehouse and Berlin carry JSON-LD on their detail pages. **Plan it as one milestone, not field by field**, because the fields and the fetch are one design. Added November 4, 2026 (Ari), extended after Hook & Ladder; Ari chose not to split it (December 4, 2026).

**Requirements (Ari, December 7, 2026).** Beta6 changes or adds these rows in `requirements-master.md`; the design detail below stays here, and each row names the item that carries it.

- **Cancelled and postponed shows**
  - [Req-SHW-1: cancelled shows displayed with status] (reworded)
  - [Req-REC-1: cancelled listings extracted, not displayed] is superseded once SHW-1 is built
  - [Req-SHW-17: postponed show links to its new date] is deferred
- **Visitor-facing fields**
  - [Req-SHW-10: ticket link shown]
  - [Req-SHW-11: door time shown]
  - [Req-SHW-12: listing description shown]
  - [Req-SHW-13: room shown inside the venue's column]
  - [Req-SHW-15: pricing shown as the venue wrote it]
  - [Req-SHW-18: show name shown], a name kept apart from the artists and from the description
  - [Req-SHW-19: poster shown within a size limit]
  - [Req-SHW-16: pricing shown as tiers]
- **Rooms**
  - [Req-VEN-7: venue lists its rooms]
  - [Req-SHW-14: show details inherited from room, then venue] replaces [Req-SHW-4: show details inherited from the venue]
- **Extraction**
  - [Req-EXT-15: ticket link extracted]
  - [Req-EXT-16: door time only from an explicit field]
  - [Req-EXT-17: description copied, not summarized]
  - [Req-EXT-18: room chosen from the venue's own list]
  - [Req-EXT-19: pricing words copied as written]
  - [Req-EXT-20: pricing tiers only where the text states them]
  - [Req-EXT-21: a listing's detail page followed for richer fields]
  - [Req-EXT-22: per-act start times on every route]
  - [Req-EXT-23: artist text captured as the venue wrote it]
  - [Req-EXT-24: show name copied as the venue wrote it]
  - [Req-EXT-25: poster link extracted from every source that has one]
- **`display_artists`**
  - [Req-SHW-9: artist text shown as the venue wrote it] moves from `Deferred` to `Planned`

#### DEF-9 — The richer fields

**Gloss:** Richer listing fields: ticket link, doors time, description, room, pricing
*Source: `arch-initial.md` §11 (the owner); `data-model-initial.md` §5 repeats it.*

- **Why it waited.** Adding any of these changes the extraction schema and prompt. A2.1's 56 of 60 and C5's baseline were measured on the current ones, so C6's accuracy gate would no longer compare like with like, and C6's gate had to settle first. It has (Ari accepted the miss under [Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60], November 6, 2026). **The consequence for Beta:** once the fields exist, the baselines are no longer comparable, so Beta8 takes new ones (see §4).
- **What a field costs.** A migration and the `show` model; the extraction schema (`agent_worker/schemas.py`) and its prompt; the API contract and regenerated frontend types; reconcile (is a changed ticket link an update?); new labeled values in `model_eval/labels.py` and a new entry in the scorer's field list (`model_eval/scoring.py`), since **a field the scorer does not count is not measured**; and the UI.
- **Order, cheapest first:** the ticket link, then door time, the room (needs a per-venue list of spaces), then pricing detail (verbatim text before structure), then description (free text, the hardest to keep to "wrong never").
- **Decided December 7, 2026 (Ari).** Both pricing parts, `admission_text` and `admission_options`, are in Beta6. A room does not get its own calendar column, so every venue lays out the same way: the room is part of the show's own display. This settles where a room is shown.
- **Decided December 11, 2026 (Ari).**
  - **Description is kept whole.** The show's own page shows the venue's full text. Only a calendar view may cut an extremely long one short ([Req-SHW-12: listing description shown]).
  - **A show name is its own field,** apart from the artists and from the description ([Req-SHW-18: show name shown], [Req-EXT-24: show name copied as the venue wrote it]). A venue often names a night or a tour, and the labeling conventions for acts keep such a name out of the artists ([A2.1-D5: labelling conventions for acts]), so today it is dropped.
  - **Check the calendar at the new scale (plan review, December 14, 2026).** A row lists only the venues that have a show that date, so a busy Friday at 31 venues may hold about 20 columns on a phone, and the artist filter grows with every venue. Beta6's design proposal checks a phone-width Friday at 31 venues.
  - **The poster is a Beta6 field.** The link is already stored and extracted where the page text carries it, and the show page displays it, but the calendar views do not, and cleaning drops image links in practice. Beta6 extracts it from every source and displays it within a size limit ([Req-EXT-25: poster link extracted from every source that has one], [Req-SHW-19: poster shown within a size limit]). It changes the UX design, so where it appears is for the milestone's plan to propose. Ari's leaning (December 11, 2026) is a small version on the calendar page, with the performance cost in mind: the images are not stored, so 25 posters on the calendar page are 25 requests to other hosts, and the plan has to weigh that (lazy loading, a fixed box, or thumbnails only where it is cheap).
  - **Posters stay links to the venue's image** (hotlinked, not copied to our storage), so the venue's host serves them.
  - **Beta6's size is revisited when it is planned,** not before; it was not split on December 4 and now also holds the poster and the show name.
  - **Room lists go in through the seed file for now.** Working out a new venue's rooms during onboarding waits for that process ([DEF-74: Telling whether a venue has several rooms, during venue onboarding]).
  - **The First Avenue venues are four venues, not rooms** of one: 7th St Entry, Fine Line, Turf Club and First Avenue each have their own row. DEF-30 also names the Palace, which is not on Ari's list.
  - **Not in Beta6:** an artist's image ([DEF-73: Where an artist's image comes from]) and a toggle for past shows ([DEF-18: Past-dates toggle, genre filter and text search on the calendar], perhaps v1).
- **Until the fields exist,** labels describe what the captured calendar page states, which is also what the pipeline reads.
- **The six candidates** (the show name was added on December 11, 2026, and its row below was missing until December 14, 2026):

| Field | What it is | Notes |
|---|---|---|
| `show.ticket_url` (Text, nullable) | The page where a ticket can be bought, distinct from `original_url`, which is the calendar page the show was found on. | Likely the cheapest, because calendar plugins publish it as structured data (schema.org `offers.url`), which the JSON-LD route can read in code with no model ([A2.1-D4: structured data first, model as fallback]). It also bears on show identity: `requirements-initial.md` says listings under one time or ticket link are a single multi-artist show, a rule the extraction can't apply by link today. |
| `show.doors_time` (Time, nullable) | When doors open, as opposed to `start_time`, when the music starts. | The extraction schema deliberately tells the model that `time` is "not when doors open" (a listing like "Doors 7 / Show 8" is common), so doors are ignored today rather than missing. A new field needs the model to tell the two apart reliably. See "Door time" below. |
| `show.name` (Text, nullable) | The name the venue gives the show itself, such as a themed night or a tour. It is not an artist and not the description, and it is not an `event` (a parent of several shows, such as a festival, which has its own name). | Copied as the venue wrote it, empty when the listing gives none, and never made up from the artists ([Req-EXT-24: show name copied as the venue wrote it]). A wrong value is never tolerated ([Req-EXT-12: extraction accuracy standard]). |
| `show.description` (Text, nullable) | The listing's own text about the show. | The riskiest under the accuracy standard (wrong never). If built, it should copy the page's words and not summarise them. Today descriptions are read for judgements such as cancelled status and then dropped. |
| Rooms: a `venue_space` table and `show.space_id` | A venue lists its spaces (name, optional capacity, seating, setting, age restriction) and a show points at one. `NULL` means the whole venue or none stated. | Hook & Ladder has a Theater, a Zen Arcade and Under The Canopy; Underground Music Cafe has several spaces. Hook & Ladder lists its "Sleepy Weekend" in "The Hook and Ladder Event Center", the whole building. The existing inherit-from-venue rule gains a level: a show takes seating, setting and age from its space, then from its venue. A known list per venue lets validation reject an invented room, which a free-text `show.room` could not, and the rooms differ in seating, so the defaults matter. **Not chosen:** free-text `show.room` (display only, no defaults, nothing to validate against). Simultaneous shows in two rooms already reconcile, because pairing is by shared acts and not by `(date, time)` alone (`reconcile.match_shows`, [A5-K1: composite-key match of listings to stored shows]). **Open question for the UI:** a separate calendar column per room, or a label inside the venue's column (`requirements-initial.md`, the calendar layout). |
| Pricing: keep `admission_advance`, `admission_day` and `free_admission`; add `show.admission_text` first and `show.admission_options` after it, both in Beta6 | `admission_text` (Text) copies the page's words and is displayed as written, with no parsing risk. `admission_options` (JSONB, versioned, validated by a Pydantic model because Postgres will not check it) would hold tiers, each with prices by channel (box office, online, door), timing (advance or day) and an optional seat limit. | The scalars power filters and sorting and the free-versus-price CHECK, and the October 10 rule in `requirements-initial.md` maps onto them. Hook & Ladder prices by ticket type and by where you buy, with a seat limit ("RESERVED SEAT: $32 ADV (Box Office) / $36 ADV (Online) / $39 DOOR (limited to 48 seats); GA: $22 / $25 / $29"), which two numbers cannot hold. JSONB follows `data-model-initial.md` §1's rule that speculative fields land in JSONB before they graduate; `show` has no `extra_metadata` column yet. Needs a headline rule when built (recommended: the cheapest tier's online advance price and its door price fill the scalars). A structured parse of messy pricing text risks a wrong value under the accuracy standard, which is why the verbatim text goes first. |

- **Door time, found on Hook & Ladder (November 5, 2026; Ari).** The page prints the *doors* time (6:30 pm), and its embedded events carry both an explicit `doorTime` (equal to the printed `date` on all 41 events) and a `startTime` (30 or 60 minutes later on most shows). C6.1 stores the `startTime` as the show's time ([C6.1-D3: which time is the start time]), and the 27 Hook & Ladder labels were relabeled to match, so door time is currently dropped. When this milestone adds `show.doors_time`, **read it only from an explicit field such as `doorTime`; do not infer doors from a `date` that is earlier than `startTime`**, since on another feed that value may be a publish or on-sale time (Ari agreed, November 5). The reader (`sources/embedded_events.py`) then needs the field carried through, the labels need a door-time column and the scorer a field entry.

#### DEF-39 — The detail-page fetch

**Gloss:** The detail-page fetch
*Source: `arch-initial.md` §11 (this is the fetch half of [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing]).*

- **A second level of fetch that follows each upcoming listing's link, on every fetch (Ari, December 14, 2026, changing the lazy design).** The first design followed only the shows reconcile found new or changed. That misses a change visible only on a detail page (a price, a ticket link, a description): the calendar entry is unchanged, so its page is never read ([Req-EXT-21: a listing's detail page followed for richer fields], [Req-LOG-13: detail pages followed on every fetch]).
- **The cost stays tied to change, not to the number of shows.** Every detail page is fetched, but the model reads one **only when its text has changed** since the last fetch. A page's main text, or its structured data, is normalised and hashed, and an equal hash skips the model. Illustrative scale, not measured: about 30 upcoming shows at each of 31 venues is roughly 900 fetches a night, and a handful of model calls on a quiet night.
  - **Pacing.** Fetches are paced per host (a small delay, one or two at a time), so no venue site sees a burst. Beta5's shared fetch gate covers every follow ([PQR1-21: The fetch trusts venue.calendar_url completely]).
  - **Which shows.** All upcoming shows at first. A horizon (for example the next 60 days) is a lever to pull if cost or run time bites, at the price of a far-off show's change waiting until it enters the window.
  - **The hash can be noisy.** A page that changes every night for reasons that are not the show (ads, a "tickets left" counter, a token) would defeat the skip. The hash covers the main content or the structured data only, and a venue that stays noisy falls back to a model call each night. Which venues are noisy is found in the milestone, not assumed.
  - **Where the last hash lives** is for the milestone plan: the audit rows already store a fetched page's SHA-256, so a lookup there needs no schema change, but a small column is simpler to query.
  - **Likeliest mistake, and a test for it:** when the model is skipped, the listing arrives with no detail fields, and **absent is not the same as empty**. Reconcile must keep the stored values for a skipped page, not blank them. A test pins this: a show with a stored ticket link, an unchanged detail page and a skipped model keeps its link.
- **Existing shows need no special pass.** Every upcoming detail page is read on the first run after the drop, so a field found only on a detail page fills in on that run, with a burst of `update` rows from the new prompt. The forced pass planned on December 12 is no longer needed. That first run is also the heaviest, which is the steady state, so drop B's burn-in reads its duration against the stop check "a run did not finish" ([Req-ADM-10: the admin app shows the drop stop checks]).
- **Snapshots only on change.** A page keeps its own snapshot in Cloudflare R2 when its hash differs from the last one, so nightly copies of an unchanged page do not pile up.
- **Structured data first.** Hook & Ladder's detail pages carry JSON-LD (Ari, November 4), so price, ticket link and description may be readable in code with no model, as the calendar JSON-LD route is ([A2.1-D4: structured data first, model as fallback]).
- **Shared with [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader].** First Avenue's detail pages ([A2.1-E9: First Avenue detail pages for times]) are the other case; see Beta7.

#### DEF-16 — `show.display_artists`

**Gloss:** The display_artists field: artist text as written
*Source: `requirements-initial.md` ("Possible enhancement: artists, display text and associations", Ari, October 10, 2026); `a2.1-extraction-reliability.md` ([A2.1-D5: labelling conventions for acts] and [A2.1-E14: artist display text vs associations]).*

- **The problem.** A listing such as "ABC ft. DEF" names two artists. The show should be associated with both as Artist records, and "ABC ft. DEF" must not become a third artist of its own. But the show should still be *displayed* the way the venue wrote it, not as two names on separate lines.
- **The proposal.** A `display_artists` field on the show holding the listing's artist text verbatim (newlines included), alongside the show's artist associations. The UI renders `display_artists` and turns each artist name it finds inside that text into a link to the artist's page.
- **What it touches.** A schema and display change, and the agent must also capture the verbatim artist text when it extracts a show: a field on the model route (the JSON-LD `name` already is it). The title-split route already returns each listing's verbatim title (`notes["titles"]`).
- **Status.** Ari chose not to make the change in A2.1 (A2.1-D5's conventions stand for *which artists a show is associated with*). On October 11, 2026 Ari said those conventions were good enough to move forward with and would keep being refined as variations turn up. No trigger was recorded; Beta is the trigger.

#### DEF-33 — Per-act start times on the title-split route

**Gloss:** Per-act start times on the title-split route
*Source: `alpha-deployment-plan.md` C6 (the one unchecked box); `c6-hosted-inference.md` ([C6-D7: per-act start times accepted as lost]).*

- **The loss.** The title-split route returns each listing's verbatim title and no act objects, so per-act start times are lost. Ari accepted this for the alpha on October 12, 2026 ([A2.1-CR2-9: title-split model text problems]); it departs from [A2-D8: per-act start time kept in schema].
- **Two ways back.** (1) A larger page model returns acts directly again, dropping title split. (2) Add an optional verbatim `set_times` text to `ListingExtraction`. C6-D7 prefers (2): it is smaller and does not reopen the measured splitter result.
- **The rule C6 set:** defer again unless a page states per-act times. C6's Step 8 was to check the new pages while labeling; it was not re-checked against the Icehouse and Dakota pages, so "still no page needs it" is unproven.
- **Reopens when** a page states per-act times.

#### DEF-10 — Cancelled and postponed shows, with their status

**Gloss:** Showing cancelled and postponed shows with their status
*Source: `arch-initial.md` §11 (Ari, October 27, 2026; [C2-D11: cancelled shows display deferred]); `api-contract.md`; `c2-api-reads-database.md`.*

- **Today.** A listing the page marks cancelled or postponed is stored as `removed` and the read API hides it, with the reason only in the audit trail ([A5-D6: cancelled or postponed shows stored as removed]).
- **Showing it needs:** a stored reason (`removed` also covers a show that simply vanished from the page), an API field, a badge, a reconcile change, and labels for the accuracy gate.
- **Decided December 7, 2026 (Ari).** A cancelled or postponed show appears everywhere a regular show does, with a label saying cancelled or postponed. Linking a postponed show to its rescheduled show is not in Beta6 ([DEF-70: Linking a postponed show to its rescheduled show]). The requirement is [Req-SHW-1: cancelled shows displayed with status]; [Req-REC-1: cancelled listings extracted, not displayed] stays in force until this is built.

### Beta7 — Venue coverage (Pipeline, with Operations)

Venues the alpha's fetch and extraction can't read yet. A2.1 found each case in October 2026.

**Scope (Ari, December 8, 2026).** Beta7 adds every venue on the list below, 31 so far, because Ari checked by hand that each has live music on a regular basis. It builds only the readers those sites need. The items below stay as written, but each is built only when a venue on the list needs it. Rules for the list, from the requirements ([Req-VEN-8: venues chosen by the operator], [Req-VEN-9: a venue needs a website with a calendar page]): venues are selected by hand, each needs its own website with a calendar page, and a venue known only through Facebook or Instagram is out for now. The list is a one-time job: for another metro, venues would come in through suggestions ([Req-VEN-5: any visitor can suggest a venue]) and the agentic process, not a list like this one.

- **First task: a survey, in a local session.** It captures each venue's page and records what reading it takes (plain fetch, structured data, detail pages, a browser, images, an age-verification gate). The procedure and the results table are in the milestone's plan file, `docs/dev/implementations/beta/beta7-add-venues.md`.
- **A venue that can't be read.** The plan makes a reasonable effort to read each site. If a site can't be read, Ari may still include the venue: it appears on the venues list with a note that its calendar can't be read by AI agents, and none of its shows appear on the calendar ([Req-VEN-11: a venue with no readable calendar is still listed]).
- **Accuracy is not checked venue by venue.** Accuracy work waits for Beta8, and Beta8 gates on the harder sites, with the simpler lower-tier venues assumed accurate enough (see Beta8). This milestone only has to get each venue reading.

**The venue list, the survey procedure and its results** are in the milestone's plan file, `docs/dev/implementations/beta/beta7-add-venues.md`. The list has 31 venues in 10 categories (the category is a guess from Ari's notes until the survey), and Ari chose which of them gate Beta8's accuracy check: one or two per category, with First Avenue's three covered by 7th St Entry.

**What Beta7 builds (Ari, December 8, 2026, after the survey).** 17 of the 31 venues are read by the pipeline as it stands. The other 14 need the following. The evidence is in the milestone's plan file.

| Build | Venues | Item |
|---|---|---|
| A fix for long answers | Dubliner, Berlin | [DEF-72: Calendar pages that overrun the model's output limit] |
| An iCal reader | Bunker's, Driftwood, Uptown Arthouse | [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader], the iCal part ([A2.1-E11: iCal reader for calendar feeds]) |
| A DICE venue-page reader | Cloudland, Zhora Darling, Underground | [DEF-71: A reader for DICE venue pages] |
| A browser reader | Green Room, Crooners, Aster Cafe, Midway | [DEF-31: Browser fetching, and a sanctioned route for Midway] |
| The browser reader, plus image reading | Schooner, Blues Saloon | [DEF-31: Browser fetching, and a sanctioned route for Midway], [DEF-29: Image-based show listings, a third route] |

#### DEF-30 — Deeper venue sources

**Gloss:** Deeper venue sources: detail pages, Mortimer's data, an iCal reader
*Source: `a2.1-extraction-reliability.md` ([A2.1-E9: First Avenue detail pages for times] to [A2.1-E11: iCal reader for calendar feeds]); `alpha-build-plan.md` §8; `alpha-deployment-plan.md` §8.*

| Source | Addresses | Notes |
|---|---|---|
| A2.1-E9: First Avenue detail pages for show times | 7th St Entry's missing times, and the same reader would cover First Ave, Turf Club, Fine Line and the Palace: one reader, five venues | A deeper fetch (following links); times are a tolerated-missing field. **Overlaps [DEF-39: The detail-page fetch]'s detail-page fetch** (Beta6). Beta6 builds it, First Avenue's show times included (Ari, December 11, 2026); Beta7 builds only the iCal part of this item. |
| [A2.1-E10: Mortimer's Wix event data]: Mortimer's Wix event data (the JSON behind "More info") | Mortimer's times, and its listings exactly | A platform-specific reader; deferred until the basic case passes. |
| A2.1-E11: an iCal reader for public calendar feeds | The Uptown Art House (its Google Calendar feed is captured as a fixture) | Deferred by Ari (October 10) as a distraction from the basic case. |

No trigger was recorded; it is Ari's call, and Beta is the trigger.

#### DEF-31 — Browser fetching, and a sanctioned route for Midway

**Containment (Ari asked what the worry is, December 12, 2026).** A plain fetch downloads text and reads it, and nothing in the page runs. The browser reader opens the page in a real browser inside the worker, so the page's JavaScript runs, including any third-party script it loads. The worker's environment holds production credentials, so the concerns are: a browser flaw exploited by a hostile or compromised page, a page that makes the browser request addresses on our own network (the private-address problem of [PQR1-21: The fetch trusts venue.calendar_url completely], but sent by the page itself), and a page that loops or downloads without end and hangs the daily run for every venue. The likelihood is low, because the venues are chosen by hand. The milestone plan has to give the browser: no secrets in its environment (a separate process with an empty environment), a block on private addresses, time and size limits, and no file downloads. Beta5's gate comes first and covers the address check.

**Gloss:** Browser fetching, and a sanctioned route for Midway
*Source: `a2.1-extraction-reliability.md` ([A2.1-E12: browser fetching with Playwright], [A2.1-E13: a sanctioned route for Midway]); `alpha-build-plan.md` §8; `c8-worker-on-railway.md` ([C8-D2: base image from Playwright]).*

- **A2.1-E12, Playwright fetching, for Zhora.**
  **Gloss:** browser fetching with Playwright

  A2.1 found (October 10) that Zhora's listings, and its schema.org data, are drawn client-side by the DICE widget, so a plain fetch gets none of them. `venue.fetch_strategy` exists as a column from A1, with only the `http` path implemented. A browser would also serve whichever venue needs click-driven pagination.
- **A2.1-E13, a sanctioned route for Midway.**
  **Gloss:** a sanctioned route for Midway

  Midway answers the plain fetch with a Cloudflare bot challenge, which this project will not try to get past ([A2.1-D3: unreachable venues stay out of A2.1]). The way back is a sanctioned route: asking the venue, or a public feed.
- **After the Beta7 survey (December 8, 2026).** Zhora no longer needs a browser ([DEF-71: A reader for DICE venue pages]), and Midway answered a plain fetch with a 200 and no bot challenge, though its listings are drawn by script. Ari chose one browser reader for Green Room, Crooners, Aster Cafe, Midway, Schooner and Blues Saloon.
- **What a browser costs the worker.** C8-D2 chose `python:3.13-slim` with `uv` for the worker image and installed **no browser**. When a venue needs one, that milestone adds the base image or `playwright install --with-deps chromium`, and a test that the browser starts. (The `playwright` Python package is already a dependency.)
- **A related, larger idea not in Beta** (`arch-initial.md` §11): fetching every page through a headless browser set to the metro timezone, comparing extraction with the rendered page, and a screenshot audit. Found on Hook & Ladder, whose page states evening dates one day late in the fetched HTML; C6.1 reads the embedded events instead. It is [DEF-32: Metro-timezone browser fetch, compared with the rendered page] in the register and waits for a second venue with a rendering-dependent error.

#### DEF-29 — Image-based show listings, a third route

**Gloss:** Image-based show listings, a third route
*Source: `arch-initial.md` §11 (deferred October 12, 2026; not planned for the alpha).*

- **The problem.** Some venues put a show's details, or only some of them, in poster images rather than page text. Terminal Bar posts flyer screenshots whose times appear nowhere in its text. The two routes today can't see them: the schema.org JSON-LD route reads structured data, and the page-text route works on the visible text, where images are dropped.
- **Reading a poster is already solved.** The image route (`agent_worker/extraction.py`, `extract_image`) gets date, acts and price right on saved poster files, with the same output schema as the other routes (A2.1's `a21-confirm`). What's missing is everything around that call: a third route, *page text plus posters*.
  1. **Find and fetch the posters.** Pick out the show flyers among a page's images (logos, decoration and gallery images are mixed in; Terminal Bar's are WordPress gallery images named `screen-shot-…`, with nothing linking an image to a listing) and download them, following lazy-load attributes. A vision call can also answer "is this a show poster?".
  2. **One vision call per poster.** About 15 for Terminal Bar's October page: slow on the development laptop, cheap on hosted inference (DeepInfra).
  3. **Merge with the text listings.** Where the text already gives dates and acts, a poster supplies the fields the text lacks, mainly start times. Match it to its listing by date and identifying words of its acts, like the cancelled-listing merge (`agent_worker/status_check.py`): no match means no new show unless the page supports it. A venue that lists shows *only* as images skips the merge, and its posters become the listings.
  4. **Validate the image route on its own.** A poster's "9PM" has landed in `end_time` ([A2-F6: invented values in new fields], seen again in A2.1), a wrong value under the accuracy standard. Add a check for it before the route's output is trusted.
- **Reopened (December 8, 2026).** The Beta7 survey found two venues whose listings are only pictures, Schooner and Blues Saloon, and Ari wants both read. The picture can come from the browser reader's screenshot.
- **Reopens when** (the condition that was recorded) more venues turn out to need it (Ari, October 11, 2026), which is what Beta's venue additions will show. Evidence: [A2.1-E6: group a date's lines before the model] and [A2.1-E7: shows listed only in images] in `a2.1-extraction-reliability.md`.

#### DEF-71 — DICE venue pages

**Gloss:** A reader for DICE venue pages
*Source: `implementations/beta/beta7-add-venues.md`, decision 2.*

- **The problem.** Cloudland, Zhora Darling and Underground show their listings through DICE, so their own pages give a plain fetch no usable shows.
- **The build.** DICE's venue page (`dice.fm/venue/...`) lists the events as schema.org data under a `Place` object's `event` key, which `sources/jsonld.py` does not look into. Underground has two pages, one per room.
- **Decided (Ari, December 8, 2026):** the worker may read dice.fm instead of the venue's own site. DICE's `robots.txt` allows the pages to a general user agent. Its terms of use were not read (behind a bot check).

#### DEF-72 — Long answers

**Gloss:** Calendar pages that overrun the model's output limit
*Source: `implementations/beta/beta7-add-venues.md`, "How the survey was run"; `notes.md`.*

- **The problem.** Dubliner and Berlin fail with `IncompleteOutputException`: all 16,000 output tokens (`RequestOptions.max_tokens`) are used after 49 and 44 listings. Cedar and Dakota have longer pages and were not tried.
- **First step:** find out what uses the limit, since those answers are far shorter than 16,000 tokens should give. The fix is not designed.

### Beta8 — Extraction accuracy (Pipeline)

The alpha accepted an accuracy miss ([Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60]). This milestone measures it across the fields Beta6 added and the venues Beta7 added, and works on it. **Which venues gate it (Ari, December 8, 2026).** Not every venue needs to pass an accuracy check. The more complex sites are the gate; for lower-tier venues, whose sites are simple, accuracy is assumed to be good enough. The gate is two sets of venues (Ari, December 11, 2026):

- **The alpha's gated set:** White Squirrel, 7th St Entry (which stands for the First Avenue family), Mortimer's, Ginkgo, Hook & Ladder and Turf Club. Terminal Bar stays informational, as in the alpha.
- **The 11 Beta7 gate venues:** Cloudland, Driftwood, 331 Club, Green Room, Amsterdam, Hook & Ladder, Zhora Darling, MetroNOME, Dakota, Icehouse and Cedar (chosen December 8, 2026; the list and the four held-out pages are in `docs/dev/implementations/beta/beta7-add-venues.md`, "Held-out pages").

A held-out page is scored once, before any tuning, and a page tuned on afterwards is burned (the C6 rule for keeping the held-out set held out). Ari accepted that the four held-out pages (331 Club, Amsterdam, Cedar, Dakota) are burned by the end of Beta, because the pool of venues is finite.

**Done means** (Ari, December 11, 2026; the standard itself is [Req-EXT-12: extraction accuracy standard], reworded for the fields Beta6 adds): every gate venue meets the standard on N consecutive runs, a named list records any accepted misses, and the milestone is time-boxed. N and the time box are set when the milestone is planned.

#### DEF-67 — The accuracy standard is not met

**Gloss:** The accuracy standard is not met
*Source: GitHub issue #129 (opened from the C11 burn-in); `alpha-deployment-plan.md` C11 status and §2; `notes.md` (three C11 burn-in entries).*

- **What is not met.** Definition of done §2 point 4 (the accuracy standard). Ari accepted the miss under [Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60], so it was not a gate for the alpha.
- **Fault 1: the act before "w/" is sometimes dropped.** Seen in the C11 burn-in (production worker, model `google/gemma-4-26B-A4B-it`, November 25 to December 1, 2026). Mortimer's December 18, "Gully Boys 10 Year Anniversary Tour w/ Jooliette", was stored without Gully Boys. Mortimer's December 12, "PV$$¥ CNTRL W/ DJ SHANNON BLOWTORCH + SOPHIA ERIS", drops and restores "PV$$¥ CNTRL" from run to run (show 49).
- **Fault 2: lineups flip between runs, so an `update` is not always a real change.** From the audit rows of the cron runs (runs 10 to 29): show 44 (Mortimer's December 4) is "EMMA | AUGGIE" in one run and "EMMA AND AUGGIE" in another (the page prints one string, "EMMA AND AUGGIE"); show 57 (Terminal Bar, November 24) is "Bobby J’s West Bank" or "Bobby J’s". To tell this from a venue edit, read `previous_value` and `new_value` of the same show's `audit_log` rows in order: a value that returns to what it was is the model varying, not the page.
  - **A cheap lever to weigh at planning (suggested by the plan review, December 14, 2026).** The skip rule used for detail pages ([DEF-39: The detail-page fetch]), applied to calendar pages too, would remove this fault on quiet nights and cut model spend. Its skip key must include the prompt and schema version, as `Beta-PR1-8` asks for the detail pages.
- **Validation does not see any of this.** Every cron run on November 26 to 30 finished `EXITED` with `failed=0`, `attempts=1` and `escalated=false`, because a lineup with one act missing is still a valid lineup.
- **Fault 3: a show can be removed while it is still upcoming.** Mortimer's December 1 listing was soft-removed on November 28 (run 20) as "absent from the page", and the page on November 30 lists only "PENNY'S BIRTHDAY PARTY" for December 1. Whether show 41 was that listing (wrongly removed by extraction) or something the venue took down is **not known yet**: its artists have not been read. The removal guard protects against mass removals, not against one listing the model skips. A single page can be settled by downloading the object named by that fetch row's `snapshot_key` from R2's dashboard.
- **Fault 4 (not the model's): a venue's date typo becomes a past-dated show, and the real night goes missing.** On November 30 the first run after The Terminal Bar's page rolled over to December inserted a show dated November 12. The page itself prints "Saturday November 12th" between December 11 and 18 (December 12 is that Saturday; November 12 is a Thursday). The extraction was faithful, so look at the venue's page before blaming the model for an odd date. The effect is two-sided: a row dated in the past, and nothing listed on December 12.
- **Still unverified (from the issue), and the first local reading task of Beta8:** whether the name variants ("EMMA | AUGGIE" vs "EMMA AND AUGGIE") leave extra `artist` rows behind, and whether the Terminal Bar listings that were not stored ("The Get-Up Mondays" December 5, "Flips For Tips" December 11, "M.O. 1962" December 26) are extraction misses or something else.
- **Why it matters.** A dropped headliner is a wrong listing that looks right, and a flip writes a real `update` and an audit row for a change that did not happen.
- **Fault 4's fix is a validation rule, not a model change (Ari, December 11, 2026).** A show whose weekday disagrees with its date is held back from the calendar and reported as a warning ([Req-VAL-9: a weekday that disagrees with its date holds the show back]), because a show must never be displayed with a wrong date. Two things the milestone plan has to settle: a held-back show must not make reconcile remove the stored show it would have matched (otherwise the venue's real night disappears), and who sees the warning before Beta4's review queue exists ([Req-VAL-8: a failed show is never silently dropped] is Deferred).
- **Ideas to test, each against the pages above as fixtures** (the issue calls this "not a plan yet"): a rule for "X w/ Y" and "X + Y" titles that keeps the act before the "w/" as a headliner; keep a title like "EMMA AND AUGGIE" as the venue prints it, or normalize both forms to one before reconcile compares lineups; a validation check or an eval case that fails when the title text contains a name the extracted lineup lacks.
- **Constraints.** The fix touches the extraction prompt or splitter (the worker run path), and it needs a **local session**, because it calls the model and the venue pages (cloud sessions have no model and no route to venue sites).

#### DEF-61 — The labeled accuracy sample, and the snapshot sampler

**Gloss:** The labeled accuracy sample, and the snapshot sampler
*Source: `c11-go-live.md` ([C11-DF4: labeled accuracy sample deferred], Ari's decision, December 3, 2026; [C11-D1: what C11 builds]).*

- **What.** A labeled accuracy sample drawn from production's stored pages, and the snapshot sampler that makes it possible.
- **Why it was deferred.** Ari's visual QA of the extraction against the venue sites is a few minutes with four venues, and Beta adds many venues with accuracy work of their own, so a measured figure would not certify the alpha. [Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60] had already made the result not a gate.
- **The sampler's design problem (C11-D1).** `Settings` refuses a `-prod` `R2_BUCKET` on `APP_ENV=local` ([C9-D9: fifth environment check for buckets]), so a laptop sampler must run as `APP_ENV=prod` with production's whole variable set, bypass `Settings`, or use a separate **read-only** token. Any of those moves a production credential to a laptop, so the sampler is a Tier 2 issue under `docs/dev/issues/README.md` (a security design choice: a plan, a plan review and Ari's approval).
- **Without the sampler,** one page can be read: download the object named by the fetch row's `snapshot_key` from R2's dashboard.
- **Reopened (December 11, 2026).** Beta7's venue additions and Beta8's accuracy work have begun, so the labeled sample is back in scope. The sampler is **not built** (Ari, December 11, 2026): the sample is labeled from freshly captured fixtures, and the sampler stays deferred until production shows a discrepancy that a fixture and the audit trail cannot explain.
- **Reopens when** Beta's venue additions or accuracy work begin, or a discrepancy that the live source page and the audit trail cannot explain.

#### DEF-38 — Revisit confidence-based routing

**Gloss:** Revisiting confidence-based routing
*Source: `c7-pipeline-eval.md` status; `alpha-deployment-plan.md` C7.*

- **What was decided (November 6, 2026).** C7 measured and Ari decided: threshold kept at 0.8 (inert on the shipped model), the retry cap lowered from 3 to 2, no escalation model (`google/gemma-4-31B-it` did not pass the pre-registered rule). Confidence did not separate right from wrong rows (no table read "yes"), so it is not used to route.
- **The evidence.** [C7-F4: confidence does not mark errors]: on Icehouse (model route, 47 shows) all 255 show-instances are 1.0, and 98 of the shows returned with acts carry an error; Turf Club's two wrong shows are 0.9, as are 15 correct ones. [C7-R1: The reading for Q4, confidence against correctness] read "not enough evidence" on one pass (17 wrong rows outside the largest contributor, where 20 were needed) and "no" on another.
- **What Ari accepted.** Ari accepted the C7-R1 readings and said he will revisit confidence scoring later. No trigger was recorded.
- **In Beta8 (Ari, December 11, 2026).** Kept in the milestone. The outcome may be to stop using confidence scores altogether, if the new measurements show they do not help.

#### DEF-35 — A2.1's remaining explorations

**Gloss:** A2.1's remaining explorations
*Source: `a2.1-extraction-reliability.md` ("Deferred explorations").*

| Exploration | Addresses | Why deferred / what it needs |
|---|---|---|
| [A2.1-E6: group a date's lines before the model]: grouping a date's lines before the model sees them (e.g. "Saturday October 17th: Customers Band / Lone Sum / Nancy Gross") | Terminal Bar's layout, a date line and then one line per act, where the model takes the first line as the act and turns the rest into extra shows. A layout rule in words (`a21-conventions-headings`) did not change it. | Ari moved Terminal Bar to informational as an outlier (October 11). Worth revisiting if another venue uses that layout. |
| [A2.1-E8: chunking long pages]: chunking long pages ([A2-S5: chunk the page]) and two-pass listing extraction beyond titles ([A2-S6: two passes: list entries, then parse]'s full form) | Very long pages; speed | Not needed at the current page sizes. Beta7's long-answer fix ([DEF-72: Calendar pages that overrun the model's output limit]) is new evidence about chunking and schema-constrained output, so read it before deciding. |
| [A2.1-E5: schema-constrained output]: schema-constrained output ([A2-S12: constrain output to the JSON schema]) | Parse failures, already rare | Not needed so far. DEF-72's evidence (a long answer cut off) may reopen it. |

### Beta9 — Show corrections from visitors (Product, with Platform)

**Renamed and narrowed December 12, 2026 (Ari).** The milestone was "Community edits and flags". What visitors are for, in Ari's words, is to "correct the errors in our extraction", so Beta9 builds one thing: an edit mode on the show page, whose suggestions are checked against the venue's own page before they change anything, and which teach the extractor.

**In Beta9:** an edit mode on the show page; suggestions stored apart from the show; a validation agent; per-venue hints for the extractor; artists changed only through a show correction; an anonymous session identity, CSRF protection and Cloudflare Turnstile; and the review flag for uncertain act splits ([DEF-22: Review flag and surface for uncertain act splits], described in the section at the end of this milestone).

**The edit-mode flag is the first flag the browser reads.** That is the trigger of [DEF-45: Vercel's treatment of the FLAG_* wildcard in turbo.json]: check how Vercel treats the `FLAG_*` variable in `turbo.json` before writes are switched on.

**Not in Beta9 (deferred, December 12, 2026):** venue suggestions ([DEF-75: Venue suggestions, checked by an agent]), email identity, verification and the contribution history ([DEF-76: Email identity, verification and contribution history], so no Resend), direct edits of venues and artists ([DEF-77: Direct edits of venues and artists]), visitor flags ([DEF-78: Visitor flags on shows]), protection tiers ([DEF-14: Protection tiers and a contributor trust tier]) and a user-facing revert ([DEF-17: Revert as a user-facing action]).

#### DEF-11 — Visitor corrections to shows, with Turnstile

**Gloss:** Visitor corrections to shows, with Turnstile
*Source: `arch-initial.md` §5, §7, §11; `data-model-initial.md` §3; `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8; Ari, December 12, 2026.*

- **Requirements:** [Req-CMT-1: any visitor can suggest a correction to a show], [Req-CMT-3: a suggestion never changes the show directly], [Req-CMT-4: a suggestion is checked against the venue's page], [Req-CMT-5: every suggestion and its outcome are in the audit trail], [Req-CMT-6: the submitter sees their own suggestion at once], [Req-CMT-7: suggested text is plain and bounded], [Req-ART-9: a suggestion can change a show's artists], [Req-ART-10: a replaced artist with no other show is assumed invalid], [Req-ART-11: an artist is listed only with a valid show in the metro], [Req-EXT-26: a confirmed correction can leave the extractor a hint], [Req-EXT-27: every hint is traceable and can be switched off], and, from Beta5's side, [Req-SEC-6: validation runs are limited per show], [Req-SEC-7: anonymous writes need a human check] and [Req-SEC-8: anonymous identity without an account].
- **The flow.**
  1. **Edit mode.** A visitor opens a show's page in edit mode and corrects a field, adds a value to a field that has none, or changes the artists. Turnstile gates the submit.
  2. **A suggestion is stored, not applied.** It goes into its own table and the show is untouched, so a wrong or hostile suggestion cannot change what other visitors see. The audit trail records the submission.
  3. **The validation agent** reads the venue's source page again, through Beta5's shared fetch gate ([Req-SEC-2: fetches go only to public web addresses]), and compares it with the suggestion. It has three outcomes: **confirmed** (the page supports it), **rejected** (the page contradicts it) and **can't tell** (the page neither says it nor contradicts it, for example a door time the venue never published). Only a confirmed suggestion is applied. A confirmation must quote the passage it rests on, and the system checks that the quote is really in the page text, because the agent is a model of the kind that made the error in the first place.
  4. **Applying** overwrites the show's fields and writes an audit row with the previous and new values. A changed lineup goes through the same artist matching as extraction ([Req-ART-6: similar artist names go to review]); a new name creates an artist only if it matches none.
  5. **Artists.** If a confirmed correction replaces an artist and that was the artist's only show, the old artist is marked assumed invalid, not deleted, and is hidden. An artist that a person has filled in is never marked this way. Separately, an artist is listed in a metro only if it has at least one valid show there, past or future, and its page answers "not found" otherwise ([Req-ART-11: an artist is listed only with a valid show in the metro]).
  6. **Hints** (below).
- **What the submitter sees.** After submitting, a confirmation says the edit will be checked against the venue's site and that the listing stays as it is if it cannot be confirmed. The submitter's browser then shows their values on the show, marked as edited and pending validation, kept in `localStorage`. The browser drops the entry when the show's `updated_at` is newer than the saved time, after a few days, or when the show's date has passed. The API needs to expose `updated_at` on shows, which it does not today (a contract change for the early schema PR, dependency 2). The calendar's pages are cached, so the overlay is client-side. The marking is text, announced to screen readers ([Req-GLB-2: WCAG 2.2 AA on every screen]). A rejected or unsettled suggestion shows its submitter no message (Ari, December 12, 2026: the listing is updated daily anyway). One pending suggestion per show per visitor; a new one replaces the old.
- **Venue hints: a change to the agentic workflow (Ari, December 12, 2026).** When a confirmed suggestion shows that the extractor got a field wrong or missed it (a venue whose door time is often missed, say), the validation agent writes a **hint for that venue**: a short note on how to read it. The extractor's prompt includes the venue's approved hints on later fetches.
  - **Per venue only.** A venue's layout causes systematic misses, and a one-off show rarely recurs. A per-show hint or a per-artist hint (which would really be name matching, already [Req-ART-6: similar artist names go to review]'s job) is not built.
  - **Written by the agent from what it verified, never copied from visitor text.** Visitor text is untrusted ([PQR1-22: Prompt injection is accepted by design, with one edge remaining]), and a hint goes into a prompt.
  - **An operator approves a hint before the extractor uses it.** A hint is `proposed`, then `approved` or `disabled`. Until Beta4 gives the operator a screen, approval is a command or an MCP tool ([DEF-23: needs_review queue for reconcile's flagged decisions]).
  - **Traceable.** A hint records its source suggestion, and each extraction run records which hints it used ([Req-EXT-27: every hint is traceable and can be switched off]).
  - **Measurement.** Beta8's baselines were taken without hints. The gate runs of [Req-EXT-12: extraction accuracy standard] run with hints **off** by default, so they measure the model, and a separate run with hints on reports production behavior. The results file records which hints were used.
  - **Where this is written down:** `arch-initial.md` §7 (the workflow and where a hint enters the prompt), `data-model-initial.md` (the tables), `api-contract.md`, `apps/api/AGENTS.md` (hints are data, never code), `docs/dev/evaluating-model-performance.md` and `agent_worker/model_eval/README.md` (the hints-off default). The prompt's own conventions are documented in `prompts.py` when it is built.
- **The tables** (`data-model-initial.md`; none built):
  - `contributor`: `id`, `session_hash` (unique, a hashed anonymous session identifier), `created_at`. The email columns are omitted until the email identity is built ([DEF-76: Email identity, verification and contribution history]); `agent_run.triggered_by` and `audit_log.contributor_id` are added with it.
  - `show_suggestion`: typed header columns `id`, `show_id`, `contributor_id`, `status` (`pending`, `confirmed`, `rejected`, `unsettled`, `stale`), `created_at`, `validated_at` and `run_id`, plus a JSONB `changes` holding **only the changed fields** (the lineup is a list inside it) and a JSONB `base_values` snapshot of those fields when the suggestion was made. The shape of `changes` is checked on write by the same Pydantic model that validates extracted shows. **Why not a copy of the `show` table:** every field Beta6 adds would need a migration on both tables, "unchanged" cannot be told from "cleared", and a suggestion is short-lived (the show table and the audit trail hold the truth afterwards). **Why not a bare JSONB blob:** the header stays typed and queryable.
  - `extraction_hint`: `id`, `venue_id`, `text`, `status` (`proposed`, `approved`, `disabled`), `source_suggestion_id`, `created_at`.
  - `artist.status` (`active`, `assumed_invalid`), a new column. There is no status on artists today ([Req-ART-7: unenriched artist stubs and merging duplicates], deferred, could share it).
- **External accounts.** Turnstile is not provisioned: "not needed until the app actually accommodates an anonymous public user" (`arch-initial.md` §11). Only Ari can create the account and keys. Resend is not needed in Beta.
- **Needs a local session.** The validation agent calls the model and fetches venue pages, which a cloud session cannot do (dependency 12).
- **For the milestone plan to settle:**
  - How a hint is approved before Beta4's screen, and whether the operator or a reviewer model writes the first ones.
  - **A window between a confirmation and the next fetch.** A confirmed value is written to the show, but until the hint is approved the next daily fetch can overwrite it with the extractor's wrong value. Say whether a confirmed field is protected until the page itself changes.
  - The number of days before the pending marking clears, the limits in [Req-SEC-6: validation runs are limited per show], and what a stale suggestion is (the show changed after the suggestion was made).
  - Where an unsettled suggestion waits before Beta4's queue exists.
  - Whether the validation agent uses the same model route as extraction.
- **Reopens when** the app accommodates an anonymous public user, which Beta decides.

#### DEF-48 — Authenticating `/docs`; identity, sessions and CSRF

**Gloss:** Authenticating /docs: identity, sessions and CSRF
*Source: `c10-wiring-and-guard-rails.md` ("Not doing"); `arch-initial.md` §5, §7.*

- **`/docs`.** [C10-D2: guard also turns off public docs] turns the API docs off outside `local` and `dev` instead of authenticating them; a protected docs page would need a header a browser cannot send.
- **Per-user identity, sessions and CSRF protection** are "the community edit and flag endpoints' own milestone", which is this one (narrowed to show corrections on December 12, 2026): they need the forms and the `contributor` table that Beta9 builds, so they cannot be exercised earlier (Ari, December 12, 2026; [Req-SEC-8: anonymous identity without an account]). The design in `arch-initial.md` is: anonymous session identity through Starlette's `SessionMiddleware`; an optional email at edit time with a verification link that does not block the edit; verification unlocks a contribution-history page and a later magic-link login that re-establishes the same session in a confirmed state. Resend sends the links. The edit and flag endpoints are gated by Cloudflare Turnstile.
- **Shared-secret note.** Private networking or an IP allowlist instead of the shared secret was ruled out in C10: Vercel's Hobby functions have no fixed egress address and cannot join Railway's private network.

#### DEF-14 — Protection tiers and a contributor trust tier

**Gloss:** Protection tiers and a contributor trust tier
**Out of Beta (December 12, 2026, Ari):** a suggestion never writes directly, so vandalism is far less likely, and a trust tier needs verified contributors. It reopens with direct edits ([DEF-77: Direct edits of venues and artists]) or the email identity ([DEF-76: Email identity, verification and contribution history]).
*Source: `arch-initial.md` §11; `data-model-initial.md` §5.*

- **Per-record protection tiers.** A record repeatedly vandalized could require identification or admin-only editing. Not built, "but worth reserving a field for now" (`data-model-initial.md`: "worth reserving a column for later").
- **Contributor trust tier.** Verified contributors with an established track record could unlock small capabilities, such as their flags counting more toward the re-trigger threshold. A natural extension of `contributor.email_verified_at`; not built.
- **Reopens when** direct edits or verified contributors exist (see the note above).

#### DEF-22 — A review flag and surface for uncertain act splits

**Its home is Beta9, the show-corrections milestone, the last drop (Ari, December 12, 2026; moved here under Beta9's heading on December 14, 2026).** It changes the act splitter, which Beta6's per-act times ([DEF-33: Per-act start times on the title-split route]) and Beta8 also change, so it follows Beta8. It has the same job as the corrections flow, getting an uncertain extraction to a person, and it uses the review queue that Beta4 builds first. It is not the visitor flag, [DEF-78: Visitor flags on shows], which stays deferred.

**Gloss:** Review flag and surface for uncertain act splits
*Source: `arch-initial.md` §11 (added November 5, 2026, Ari; deferred out of C6); `c6-hosted-inference.md` log round 7; `c7-pipeline-eval.md`.*

- **The case.** "Flange August Back to Back" names two different EDM artists, Flange and August, performing "back to back" (one after another; Ari's correction the same day). No model can tell them apart from the title alone, and a rule can't catch it, since "back to back" is rare phrasing and many shows have several acts playing in turn. The right outcome is a low-confidence flag that sends the show to a human, not a guess.
- **Today nothing carries that signal.** The act splitter returns no confidence, the JSON-LD route stamps a placeholder `1.0`, `is_ambiguous` is about listing order and timing and never routes ([A3-D3: is_ambiguous is a warning, never a route]), and nothing shows a human a flagged show.
- **What it needs:** a per-title uncertainty field on the splitter (or a deterministic check), and a review surface, which belongs with the review list that Beta4 builds.
- **Not planned:** a heavier alternative, a web search that works out which artist identities are most plausible, "is a project in itself".
- **Related.** Confidence does not separate right from wrong rows on the shipped model ([DEF-38: Revisiting confidence-based routing], [C7-F4: confidence does not mark errors]), so a splitter uncertainty field has to be a new signal and not the existing confidence.

## 4. Cross-workstream dependencies

Each row is a place where one workstream has to wait for, or coordinate with, another. "Confirm" means I read it as likely but did not verify it.

| # | From | Needs | Why |
|---|---|---|---|
| 1 | Beta9 (Product), and since December 12, 2026 Beta6 to Beta8 | Beta5 (Platform) first | [DEF-5: Rate limiting, and the unused dependencies] waits on "the first anonymous endpoint", and [PQR1-21: The fetch trusts venue.calendar_url completely] (fetch hardening) must land **before** venues become community-editable or suggestible. [DEF-48: Authenticating /docs: identity, sessions and CSRF] and Turnstile moved into Beta9 itself on December 12, 2026, because they need its forms. |
| 2 | Beta6 (Product, Pipeline) | The generated contract rebuilt | A change to `app/schemas.py` regenerates `lib/api-types.ts` and the fixtures. `AGENTS.md` says to keep schema changes in their own early PR so the frontend branches can rebase onto them. Beta6 changes the schema for [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing], [DEF-10: Showing cancelled and postponed shows with their status] and [DEF-16: The display_artists field: artist text as written] (and likely needs a migration). |
| 3 | Beta8 (Pipeline) | Beta6 and Beta7 first, then new baselines | The fields in Beta6 change the extraction schema and prompt, so the A2.1 and C5 baselines stop being comparable (`arch-initial.md` §11). Beta7's new venues add pages the old baselines never covered. Beta8 therefore takes new baselines **after** Beta6 and Beta7, with labels for every new field and every new venue in `model_eval/labels.py` and entries in `model_eval/scoring.py` (a field the scorer does not count is not measured). Any edit to `labels.py` changes `labels_sha`, so the label work should be batched. This is the reason for the order Ari chose (December 8, 2026: venues before accuracy, so each venue's accuracy work is done once, at the end). |
| 4 | Beta6 ([DEF-39: The detail-page fetch]) and Beta7 ([DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader]) | Shared detail-page fetch | DEF-30 overlaps DEF-9's detail-page fetch (First Avenue detail pages). Beta6 builds that fetch, including First Avenue's times, and Beta7 builds only the iCal part of DEF-30, so Beta7's venues reuse what Beta6 builds (Ari, December 11, 2026). |
| 5 | Beta8 | Beta7's venues, then the measurement ([DEF-61: The labeled accuracy sample, and the snapshot sampler]) | The labeled sample covers the gate venues (the complex sites Ari picks), so it is built after the venues are added. DEF-61's own trigger names "Beta's venue additions". Beta7 captures each new venue's page while it surveys what the site needs; labeling those captures is Beta8's work. |
| 6 | Beta7 (Pipeline) | Operations: worker image and cost | [DEF-31: Browser fetching, and a sanctioned route for Midway] needs a Chromium in the worker image ([C8-D2: base image from Playwright] left one out), which changes the image the `Worker image` CI check builds. [DEF-29: Image-based show listings, a third route] adds one vision call per poster to the DeepInfra bill. Confirm both against C8 and `arch-initial.md` §10. |
| 7 | Beta4 (Admin) | A password, no sessions | Decided (December 14, 2026): HTTP basic auth ([Req-ADM-3: admin pages need a password]), with admin endpoints that use a secret of their own. It does **not** wait on Beta9's sessions. Beta5 comes after Beta4 in the same drop, so the admin endpoints have no rate limit for a short time on staging (they are behind the secret). Serving the app at its own address waits on a hosting check (Beta4's "Hosting the deployed app"). |
| 8 | Beta9 (Product) | Beta4's review queue first | A suggestion the validation agent cannot settle, and a hint waiting for approval ([DEF-11: Visitor corrections to shows, with Turnstile]), need a person. With Beta4 built first, they plug into the queue ([DEF-23: needs_review queue for reconcile's flagged decisions]) on day one and the queue is built once. No approval-by-command workaround is needed. |
| 9 | Beta9 (Product) | An external account | Turnstile needs an account and keys on Vercel and Railway. This is a step only Ari can do. Resend is not needed in Beta (December 12, 2026). |
| 10 | Beta1 | None left | [DEF-46: Running B6's end-to-end suite against a deployed staging] and [DEF-7: Resetting staging's data from production] left Beta on December 14, 2026, so they no longer constrain each other. |
| 11 | Beta2 ([DEF-54: American spelling: labeled]) | A quiet repo | Both steps of the spelling change touch many files: step B edits comments and docstrings, and step C renames identifiers repo-wide. Any branch open at the time conflicts. Beta2 runs early for this reason (December 12, 2026): after Beta1 and before any feature branch, with Ari's outstanding local work pushed first. The renumbering of the milestones was done in the same quiet window, on December 12, 2026. |
| 12 | Beta2, Beta6, Beta7, Beta8, Beta9 | A local session | Anything that calls the model, captures venue pages or runs the evaluation harness cannot run in a cloud session (no model, no route to venue sites). `AGENTS.md` ("Cloud sessions") has the list. The schema, API, reconcile and frontend halves of Beta6 are cloud-suited; extraction, labeling and the measurement in Beta8 are local. In Beta9, the validation agent and the extractor's use of hints are local. In Beta2, the migration of the old-key results files on Ari's laptop is local. |
| 13 | Beta1 (tooling) | Before the risky drop | Beta6 to Beta8 are one production drop and carry the largest migration chain, so the CI job that upgrades a populated database and `make promote` ([DEF-8: Automating the promotion and its proofs]) exist first (December 12, 2026). |
| 14 | Beta3 (analytics) | Before the new UI | Instrumentation is generic (one wrapper or event delegation), so Beta6's and Beta9's new elements are tracked without rework. |

## 5. The order, and the production drops (decided December 12, 2026)

**The principle (Ari):** guardrails before risk. The tooling, the health view, the baseline and a quiet repo come first, so the large change goes into production with them in place. Production is not updated after every milestone: there are three **drops**.

| Order | Milestone | Why here | Drop |
|---|---|---|---|
| 1 | **Beta1** release and environment tooling (trimmed) | The hotfix lane and the promotion tooling must exist before the large drop (dependency 13) | **A** |
| 2 | **Beta2** code quality and conventions, with the whole of DEF-54 | A quiet repo and a small codebase (dependency 11) | A |
| 3 | **Beta3** usage analytics and Core Web Vitals | A baseline before the new UI. The privacy stance is decided (counts only); the service is chosen inside the milestone | A |
| 4 | **Beta4** run health, review queues and the admin gate (DEF-22 moved out) | Watches the rollout, and is the queue Beta9 plugs into (dependency 8) | A |
| 5 | **Beta5** hardening for anonymous users | The fetch gate, URL checks, rate limit and referrer policy that the new readers, fields and posters need (dependency 1) | A |
| 6 | **Beta6** richer listings | Fields first, so accuracy is measured on them; the schema change goes in an early PR (dependency 2) | **B** |
| 7 | **Beta7** venue coverage | Reuses Beta6's detail-page fetch (dependency 4); starts with a survey (done) | B |
| 8 | **Beta8** extraction accuracy | Last of the three, so each venue's accuracy is handled once (dependency 3) | B |
| 9 | **Beta9** show corrections from visitors, with DEF-22 | Public writes come last, onto a queue, a gate and run health that already exist | **C** |

**What each drop carries.**

- **Drop A** (Beta1, Beta2, Beta3, Beta4, Beta5): additive and behavior-neutral work, plus the admin gate and analytics. Beta1's tooling and Beta2's renames are not production behavior. A short burn-in.
- **Drop B** (Beta6, Beta7, Beta8): the largest change since go-live: new fields and a migration chain, about 27 new venues and four readers, and the accuracy fixes. Production runs about 31 venues in place of 4 (at go-live a run took about 139 s for 4 venues, about 35 s each, which suggests about 18 minutes for 31, before the detail pages that [Req-EXT-21: a listing's detail page followed for richer fields] now follows on every run; an estimate to re-check). A defined burn-in with stop checks (below), watched on Beta4's dashboard, with Ari's visual checks on the non-gate venues, which Beta8 only assumes accurate.
- **Drop C** (Beta9): the first anonymous writes, Turnstile, hints, rate limits. The edit mode ships **behind a feature flag** (`docs/dev/environments.md`, "Feature flags"), so the code deploys first and writes switch on after a short burn-in.

**Rules for every drop.**

- **Every migration in a drop is additive**, so the previous drop's code runs on the new schema and a code-only rollback works ([C11-D8: promotion is one pinned fast-forward]). The migration-diff check enforces it.
- **A drop is one pinned fast-forward** of `production` ("Later promotions" in `c11-go-live.md`). Milestones merge to `main` in order, so the pin is the last commit of the drop's last milestone.
- **Checklist.** Additive migrations; a rehearsal of the whole migration chain on a copy of production's data (a Neon branch); new secrets and settings staged (Turnstile keys, the browser in the worker image); the cost and cron-window check; the rollback pair for each service; a push clear of the 10:00 UTC run. Drop B's first run follows every upcoming detail page ([DEF-39: The detail-page fetch]; it is the steady state, not a special pass, so its duration is read against the stop checks) and a Lighthouse check of staging against Beta3's baseline, compared page type by page type (the baseline was taken at 4 venues, so page weight is expected to grow with the number of shows and not only with posters).
- **Hotfix lane (Ari, December 12, 2026).** A branch off `production`, fast-forwarded into `production`, then merged back into `main`. Used by hand until Beta1 builds the tooling. It carries a production bug (the GitHub #129 faults, if a fix cannot wait) or a security patch between drops. Dependabot still merges to `main` and reaches production at the next drop.
- **Risk accepted in drop B:** the readers run in production without anonymous endpoints, so the only addresses they fetch are venues you chose by hand.

**What stopping a drop means (Ari asked, December 14, 2026).** A drop's burn-in watches the stop checks on the admin dashboard ([Req-ADM-10: the admin app shows the drop stop checks]), from the first run after the promotion until the days the drop's plan names have passed clean. A crossed check is a decision, and the response is, in order:

1. **One venue.** Stop fetching that venue and let the rest run. Today a venue is skipped when it has no live calendar URL ([Req-OPS-1: every venue fetched daily]), so the way to pause one is to be settled in Beta4's plan.
2. **The whole run.** Roll the code back to the previous pinned sha. It works because every migration in a drop is additive, so the old code runs on the new schema (C11's rollback pair).
3. **The data itself is wrong.** Restore from Neon's history. This is why the checklist has a rehearsal on a copy of production's data first.

Nothing is automatic: the checks tell the operator, and the operator decides. **The first response to any crossed check is to re-run once** (`make worker-hosted ENV=prod`, which runs from the operator's machine with that service's variables), because a venue's site being down or Neon being slow is transient. If it repeats, the table says what the check usually means and what to decide. The dashboard's run page ([Req-ADM-15: the admin app shows a run's and a show's history]) is where the cause is read.

| Check crossed | What it usually means | What the operator decides |
|---|---|---|
| A run did not finish | A crash, a timeout (31 venues make a longer run) or a redeploy ended it | Re-run. If it fails the same way, read the failing step on the run page. If it began with the drop, roll back the code. |
| A venue that had shows returned none | Its page changed, a reader broke or the site blocked the fetch | Pause that venue and let the rest run, then fix its reader or prompt at leisure. |
| A venue's count fell below half its recent median | The same causes, or a partial read of the page | Compare with the page by hand. A changed page means a reader fix. A prompt change means tweak or revert the prompt. |
| Removals held back for several venues | Reconcile thinks many shows vanished, usually a layout change or a bad extraction | The guard already protects the data. Decide whether it is one venue's page (pause it) or the drop's code (roll back). |

A single show with a wrong time or artist is **not** a stop check. It is an accuracy problem, found through the corrections list (Beta9), spot checks and Beta8.

**What "Built" means now.** A milestone is signed off when it is merged to `main` and green on staging. `requirements-master.md` marks a row `Built` for that (it says "in production or staging"). Which drop put a requirement in production is in this table, and `docs/dev/environments.md` ("Current state") and `AGENTS.md` ("Current phase") are updated at every drop.

**Not changed:** the order inside drop B (Beta6, then Beta7, then Beta8) and the dependencies in §4 that still hold.

## 6. Decisions and open points

**Decided by Ari, December 14, 2026 (Beta3, usage analytics):**

- **Counts only** for privacy ([Req-ANL-4: analytics privacy stance]): no cookies, no personal data, no consent banner.
- **The service is chosen during the milestone.** Umami and Cloudflare Web Analytics are the front-runners; not Vercel's own, because Ari is not committed to the platform. Google Analytics 4 is the fallback.
- **Core Web Vitals use Google's free tools, apart from the analytics service**, if the first task confirms they work for the site ([Req-ANL-5: Core Web Vitals measured]).
- **Event delegation with `data-track` and one `track()` function**, a test that fails on an untracked element, production only with bots filtered, and a lab baseline recorded before Beta6.
- **Beta3 is [fill-in]** with one candidate gap, the event vocabulary.

**Decided by Ari, December 14, 2026 (Beta2, code quality):**

- **Existing comments are not touched** ([PQR1-10: Comment density and internal plan IDs make the code hard to read]). The rules for future comments are edited instead, in `AGENTS.md` and the style guides.
- **Order:** step B (comment-only, proven by a syntax-tree comparison), then step C, then the Python findings, then the comment instruction, as four commits on one branch.
- **The readers of results files accept both keys.** The committed baselines are untouched, and the laptop's raw files need no migration.
- **A local rename check** before and after, comparing page scores.
- **[PQR1-14: Model-call timeout and retries are implicit]** becomes explicit settings with today's values. [PQR1-16: The first migration's filename has no date prefix] is left alone and noted. [PQR1-19: Graph nodes mutate the state in place and return the whole object] waits for Beta6.
- **Beta2 is [written]** and runs in a cloud session, except the rename check.

**Decided by Ari, December 14, 2026 (Beta1, release tooling):**

- **The promotion command refuses an unsafe moment by asking whether a run is in progress**, not only by the time of day ([Req-OPS-2: promotion refuses an unsafe moment]). It fails closed, and keeps a time window as a backstop.
- **The release tooling is trimmed:** `make promote`, the environment proof and the CI job on a populated database are in. `make burnin-check` is replaced by Beta4's dashboard, and the approval workflow stays out ([Req-OPS-6: promotion workflow with approval]).
- **[DEF-7: Resetting staging's data from production] and [DEF-46: Running B6's end-to-end suite against a deployed staging] leave Beta**, and [DEF-1: Lifespan startup failure on a Railway deploy (unverified)] is run once in Beta1.
- **[DEF-2: Circuit breaker for R2 failures] and [DEF-63: Automated purge of old page snapshots]** have triggers the venue rollout meets. They stay untriaged, with their triggers updated, and are Ari's call.

**Decided by Ari, December 14, 2026 (Beta6, richer listings):**

- **Every upcoming listing's detail page is followed on every fetch**, and the model reads a page only when its text has changed ([Req-EXT-21: a listing's detail page followed for richer fields], [Req-LOG-13: detail pages followed on every fetch]). All upcoming shows at first, with a horizon as a later lever; where the last hash lives is for the milestone plan. The forced backfill pass is dropped.
- **The show name has its own column**, `show.name`, in the DEF-9 field table, and the description is its own field, `show.description` ([Req-SHW-18: show name shown], [Req-SHW-12: listing description shown]).

**Decided by Ari, December 14, 2026 (the run-health milestone, Beta4):**

- **A read-only dashboard** in `apps/admin`, a password by HTTP basic auth, and editing records deferred ([Req-ADM-12: admin can edit records]).
- **The permanent home is `admin.pebblebeats.com`**, but it is not required in Beta: a feasibility check comes first, and the app stays on the operator's machine if serving it is hard or changes the hosted architecture. Ari does not want to move the UI off Vercel in Beta.
- **The change list covers every change**: additions and updates as well as cancellations, postponements and removals, colour-coded, so a show that was removed and came back is easy to see.
- **Visitor suggestions appear on the dashboard** once Beta9 builds them, as a way to watch accuracy.
- **One review list** with a `kind`, built in Beta4 and displayed only; Beta9 adds kinds.
- [DEF-20: The MCP admin server, and the purpose of apps/admin] joins Beta4. The MCP server is an optional, read-only, last step.

**Decided by Ari, December 12, 2026 (build order and drops):**

- **The order** in §5, with three production drops: A (Beta1, Beta2, Beta3, Beta4, Beta5), B (Beta6, Beta7, Beta8) and C (Beta9). This supersedes the December 8 order (richer listings, venue coverage and extraction accuracy first, then the rest in a possible order) and the December 8 note that analytics goes last "so it measures the finished Beta app".
- **Hotfix lane:** a branch off `production`.
- **Beta2 does the whole of DEF-54 in one go**, with no re-baseline run for it.
- **Beta4 is split:** DEF-22 follows Beta8, and lands in Beta9 (the last drop), confirmed by Ari the same day.
- **Beta1 is trimmed** to the items with proven value first.
- **An early forced detail-page pass** at drop B (superseded on December 14, 2026: detail pages are followed on every fetch, so no special pass is needed), and the edit mode behind a feature flag at drop C.
- **The milestone numbers are renumbered to match the order**, as the last step of this scoping (a script-checked, mechanical commit). The new numbers (old to new): 7 to 1, 8 to 2, 9 to 3, 6 to 4, 4 to 5, 1 to 6, 2 to 7, 3 to 8, 5 to 9. A milestone added later takes a decimal, as the alpha did (A2.1, C6.1).

**Decided by Ari, December 12, 2026:**

- **Beta9 is "Show corrections from visitors".** Visitors correct shows, in an edit mode on the show page, and the correction changes nothing until a validation agent has confirmed it against the venue's page. Artists change only through a show correction. Deferred: venue suggestions ([DEF-75: Venue suggestions, checked by an agent]), email identity ([DEF-76: Email identity, verification and contribution history]), direct venue and artist edits ([DEF-77: Direct edits of venues and artists]) and flags ([DEF-78: Visitor flags on shows]). Protection tiers ([DEF-14: Protection tiers and a contributor trust tier]) and a user-facing revert stay out of Beta.
- **A confirmed correction can leave a per-venue hint for the extractor**, written by the agent and approved by an operator first. Gate runs measure the model with hints off.
- **Suggestions are stored in one table with typed header columns and a JSONB of the changed fields.** The pending marking is client-side and clears with the show's `updated_at` or after a few days. A rejected suggestion shows no message.
- **An artist is listed in a metro only with a valid show there**, and an artist replaced by a correction with no other show is assumed invalid.
- Beta5 has no user interface, so Turnstile, anonymous identity, sessions and CSRF ([DEF-48: Authenticating /docs: identity, sessions and CSRF]) and the per-record re-run limit move to Beta9. Beta5 is [Req-SEC-1: the API limits requests per client] to [Req-SEC-5: the site discloses little to the third-party hosts it links to].
- Two cheap rules go into Beta6: same-host links for the detail-page fetch, and the http or https check on Beta6's new URL fields. The shared fetch gate stays in Beta5.
- A security-headers item (referrer policy, image-source rule) is added to Beta5 for the hotlinked posters.
- Beta5 is done when each abuse case has an automated test.

**Decided by Ari, December 11, 2026:**

- Beta8: the gate is the alpha's gated set plus the 11 Beta7 gate venues, and "done" is every gate venue meeting the reworded [Req-EXT-12: extraction accuracy standard] on N consecutive runs. The reworded standard gives artists a small tolerance (at most 1 act in 20, headliner always right), keeps "missing tolerated, wrong never" for every other field, and requires the same lineup from the same page. A show with a weekday that disagrees with its date is held back ([Req-VAL-9: a weekday that disagrees with its date holds the show back]). The sampler is not built. Confidence routing ([DEF-38: Revisiting confidence-based routing]) stays in Beta8 and may end with confidence scores retired.
- Beta6 delivers First Avenue's show times through the detail-page fetch, and Beta7 builds only the iCal part of DEF-30.
- A description is shown whole on the show page and may be cut only on calendar views. A show name is a separate field. The poster is a Beta6 field. Room lists come from the seed file. The details are in the DEF-9 section.
- Not in Beta6: an artist's image (DEF-73) and a toggle for past shows (DEF-18, perhaps v1). Venue onboarding's room detection is DEF-74.
- Core Web Vitals join Beta3 (then the last Beta milestone; Beta3 moved early on December 12, 2026).

**Decided by Ari, December 4, 2026:**

- [DEF-60: Reading the first scheduled fetch's cron run] and [DEF-64: Re-reading Neon's compute hours in mid-December] leave Beta (dated chores, managed on the register's Dated list; nothing in Beta depends on them).
- Richer listings comes **before** extraction accuracy, so accuracy is checked and improved after the new fields exist.
- [PQR1-22: Prompt injection is accepted by design, with one edge remaining] and [PQR1-20: List endpoints are unpaginated and sorted in Python] join Beta5.
- Richer listings is **not** split.
- [DEF-33: Per-act start times on the title-split route] is in Beta6, because it adds a field to the extraction.
- The new Beta6 fields fall under [Req-EXT-12: extraction accuracy standard]'s "other fields" rule (a missed value is tolerated, a wrong one never). Ari: "generally yes", and the accuracy rule itself is to be revisited (December 8, 2026).
- Beta7 and Beta8 swapped: venues are added before the accuracy work, so each venue's accuracy is handled once, at the end (December 8, 2026). A new Beta3 covers usage analytics. Venue submissions from visitors are suggestions the operator reviews, never automatic additions.
- Beta6's requirements are written as rows in `requirements-master.md`, one statement a reader could test, with the design detail kept in this plan (December 7, 2026).
- Beta7's readers, after its venue survey (December 8, 2026): an iCal reader, a DICE venue-page reader and one browser reader, which also has to read the two venues whose listings are pictures.
- Beta4's admin access starts with a simple gate.
- The details of each deferred item are copied into this plan.
- Requirements live in one current document, `docs/arch/requirements-master.md`, with the alpha's frozen in `requirements-initial.md` and every change logged with the old wording quoted.

**Decided December 3, 2026:** [DEF-21: Production run-health monitoring in the admin app] joins Beta ([DEF-22: Review flag and surface for uncertain act splits] and [DEF-23: needs_review queue for reconcile's flagged decisions] build on it); [DEF-5: Rate limiting, and the unused dependencies], [DEF-14: Protection tiers and a contributor trust tier] and [DEF-48: Authenticating /docs: identity, sessions and CSRF] join Beta (the public edit and flag endpoints trigger them).

**Smaller points, both settled (kept here for reference):**

- **[PQR1-14: Model-call timeout and retries are implicit] (model-call timeouts)** is in Beta2 with today's defaults, so behavior does not change, and Beta8, which also changes the worker's model client, tunes them.
- **Revert ([DEF-17: Revert as a user-facing action]) is decided (December 12, 2026):** no user-facing revert in Beta. Visitors no longer write to records directly, and an operator reverts a bad confirmation by hand from the audit trail's previous values. Beta4 can add a tool.

## 7. To be written

- Decisions (`Beta-D…`) and each milestone's own plan file
- Test approach
- Which items are [fill-in] and which are [written]
- Verification

## Plan review

### Round 1

**Reviewer:** Claude Opus 5.5, December 14, 2026. **Author:** Claude Sonnet 5.5.

**Scope, adapted for a build plan.** This file is a build plan, not a milestone plan, so the round reviews the whole Beta scope (§1 to §6) together with the documents it has to agree with: `requirements-master.md` (rows, states, `Built by`, change log), `deferred.md` (Beta horizon and the rows that left it), `data-model-initial.md` (Beta4 and Beta9 additions), `api-contract.md` §2, `arch-initial.md` §5, §7 and §11, `conventions.md` (scopes, glosses), `environments.md` (worker on Railway, feature flags, data state), `notes.md`, `AGENTS.md`, `implementations/beta/beta7-add-venues.md`, and, where the plan leans on them, `c11-go-live.md` ([C11-D8: promotion is one pinned fast-forward], [C11-PR1-1: rollback does not work as written], row 4(a)) and the frontend guide's Anti-patterns table. "Tests come first" is checked as a Beta-wide test approach, which §7 says is not written yet. The `TODO(Ari)` question is answered for the two milestones that name gaps (Beta2 none, Beta3 the event vocabulary): both choices are sound.

**How it was checked.** Read the files above in full or in the sections cited. Read the code the plan makes claims about: `apps/api/agent_worker/reconcile.py` (decision reasons, `match_shows`), `agent_worker/main.py` (`load_venues`), `agent_worker/nodes.py` (fetch, User-Agent), `agent_worker/snapshots.py`, `app/enums.py`, `app/db/models/calendar.py` (`Venue`), `app/db/seed.py`, `app/main.py` (`/health`), `apps/calendar/lib/api.ts`, `apps/calendar/app/_components/remote-image.tsx` and `calendar-grid.tsx`, `apps/calendar/proxy.ts`, `apps/admin/`, `.github/workflows/ci.yml`, `Makefile`, `docs/dev/audit-queries.sql`, `pyproject.toml`. Grepped the repository for every `Beta<n>` outside the plan and compared the renumber commit (`e64c7f3`, dated December 12, 2026, not December 14 as the review prompt said; the plan's own date is right) against its old text. Counted `labell` occurrences and the glosses that contain it. Commands: `python3 scripts/check_glosses.py --strict` gave "definitions with a gloss: 1491 | citations checked: 5159 | problems: 0", exit 0 (run before this round was written); `make designation-check BASE=origin/main` printed nothing, exit 0. Both pass again with this round in place (1524 glossed definitions, 5222 citations, 0 problems). This round's items are written `Beta-PR1-<n>`, scoped, even inside this file: `scripts/check_designations.py` skips only `docs/dev/implementations/` and `docs/dev/issues/`, not this plan, so a bare `PR1-<n>` here fails `make check`. No worktree was needed and none was created; nothing outside this file was changed. The cloud sandbox has no model, no venue sites and no hosted services, so nothing hosted was read: every hosted fact below is marked PLAUSIBLE or taken from the documents.

**Counts:** 2 blockers, 18 should-fix, 13 nits.

**Verdict: proceed after fixes.** Beta1 to Beta4 can go to `/plan-milestone` once their should-fix rows are resolved. Beta5, Beta6, Beta7 and Beta9 should not be planned until Beta-PR1-1 and Beta-PR1-2 are decided, because each one's design depends on the answer. Beta8 can't be planned yet in any case (by design it follows Beta6 and Beta7).

#### Question 1: are the scopes and requirements defined enough to proceed to build?

| Milestone | Ready for `/plan-milestone`? | What it still hides |
|---|---|---|
| Beta1 | **Yes, after fixes.** | The hotfix lane can't apply "the same refusals" (Beta-PR1-6). The CI upgrade job seeds the wrong revision for a drop that carries a chain (Beta-PR1-7). The time window is to be sized "from the measured duration of a run at the new venue count", which won't exist until Drop B, so it needs a provisional value (Beta-PR1-5). The unverified Railway "running" state is planned for correctly: check (b), then fall back to (a). |
| Beta2 | **Yes, after Beta-PR1-15.** | Step B renames text that glosses copy from frozen plans, so either `check_glosses` fails or the frozen records change. The counts in DEF-54 are stale. The [written] marking is right. |
| Beta3 | **Yes.** | The service choice and the Search Console facts are the milestone's own first tasks, and nothing upstream blocks them. The one `TODO(Ari)` gap, the event vocabulary, is where the design weight is. |
| Beta4 | **Yes, after fixes.** | It needs an owner for the venue fetch switch, which the triage in §5 relies on (Beta-PR1-3). It also needs stop checks that cover new venues (Beta-PR1-16), one rule for filing a review item (Beta-PR1-26), and agreed states for [Req-ADM-13: the admin app is served at its own address] and [Req-ADM-14: an MCP server answers admin questions] (Beta-PR1-12). The admin app's tooling (types, tests, `proxy.ts`) isn't mentioned (Beta-PR1-25). |
| Beta5 | **No.** | It is unclear which client a rate limit applies to: the browser never calls the API (Beta-PR1-2). Paginating `/artists` breaks the artist filter (Beta-PR1-13). An image-source allowlist conflicts with posters hotlinked from any host (Beta-PR1-14). |
| Beta6 | **No.** | The drop's rollback rule doesn't cover data written by the new code, and the choice of how a status is stored depends on that rule (Beta-PR1-1). The detail-page hash ignores the prompt (Beta-PR1-8). [Req-SHW-1: cancelled shows displayed with status] conflicts with [Req-ART-11: an artist is listed only with a valid show in the metro] (Beta-PR1-9). It doesn't say how room lists reach production (Beta-PR1-4). The plan itself says the milestone's size is revisited at planning. |
| Beta7 | **Not yet.** | [Req-VEN-11: a venue with no readable calendar is still listed] needs a fetch switch that doesn't exist (Beta-PR1-3). Underground's two DICE pages don't fit one `calendar_url`, and nothing says how 27 venues reach production (Beta-PR1-4). There is no robots or terms policy (Beta-PR1-20). The survey is done, and DEF-72's first step (find the cause) is correctly framed as the milestone's own work. |
| Beta8 | **Not plannable yet, by design.** | The requirements are adequate. N and the time box are set at planning. One sentence is stale (Beta-PR1-10). |
| Beta9 | **No.** | Sessions, CSRF, Turnstile and per-visitor limits all assume a browser that talks to the API (Beta-PR1-2). Hint approval contradicts a read-only Beta4 (Beta-PR1-10). [DEF-22: Review flag and surface for uncertain act splits] has no home (Beta-PR1-11). It also needs the Beta-PR1-9 conflict settled, a privacy notice (Beta-PR1-19) and the first web-readable flag (Beta-PR1-28). |

Beta-wide: the plan has no `Beta-D` decisions, no exit criteria and no test approach (Beta-PR1-17). Milestone plans will need to cite the drop rules, and today they can't.

#### Question 2: do the build plan and the relevant documents agree?

- **Mostly yes, and checked by tool.** `check_glosses --strict` reports 0 problems across 5,159 citations, and `designation-check` passes. Every Beta-horizon row in `deferred.md` (26 rows) appears in §2's "Covers" column, and every milestone's DEF appears in the register's Beta horizon. [DEF-7: Resetting staging's data from production], [DEF-14: Protection tiers and a contributor trust tier] and [DEF-46: Running B6's end-to-end suite against a deployed staging] are correctly Untriaged. The `Built by` numbers in `requirements-master.md` match §2 for every Planned row. `data-model-initial.md` and `api-contract.md` carry the Beta4 and Beta9 additions the plan describes.
- **The renumbering left one mechanical artifact** (Beta-PR1-21: `AGENTS.md` now says "milestones Beta6 to Beta3", which was "Beta1 to Beta9"). It also left several sentences that are false after the renumber, because they described the old order: "the last Beta milestone", "before Beta5's fetch hardening exists", "before Beta4's review queue exists" (Beta-PR1-10, Beta-PR1-22). Code and tests use the right numbers: `labels.py` and `test_labels.py` name the Beta7 survey and Beta8 labels.
- **Requirement states don't match the register in six places** (Beta-PR1-12): the Deferred rows EXT-6, VAL-8, ADM-2 and OPS-6 cite DEFs that sit in the Beta horizon; ADM-13 and ADM-14 are Deferred although Beta4 plans them; and ADM-12 cites [DEF-77: Direct edits of venues and artists], which is about visitor edits.
- **Claims about the code that are wrong:** "a venue is skipped when it has no live calendar URL" (Beta-PR1-3); "the migration-diff check enforces" additivity (Beta-PR1-1); "`boto3` … imported nowhere" (Beta-PR1-24); counts given for `labelled` (Beta-PR1-15).
- **Decisions held only as dated bullets.** §6 is a chronological log, and nothing in it can be cited in scoped form (Beta-PR1-17). "Open points (none decided)" holds a decided item (Beta-PR1-23).

#### Question 3: risks to settle now rather than during a milestone

The two blockers are design questions that change what several milestones build. Beta-PR1-1 is about what a code rollback does to data written by the new code. Beta-PR1-2 is about who "the client" is when the browser never reaches the API. The should-fix rows group into four areas:

- **Operations under the drop model:** Beta-PR1-3 to Beta-PR1-7 and Beta-PR1-16. The venue fetch switch doesn't exist. Nothing says how venues reach production. Run length, cost and storage at 31 venues are never measured before production. The hotfix lane's CI and staging steps are missing. The migration CI job seeds the wrong revision. The stop checks are blind to new venues.
- **Correctness across milestones:** Beta-PR1-8 (a prompt change never reaches unchanged detail pages) and Beta-PR1-9 (cancelled shows link to artist pages that 404).
- **Abuse and privacy once anonymous visitors arrive:** Beta-PR1-2, Beta-PR1-13, Beta-PR1-14, Beta-PR1-19 and Beta-PR1-20.
- **Document integrity:** Beta-PR1-10 to Beta-PR1-12, Beta-PR1-15 and Beta-PR1-17.

#### Question 4: is Beta a minimum viable product for real users?

From the visitor's side, Beta covers finding shows well. It brings 31 venues, richer fields, cancelled shows with a label, ticket links, filters that already exist, and corrections in Drop C. Three gaps would meet a first real user:

- **Must be in Beta.**
  - **Trust and recourse** (Beta-PR1-19). No page says that listings are read from venue sites by an AI each day and can be wrong, and no listing says when it was last checked. Until Drop C there is no way to report an error. There is no privacy notice either, although Drop C adds Turnstile, an anonymous session and `localStorage`, and posters already send each visitor's IP address to venue hosts.
  - **Knowing the data has gone stale** (Beta-PR1-18). If the worker stops, the calendar silently serves old listings, and the operator learns of it only by opening a dashboard.
  - **Recovering one venue without a code change** (Beta-PR1-3).
- **Can wait, with a requirement or register row:**
  - text search, the past-dates toggle and the genre filter ([DEF-18: Past-dates toggle, genre filter and text search on the calendar]);
  - visitor flags ([DEF-78: Visitor flags on shows]);
  - venue suggestions and email identity ([DEF-75: Venue suggestions, checked by an agent], [DEF-76: Email identity, verification and contribution history]);
  - artist images ([DEF-73: Where an artist's image comes from]);
  - event pages ([DEF-15: Event (festival) pages and event rows]);
  - dark mode and offline states ([DEF-57: Frontend test extras: visual snapshots, other browsers, dark mode, offline states]);
  - a metro chooser ([DEF-24: What a URL with no metro slug shows: a metro chooser and GET /metros]).
- **Can wait, not recorded yet:** a check of the calendar's layout and the artist filter at 31 venues on a phone (Beta-PR1-33).

From the operator's side, Beta4 is a good pull-based view and §5's triage is clear. What it lacks is a push signal (Beta-PR1-18), a fetch switch for each venue (Beta-PR1-3), and a known restore window for "restore from Neon's history" (Beta-PR1-5).

#### Findings

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|---|
| Beta-PR1-1 | rollback rule ignores new data | blocker | **The drop rule "every migration is additive, so a code-only rollback works" covers the schema, not the data the new code writes, and nothing enforces even the schema half.** (a) The data half: Beta6 must store "cancelled" and "postponed" for [Req-SHW-1: cancelled shows displayed with status]. If that is a new `show_status` value, the old code can't load those rows: the column is a native Postgres enum mapped to `ShowStatus`, which has only `active` and `removed`. If it is a separate column beside `status = active`, the rolled-back code displays cancelled shows as ordinary ones. Other examples are Beta7's venue rows, which the old code would fetch with the wrong reader (Beta-PR1-4), and Beta9's applied corrections. (b) The schema half: §5 says "The migration-diff check enforces it", but that check is the `--diff-filter=A/M` listing from C11, row 4(a). It finds added and edited migration files and says nothing about whether a migration is additive. **Fix:** record a `Beta-D` decision for each drop: migrations only add (expand-only), and data written by the new code must be readable and correctly interpreted by the previous drop's code. For Beta6 that could mean keeping `status = removed` for cancelled and postponed shows and adding a reason column, which the old code ignores and which still hides them. Each Drop B milestone plan then states what its own rollback leaves behind. Either add a reviewed "additive" checklist line to `make promote` or stop claiming that a check enforces it. | `app/enums.py` (`ShowStatus`: `active`, `removed`; "a native Postgres ENUM"); `data-model-initial.md` §4 (`show_status`); `c11-go-live.md` row 4(a) pre-check, [C11-D8: promotion is one pinned fast-forward], [C11-PR1-1: rollback does not work as written]; §5 "Rules for every drop". CONFIRMED by reading. That the old code fails on an unknown enum value is PLAUSIBLE: SQLAlchemy's enum type raises a lookup error. | Drop B's only fast way back (response 2 in §5) either crashes the API on the first cancelled show or shows cancelled shows as live. This happens on the drop with the largest change. | **Open: Ari's decision.** Lean: Beta6 keeps writing a hidden `status` that the old code already treats as removed, and stores cancelled or postponed in a new additive column, so a rolled-back code reads the old representation safely. Add a data rule to §5 (new code's data must be safe for the previous code, or the rollback names a data step) and a CI check that migrations are additive. |
| Beta-PR1-2 | API cannot see the visitor | blocker | **Every per-client rule in Beta assumes the browser talks to the API, and it never does.** `lib/api.ts` is `server-only`, every route except `/health` needs `X-Api-Secret`, and the calendar forwards no visitor address. So the API only ever sees Vercel's servers, which have no fixed egress address (DEF-48's shared-secret note). [Req-SEC-1: the API limits requests per client] keyed on the caller's address either does nothing or throttles the whole site at once, because crawlers and visitors share Vercel's addresses. Its test ("a request over the limit gets too many requests") passes either way. The same applies to Beta9: [Req-SEC-6: validation runs are limited per show] (the per-visitor part), [Req-SEC-8: anonymous identity without an account] (`arch-initial.md` §7's `SessionMiddleware` is a cookie on the API's domain, and the browser never visits that domain), CSRF, and the visitor address a Turnstile check can send ([Req-SEC-7: anonymous writes need a human check]). **Decide before Beta5 planning:** where a visitor-facing limit lives (Vercel's firewall or `proxy.ts`, or the API keyed on a header the Next.js server forwards and the API trusts only with the shared secret), and where Beta9's anonymous session cookie lives (on the calendar's own host, set by a server action). Then reword SEC-1 (Ari's requirement). | `apps/calendar/lib/api.ts:44` (`import "server-only"`), `:67` (`X-Api-Secret`); `app/main.py` docstring (the guard covers every route but `/health`); a grep for `forwarded`/`x-real-ip` in `apps/calendar/lib`, `proxy.ts` and `app/security.py` finds nothing; [DEF-48: Authenticating /docs: identity, sessions and CSRF] in §3 ("no fixed egress address"). CONFIRMED by reading. The effect on a limiter is PLAUSIBLE. | Beta5 ships a limit that protects nothing, or one that takes the site down under a crawler. Beta9's session and CSRF design is built for a request path that doesn't exist. | **Open: Ari's decision.** Lean: the Next.js server is the API's only client. It forwards the visitor's address and session id in headers that the API accepts only with the shared secret, and verifies Turnstile server-side. Rate limits and sessions key on that address and id. |
| Beta-PR1-3 | no switch to stop fetching a venue | should-fix | **No switch exists to stop fetching one venue, and two plans rely on one.** §5's first response ("Stop fetching that venue … Today a venue is skipped when it has no live calendar URL") is wrong about the code: `load_venues` selects every venue with no filter, and `Venue.calendar_url` is required (`Mapped[str]`). [Req-VEN-11: a venue with no readable calendar is still listed] needs the same switch, or an unreadable venue is fetched and escalates every night and sets off stop checks. **Fix:** decide now on one additive venue-level switch, either a column or a `fetch_strategy` value such as `none`. Give it to Beta4, since Drop B's burn-in needs it, and have Beta7 use it. Correct the sentence about [Req-OPS-1: every venue fetched daily]. | `agent_worker/main.py:95-108`; `app/db/models/calendar.py:117`; §5 "What stopping a drop means" step 1. CONFIRMED. | The first response to a broken reader during Drop B's burn-in becomes a code change or a hand edit of the database. A venue that can't be read adds noise to every run. | **Open: Ari's decision.** Lean: an additive `venue.fetch_enabled` column (default true) that `load_venues` checks, flipped by a command, built in Beta4 because §5's triage and VEN-11 rely on it. Correct the "skipped when it has no live calendar URL" sentence either way. |
| Beta-PR1-4 | how venues reach production | should-fix | **Nothing says how 27 venues, their readers' settings and Beta6's room lists get into production and staging.** The seed only inserts venues that are missing by name and never updates one (so Hook & Ladder's rooms and an existing venue's `fetch_strategy` can't arrive that way). Drop B's checklist has no "seed production" step. A rollback leaves the venue rows behind, so the old code then fetches DICE, iCal and browser venues over plain HTTP. Underground "has two pages, one per room", but a venue has one `calendar_url`. **Fix:** in Beta6's and Beta7's scope, name the route (a data migration, or a seed that upserts by a stable key, run as a checklist step against each environment) and how a venue gets more than one source address. Cover rollback under Beta-PR1-1. | `app/db/seed.py:94-106`; `environments.md` (staging and production hold the same four venues); DEF-71 in §3 ("two pages, one per room"); Beta6 "Room lists go in through the seed file". CONFIRMED by reading. | Drop B is promoted with code for 31 venues and data for 4, or the operator works it out by hand on production. | **Open: Ari's decision.** Lean: an idempotent venue seed command (insert or update by name, from a reviewed data file) run per environment, with a seed step in each drop's checklist. Beta7 owns the venue list; Beta6's room lists use the same command. |
| Beta-PR1-5 | run cost and length never measured | should-fix | **Run length, model spend, worker memory and storage at 31 venues are never measured before production.** Staging has no schedule ([Dep-D9: Cost and cron: persistent dev and staging on Railway, only production scheduled]), so the first full run is Drop B's first production run. Beta1's time window "comes from the measured duration of a run at the new venue count", but Beta1 is built in Drop A. Railway's $10 hard limit is expected to take production's API offline ([DEF-65: What reaching Railway's hard usage limit does]); a Chromium worker, longer runs, and possibly an admin service (Beta4 option B) all push toward it. [DEF-2: Circuit breaker for R2 failures] and [DEF-63: Automated purge of old page snapshots] have triggers the rollout meets and are in no milestone. Response 3 in §5 ("restore from Neon's history") depends on Neon's restore window, which no document records. **Fix:** add to Drop B's checklist one manual all-venue run on staging (`make worker-hosted ENV=staging`) after Beta7 merges, recording duration, memory, DeepInfra spend and R2 bytes. Give Beta1 a provisional window and revisit it at Drop B. Record the Neon restore window in `environments.md`. Ask Ari to decide DEF-2 and DEF-63 before Beta6 planning. | `environments.md` "Starting a run"; §3 Beta1 "The time window stays"; `deferred.md` DEF-2, DEF-63, DEF-65; a grep of `docs/` for "restore window", "history retention" and "PITR" finds nothing. CONFIRMED by reading; the cost effects are PLAUSIBLE. | The first production run at the new scale is also the first measurement. A cost overrun takes the public API down, and the recovery plan rests on a window nobody has checked. | **Open: Ari's decision.** Lean: run the full 31-venue worker once on staging before Drop B (a local or hosted session of Ari's) and record duration, model spend, memory and storage. Until then Beta1 uses a provisional window. |
| Beta-PR1-6 | hotfix lane skips CI and staging | should-fix | **The hotfix lane can't "apply the same refusals".** Staging deploys from `main`, so a commit cut from `production` is never on staging, and "staging serves this commit" can't pass. CI runs on pull requests and on pushes to `main` only, so a hotfix branch has CI only if someone opens a pull request. A hotfix that carries a migration forks Alembic's chain from `main`'s. If the merge back into `main` is a squash, `production` stops being an ancestor of `main`, and the next drop is no longer a fast-forward. **Fix:** state the hotfix rules: a pull request into `production` for CI, no migrations in a hotfix, a merge commit (never a squash) back into `main`, and what replaces the staging check. Settle them as [Req-OPS-4: hotfix lane to production]'s refusals. | `.github/workflows/ci.yml:3-6`; `environments.md` (Railway and Vercel staging deploy from `main`); §3 "The hotfix lane". CONFIRMED by reading. The ruleset's merge settings weren't readable from here (PLAUSIBLE). | The lane meant for security patches ships untested code, or breaks the next fast-forward. | **Open: Ari's decision.** Lean: the hotfix goes through a pull request into `production` so CI runs, the staging check is replaced by CI plus a smoke check on the deployed commit, and `make promote --hotfix` prints which refusals it skips. A migration in a hotfix is refused. |
| Beta-PR1-7 | CI seeds the wrong revision | should-fix | [Req-OPS-5: CI upgrades a populated database] seeds "at the previous revision". A drop carries a chain of migrations, and Drop B carries the largest, so the database should be seeded at **production's** revision (read from `origin/production`) and upgraded through the whole chain. Seeding one revision back exercises only the last migration. | §3 DEF-8 part 3; Beta1 "Done means" (3); §5 "a rehearsal of the whole migration chain". CONFIRMED by reading. | A migration in the middle of the chain that breaks on populated data passes CI and is first seen in the rehearsal or on production. | **Fixed.** [Req-OPS-5: CI upgrades a populated database] now seeds at production's current revision (read from `origin/production`) and upgrades through every migration the branch adds (edited in place, LOG-15), and §3 DEF-8 part 3 says the same. |
| Beta-PR1-8 | detail-page skip ignores the prompt | should-fix | **The detail-page skip is keyed on the page's text alone**, so Beta8's prompt fixes, Beta6's own later fixes and Beta9's approved hints never reach a detail page whose text hasn't changed. That covers most upcoming shows, for weeks. **Fix:** the skip key includes a prompt and schema version and the venue's approved-hint set, and a change to any of them re-reads that venue's pages once. Write this into [Req-EXT-21: a listing's detail page followed for richer fields] or Beta6's plan. | §3 DEF-39 "The cost stays tied to change"; [Req-EXT-26: a confirmed correction can leave the extractor a hint]. PLAUSIBLE (reasoned from the design). | Accuracy work measured on fixtures doesn't show up in production. A confirmed hint appears to do nothing. | **Open: Ari's decision.** Lean: the skip key is the page text hash plus a prompt and schema version and the venue's approved-hint set, so a prompt change re-reads every detail page once (a cost the milestone plan estimates). |
| Beta-PR1-9 | cancelled shows link to hidden artists | should-fix | [Req-SHW-1: cancelled shows displayed with status] (Beta6) shows cancelled and postponed shows everywhere, with their artists linked. [Req-ART-11: an artist is listed only with a valid show in the metro] (Beta9) defines a valid show as "not cancelled, postponed or removed", and every other artist's page answers "not found". An artist whose only show is cancelled is then linked from a visible show to a 404. **Fix:** Ari decides one of three: cancelled shows count as valid for ART-11, or a cancelled show's artists are not linked, or ART-11 changes. | `requirements-master.md` SHW-1 and ART-11; `api-contract.md` "Beta9 changes" (2). CONFIRMED by reading. | Broken links on the shows a visitor is most likely to check. | **Open: Ari's decision.** Lean: for [Req-ART-11: an artist is listed only with a valid show in the metro], a cancelled or postponed show still counts as valid (it is shown), and only a removed one does not. Reword ART-11 and the contract note to match. |
| Beta-PR1-10 | hint approval and stale order text | should-fix | **Hint approval contradicts Beta4, and three sentences still describe the old order.** Dependency 8 says "No approval-by-command workaround is needed". But Beta4's review list "displays and nothing more", and editing from the admin app is deferred ([Req-ADM-9: the admin app lists items that need review], [Req-ADM-12: admin can edit records]), so approving a hint needs either a command or a write action that no requirement covers. Beta9 still reads "Until Beta4 gives the operator a screen, approval is a command or an MCP tool" and "Where an unsettled suggestion waits before Beta4's queue exists", and Beta8 reads "who sees the warning before Beta4's review queue exists". All three were written when Beta4 came later. **Fix:** decide whether Beta9 adds one admin write (approve or disable a hint), with an ADM requirement, or whether approval stays a command. Then rewrite the three sentences and dependency 8. | §3 Beta9 "Venue hints" and "For the milestone plan to settle"; §3 Beta8 DEF-67 "Fault 4's fix"; §4 dependency 8. CONFIRMED. | Beta9 is planned against a screen that can't approve anything. | **Open: Ari's decision.** Lean: hint approval stays a command in Beta9 (no admin write, since editing is deferred), and I then rewrite dependency 8 and the three stale sentences. |
| Beta-PR1-11 | DEF-22 has no home in Beta9 | should-fix | [DEF-22: Review flag and surface for uncertain act splits] is in Beta9 according to §2 and §5, but its detail sits under Beta4's heading. Beta9's "In Beta9" list leaves it out, and no Planned requirement covers it: [Req-VAL-8: a failed show is never silently dropped] is Deferred and cites it. **Fix:** move the section under Beta9, add it to Beta9's list, and add a Planned requirement row (or make VAL-8 Planned for the part that is built). | §3 Beta4 "DEF-22 — …"; Beta9 "In Beta9"; `requirements-master.md` VAL-8; `data-model-initial.md` (`uncertain_split` kind). CONFIRMED. | The item is easy to drop from Beta9's plan, and nothing would show that it's missing. | **Fixed in part.** The DEF-22 section now sits under Beta9, and Beta9's "In Beta9" list names it. **Open:** whether VAL-8 becomes Planned for the part Beta9 builds, which is decided with Beta-PR1-12. |
| Beta-PR1-12 | requirement states and the register disagree | should-fix | **Requirement states and the register disagree.** (a) [Req-ADM-13: the admin app is served at its own address] and [Req-ADM-14: an MCP server answers admin questions] are `Deferred`, with an empty `Built by`, while Beta4 plans them as conditional steps 2 and 3. (b) The Deferred rows [Req-EXT-6: read as far ahead as the page goes], VAL-8, [Req-ADM-2: admin can re-run a specific attempt] and [Req-OPS-6: promotion workflow with approval] cite DEF-31, DEF-22 and DEF-23, DEF-20 and DEF-8, all of which sit in the register's **Beta** horizon. The register says "in Beta" for work that is deferred. (c) ADM-12 (admin edits) cites [DEF-77: Direct edits of venues and artists], whose item is a *visitor* editing, so admin editing has no register row. **Fix:** split those DEF rows, as was done for DEF-51, or add new DEF rows for the deferred parts. Give ADM-13 and ADM-14 a state that matches the plan, for example Planned (conditional) for Beta4, or keep Deferred and drop them from Beta4's table. | `requirements-master.md` §3 (ADM, EXT, VAL, OPS); `deferred.md` "Beta" and DEF-77. CONFIRMED. | The two documents meant to answer "what is deferred?" give different answers. | **Open: Ari's decision.** Lean: make ADM-13 and ADM-14 Planned (conditional) for Beta4, and split the DEF rows whose items are partly built, as was done for DEF-51. Do it as one small register pass once you agree. |
| Beta-PR1-13 | paging /artists breaks the filter | should-fix | [Req-SEC-4: list endpoints are bounded] makes "the artist list paginated", but `/artists` also feeds the calendar's artist filter, a multi-select that loads every artist. At 31 venues the artist table grows by hundreds a month. **Fix:** before Beta5 planning, decide where the filter gets its artists (for example a bounded search endpoint for typeahead), and note the contract change in `api-contract.md` §2, which still says "Pagination. None". | `api-contract.md` §2 (`/artists` serves "the calendar's artist filter"; "Pagination. None"); §3 PQR1-20. CONFIRMED by reading. | Beta5 either breaks the filter or leaves the unbounded list in place under another name. | **Open: Ari's decision.** Lean: the artist filter gets a bounded search (type-ahead) endpoint, and `/artists` is paged for everything else. |
| Beta-PR1-14 | image allowlist versus hotlinked posters | should-fix | [Req-SEC-5: the site discloses little to the third-party hosts it links to] asks for "images only from where it means to", but posters are hotlinked from hosts that can't be listed: each venue, its CDN, DICE. `RemoteImage` already sends `referrerPolicy="no-referrer"`, and its docstring says the remote hosts "can't be enumerated". An `img-src` allowlist would silently blank posters from every new venue, and `img-src https:` adds little. **Fix:** say what the image rule is meant to stop, and record that the referrer half is already built. | `apps/calendar/app/_components/remote-image.tsx:9-12, 51`; §3 Beta5 "Security headers". CONFIRMED. | Posters disappear without an error, or the requirement is met in name only. | **Open: Ari's decision.** Lean: reword [Req-SEC-5: the site discloses little to the third-party hosts it links to] to what can be done (no-referrer, https images only), and drop the allowlist unless posters are later copied to our own storage. |
| Beta-PR1-15 | step B breaks frozen glosses | should-fix | **Beta2 step B can't both rename prose and keep frozen records.** Glosses that contain "labelling" or "labelled" are defined in frozen plans and cited across the repository: [A2.1-D11: hand-labelling the gated pages] (9 citations), [A2.1-D5: labelling conventions for acts] (7), [C7-CR1-5: labelled spelling in new prose] (1). `check_glosses --strict` needs an exact match, so renaming the citations without the definitions fails it, and renaming the definitions edits frozen records, which "keep their wording". Decide which, or exempt glosses. The counts are also stale: about 451 occurrences outside the frontend and the baselines (the plan says 558 in 57 files), and **twelve** committed baseline files with the old key (`c5-*`, `c6-*`, `c7-*`), not "four … 165 occurrences". Reading both keys covers all of them, but the done-means and the rename check should name the real set. | `grep -rIo labell` (excluding `node_modules`, `.git`, `.venv`, `__pycache__`); `docs/dev/eval-baselines/`; `conventions.md` "Glosses". CONFIRMED. | Commit 1 of a [written] milestone fails `make check`, or quietly rewrites frozen documents. | **Open: Ari's decision.** Lean: rename in the frozen plans too, as spelling-only edits noted as such, with `check_glosses` confirming definitions and citations still match. Correct the counts in DEF-54 when the milestone is planned. |
| Beta-PR1-16 | stop checks miss new venues | should-fix | **Drop B's stop checks are blind to exactly the venues most likely to fail.** Checks 2 and 3 compare a venue with its own history, and the 27 new venues have none. That leaves "a run did not finish" as their only check. **Fix:** add a check for a venue in its first runs: no shows, escalated, or failed on its first run. [Req-ADM-10: the admin app shows the drop stop checks] should name it. | §3 Beta4 "Drop stop checks" 1 to 4. CONFIRMED by reading. | A new reader that returns nothing passes the burn-in, and Ari's visual checks become the only safety net. | **Open: Ari's decision.** Lean: add a first-runs check (a new venue with no shows, escalated, or failed on any of its first runs) to the draft stop checks. |
| Beta-PR1-17 | no decisions, exit criteria or test approach | should-fix | **Milestone plans have nothing to cite, and Beta has no exit criteria.** §6 holds the decisions as dated bullets, with no `Beta-D` IDs, so a milestone plan or a code comment can't cite "every migration in a drop is additive", "a drop is one pinned fast-forward" or the hotfix lane in scoped form, as `AGENTS.md` requires. Beta also has no definition of done comparable to the alpha's §2. What does "ready to start production usage" mean, and when may the site be announced? §7 also lists the test approach as unwritten. Build plan §3, "tests come first", is the bar each milestone plan is reviewed against. **Fix:** before the first `/plan-milestone`, give `Beta-D` IDs to the decisions milestones depend on, and write a short Beta exit list and a Beta-wide test approach. That approach covers migration tests on a populated database, the `data-track` test, accessibility for the admin app, and abuse-case tests. | §6; §7; `AGENTS.md` "Cross-references carry a scope", "Implementation plans". CONFIRMED. | Each milestone re-derives the drop rules in its own words, and nobody can say when Beta is finished. | **Open: Ari's decision.** Lean: one pass after your decisions: a `Beta-D` list for the drop rules, exit criteria for each drop, and a Beta-wide test approach. |
| Beta-PR1-18 | no push alert for a failed run | should-fix | **MVP gap for the operator: nothing pushes when the daily run fails or doesn't run.** Beta4 is pull-only ("Not in this milestone: … push alerts"), and the open point leaves the notification channel undecided. A stalled worker leaves the public calendar quietly stale. **Fix:** put one push signal in Beta: Railway's failed-cron notification, if the hosting check in Beta4 finds one, or a dead-man's-switch ping at the end of a run, plus an outside uptime check on `msp.pebblebeats.com`. | §3 Beta4 "Not in this milestone" and "Open points"; [DEF-21: Production run-health monitoring in the admin app] ("Nothing is pushed"). CONFIRMED by reading. | Visitors see removed or moved shows as current until the operator happens to look. | **Open: Ari's decision.** Lean: one push signal in Beta4: a stale-data attention flag plus a notification when the daily run fails or does not start. The channel is your choice. |
| Beta-PR1-19 | visitor trust, recourse and privacy | should-fix | **MVP gap for visitors: no trust cues, no recourse and no privacy notice.** The calendar has no About or "how this works" page saying that listings are read by an AI from venue sites each day and may be wrong. No listing says when it was last checked, and there is no way to report an error before Drop C. There is also no privacy notice, although Drop C adds Turnstile (Cloudflare processes the visitor), an anonymous session and `localStorage`, and posters already show each visitor's IP address to venue hosts (`RemoteImage`'s "accepted costs"). [Req-ANL-4: analytics privacy stance] covers analytics only. None of these has a requirement. **Fix:** Ari decides which belong in Beta. The suggestion: an About page with the disclaimer and a contact address, and a "last checked" time on the show page in Drop A or B, and a privacy page before Drop C. | Route list under `apps/calendar/app/` (no about, privacy or contact route); `remote-image.tsx:27-30`. CONFIRMED by reading. | A first user who meets a wrong listing has no way to tell how far to trust the site, or to tell anyone. | **Open: Ari's decision.** Lean: an About page, a per-venue "last checked" time and a contact link in Beta6, and a short privacy notice in Beta5 (posters send visitors' addresses to venue hosts). |
| Beta-PR1-20 | no robots or terms policy | should-fix | **No requirement covers honoring `robots.txt` or a site's terms**, and the fetcher checks neither: it sends an identifying User-Agent, and that is all. Beta6 multiplies requests per site (the plan's illustrative scale is about 900 detail fetches a night), Beta7 adds a browser reader, and DICE's terms of use were not read. **Fix:** Ari states the policy (honor `robots.txt`? read the terms of platform readers?) before Beta6 and Beta7 planning, as a requirement row. | `agent_worker/nodes.py:71-79`; §3 DEF-39 "Pacing"; DEF-71 "Its terms of use were not read". CONFIRMED by reading; the legal exposure is PLAUSIBLE. | A venue or a platform blocks the worker, or objects, after the public launch. | **Open: Ari's decision.** Lean: a requirement to honor `robots.txt` and keep the identifying User-Agent, and a robots and terms note per venue in Beta7's survey before it is added. DICE's terms are read first. |
| Beta-PR1-21 | renumber artifact in AGENTS.md | nit | `AGENTS.md` "Current phase" reads "milestones Beta6 to Beta3", a mechanical artifact of the renumber: it was "Beta1 to Beta9". | `git show e64c7f3 -- AGENTS.md`; `AGENTS.md:130-131`. CONFIRMED. | The first thing every session reads gives a nonsense range. | **Fixed.** `AGENTS.md` now says "milestones Beta1 to Beta9". |
| Beta-PR1-22 | sentences false after the reorder | nit | **Dated sentences that the renumber made false.** §6 December 11: "Core Web Vitals join Beta3, the last Beta milestone" (Beta3 is now third). `requirements-master.md` [Req-LOG-7: the detail-page fetch follows only same-host links], Why column: "arrives in Beta6, before Beta5's fetch hardening exists" (Beta5 now comes first). §4 dependency 11: "The renumbering … is done in the same quiet window" (it was done on December 12). §2's note promises that dated sentences "read in the new numbers", which makes these read as current facts. | §6; `requirements-master.md` §4; §4. CONFIRMED. | A reader trusts a false ordering claim. | **Fixed.** The December 11 bullet, the dependency 11 sentence and the Why column of LOG-7 are reworded to be true under the new order. |
| Beta-PR1-23 | stale headers and counts | nit | **Stale headers and counts.** The plan's Date line says December 12, though it has December 14 decisions. `requirements-master.md`'s Date line says December 7, though LOG-13 and LOG-14 are dated December 14. §1 says "groups the 25 rows" (the register's Beta horizon now has 26). §6 "Open points (none decided)" holds the decided DEF-17 item. | Headers; `deferred.md` "Beta". CONFIRMED. | Minor confusion. | **Fixed.** The plan's and the requirements document's Date lines read December 14, 2026; §1 says 26 rows (the register's Beta table has 26); the "none decided" heading is now "Smaller points, both settled". |
| Beta-PR1-24 | false claim that boto3 is unused | nit | The [PQR1-8: Declared but unused runtime dependencies] text says "`boto3`, `resend`, `slowapi` and `playwright` … are imported nowhere". `boto3` has been imported since C9, for the Cloudflare R2 snapshots. The [PQR1-21: The fetch trusts venue.calendar_url completely] text cites `agent_worker/nodes.py:140-148` for the file read, which now sits at about lines 147-175. | `agent_worker/snapshots.py:39`; `nodes.py`. CONFIRMED. | Beta5 "removes an unused dependency" and breaks snapshots. Tests would catch it, but the plan invites the mistake. | **Fixed.** The text says `boto3` is used (`agent_worker/snapshots.py`) and stays; a grep confirmed that `resend`, `slowapi` and `playwright` are imported nowhere. The stale line range is replaced by the function name. |
| Beta-PR1-25 | admin app tooling unplanned | nit | **The admin app's tooling isn't planned.** The plan says "password in middleware", but in Next.js 16 that file is `proxy.ts` (the frontend guide's Anti-patterns table). It cites "the frontend guide for `apps/admin`", which doesn't exist (no `apps/admin/AGENTS.md`). `make types` writes only `apps/calendar/lib/api-types.ts`. `apps/admin` has no test setup, although Beta4's done-means asks for rendering and colour-and-word tests. | `docs/references/nextjs-style-guide.md:419, 633`; `apps/admin/` listing; `Makefile:170-173`. CONFIRMED. | Beta4's plan starts from wrong names and an unstated tooling cost. | **Fixed.** Wording now says `proxy.ts`, and a Tooling paragraph under Beta4's done-means lists the missing guide, types and test setup for the milestone plan to cost. |
| Beta-PR1-26 | review-item filing rule contradicts itself | nit | Beta4's done-means (5) fills the review list "once per show and run", which files the same show again every night. The open point and `data-model-initial.md` want one item per show while it is open. Pick one. | §3 Beta4 "Done means" (5) and "Open points"; `data-model-initial.md` "Beta4 additions". CONFIRMED. | The test pins the behavior the design rejects. | **Fixed.** Done-means (5) now says one item per show while it is open, as the open point and `data-model-initial.md` say. |
| Beta-PR1-27 | when admission_options is built | nit | The DEF-9 field table says "add `show.admission_text` first and `show.admission_options` later", while the December 7 decision puts both in Beta6 ([Req-SHW-16: pricing shown as tiers] is Planned for Beta6). Say "both in Beta6, text first". | §3 DEF-9 table and "Decided December 7". CONFIRMED. | "Later" reads as after Beta. | **Fixed.** The DEF-9 table says both columns are in Beta6, text first. |
| Beta-PR1-28 | first web flag needs DEF-45 | nit | Drop C's edit-mode flag is the first web-readable feature flag, which is the trigger for [DEF-45: Vercel's treatment of the FLAG_* wildcard in turbo.json]. Beta9 doesn't mention it. | `deferred.md` DEF-45; §5 "Drop C". CONFIRMED. | The flag may not reach the Vercel build as expected on the day writes are switched on. | **Fixed.** Beta9 names DEF-45 as the check to make before writes are switched on, and DEF-45's trigger in the register names Beta9's flag. |
| Beta-PR1-29 | contract notes missing for Beta5, Beta6 | nit | `api-contract.md` has "Beta4 changes" and "Beta9 changes" notes but none for Beta5 (pagination, length caps) or Beta6 (new fields, show status). Those two change the public contract the most. | `api-contract.md` §2. CONFIRMED. | Planners read an incomplete map of what changes. | **Fixed.** `api-contract.md` has "Beta5 changes" and "Beta6 changes" paragraphs (planned). They name the changes and leave the shapes to the milestone plans, and point at Beta-PR1-1 and Beta-PR1-13 for the two undecided parts. |
| Beta-PR1-30 | env proof can't know later secrets | nit | Beta1's `make verify-env` "checks the secrets each drop adds" (the admin secret, basic auth, Turnstile), but those secrets don't exist when Beta1 is built. Say that Beta4 and Beta9 extend it, and put that in their plans. | §3 DEF-8 part 2. CONFIRMED by reading. | The check silently doesn't cover Drop A's new secrets. | **Fixed.** `make verify-env` reads a list of a drop's secrets in Beta1; Beta4 and Beta9 each add theirs in their own plans. |
| Beta-PR1-31 | Lighthouse baseline at 4 venues | nit | Drop B's Lighthouse check "against Beta3's baseline" compares a 4-venue page with a 31-venue page. Compare by page type, and expect page weight to grow with the number of shows, not only with posters. | §5 "Checklist"; §3 Beta3 "The baseline". PLAUSIBLE. | A regression that comes from scale is blamed on posters, or the other way round. | **Fixed.** The Drop B Lighthouse check is compared page type by page type, with the expected growth in page weight stated. |
| Beta-PR1-32 | skip unchanged calendar pages too | nit | A suggestion for Beta8: the same "skip the model when the text is unchanged" rule applied to calendar pages would remove DEF-67's fault 2 (lineups that flip between runs) on quiet nights and cut model spend. The skip key would follow Beta-PR1-8's rule. | §3 DEF-67 fault 2; DEF-39. PLAUSIBLE. | None if ignored. It is a cheap stability lever. | **Fixed (recorded, not adopted).** Added to Beta8's fault 2 as a lever to weigh at planning, with the skip-key rule from Beta-PR1-8. |
| Beta-PR1-33 | calendar layout at 31 venues | nit | MVP, can wait: no milestone checks the calendar at the new scale. A row lists the venues that have a show that date, so a busy Friday may hold about 20 columns, and the artist multi-select grows into the thousands (Beta-PR1-13). Ask Beta6's UX proposal to check a phone-width Friday at 31 venues. | `apps/calendar/app/_components/calendar-grid.tsx:17` (B3-D1 and B3-D2: "a row lists only the venues with a show that date"). PLAUSIBLE. | The home page gets hard to scan on a phone after Drop B. | **Fixed.** Added to Beta6's list: the design proposal checks a phone-width Friday at 31 venues. |

**Resolution of round 1 (December 14, 2026, Claude Sonnet 5.5).** 15 rows are resolved: Beta-PR1-7, 21 to 33, and Beta-PR1-11 in part. **18 rows are open for Ari's decision** (Beta-PR1-1 to 6, 8 to 10, 12 to 20), each with a lean in its Resolution cell, and the 2 blockers are among them. Because several decisions change what milestones build, no second round is started here.

Rejected: none.
