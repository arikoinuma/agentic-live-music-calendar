# Deferred register

One list of everything the project has decided to come back to, so "what is deferred?" has one answer. Built
December 3, 2026 from an audit of every document in `docs/`.

## How to read this

- **This is an index, not the reasoning.** Each row points at the document that holds the why and the reopen
  condition. When the two disagree, the owner document wins; fix the row.
- **"Deferred" means: decided to come back to, and not built.** A permanent non-goal ("we will not get past
  Midway's bot challenge", A2.1-D3) is not here. Carried items with a named owner milestone are listed in section A
  so there is no second place to look.
- **IDs are `DEF-<n>`** (scope `DEF`, `conventions.md`). They are only ever added, never renumbered, so a citation
  stays valid. Ranges are grouped for reading, not for meaning.
- **Plan-level IDs keep their own scope** (`C9-DF1`, `A2.1-E4`, `C6-D7`). The row's "Where" column gives the home.
- **Adding or closing an item:** add or edit its row here in the same change that records it in the owner
  document, and say in "Reopens when" what would bring it back. If no trigger was ever recorded, the row says so,
  which is itself a prompt to decide one.

**Status values:** `Open` (deferred, not built), `Carried` (owned by a later milestone that has not run yet),
`Pending` (a record or step that does not exist yet or a dated read), `Decide` (a decision is due, then the row closes or reopens),
`Closed (<date>, <how>)` (done or decided; the row stays and the ID is never reused).

**Updated December 3, 2026, after C11's sign-off.** Section A now records outcomes, section G holds what C11 and the alpha's close deferred, and
rows touched by the C11 runbook point at its `DF` numbers (`C11-DF1` to `C11-DF7`).

## A. Carried into C11 (outcomes recorded at C11's sign-off, December 3, 2026)

C11 is Done. Closed rows stay for the record; what C11 deferred is in section G.

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-1 | Production `API_SHARED_SECRET` pair on Railway and Vercel, and its proof (C10) | Closed (C11, Steps 2 and 4) | `alpha-deployment-plan.md` C10 and C11; `c11-go-live.md` | |
| DEF-2 | Promote `production` (carried from C8), after a migration rehearsal | Closed (C11, Steps 3 and 4; later promotions 9(a)) | `c11-go-live.md` | |
| DEF-3 | Production worker `worker-prod` and its skip proof (C8 Step 11) | Closed (C11, Step 5, November 24, 2026) | `c11-go-live.md`; GH-123 record | |
| DEF-4 | Railway hard usage limit (C8-D14), and DeepInfra's own limit | Closed (C11, Step 1, November 24, 2026): Railway alert $5, hard $10; DeepInfra alert $5, hard $10. **What reaching Railway's hard limit does is untested: DEF-105** | `c11-go-live.md` | |
| DEF-5 | C8-U3's other half (the staging API's latest build log) and `worker-shell`'s idle cost | Closed (C11): C8-U3 resolved (row 0(g), the API still builds with Railpack); the idle cost is not available, since Railway shows only a project total | `c11-go-live.md` rows 0(g), 11(b) | |
| DEF-6 | Production's R2 bucket and token (C9-D3) | Closed (C11, Step 2, bucket `r2-pebble-prod`, November 24, 2026) | `c9-r2-snapshots.md`; `c11-go-live.md` | |
| DEF-7 | C9-U4's write half (a write from inside Railway's container) and bucket size against the meter | Closed (C11): the first scheduled run wrote snapshots from the container; 37 ledger rows matched 37 production objects by count and bytes on December 2 (not key by key) | `alpha-deployment-plan.md` C9 status; `c11-go-live.md` rows 7(c), 11(a) | |
| DEF-8 | C3.1-D20's production proof that the scheduled-run feature flag is off | Closed (C11, Step 5(c), November 24, 2026) | `c3.1-feature-flags.md`; `c11-go-live.md` | |
| DEF-9 | Attach `msp.pebblebeats.com`, the wildcard and `SITE_ZONE`; turn on the apex chooser | Closed (C11, Step 9, December 3, 2026) | `c11-go-live.md` row 9(e) | |
| DEF-10 | Production `robots` and `sitemap` | Closed (GH-130, PR 131, promoted December 3, 2026) | `issues/gh-130-robots-and-sitemap.md`; `c11-go-live.md` | |
| DEF-11 | A way to pull stored snapshots into `captured_pages/` for burn-in labeling (C9-D10; C11-D1) | Moved to DEF-101 (C11-DF4; not built) | `c11-go-live.md` (C11-DF4) | See DEF-101 |
| DEF-12 | Burn-in labeling of a snapshot sample; cost and duration measurement against `arch-initial.md` §10 | Cost and duration closed (`arch-initial.md` §10 holds the figures). The labeled sample moved to DEF-101 | `c11-go-live.md` rows 10, 11(a), 11(b) | See DEF-101 |
| DEF-13 | Decide C9-DF1 (end-of-run retry) and C9-DF4 (retention) from burn-in data | Closed (C11, Step 12, December 3, 2026): see DEF-20 and DEF-23 | `c11-go-live.md` row 12 | |
| DEF-14 | Neon plan decision (compute hours shared by production, staging and dev) | Closed (November 24, 2026): the $5 add-on was taken. The hours are re-read in mid-December: DEF-104 | `c11-go-live.md` (C11-D4), rows 1(a), 12 | |
| DEF-15 | C10-DF3: hide `app_env` and feature flag values from callers without the secret | Closed (C11, Step 12, December 3, 2026): no change, production already hides the flag values | `c10-wiring-and-guard-rails.md`; `c11-go-live.md` row 12 | |
| DEF-16 | C10-U3: what a lifespan startup failure does to a Railway deploy (optional check, not run) | Open: the local half is confirmed; the Railway half stays unverified | `c10-wiring-and-guard-rails.md`; `environments.md` ("Checks recorded", C10) | "Until someone does it": delete the secret on staging and watch the redeploy fail while the old deploy keeps serving. No owner |
| DEF-17 | After C11: update `arch-initial.md` §11's "Custom domain" bullet, the multi-metro line, and the stale `env-setup.md` notes | Closed (C11 Step 13, December 3, 2026; arch §3, §9, §10, §11 and `env-setup.md` updated) | `c11-go-live.md` | |

## B. Deferred with a recorded "what reopens it" (plan `DF` tables)

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-20 | C9-DF1: an end-of-run retry for transient R2 failures | Closed (C11, December 3, 2026): not built, since the burn-in produced no `snapshot_error` row | `c9-r2-snapshots.md` "Deferred"; `c11-go-live.md` rows 12 | Reopens if a transient `snapshot_error` appears in production (the original trigger stands) |
| DEF-21 | C9-DF2: a circuit breaker for R2 failures | Open | Same | Venue count well past a dozen, or run time starting to matter |
| DEF-22 | C9-DF3: a staging outbox for pages R2 refused | Open | Same | R2 outages costing more than one stale day, or a missed day mattering to a visitor |
| DEF-23 | C9-DF4: a snapshot retention rule | Decided (C11, December 3, 2026): no rule now; an automated purge is wanted later: DEF-103 | `c9-r2-snapshots.md`; `c11-go-live.md` (C11-DF6) | See DEF-103 |
| DEF-24 | C10-DF1: a two-value overlap for rotating `API_SHARED_SECRET` | Open | `c10-wiring-and-guard-rails.md` "Deferred" | The first rotation after production is live |
| DEF-25 | C10-DF2: rate limiting (`slowapi`), and the PQR1-8 decision on the unused `slowapi` and `resend` dependencies | Open | Same | The first anonymous endpoint |
| DEF-26 | C11-DF1: a production `worker-shell` | Open (kept deferred by Ari at C11 Step 12, December 3, 2026) | `c11-go-live.md` "Deferred" | A run that needs Railway's network and cannot be reproduced from the laptop |
| DEF-27 | C11-DF2: resetting staging's data from production | Open (kept deferred by Ari at C11 Step 12, December 3, 2026) | Same | After the burn-in, if staging has drifted enough to matter for a rehearsal |
| DEF-28 | C11-DF3: automating the promotion and its proofs (five parts) | Open (kept deferred by Ari at C11 Step 12, December 3, 2026) | Same | After the first promotion, from the log of which steps were slow or manual |

## C. Product features

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-30 | Richer listings: ticket link, doors time, description, room, pricing detail (one milestone, after C6's gate settled) | Open | `arch-initial.md` §11; `data-model-initial.md` §5 (the same text, duplicated; arch §11 is the owner) | After C6's gate passed or was accepted (Dep-D13: accepted November 6), when planned |
| DEF-31 | Showing cancelled and postponed shows with their status (C2-D11) | Open | `arch-initial.md` §11; `api-contract.md`; `c2-api-reads-database.md` | Ari's call; needs a stored reason, an API field, a badge and labels |
| DEF-32 | Public edit and flag endpoints, with Turnstile and Resend; the `contributor`, `flag` and `venue_submission` tables | Open | `alpha-deployment-plan.md` §8; `arch-initial.md` §11; `alpha-build-plan.md` §8; `env-setup.md` | The app accommodates an anonymous public user |
| DEF-33 | The genre, instrument and member vocabularies and join tables; `socials` on venues and artists | Open | `alpha-build-plan.md` §8; `api-contract.md` §6 | No UI edits them yet |
| DEF-34 | Artist "stub" state, and artist merge or de-duplication (a decision memory for ambiguous artists) | Open | `requirements-initial.md`; `data-model-initial.md` §5; `a5-reconcile.md` "Not doing" | Possible v2; no trigger recorded |
| DEF-35 | Per-record protection tiers and a contributor trust tier | Open | `arch-initial.md` §11; `data-model-initial.md` §5 | Once verification and edits exist |
| DEF-36 | Event (festival) pages and `event` rows | Open | `requirements-initial.md` ("perhaps v2"); `a6-commit.md` | No trigger recorded |
| DEF-37 | `show.display_artists`, the listing's verbatim artist text shown as written (A2.1-E14) | Open | `requirements-initial.md`; `a2.1-extraction-reliability.md` | Ari: "good enough to move forward"; no trigger recorded |
| DEF-38 | Revert as a user-facing action (the snapshots exist) | Open | `alpha-build-plan.md` §8; `a6-commit.md` | No trigger recorded |
| DEF-39 | Past-dates toggle, genre filter and text search on the calendar | Open | `b3-the-calendar.md` "Not doing"; `requirements-initial.md` ("later") | No trigger recorded |
| DEF-40 | Chat search, vector storage (Upstash Vector) | Open | `alpha-deployment-plan.md` §8; `arch-initial.md` §11 | Chat search is built |
| DEF-41 | The MCP admin server; the purpose of `apps/admin` | Open | `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8 | The pipeline is finished and an operational interface is wanted |
| DEF-42 | Production run-health monitoring in the admin app (label-free signals: escalations, churn, withheld removals, `needs_review`) | Open | `arch-initial.md` §11 | The hosted alpha has run on a schedule for about a week |
| DEF-43 | A review flag and surface for uncertain act splits ("Flange August Back to Back") | Open | `arch-initial.md` §11; `c6-hosted-inference.md`; `c7-pipeline-eval.md` | With the run-health work (DEF-42) |
| DEF-44 | A `needs_review` queue for reconcile's flagged decisions | Open | `a5-reconcile.md`, `a6-commit.md` "Not doing" | With DEF-42 |
| DEF-45 | What a visitor sees at a URL with no metro slug: a metro chooser and `GET /metros` | Open | `arch-initial.md` §11; `c4-metro-hosts.md` (C4-D5) | A second metro goes live |
| DEF-46 | Scoping every query by metro; metro aliases (`chicago`); multi-region | Open | `alpha-deployment-plan.md` §8; `arch-initial.md` §11; `data-model-initial.md` §5 | A second metro area |
| DEF-47 | Metro-aware fetch scheduling | Open | `arch-initial.md` §11; `c8-worker-on-railway.md` (C8-D5) | A second metro in a different timezone |
| DEF-48 | Calendar data loading and caching (load the whole future calendar once, filter client-side) | Open | `arch-initial.md` §11; `b2-routes-and-data-loading.md` (B2-D1) | Ari: worth building deliberately; no date |
| DEF-49 | Event, artist-page and day-view extras: JSON-LD on the artist page, previous and next day links, "The"-insensitive venue sort | Open | `b4-detail-pages.md` "Not doing" | No trigger recorded |

## D. Extraction pipeline

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-50 | Image-based show listings, a third route (find and fetch posters, one vision call each, merge, validate) | Open | `arch-initial.md` §11; `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8 | More venues turn out to need it (Ari, October 11) |
| DEF-51 | Deeper venue sources: First Avenue detail pages (A2.1-E9), Mortimer's Wix data (A2.1-E10), an iCal reader (A2.1-E11) | Open | `alpha-deployment-plan.md` §8; `a2.1-extraction-reliability.md` | Ari's call; no trigger recorded. Overlaps DEF-30's detail-page fetch |
| DEF-52 | Browser fetching (Playwright) for Zhora (A2.1-E12); a sanctioned route for Midway (A2.1-E13) | Open | `alpha-deployment-plan.md` §8; `a2.1-extraction-reliability.md` | A venue that needs it and a Chromium image (C8-D2 left a browser out) |
| DEF-53 | Fetch through a metro-timezone browser, compare extraction with the rendered page, and a screenshot audit | Open | `arch-initial.md` §11 (cited as §10 elsewhere until December 3) | A second venue shows a rendering-dependent error the embedded-events reader does not cover |
| DEF-54 | Per-act start times on the title-split route | Open | `alpha-deployment-plan.md` C6 (the one unchecked box); `c6-hosted-inference.md` (C6-D7: "defer again") | A page that states per-act times; C6 noted it was not re-checked against the Icehouse and Dakota pages |
| DEF-55 | Thinking on and off for the splitter or page model (A2.1-E4), never compared | Open | `a2.1-extraction-reliability.md`; `alpha-deployment-plan.md` C6 ("not compared") | Latency or cost starting to matter; a one-flag experiment |
| DEF-56 | A2.1's remaining explorations: date-then-lines grouping (A2.1-E6), chunking and two-pass extraction (A2.1-E8), schema-constrained output (A2.1-E5) | Open | `a2.1-extraction-reliability.md` "Deferred explorations" | A2.1-E6: another venue with Terminal Bar's layout. A2.1-E8: very long pages. A2.1-E5: parse failures |
| DEF-57 | Promote `ACT_NOT_IN_TITLE` from a warning to an error | Open | `c6-hosted-inference.md` Step 10; `c7-pipeline-eval.md` (C7-D8) | Evidence it is reliable; no trigger recorded |
| DEF-58 | Replay extraction from saved snapshots, so dev and staging need not refetch venue sites | Open | `alpha-deployment-plan.md` C9 ("idea, not scoped"); `c9-r2-snapshots.md` "Not doing" | No trigger recorded |
| DEF-59 | Revisit confidence-based routing (Ari accepted C7's R1 readings and will revisit later) | Open | `c7-pipeline-eval.md` status; `alpha-deployment-plan.md` C7 | No trigger recorded |
| DEF-60 | Following each listing's detail page lazily for richer fields (the fetch half of DEF-30) | Open | `arch-initial.md` §11 | With DEF-30 |

## E. Infrastructure and environments

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-70 | Ephemeral PR environments on Railway and Neon; the Neon–Vercel integration (Dep-D14) | Open | `alpha-deployment-plan.md` §8; `env-setup.md` | Revisit for ephemeral previews |
| DEF-71 | A `dev` Railway service, a `dev` worker, a `dev` R2 bucket, and seeding `dev` | Open | `c3-environments-and-deploy.md` (C3-D1); `c8-worker-on-railway.md` (C8-D1); `c9-r2-snapshots.md` (C9-D3); `c10-wiring-and-guard-rails.md` | `dev` is needed for a hosted trial; "on demand" |
| DEF-72 | A custom domain for the API (the browser never calls it) | Open | `alpha-deployment-plan.md` §8 | Something needs it |
| DEF-73 | Database-backed, Vercel and vendor feature flags (Dep-D17) | Open | `alpha-deployment-plan.md` §8; `c3.1-feature-flags.md` | C3.1 lists what brings each back |
| DEF-74 | Automating the steps of adding a feature flag (generated inventory, `make flags-new`) | Open | `alpha-deployment-plan.md` §8 | Needs a milestone number or an issue record when picked up |
| DEF-75 | Check Vercel's treatment of the `FLAG_*` wildcard in `turbo.json` | Open | `environments.md`; `c3.1-feature-flags.md` log | The first web-readable feature flag is added and its variable set on Vercel |
| DEF-76 | Run B6's end-to-end suite against a deployed staging | Open | `alpha-deployment-plan.md` §8; `b6-accessibility-and-e2e.md` | The hosted phase wants it; the harness is built for the local stack only |
| DEF-77 | A CI job for the evaluation harness; CodeQL as a required check; a check on the `production` ruleset | Open | `c10-wiring-and-guard-rails.md` "Not doing" (C10-D4) | The harness stops needing Ollama and gitignored fixtures; no trigger recorded for the other two |
| DEF-78 | Authenticating `/docs`; per-user identity, sessions and CSRF protection | Open | `c10-wiring-and-guard-rails.md` "Not doing" | The community edit and flag endpoints (DEF-32) |
| DEF-79 | Dedicated log aggregation; true micro-frontend federation | Open | `arch-initial.md` §11 | Platform dashboards stop being enough; a second frontend surface |
| DEF-80 | A Neon archive and wake-cost measurement (C3 Step 3 note) | Open | `c3-environments-and-deploy.md` | No trigger recorded |

## F. Quality, testing and process

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-90 | Python code review findings still open: PQR1-6, 8, 9, 10, 13, 14, 16, 18, 19, 20, 21, 22 | Open | `review/2026-11-06-python-code-quality-review.md` §8 (the tracker) | PQR1-21 (fetch hardening) must land **before** venues become community-editable; PQR1-10 is Ari's decision |
| DEF-91 | PQR1-5's id-list length cap (deliberately not done) | Open | Review tracker; `issues/pqr1-5-id-bounds-and-error-shape.md` | Ari decided: deferred |
| DEF-92 | Triage the open Dependabot alerts (23 on November 6) | Open | `review/2026-11-06-python-code-quality-review.md` §6; `notes.md` | Not on the tracker; a cloud session cannot read the list |
| DEF-93 | American spelling `labeled` across the codebase: step B (prose and comments) and step C (everything, with a re-baseline) | Open | `arch-initial.md` §11 | A re-baseline is happening anyway, or the remaining `labelled` bothers a reader |
| DEF-94 | Committing sanitized venue fixtures so CI can run the 14 real-page tests that skip in the cloud | Open | `a7-testing.md` "Not doing" ("A8 or the hosted phase") | Neither the evaluation nor the hosted phase picked it up; a copyright and maintenance call |
| DEF-95 | A coverage gate, mutation testing over the whole suite, stricter mypy | Open | `a7-testing.md` "Not doing" | No trigger recorded |
| DEF-96 | Frontend test extras: visual snapshots, Firefox and WebKit, dark mode, throttled and offline states, API-down detail pages | Open | `b5-frontend-testing.md`; `b6-accessibility-and-e2e.md` "Not doing" | Dark mode is added; the proxy's `__fail` mode makes the rest cheap |
| DEF-97 | A5 and A6 mechanics: `pg_trgm` or `rapidfuzz` for artist similarity, pagination-aware coverage, concurrency control between workers, stale-plan detection | Open | `a5-reconcile.md`, `a6-commit.md` "Not doing" | The artist table grows; fetch paginates; human edits exist |
| DEF-98 | The three learning write-ups: agent orchestration, validating agentic output, auditability | Open | `alpha-build-plan.md` §7; `AGENTS.md` ("Current phase") | Written "as the work lands": two are overdue by their own markers. "Validating agentic output" waited on C7, which is signed off |

## G. Deferred at C11 and the alpha's close (December 3, 2026)

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-100 | **C11-DF7**: read the December 4, 10:00 UTC cron run, the first scheduled fetch on the libraries promoted on December 3 | Pending (due December 4, 2026, after 10:00 UTC) | `c11-go-live.md` (C11-DF7) | `worker-prod`'s log should end `failed=0` with `run_history` rows for four venues and a `snapshot_key` on each fetch. If it fails or does not start, roll the worker back to row 9(a)'s target (C11-D8) and open an issue |
| DEF-101 | **C11-DF4**: the labeled accuracy sample from production's stored pages, and the snapshot sampler (C11-D1) it needed | Open | `c11-go-live.md` (C11-DF4); `alpha-deployment-plan.md` §2 point 4 | Beta's venue additions or accuracy work, or a discrepancy that the source page and audit trail cannot explain. One page can be read without the sampler: download the object named by the fetch row's `snapshot_key` from R2's dashboard |
| DEF-102 | **C11-DF5**: move the frontend off Vercel's Hobby plan before PebbleBeats earns money (Hobby is non-commercial) | Open | `c11-go-live.md` (C11-DF5); `arch-initial.md` §3; `notes.md` | **Before** the first commercial feature (ads, sponsorship, payments, affiliate links): re-read the terms, then compare Pro (about $20 a month) with other hosts. A move has to carry the wildcard metro subdomains, `production` branch deploys, gated staging hosts and per-environment variables |
| DEF-103 | **C11-DF6**: an automated purge of old page snapshots (C9-DF4 decided: no rule now) | Open | `c11-go-live.md` (C11-DF6); `c9-r2-snapshots.md` "Deferred" | Beta, or sooner if venue count makes storage grow quickly (about 50 venues is about 6 GB a year). The design must say how long a page is kept and what a purged page means for its audit row |
| DEF-104 | Re-read Neon's compute hours in mid-December: the 10.19 CU-hours of 250 reading is **not understood** (an earlier reading was higher) | Pending (mid-December 2026) | `c11-go-live.md` row 11(c), (C11-D4); `arch-initial.md` §10 | About 5 hours a day times the days elapsed confirms or refutes the inference; decides whether the $5 add-on stays |
| DEF-105 | What reaching Railway's hard usage limit does (expected: the workspace's services, production's API included, go offline) | Open | `environments.md` "Not done or not verified"; `c11-go-live.md` (C11-D10) | Untested by choice; the limit is $10 against about $3 a month used |
| DEF-106 | A failed migration on production: what happens to a deploy, and the rollback | Open | `environments.md` "Not done or not verified" | Not verified; reopens with the next migration promotion |
| DEF-107 | **The accuracy standard is not met** (definition of done §2 point 4; Ari accepted the miss, Dep-D13): production faults in GitHub issue #129 (date typos becoming past-dated shows, lineups flipping between runs so an `update` is not always a real change, a show removed while still upcoming) | Open | GitHub issue #129; `alpha-deployment-plan.md` C11 status and §2; `notes.md` (three C11 burn-in entries) | Beta accuracy work (also DEF-101). Dep-D13 made the result not a gate |
| DEF-108 | `/gate` answers 200 with a password form on production, which has no password, and is an indexable page (C4-CR1-2; only crawlers are not sent to it) | Open | `c11-go-live.md` row 9(e); `issues/gh-130-robots-and-sitemap.md` "Noticed, not in scope" | No trigger recorded; unlinked and disallowed in `robots.txt` |
| DEF-109 | `/robots.txt` on staging and dev is behind the gate; letting it through would change `request-plan.ts`'s order of checks (C4-K2) | Open | `issues/gh-130-robots-and-sitemap.md` "Noticed, not in scope" | Only if a crawler ever reaches a gated host |

## Maintenance

- **Done = remove the row's status, not the row.** Change the status to `Closed (<date>, <how>)` and keep the ID.
- **A row with "no trigger recorded"** is a gap in its owner document. Add the trigger there, then here.
- **Section A is history.** Anything C11 left open lives in section G (or kept its row, as DEF-16).
- **The alpha closed December 3, 2026.** The deployment plan lists as also open at the close: the accuracy standard
  (DEF-107), per-act start times (DEF-54), the hosted `dev` environment (DEF-71), the three write-ups (DEF-98) and
  `C11-DF1` to `C11-DF7` (DEF-26 to DEF-28 and DEF-100 to DEF-103).
