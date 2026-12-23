# Beta4 — Run health and review queues (Admin)

**Status:** Plan review
**Date:** December 23, 2026
**Author model:** Claude Sonnet 5.6
**Reviewer model:** —
**Spec:** `docs/dev/beta-build-plan.md` §3 "Beta4 — Run health and review queues (Admin)" (its "Done means" and open points), §4 dependencies 5, 6 and 13, §5 (Drop A, "What stopping a drop means"), §6 (accessibility and environment-proof rows); `docs/arch/requirements-master.md` (Req-ADM-1 to Req-ADM-17, Req-SEC-4); `docs/arch/data-model-initial.md` ("Beta4 additions"); `docs/dev/api-contract.md` ("Beta4 changes"); `docs/dev/audit-queries.sql`; `docs/references/fastapi-style-guide.md`, `docs/references/nextjs-style-guide.md`; `apps/api/AGENTS.md`

**Designations.** Inside this plan the decisions are D1 to D16, the fill-in key points K1 to K3, the unverified outside facts U1 to U3 and the test rows T1 to T14, all written bare. Everywhere else (code, tests, comments, other documents) the scoped form is the only one allowed, because the build step copies from this file: `Beta4-D2`, `Beta4-K1`, `Beta4-U1`, `Beta4-T8`. Review items are `Beta4-PR<round>-<n>` and `Beta4-CR<round>-<n>` (`docs/dev/conventions.md`).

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
| D12 | sign-off reads the production database through a local API | Done-means (9) says "pointed at the production API", but production has no `/admin/` routes until Drop A. | (a) Run the API on the operator's machine against production's database with a one-command `DATABASE_URL=…` override, look at the real runs, and repeat against the production API at Drop A. (b) Point at staging only. (c) Promote early. | **(a)**. Real runs, no early promotion. The admin routes only read. The `review_item` table is not on production before Drop A, so the review page is expected to show its error there. |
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
From the last attempt: extract row `detail.shows` minus validate row `detail.excluded`, only when that attempt's verdict passed. Otherwise the venue's found is null and shows as "no result", not 0. `detail.shows` is absent for an escalated run.

**D3. A run page covers one venue's run; the "daily run" is a filtered list.**
**Gloss:** the daily run is a date-filtered run list
Req-ADM-17's "each run's venue results" is served by the run list filtered to one date; a chart bar links to `/runs?date=…`.

**D4. Admin routes get their own router and guard, closed when unset.**
**Gloss:** admin routes fail closed
`require_admin_secret` reads header `X-Admin-Secret` against `ADMIN_API_SECRET`, reusing `check_shared_secret`. The router is included on the app, not inside `protected`, so the public secret neither helps nor is needed. Unset means 401 **everywhere, including local**. A hosted start refuses an admin secret that is shorter than 32 characters or equal to `API_SHARED_SECRET`, but does not require one, so the Drop A deploy cannot fail on a missing variable.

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
| T1 | `agent_worker/tests/test_admin_reads_real_runs.py` | The real `run_venue` with a scripted model, then the admin queries: every JSON key the readers use is the one the writer writes | 1, 6 |
| T2 | `app/tests/test_admin_changes.py` | K1: each (outcome, reason) pair maps to one kind; an unknown pair is shown as such, not dropped | 1 |
| T3 | `app/tests/test_run_health.py` | K2: each stop check has a run built to cross it and one just under it | 4 |
| T4 | `app/tests/test_admin_guard.py` | Every `/admin/` operation from the OpenAPI document: no secret, wrong secret and public secret give 401; only GET exists; unset secret refuses on local | 2 |
| T5 | `app/tests/test_admin_routes.py` | Response contents over `sample_runs`; range and page bounds; `q` matches a row that is only on page 2 | 1, 6, 8 |
| T6 | `agent_worker/tests/test_review_filing.py` | K3, plus the database: two nights file one open item; an insert's item has its new id; the partial unique index refuses a duplicate | 5 |
| T7 | `agent_worker/tests/test_heartbeat.py` | D9: success, commit failure and all-escalated send the right ping through a fake transport; manual and skipped runs send none; a ping error keeps the exit code | 7 (failed run) |
| T8 | `app/tests/test_admin_routes.py` | A day with no run is present in daily results with `runs = 0` | 7 (dashboard side) |
| T9 | `apps/admin/lib/proxy-handler.test.ts` | No header, wrong password, malformed header and unset `ADMIN_APP_PASSWORD` all get 401; the right one passes | 3 |
| T10 | `apps/admin/**/*.test.tsx` | Each piece renders from JSON fixtures generated from `sample_runs`; every change kind renders its word, not colour alone | 1, 6 |
| T11 | `apps/admin/e2e/dashboard.spec.ts` | Password prompt, each page against the real API, a filter across pages, axe on every page | 1, 3, 8 |
| T12 | `scripts/tests/test_verify_env.py` | The two new secret names are checks | — |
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
- Code: `inserted` → addition; `removed` with reason `cancelled` / `postponed` / `absent from the page` → cancellation / postponement / removal; `updated` with `reappeared` → returned; other `updated` → update; anything else → other.
- Check: T2. Likely mistake: deciding on the reason alone, so a skipped or no-op reason reads as a change.

#### K2 — when a venue crosses a stop check (`apps/api/app/run_health.py`, `stop_checks`)
**Gloss:** when a venue crosses a stop check
Pure functions over per-venue day results. The design weight is in what "its own history" means.

| Check | Number (D15) |
|---|---|
| 1. A run did not finish | Any never-finished or crashed run on the latest day |
| 2. Had shows, returned none | Previous day with a result had found > 0; latest has 0 |
| 3. Under half its median | Median of the last 7 earlier days with found > 0, at least 3 of them; latest < 50% |
| 4. Guard held back removals widely | 3 or more venues with a withheld removal on the latest day |
| 5. New venue in trouble | Among its first 3 runs: found 0, escalated, or failed |

- Code: the five predicates, each returning the venue names that crossed it.
- Check: T3. Likely mistakes: including the latest day in its own median; counting no-result days as 0.

#### K3 — whether to file a review item (`apps/api/agent_worker/review_queue.py`, `should_file`)
**Gloss:** whether to file a review item
The open point: not filing the same show every night.
- Code: false if the show has an item of this kind that is `open` or `seen`; false if it has a `dismissed` one whose `(date, start_time)` equal the candidate's; otherwise true.
- Check: T6. Likely mistake: treating `dismissed` like no item, so a dismissed tie comes back the next night.

The partial unique index is the database's backstop for the first rule only.

### Steps

| # | Mark | Step |
|---|---|---|
| 1 | [written] | `app/testing/sample_runs.py`; T1's skeleton; add both new modules' tests, red. |
| 2 | [fill-in] K1 | `app/admin_changes.py`: change rows from show-write audit rows, artist names joined, day totals (D1, D2). |
| 3 | [fill-in] K2 | `app/run_health.py`: run status (D8), venue flags, attention flags (unfinished, failed writes, withheld, `needs_review`, storage per D14), stop checks. |
| 4 | [written] | `Settings.admin_api_secret`, `require_admin_secret`, lifespan rule (D4), `.env.example`. |
| 5 | [written] | `app/admin_queries.py`, admin schemas, `app/routers/admin.py`; one additive migration index on `audit_log (entity_type, entity_id)` for show history; `make types` (D6); `api-contract.md`. |
| 6 | [fill-in] K3 | `review_item` model, enums and migration (hand-managed enum types, partial unique index on `(show_id, kind)` where status is `open` or `seen`); `ReviewQueue`; `CommitResult.review_show_ids` collected in `write_plan`; candidates are those ids plus the plan's `needs_review` decisions that have a `stored_id`; `review_filed` count on the commit summary row. |
| 7 | [written] | `agent_worker/heartbeat.py` (httpx, short timeout, URL never logged), `run_all` summary, `Settings.heartbeat_url` (D9, D11). |
| 8 | [written] | `apps/admin`: `AGENTS.md` first; Tailwind, Vitest, Testing Library; `proxy.ts` plus testable `lib/proxy-handler.ts` (basic auth, any user name, `ADMIN_APP_PASSWORD`, constant-time compare, closed when unset); `server-only` API client (`API_BASE_URL`, `ADMIN_API_SECRET`, `no-store`); env names in `turbo.json`. No client component calls the API. |
| 9 | [written] | Pages: `/` (stop checks, chart, venue table), `/changes`, `/attention`, `/runs`, `/runs/[id]`, `/shows/[id]`, `/review`. Filters are plain GET forms. Chart is HTML and CSS bars with a text table beside it, a word on every colour; no chart library. Error and empty states. |
| 10 | [written] | Admin Playwright and axe spec, run by `make e2e` inside the existing CI job (its name is a required check and does not change); walk the keyboard path once by hand. |
| 11 | [written] | `verify_env` checks and `SECRETS_BY_ENV` for `ADMIN_API_SECRET` and `ADMIN_APP_PASSWORD` where they are set; `environments.md` (settings, runbook for the dashboard and heartbeat); `data-model-initial.md` (fold `review_item` into the tables and ERDs); build-plan pointer. |
| 12 | Ari | Set `ADMIN_API_SECRET` on staging and production; create the heartbeat check and set `HEARTBEAT_URL` on the production worker before Drop A; run D12; decide the hosting feasibility check (U2, U3) and the MCP server. |

`verify_env` can only check the admin app's password once the app is deployed somewhere, so before then the second name is recorded as not applicable.

### Routes

| Route (all GET) | Returns |
|---|---|
| `/admin/daily` | Per day: found, added, updated, returned, cancelled, postponed, removed, runs |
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
| `apps/api/app/db/models/` and `alembic/versions/` | `review_item`, audit index |
| `apps/api/agent_worker/{main,trace,context,calendar_writer,commit}.py`, `review_queue.py`, `heartbeat.py` | Filing and ping |
| `apps/admin/**` | New app content |
| `Makefile`, `turbo.json`, `.github/workflows/ci.yml` | Types, tests, env names |
| `scripts/verify_env.py` | New checks |
| `docs/dev/{api-contract,environments}.md`, `docs/arch/{data-model-initial,requirements-master}.md` | Records |

## Verification

1. `make check` green (after K1 to K3 are filled).
2. `make designation-check BASE=origin/main` clean.
3. Locally: `make dev`, admin on port 3001, over a database loaded with `sample_runs`; wrong password refused.
4. Migrations apply on a populated database and are additive.
5. Ari: D12, then the same look against the production API at Drop A.

## Deferred by this plan

- Deployed address (conditional) and MCP server (optional): decided at step 12.
- Changing a review item's status from the app (the build plan keeps it in the database).
- Rate limit on `/admin/` (Beta5).

## Plan review

## Implementation log

## Code review
