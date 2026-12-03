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
`Pending` (a record or step that does not exist yet), `Decide` (a decision is due, then the row closes or reopens).

**Held for C11:** `c11-go-live.md` and the C11 section of `alpha-deployment-plan.md` were not edited when this
register was written (Ari, December 3, 2026). Section A rows only point at them; the notes marked "after C11" are
changes to make once C11 is done.

## A. Carried into C11 (tracked in the C11 runbook)

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-1 | Production `API_SHARED_SECRET` pair on Railway and Vercel, and its proof (C10) | Carried | `alpha-deployment-plan.md` C10 and C11; `c11-go-live.md` Step 2 | C11 |
| DEF-2 | Promote `production` (carried from C8), after a migration rehearsal | Carried | Same; `c11-go-live.md` Steps 3 and 4 | C11 |
| DEF-3 | Production worker `worker-prod` and its skip proof (C8 Step 11) | Carried | `c11-go-live.md`; GH-123 record | C11 |
| DEF-4 | Railway hard usage limit (C8-D14), and DeepInfra's own limit | Carried | `c11-go-live.md` Step 1 | C11, before the first scheduled run |
| DEF-5 | C8-U3's other half (the staging API's latest build log) and `worker-shell`'s idle cost | Carried | `alpha-deployment-plan.md` C8 status; `c11-go-live.md` Step 11 | C11 |
| DEF-6 | Production's R2 bucket and token (C9-D3) | Carried | `c9-r2-snapshots.md`; `c11-go-live.md` | C11, before the production worker's skip proof |
| DEF-7 | C9-U4's write half (a write from inside Railway's container) and bucket size against the meter | Carried | `alpha-deployment-plan.md` C9 status; `c11-go-live.md` Steps 7 and 11 | The first scheduled run with the flag on |
| DEF-8 | C3.1-D20's production proof that the scheduled-run feature flag is off | Carried | `c3.1-feature-flags.md`; `c8-worker-on-railway.md` Step 11; `c11-go-live.md` | C11 production worker |
| DEF-9 | Attach `msp.pebblebeats.com`, the wildcard and `SITE_ZONE`; turn on the apex chooser | Carried | `c11-go-live.md` Step 9; `c4-metro-hosts.md` | C11 |
| DEF-10 | Production `robots` and `sitemap` (its own `/resolve-issue` record, C11-D1) | Pending | `c11-go-live.md` (C11-D1); `alpha-deployment-plan.md` C11 | Before C11's domain step |
| DEF-11 | A way to pull stored snapshots into `captured_pages/` for burn-in labeling (C9-D10; C11-D1) | Pending | `c9-r2-snapshots.md`; `c11-go-live.md` | Before the burn-in labeling |
| DEF-12 | Burn-in labeling of a snapshot sample; cost and duration measurement against `arch-initial.md` §10 | Carried | `c11-go-live.md` Steps 10 and 11 | C11 burn-in |
| DEF-13 | Decide C9-DF1 (end-of-run retry) and C9-DF4 (retention) from burn-in data | Decide | `c9-r2-snapshots.md` "Deferred"; `c11-go-live.md` Step 12 | End of the burn-in |
| DEF-14 | Neon plan decision (compute hours shared by production, staging and dev) | Decide | `c11-go-live.md` (C11-D4), Step 1 | C11, before the promotion |
| DEF-15 | **C10-DF3**: hide `app_env` and feature flag values from callers without the secret | Pending | `c10-wiring-and-guard-rails.md` "Deferred" names C11 as the decider; **`c11-go-live.md` does not mention it** | C11. *After C11: add a step or a line to the runbook.* |
| DEF-16 | **C10-U3**: what a lifespan startup failure does to a Railway deploy (optional check, not run) | Open | `c10-wiring-and-guard-rails.md`; `alpha-deployment-plan.md` C10 status ("carried to a later change") | No owner or trigger recorded. *After C11: give it one or close it.* |
| DEF-17 | After C11: update `arch-initial.md` §11's "Custom domain — deferred" bullet, the multi-metro line, and the stale `env-setup.md` notes | Pending | `c11-go-live.md` Step 13 | C11's docs step |

## B. Deferred with a recorded "what reopens it" (plan `DF` tables)

| ID | Item | Status | Where | Reopens when |
|---|---|---|---|---|
| DEF-20 | C9-DF1: an end-of-run retry for transient R2 failures | Decide | `c9-r2-snapshots.md` "Deferred" | A transient `snapshot_error` on more than one day in the first burn-in week |
| DEF-21 | C9-DF2: a circuit breaker for R2 failures | Open | Same | Venue count well past a dozen, or run time starting to matter |
| DEF-22 | C9-DF3: a staging outbox for pages R2 refused | Open | Same | R2 outages costing more than one stale day, or a missed day mattering to a visitor |
| DEF-23 | C9-DF4: a snapshot retention rule | Decide | Same | The burn-in projecting more than half of the free 10 GB a year |
| DEF-24 | C10-DF1: a two-value overlap for rotating `API_SHARED_SECRET` | Open | `c10-wiring-and-guard-rails.md` "Deferred" | The first rotation after production is live |
| DEF-25 | C10-DF2: rate limiting (`slowapi`), and the PQR1-8 decision on the unused `slowapi` and `resend` dependencies | Open | Same | The first anonymous endpoint |
| DEF-26 | C11-DF1: a production `worker-shell` | Open | `c11-go-live.md` "Deferred" | A run that needs Railway's network and cannot be reproduced from the laptop |
| DEF-27 | C11-DF2: resetting staging's data from production | Open | Same | After the burn-in, if staging has drifted enough to matter for a rehearsal |
| DEF-28 | C11-DF3: automating the promotion and its proofs (five parts) | Open | Same | After the first promotion, from the log of which steps were slow or manual |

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

## Maintenance

- **Done = remove the row's status, not the row.** Change the status to `Closed (<date>, <how>)` and keep the ID.
- **A row with "no trigger recorded"** is a gap in its owner document. Add the trigger there, then here.
- **Section A and rows with a C11 note** are to be revised once C11 is done: close what C11 closed, move what it
  deferred again into sections B to F, and add C10-DF3 and C10-U3's resolution to the runbook.
