# Beta4 — Run health and review queues (Admin)

**Status:** Awaiting approval
**Date:** December 23, 2026
**Author model:** Claude Sonnet 5.6
**Reviewer model:** Claude Opus 5.6 (plan review round 1, December 23, 2026)
**Spec:** `docs/dev/beta-build-plan.md` §3 "Beta4 — Run health and review queues (Admin)" (its "Done means" and open points), §4 dependencies 5, 6 and 13, §5 (Drop A, "What stopping a drop means"), §6 (accessibility and environment-proof rows); `docs/arch/requirements-master.md` (Req-ADM-1 to Req-ADM-17, Req-SEC-4); `docs/arch/data-model-initial.md` ("Beta4 additions"); `docs/dev/api-contract.md` ("Beta4 changes"); `docs/dev/audit-queries.sql`; `docs/references/fastapi-style-guide.md`, `docs/references/nextjs-style-guide.md`; `apps/api/AGENTS.md`

**Designations.** Inside this plan the decisions are D1 to D17, the fill-in key points K1 to K3, the unverified outside facts U1 to U3 and the test rows T1 to T14, all written bare. Everywhere else (code, tests, comments, other documents) the scoped form is the only one allowed, because the build step copies from this file: `Beta4-D2`, `Beta4-K1`, `Beta4-U1`, `Beta4-T8`. Review items are `Beta4-PR<round>-<n>` and `Beta4-CR<round>-<n>` (`docs/dev/conventions.md`).

## Context

The production worker runs daily at 10:00 UTC and tells nobody how it went. The evidence is there (`agent_run`, `audit_log`), but reading it takes SQL. Beta4 adds a read-only dashboard, a review list, drop stop checks and one email when the daily run fails or does not happen. It is built before the venue rollout so there is something to watch it with.

### What exists today (read from the repo, December 23, 2026)

| Piece | State | What it means for this plan |
|---|---|---|
| `apps/admin` | Untouched Next.js 16 template. No Tailwind, no tests, no `lib/`, no `AGENTS.md`. Dev port 3001. | All tooling is new (step 8). |
| `agent_run` | One row **per venue** per run. No status column and no id that groups one night's venues. | "A day" and a run's status are derived (D1, K2). |
| `audit_log` | Step rows (fetch, extract, validate, reconcile, commit, escalate) and one row per show written, with outcome, `detail.reconcile_reason`, both snapshots. | Nothing new has to be recorded for the change list. |
| Removal-by-absence wording | `"absent from the page"` (`reconcile.build_plan`). `cancelled` and `postponed` removals carry the status as the reason. Others: `new show`, `details changed`, `reappeared`. | Confirms the open point; K1 reads these. |
| Snapshots | `lineup` holds artist **ids** only. | Names need a join to `artist`. |
| `needs_review` | In the reconcile summary (no show id for an insert) and on the commit row (id, but only for writes). `CommitResult` does not return written ids. | Filing reads both (step 6). |
| Escalations | `run_all` counts infrastructure errors and commit failures, **not** escalations. | The email rule needs its own count (D9). |
| `/admin/` routes | None. The public routes share one guard, `require_shared_secret`. | A second router with its own guard (D4). |
| Production | Moves only at Drop A, after Beta5. | Affects done-means (9): see D12. |

### What Beta4 delivers

| # | Deliverable | Requirement |
|---|---|---|
| 1 | Read-only `/admin/` endpoints behind their own secret, bounded and filtered on the API | Req-ADM-4, Req-ADM-17, Req-SEC-4 |
| 2 | Admin app: password, chart, venue table, change list, attention flags, run and show pages, review list, stop checks | Req-ADM-2 (stays deferred), Req-ADM-3, 5 to 10, 15, 17 |
| 3 | `review_item` table, filled by the worker from `needs_review` | Req-ADM-9 |
| 4 | A heartbeat ping from the scheduled run, so an outside service can email | Req-ADM-16 |

### What Beta4 is not

- No edit from the dashboard, no weekly digest, no other push alert.
- **No MCP server.** The build plan says it is decided after the dashboard exists; at sign-off Ari either opens a follow-up or Req-ADM-14 is marked Deferred.
- **No deploy of the admin app.** Step 2 of the build plan is conditional on a feasibility check, which is Ari's (step 12). The app is built so it can be deployed.
- No change to `apps/calendar` pages.

## Decisions

### Decisions for the user / reviewer

Each carries my recommendation; the plan proceeds on it.

| # | Gloss | Question | Options | Recommendation |
|---|---|---|---|---|
| D10 | Beta4 does not wait for Beta3 | Can Beta4 be built before Beta3 is merged? | (a) Yes. (b) Wait for Beta3. | **(a)**. The build plan §4 lists no dependency. Beta3 changes `apps/calendar` and `packages/ui` with no Python or schema change; Beta4 changes `apps/api` and `apps/admin`. Shared files are `Makefile`, `turbo.json`, `environments.md`, the end-to-end setup and the build plan's pointers; all are additive merges. Conditions: whichever merges second merges `main` in first, and Beta4 touches no calendar page. |
| D11 | email comes from a heartbeat service | Who sends the email? | (a) The worker pings an outside dead-man service (healthchecks.io free plan, U1), which emails on a `/fail` ping or a missing one. (b) The worker sends through `resend` and a second thing detects a missing run. (c) The host's cron notice (not found to exist; `environments.md` only records that `railway cron list` can't see manual runs). | **(a)**. One mechanism covers a failed run, a crash, a config error and a run that never started, with no email code. **It departs from Req-ADM-16's wording:** the admin address is set in that service's account, not in an environment variable. It is still not in the repository. If (a), the requirement row changes and gets a change-log entry at sign-off. |
| D12 | sign-off reads the production database through a local API | Done-means (9) says "pointed at the production API", but production has no `/admin/` routes until Drop A. | (a) Run the API on the operator's machine against production's database, look at the real runs, and repeat against the production API at Drop A. (b) Point at staging only. (c) Promote early. | **(a), with a new read-only database role** (`admin_reader_prod`, `SELECT` only; a few lines of SQL for you to run once). Overriding `DATABASE_URL` alone is refused at start-up; the full command is under "The D12 command". Without the new role it has to use the worker's or API's read-write role, since `promote_reader` sees three columns and its name fails the check. The `review_item` table is not on production before Drop A, so the review page is expected to show its error there. |
| D13 | two pull requests | One PR or two? Beta4 is large: a new app's tooling, about ten endpoints and fifteen requirement rows. | (a) Two: steps 1 to 7 (API, table, worker), then 8 to 11 (app). (b) One. | **(a)**, both on this milestone. It departs from "one milestone per branch" only in that the branch is reused after the first merge. |
| D14 | snapshot storage is a line on the attention page | The open point on a storage line. | (a) Show total distinct snapshot bytes and flag at 8 GB of the free 10 GB. (b) Leave it out. | **(a)**. The bytes are already in the fetch rows, and the venue rollout is what would reach the limit. |
| D15 | stop check numbers | Numbers for K2 | See the table under K2. | Approve as drafted, tune after Drop B's burn-in. |
| D16 | a returned show is its own word | A removed show that comes back is stored as an update with reason `reappeared`. What does the change list call it? | (a) "Returned", a sixth word, stacked in the chart. (b) "Update". (c) "Addition". | **(a)**. It makes the remove-then-return pair you described visible at a glance. Req-ADM-5 and 7 list five words, so their rows get the sixth at sign-off. |

### Decisions made in the plan (reviewer, please challenge)

**D1. A day is the metro-local date a run started.**
**Gloss:** a day is the metro-local start date
There is no batch id. Rows are grouped by the date of `started_at` in the venue's metro time zone. A venue's "found" for a day is from its **latest** run that day; changes are summed over **all** that day's runs, because each really changed the calendar. No migration adds a batch id: history before Beta4 would not have one.

**D2. "Found" is extracted listings minus excluded ones.**
**Gloss:** found means extracted minus excluded
From the last attempt: extract row `detail.shows` minus validate row `detail.excluded`, when that attempt's verdict is `passed` **or** `confirmed_empty` (a page that lists nothing is a real result: found 0). With a `failed` verdict the venue's found is null and shows as "no result", not 0. `detail.shows` itself is absent only when extraction failed; a run that escalated on validation has the count, and it is still not used.

**D3. A run page covers one venue's run; the "daily run" is a filtered list.**
**Gloss:** the daily run is a date-filtered run list
Req-ADM-17's "each run's venue results" is served by the run list filtered to one date; a chart bar links to `/runs?date=…`.

**D4. Admin routes get their own router and guard, closed when unset.**
**Gloss:** admin routes fail closed
`require_admin_secret` reads header `X-Admin-Secret` against `ADMIN_API_SECRET`, reusing `check_shared_secret`. The router is included on the app, not inside `protected`, so the public secret neither helps nor is needed. Unset means 401 **everywhere, including local**. A hosted start refuses an admin secret that is shorter than 32 characters or equal to `API_SHARED_SECRET`, but does not require one, so the Drop A deploy cannot fail on a missing variable. `ADMIN_API_SECRET` and `HEARTBEAT_URL` are `SecretStr` settings and join the blank-means-unset validator.

**D5. Every list takes `q`, `page` and `page_size`; ranges are bounded.**
**Gloss:** admin lists are bounded and filtered on the API
Date range at most 92 days (default the last 30); `page_size` default 50, maximum 100; `q` at most 100 characters, a case-folded substring over the row's visible text. Filter in Python, then page, as the repo orders in Python. Envelope `{items, total, page, page_size}`, shaped so Beta5 can reuse it.

**D6. The admin app gets its own generated types.**
**Gloss:** admin types are generated too
`make types` also writes `apps/admin/lib/api-types.ts` from the same `openapi.json`, and `contract-check` compares it.

**D7. Review items are filed by the worker, after the writes.**
**Gloss:** the worker files review items after commit
A `ReviewQueue` on `WorkerContext`, with a do-nothing default like `snapshots`, so the eval harness and existing tests are unchanged. Filing runs in `trace.audited`'s commit step, after `write_plan` and before the summary row. A filing error therefore fails the venue's run loudly, and the run shows as unfinished; the show writes, already committed with their audit rows, stand. A show whose write failed, or with no id, files nothing; the attention flags cover it.

**D8. A run is "never finished" after 3 hours.**
**Gloss:** unfinished means three hours
The same figure as `STALE_AFTER` in `scripts/run_state.py`. A run closed with neither a commit summary row nor an escalate row is "crashed" (`run_venue` closes runs in a `finally`).

**D9. The run "failed" for email when any venue failed, or every venue escalated.**
**Gloss:** what counts as a failed daily run
One venue escalating is normal and belongs on the dashboard. `run_all` returns a small summary (failed, escalated, total) in place of an int. A ping that cannot be sent is logged and never changes the exit code. Only a `scheduled` run that was not skipped pings, and only when `HEARTBEAT_URL` is set (production only).

**D17. The stop checks judge the latest day whose run is due.**
**Gloss:** the checks judge the latest day a run is due
The clock is `app.clock.get_now`, so the end-to-end job can freeze it. A day's run is **due** at 13:00 UTC (the 10:00 UTC schedule plus D8's three hours). The judged day is today once that has passed, otherwise yesterday; a run still going inside its three hours is ignored. Check 1 fails when the judged day has **no scheduled run**, so a stopped worker cannot leave the board green, and a manual `--venue` run does not count as the day's run. Checks 2, 3 and 5 judge each venue on its own latest finished run, whatever started it; check 4 counts the judged day. On a laptop or staging, where nothing is scheduled, check 1 fails by design and says why.

## Unverified outside facts

| # | Fact | Why unverified | Check |
|---|---|---|---|
| U1 | healthchecks.io free plan: 20 checks, email alerts, `/fail` endpoint, period plus grace | Web search only; the site was not opened from this session | Ari, when creating the check (step 12) |
| U2 | An explicit `admin.pebblebeats.com` on a second Vercel project wins over the calendar project's wildcard | No Vercel document found states it | Feasibility check: attach both |
| U3 | Hobby allows a second project with a custom domain | No limit found, which is not the same as allowed | Feasibility check |

## Test approach (written first, watched fail, then made green)

**Test data.** `app/testing/sample_runs.py` adds `agent_run` and `audit_log` rows over the existing sample world (`sample_data.py` itself is unchanged): a clean day, an updated, cancelled, postponed, absent-removed and returned show, an escalated venue, a crashed run, a withheld removal, a `needs_review` pair, a commit failure and a day with no run. Because hand-written rows could drift from what the worker writes, T1 checks them against the real writer.

| # | Test (where) | Proves | Done means |
|---|---|---|---|
| T1 | `agent_worker/tests/test_admin_reads_real_runs.py` | The real `run_venue` with a scripted model, then the admin queries: every JSON key the readers use is the one the writer writes, including a real empty page that reads as found 0 | 1, 6 |
| T2 | `app/tests/test_admin_changes.py` | K1: each (outcome, reason) pair maps to one kind; an unknown pair is shown as such, not dropped; a refused write (no outcome) is never a change | 1 |
| T3 | `app/tests/test_run_health.py` | K2: each stop check has a run built to cross it and one just under it; a confirmed-empty page after a full one; a due day with no scheduled run; a one-venue manual day; the minute before and after due | 4 |
| T4 | `app/tests/test_admin_guard.py` | Every `/admin/` operation from the OpenAPI document: no secret, wrong secret and public secret give 401; only GET exists; unset secret refuses on local | 2 |
| T5 | `app/tests/test_admin_routes.py` | Response contents over `sample_runs`; range and page bounds; `q` matches a row that is only on page 2 | 1, 6, 8 |
| T6 | `agent_worker/tests/test_review_filing.py` | K3, plus the database: two nights file one open item; an insert's item has its new id; the partial unique index refuses a duplicate; a failed update files nothing; a dismissed item stays dismissed the next night | 5 |
| T7 | `agent_worker/tests/test_heartbeat.py` | D9: success, commit failure and all-escalated send the right ping through a fake transport; manual and skipped runs send none; a ping error keeps the exit code | 7 (failed run) |
| T8 | `app/tests/test_admin_routes.py` | A day with no run is present in daily results with `runs = 0` | 7 (dashboard side) |
| T9 | `apps/admin/lib/proxy-handler.test.ts` | No header, wrong password, malformed header and unset `ADMIN_APP_PASSWORD` all get 401; the right one passes | 3 |
| T10 | `apps/admin/**/*.test.tsx` | Each piece renders from JSON fixtures generated from `sample_runs`; every change kind renders its word, not colour alone | 1, 6 |
| T11 | `apps/admin/e2e/dashboard.spec.ts` | Password prompt, **every page requested with no password gives 401**, each page against the real API, a filter across pages, axe on every page | 1, 3, 8 |
| T12 | `scripts/tests/test_verify_env.py` | `ADMIN_API_SECRET` is a check where it is set; `ADMIN_APP_PASSWORD` is not listed until the app is deployed | — |
| T13 | existing `test_api_guard.py`, environment-document tests, `contract-check` | Still green with the new routes and settings | 2 |
| T14 | Ari, locally (D12) | Real runs on the dashboard | 9 |

A missing run's email (done-means 7, second half) is the outside service's behaviour. The check is manual: Ari pauses nothing in production but creates the service's check with a short period and sees one alert before setting the real period.

## Implementation steps

### Working protocol

Steps 1 to 7 are the first PR, 8 to 11 the second (D13). Fill-in steps push a scaffold with red tests.

### TODO(Ari) gaps

#### K1 — what kind of change a row is (`apps/api/app/admin_changes.py`, `change_kind`)
**Gloss:** what kind of change a row is
The dashboard has no record of "cancelled" or "returned"; it reads them out of the outcome plus reconcile's reason string. That reading is the change list's meaning, and Beta6 will extend it (cancelled becomes an update of `status`).
- Code: `inserted` → addition; `removed` with reason `cancelled` / `postponed` / `absent from the page` → cancellation / postponement / removal; `updated` with `reappeared` → returned; other `updated` → update; anything else → other. It is given only rows that have an outcome: a refused write leaves a show row with a null outcome and a normal reason, and belongs to the attention flags. "Other" is counted in its own column, so day totals match the list.
- Check: T2. Likely mistake: deciding on the reason alone, so a skipped or no-op reason reads as a change.

#### K2 — which days a venue is compared with (`apps/api/app/run_health.py`, `compare_with_history`)
**Gloss:** which days a venue is compared with
Checks 2 and 3 judge a venue against its own past. The design weight is in which days count as that past.

| Check | Number (D15) | Written by |
|---|---|---|
| 1. A run did not finish, or none ran | Any never-finished or crashed run on the judged day, or no scheduled run (D17) | Claude |
| 2. Had shows, returned none | The last earlier day with a result had found > 0; latest has 0 | **Ari (K2)** |
| 3. Under half its median | Median of the last 7 earlier days with found > 0, at least 3 of them; latest < 50% | **Ari (K2)** |
| 4. Guard held back removals widely | 3 or more venues with a withheld removal on the judged day | Claude |
| 5. New venue in trouble | Among its first 3 runs: found 0, escalated, or failed | Claude |

- Code:

      earlier = [d.found for d in history if d.date < latest.date and d.found is not None]
      went_empty = latest.found == 0 and bool(earlier) and earlier[-1] > 0
      window = [n for n in earlier if n > 0][-7:]
      halved = len(window) >= 3 and latest.found is not None and latest.found < 0.5 * median(window)

- Check: T3. Likely mistakes: including the latest day in its own median; counting no-result days as 0.

#### K3 — whether to file a review item (`apps/api/agent_worker/review_queue.py`, `should_file`)
**Gloss:** whether to file a review item
The open point: not filing the same show every night.
- Code: false if the show has an item of this kind that is `open` or `seen`; false if it has a `dismissed` one whose `(date, start_time)` equal the candidate's; otherwise true.
- Check: T6. Likely mistake: treating `dismissed` like no item, so a dismissed tie comes back the next night.

The item's `detail` holds `action`, `reason`, `date` and `start_time` (`"HH:MM:SS"` or null); the candidate is turned into the same strings before comparing, because JSONB returns strings.

The partial unique index is the database's backstop for the first rule only.

### Steps

| # | Mark | Step |
|---|---|---|
| 1 | [written] | `app/testing/sample_runs.py`; loading it in `app/testing/e2e_database.py`; T1's skeleton; add both new modules' tests, red. |
| 2 | [fill-in] K1 | `app/admin_changes.py`: change rows from show-write audit rows, artist names joined, day totals (D1, D2). |
| 3 | [fill-in] K2 | `app/run_health.py`: run status (D8), the judged day (D17), venue flags, attention flags (unfinished, failed writes, withheld, `needs_review`, storage per D14), all five stop checks. |
| 4 | [written] | `Settings.admin_api_secret`, `require_admin_secret`, lifespan rule (D4), `.env.example`, and the setting's row in `environments.md` (a test requires every setting there). |
| 5 | [written] | `app/admin_queries.py`, admin schemas, `app/routers/admin.py`; one additive migration index on `audit_log (entity_type, entity_id)` for show history; `make types` (D6); `scripts/generate_fixtures.py` also writes `apps/admin/lib/fixtures/` from `sample_runs`, and `contract-check` compares that folder; `api-contract.md`. |
| 6 | [fill-in] K3 | `review_item` model, enums and migration (hand-managed enum types, partial unique index on `(show_id, kind)` where status is `open` or `seen`); `ReviewQueue`; `CommitResult.review_written`, (show id, decision) pairs collected in `write_plan` for shows actually written, so an insert keeps its reason and a failed write files nothing; plus the plan's `needs_review` **no-op** decisions with a `stored_id`; `review_filed` count on the commit summary row; fold `review_item` into `data-model-initial.md`'s tables and ERDs. |
| 7 | [written] | `agent_worker/heartbeat.py` (httpx, short timeout, URL never logged), `Settings.heartbeat_url` and its `environments.md` row, `run_all` summary (D9, D11). |
| 8 | [written] | `apps/admin`: `AGENTS.md` first; Tailwind, Vitest, Testing Library; `proxy.ts` plus testable `lib/proxy-handler.ts` (basic auth, any user name, `ADMIN_APP_PASSWORD`, constant-time compare, closed when unset; `config.matcher` `["/((?!_next/static|_next/image|favicon.ico).*)"]`); `server-only` API client (`API_BASE_URL`, `ADMIN_API_SECRET`, `no-store`); env names in `turbo.json`. No client component calls the API. |
| 9 | [written] | Pages: `/` (stop checks, chart, venue table), `/changes`, `/attention`, `/runs`, `/runs/[id]`, `/shows/[id]`, `/review`. Filters are plain GET forms. Chart is HTML and CSS bars with a text table beside it, a word on every colour; no chart library. Error and empty states. |
| 10 | [written] | Admin Playwright and axe spec, run by `make e2e` inside the existing CI job (its name is a required check and does not change); a `make admin` target for the dev server; walk the keyboard path once by hand. |
| 11 | [written] | `verify_env` check and `SECRETS_BY_ENV` entry for `ADMIN_API_SECRET`; `environments.md` runbook for the dashboard and heartbeat (**pause the outside check when `worker.scheduled_runs` is turned off**, or a missing-run email arrives daily; start-up failures, exit 2, are seen only as a missing ping after the grace period); in the build plan, a pointer and a line that the `data-track` rule is for the public calendar, not the private admin app, which has no analytics. |
| 12 | Ari | Set `ADMIN_API_SECRET` on staging and production; create the read-only role (D12); create the heartbeat check and set `HEARTBEAT_URL` on the production worker before Drop A; run D12; decide the hosting feasibility check (U2, U3) and the MCP server. |

`ADMIN_APP_PASSWORD` joins `verify_env` when the admin app is first deployed; until then there is nothing for a check to ask.

### The D12 command

Export one admin secret, so the admin app can be given the same value, then start the API. The connection string is typed at the terminal and never written to a file.

```bash
export ADMIN_API_SECRET="$(openssl rand -hex 32)"
```

```bash
APP_ENV=prod API_SHARED_SECRET="$(openssl rand -hex 32)" \
  DATABASE_URL='<the read-only production connection string>' make api
```

The two refusals it avoids were reproduced in plan review; that this command starts is for the builder to confirm with a made-up `_prod` role before Ari runs it.

### Routes

| Route (all GET) | Returns |
|---|---|
| `/admin/daily` | Per day: found, added, updated, returned, cancelled, postponed, removed, other, runs |
| `/admin/venues` | Each venue's latest run, status and flags |
| `/admin/changes` | Change rows, newest first; filters `q`, `venue_id`, `kind` |
| `/admin/attention` | Attention flags and the storage line |
| `/admin/runs`, `/admin/runs/{id}` | Run history; one run's steps and details |
| `/admin/shows/{id}/history` | Every change to one show |
| `/admin/review-items` | The review list; filters `q`, `status` |
| `/admin/stop-checks` | Pass or fail per check, with the venues |

`/admin/daily` is not in `api-contract.md`'s planned list; step 5 adds it.

### Rules later milestones follow

A new signal is added to `run_health.py`; a new change category to `change_kind` and its words; a new review source adds a `kind` value. Beta6's plan must revisit K1.

## Critical files

| File | Change |
|---|---|
| `apps/api/app/{config,security,main,schemas,enums}.py` | Setting, guard, router, response shapes, review enums |
| `apps/api/app/routers/admin.py`, `app/admin_queries.py`, `app/admin_changes.py`, `app/run_health.py` | New |
| `apps/api/app/db/models/` and `migrations/versions/` | `review_item`, audit index |
| `apps/api/agent_worker/{main,trace,context,calendar_writer,commit}.py`, `review_queue.py`, `heartbeat.py` | Filing and ping |
| `apps/admin/**` | New app content |
| `apps/api/scripts/generate_fixtures.py`, `app/testing/e2e_database.py` | Admin fixtures and end-to-end data |
| `Makefile`, `turbo.json`, `.github/workflows/ci.yml` | Types, tests, env names |
| `scripts/verify_env.py` | New checks |
| `docs/dev/{api-contract,environments}.md`, `docs/arch/{data-model-initial,requirements-master}.md` | Records |

## Verification

1. `make check` green (after K1 to K3 are filled).
2. `make designation-check BASE=origin/main` clean.
3. Locally: `make dev` plus `make admin` (port 3001), over a database loaded with `sample_runs`; wrong password refused.
4. Migrations apply on a populated database and are additive.
5. Ari: D12, then the same look against the production API at Drop A.

## Deferred by this plan

- Deployed address (conditional) and MCP server (optional): decided at step 12.
- Changing a review item's status from the app (the build plan keeps it in the database).
- Rate limit on `/admin/` (Beta5).

## Plan review

### Round 1 — Claude Opus 5.6, December 23, 2026

**Scope.** The whole plan (Context to Deferred), before approval. Base: `c71a4b2`. No code exists yet.

**What was checked, and how.**
- Read: `AGENTS.md`; the build plan's Beta4 section, dependencies, drops and test-approach table; the `ADM` and `SEC-4` requirement rows; "Beta4 additions" in the data model; "Beta4 changes" in the API contract; `audit-queries.sql`; the proxy parts of the Next.js guide; and Beta3's file list, for D10.
- Read the code the plan builds on: the worker's `main`, `trace`, `audit`, `commit`, `calendar_writer`, `reconcile`, `policy` and `validation`; the API's `security`, `main` and `config`; `run_state.py`, `verify_env.py`, `generate_fixtures.py`, the end-to-end database code, the `Makefile`, `turbo.json` and `ci.yml`.
- Ran the API's start-up with D12's override, using a made-up host and no connection (finding 2).
- Not checked: U1 to U3 (outside services). `make check` was not run, since there is no code. No worktree was used.

**What held up.** The reason strings, the missing batch id, artist ids in snapshots and the uncounted escalations are as the Context table says. The separate router passes the existing guard sweep, and failing closed when unset is sound. The partial unique index fits the filing rule. Beta3 changes no Python or schema, so D10(a) is reasonable. The worker does not configure standard-library logging, so `httpx` will not log the ping address by default. D11's departure from [Req-ADM-16: the operator is emailed when the daily run fails or does not start] is put to Ari openly. Tests come first.

**Counts.** 1 blocker, 7 should-fix, 4 nit.

**Verdict: proceed after fixes.** The design is sound, and the blocker is a small change to D2. Before Ari approves, fix 1 and 3 (what the stop checks can see) and 2 (what D12 asks of him).

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|---|
| 1 | confirmed-empty page read as no result | blocker | **An empty page never counts as "found 0", so the main stop check cannot fire on it.** D2 gives a number only when the verdict "passed" and calls everything else "no result". The pipeline has three verdicts, and a page that lists nothing gets its own passing one, `confirmed_empty`. Under D2 it becomes null. Count both passing verdicts, so `confirmed_empty` gives 0, and add a T3 case and a T1 case built from a real empty page. Also correct D2's last sentence: `detail.shows` is absent only when extraction itself failed. A run that escalated on validation has the count. | `agent_worker/validation.py` `Verdict` (`CONFIRMED_EMPTY`, "a legitimate pass"); `policy.py` `combine`; `audit.py` `_detail`, extract and validate cases. CONFIRMED by reading. | A venue that had 20 shows yesterday and lists none today shows as "no result". Checks 2 and 3, check 5's "found 0" and [Req-ADM-6: the admin app shows each venue's latest run]'s "found no shows" flag all miss it. K2 would be filled in to match. | **Fixed.** D2 counts `passed` and `confirmed_empty`; its last sentence corrected; empty-page cases in T1 and T3. |
| 2 | local API refuses the production database | should-fix | **D12's sign-off command does not start.** Overriding only `DATABASE_URL` is refused, because `APP_ENV=local` with a hosted host is an error. With `APP_ENV=prod` the role must end in `_prod`, and the lifespan also needs `API_SHARED_SECRET`. Write out the real command: `APP_ENV=prod`, `DATABASE_URL`, and throwaway values for both secrets. Say which role it uses: `promote_reader` sees three columns and fails the role-name rule, so today it is the worker's or API's read-write role. Ari should know that when he picks (a). | Ran both forms with a made-up Neon host: `APP_ENV=local but the database host is ...`, then `APP_ENV=prod but API_SHARED_SECRET is not set`. `app/config.py` `environment_problem`; `environments.md` line 542. CONFIRMED. | Done-means (9) fails at the last step, in front of Ari, on a choice he approved from a wrong description. | **Fixed.** D12 states the refusal, recommends a read-only `admin_reader_prod` role, and "The D12 command" writes the command out. |
| 3 | no run today leaves the checks green | should-fix | **"The latest day" is undefined, and a missing run passes every stop check.** If the latest day is the last one with rows, a worker that stopped on Monday still shows Monday's passes on Thursday. If it is today, everything is empty until 10:00 UTC and half-empty during a run. A manual `--venue` run also becomes a "day" holding one venue. Define it: which clock (`app.clock.get_now`, so the end-to-end job can freeze it), what shows before today's run is due, whether each venue is judged on its own latest run, and that a day with no run once one is due fails check 1. Add T3 cases for a missing day and a one-venue day. | K2 table; D1; T8 covers `/admin/daily` only; `agent_worker/main.py` `--venue`; `app/testing/e2e_app.py` pins `get_now`. CONFIRMED that the plan does not define it. | The view meant to make a drop "a glance" says all clear while the calendar goes stale. | **Fixed.** New D17 defines the judged day, the clock, per-venue judging and the failure for a due day with no scheduled run; T3 cases added. |
| 4 | filing candidates lose the decision | should-fix | **Step 6 does not carry what filing needs, and it contradicts D7.** (a) `CommitResult.review_show_ids` holds bare ids. An inserted show's id cannot be tied back to its decision, yet the item's `detail` needs the action, reason and date, and K3 compares `(date, start_time)`. (b) Adding every `needs_review` decision with a `stored_id` includes updates and removals whose write failed, which D7 says file nothing. Return (id, decision) pairs for the shows written, and take only no-op decisions from the plan. (c) `start_time` is not in the documented `detail`. Add it, and compare in one form, since JSONB returns strings. T6 should cover a failed update and a dismissed item that stays dismissed. | `agent_worker/commit.py` (`CommitResult`, `ShowFailure.stored_id`); `calendar_writer.py` `write_plan`; `data-model-initial.md` "Beta4 additions", `detail` row. CONFIRMED. | Insert items have no reason to show, failed writes are filed against D7, and a time-against-string compare re-files dismissed items every night. | **Fixed.** Step 6 returns (id, decision) pairs for written shows and takes only no-ops from the plan; `detail` gains `start_time` compared as strings; T6 covers both cases. |
| 5 | environments document lands in the wrong PR | should-fix | **The first pull request would be red.** Steps 4 and 7 add `admin_api_secret` and `heartbeat_url` to `Settings`, but the `environments.md` rows come in step 11, in the second PR. A test requires every `Settings` field in that inventory. Move the two rows into steps 4 and 7. The `review_item` documentation should also move to step 6: `data-model-initial.md` says the change that builds an addition folds it in. | `app/tests/test_environments_doc.py` `test_every_settings_field_is_in_the_inventory`; `data-model-initial.md`, "How the planned additions are documented"; D13. CONFIRMED. | `make check` fails on PR 1, or the documentation is improvised outside the plan. | **Fixed.** The `environments.md` rows moved into steps 4 and 7, and the data-model fold-in into step 6. |
| 6 | failed writes can look like changes | should-fix | **K1's "anything else → other" has no rule for rows with no outcome.** A refused write also leaves a commit row with `entity_type = show`, but with a null outcome, no snapshots, and a normal reason such as `details changed`. Say that `change_kind` is only given rows with an outcome, and test it in T2. Also say where "other" is counted: `/admin/daily` has no column for it, so an unknown kind vanishes from the day totals that T2 says must not drop it. | `agent_worker/audit.py` `show_failure_entry`; `audit-queries.sql` "commit failure"; the Routes table. CONFIRMED. | The change list reports changes that never happened, and the totals disagree with the list. | **Fixed.** K1 takes only rows with an outcome (T2); `/admin/daily` has an `other` column. |
| 7 | admin fixtures have no generator step | should-fix | **T10 relies on fixtures nothing produces or checks.** `generate_fixtures.py` writes only to `apps/calendar/lib/fixtures`, and `contract-check` compares only that folder. No step, and no critical-files row, adds an admin output. Name the script change, the output folder and the `contract-check` comparison. Loading `sample_runs` into the end-to-end database (`app/testing/e2e_database.py`), which T11 needs, is missing too. | `apps/api/scripts/generate_fixtures.py` `OUT_DIR`; `Makefile` `contract-check`; `e2e_database.py` `_migrate_and_load`. CONFIRMED. | Done-means (1) and (6) can pass on stale JSON after the API changes shape. | **Fixed.** Step 5 extends `generate_fixtures.py` and `contract-check`; step 1 loads `sample_runs` into the end-to-end database; critical files updated. |
| 8 | K2 is too large for one gap | should-fix | **K2 asks Ari to copy five predicates.** `AGENTS.md` limits a gap to a few lines at the point where the decision lives. That point is the history rule in checks 2 and 3: which days count, and leaving the latest day out. Make K2 those lines and write checks 1, 4 and 5 complete. K1 and K3 are the right size and in the right places. | `AGENTS.md` "[fill-in] tasks", step 2 and "Picking the gaps"; K2 "Code: the five predicates". CONFIRMED. | The gap becomes typing, and the one subtle rule is buried among four plain ones. | **Fixed.** K2 is now the history rule for checks 2 and 3; checks 1, 4 and 5 are written. |
| 9 | pausing the worker raises the alarm | nit | **A skipped run sends no ping, so turning `worker.scheduled_runs` off triggers a "missing run" email every day.** That follows from D9 and may be right, but the runbook in step 11 should say to pause the outside check too. It should also say that start-up failures (exit 2: configuration, MongoDB, snapshot storage) reach Ari only through the missing ping, after the grace period. | `agent_worker/main.py`: the skip returns 0, the three preflight failures return 2 before `run_all`. CONFIRMED. | Daily false alarms during a deliberate pause teach Ari to ignore the one alert. | **Fixed.** Step 11's runbook covers pausing the check and exit 2. |
| 10 | not applicable secret has no place | nit | **`SECRETS_BY_ENV` cannot record "not applicable".** Every entry must name a check that runs in that environment, or a test fails. T12 says both names are checks, while the note under the steps says the second is not one yet. Leave `ADMIN_APP_PASSWORD` out until the app is deployed, and say so in T12. | `scripts/tests/test_verify_env.py` `test_the_registry_names_only_checks_that_exist_and_covers_every_secret_variable`. CONFIRMED. | The builder has to add a fake check or change the registry's rule. | **Fixed.** Only `ADMIN_API_SECRET` is registered now; T12 and the note under the steps say so. |
| 11 | proxy matcher is untested | nit | **T9 tests the handler, not which paths reach it.** Name the `config.matcher` in step 8, and have T11 request every page with no password and expect 401, not only the first prompt. | `docs/references/nextjs-style-guide.md`, Anti-patterns row on `config.matcher`; done-means (3). CONFIRMED that the plan names no matcher. | A page left out of the matcher is served with no password while T9 stays green. | **Fixed.** Step 8 names the matcher; T11 requests every page with no password. |
| 12 | small corrections | nit | (a) Critical files says `alembic/versions/`; the folder is `apps/api/migrations/versions/`. (b) Verification 3 uses `make dev` for the admin app, but that target starts only the API and the calendar; add a target or give the command. (c) `ADMIN_API_SECRET` and `HEARTBEAT_URL` should be `SecretStr` and join the blank-means-unset validator. (d) Beta3's `data-track` rule says every later milestone with UI runs under it; state that the admin app is exempt, and why. | `apps/api/migrations/versions/`; `Makefile` `dev`; `app/config.py` `_blank_value_is_unset`; `beta-build-plan.md` test-approach table, `data-track` row. CONFIRMED. | Small detours for the builder; for (c), a blank variable counts as a configured value. | **Fixed.** (a) folder name; (b) `make admin` target in step 10; (c) `SecretStr` and blank validator in D4; (d) exemption recorded in step 11. |
Rejected: none.

Not re-reviewed: D17, the read-only role in D12 and the narrowed K2 were written while resolving this round.

## Implementation log

## Code review
