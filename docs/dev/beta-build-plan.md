# Beta Build Plan — from a live alpha to production use

**Status:** Draft. The scope is grouped into milestones and their cross-workstream dependencies are listed. No decisions, test approach or step lists yet, so this is not ready for plan review.

**Date:** December 3, 2026

**Author model:** Claude Sonnet 5.5

**Version:** v0.2 (Beta). The alpha was v0.1 (`alpha-build-plan.md`, `alpha-deployment-plan.md`).

**Designations:** the plan's own IDs (decisions, deferred items) use the scope `Beta` (`Beta-D1`, `Beta-DF1`), as `Dep` does for the deployment plan. Each milestone, when planned, gets its own scope `Beta<n>` (`Beta1-D2`, `Beta3-K1`); the hyphen tells the two apart. Bare IDs appear only inside the document that defines them. See `conventions.md`.

**Purpose:** The alpha is live at `msp.pebblebeats.com` and its worker runs daily. Beta adds the functionality that makes the application ready to start production usage.

Read `alpha-deployment-plan.md` §2 ("Outcome at sign-off") for what the alpha left open, and `deferred.md` for the register this scope was chosen from.

## 1. How the scope was chosen

- On December 3, 2026 Ari went through the deferred register and marked 25 rows as Beta, then added the two dated items (DEF-60 and DEF-64), because their dates fall while Beta is being worked on.
- The plan groups those 27 rows into **milestones**, one per piece of work that hangs together. A milestone cites every `DEF-<n>` it covers; the register row stays the index entry and this plan owns the detail. Where one register row spans two milestones, the row is split here and the text says so (DEF-51).
- The `Beta<n>` numbers are labels, not an order. The order is in §5, and it is a proposal.
- New features the app does not have yet are still to be added (Ari's note, December 3, 2026).

## 2. Workstreams and milestones

A **workstream** is an area of the code and the services around it. Milestones in different workstreams can run in parallel, except where §4 says they can't.

| Workstream | What it is | Where it lives |
|---|---|---|
| **Pipeline** | The agent worker: fetch, extract, validate, reconcile, commit | `apps/api/agent_worker/` |
| **Product** | The data model, API and public calendar | `apps/api/app/`, `apps/calendar/`, `app/schemas.py` and the generated contract |
| **Platform** | Security and access for anonymous users | The API and the Next.js request path |
| **Operations** | Hosted services, CI and runbooks | Railway, Vercel, Neon, R2, `.github/`, `Makefile` |
| **Admin** | The operator-facing surface | `apps/admin/` (an untouched template today, `arch-initial.md` §7) and the MCP admin server |
| **Quality** | Conventions and review findings that cut across the repo | The whole repo |

| Milestone | Name | Workstream | Covers |
|---|---|---|---|
| Beta1 | Alpha watch items | Operations | DEF-60, DEF-64 |
| Beta2 | Extraction accuracy | Pipeline | DEF-67, DEF-61, DEF-38, DEF-35 |
| Beta3 | Richer listings | Product, with Pipeline | DEF-9, DEF-39, DEF-16, DEF-33, DEF-10 |
| Beta4 | Venue coverage | Pipeline, with Operations | DEF-30, DEF-31, DEF-29 |
| Beta5 | Hardening for anonymous users | Platform | DEF-5, DEF-48, DEF-52, DEF-51 (part: PQR1-21) |
| Beta6 | Community edits and flags | Product, with Platform | DEF-11, DEF-14 |
| Beta7 | Run health and review queues | Admin | DEF-21, DEF-22, DEF-23 |
| Beta8 | Release and environment tooling | Operations | DEF-7, DEF-8, DEF-16, DEF-46 |
| Beta9 | Code quality and conventions | Quality | DEF-51 (the rest), DEF-54 |

## 3. Milestones

### Beta1 — Alpha watch items (Operations)

Two dated reads that fall while Beta is under way. Neither builds anything unless it finds a fault.

| DEF | What | Due | Where |
|---|---|---|---|
| DEF-60 | Read the December 4, 10:00 UTC cron run, the first scheduled fetch on the libraries promoted on December 3. `worker-prod`'s log should end `failed=0`, with `run_history` rows for four venues and a `snapshot_key` on each fetch. If it fails or does not start, roll the worker back to row 9(a)'s target (C11-D8) and open an issue. | December 4, 2026, after 10:00 UTC | `c11-go-live.md` (C11-DF7) |
| DEF-64 | Re-read Neon's compute hours. The 10.19 CU-hours of 250 reading is **not understood** (an earlier reading was higher). About 5 hours a day times the days elapsed confirms or refutes the inference, and decides whether the $5 add-on stays. | Mid-December 2026 | `c11-go-live.md` row 11(c), C11-D4; `arch-initial.md` §10 |

### Beta2 — Extraction accuracy (Pipeline)

The alpha accepted an accuracy miss (Dep-D13). This milestone measures it and works on it.

| DEF | What | Where |
|---|---|---|
| DEF-67 | The accuracy standard is not met (definition of done §2 point 4). Production faults in GitHub issue #129: date typos becoming past-dated shows, lineups flipping between runs so an `update` is not always a real change, a show removed while still upcoming. | GitHub issue #129; `alpha-deployment-plan.md` C11 status and §2; `notes.md` |
| DEF-61 | The labeled accuracy sample from production's stored pages, and the snapshot sampler (C11-D1) it needs. One page can already be read without the sampler: download the object named by the fetch row's `snapshot_key` from R2's dashboard. | `c11-go-live.md` (C11-DF4) |
| DEF-38 | Revisit confidence-based routing (Ari accepted C7's R1 readings and will revisit later). | `c7-pipeline-eval.md`; `alpha-deployment-plan.md` C7 |
| DEF-35 | A2.1's remaining explorations: date-then-lines grouping (A2.1-E6), chunking and two-pass extraction (A2.1-E8), schema-constrained output (A2.1-E5). | `a2.1-extraction-reliability.md` "Deferred explorations" |

### Beta3 — Richer listings (Product, with Pipeline)

More of what a venue's page says, shown on the calendar. This is the one milestone that crosses the whole stack, from extraction to a rendered page.

| DEF | What | Where |
|---|---|---|
| DEF-9 | Richer listings: ticket link, doors time, description, room, pricing detail. | `arch-initial.md` §11 (the owner); `data-model-initial.md` §5 |
| DEF-39 | Follow each listing's detail page lazily for the richer fields. This is the fetch half of DEF-9. | `arch-initial.md` §11 |
| DEF-16 | `show.display_artists`: the listing's verbatim artist text, shown as written (A2.1-E14). | `requirements-initial.md`; `a2.1-extraction-reliability.md` |
| DEF-33 | Per-act start times on the title-split route. C6 noted it was not re-checked against the Icehouse and Dakota pages. | `alpha-deployment-plan.md` C6; `c6-hosted-inference.md` (C6-D7) |
| DEF-10 | Show cancelled and postponed shows with their status (C2-D11). Needs a stored reason, an API field, a badge and labels. A small vertical slice that could be its own milestone. | `arch-initial.md` §11; `api-contract.md`; `c2-api-reads-database.md` |

### Beta4 — Venue coverage (Pipeline, with Operations)

Venues the alpha's fetch and extraction can't read yet.

| DEF | What | Where |
|---|---|---|
| DEF-30 | Deeper venue sources: First Avenue detail pages (A2.1-E9), Mortimer's Wix data (A2.1-E10), an iCal reader (A2.1-E11). | `a2.1-extraction-reliability.md`; `alpha-deployment-plan.md` §8 |
| DEF-31 | Browser fetching (Playwright) for Zhora (A2.1-E12), and a sanctioned route for Midway (A2.1-E13). Needs a Chromium in the worker image, which C8-D2 left out. | `a2.1-extraction-reliability.md`; `c8-worker-on-railway.md` |
| DEF-29 | Image-based show listings, a third route: find and fetch posters, one vision call each, merge, validate. | `arch-initial.md` §11; `alpha-deployment-plan.md` §8 |

### Beta5 — Hardening for anonymous users (Platform)

What the API and the app need before the first anonymous write exists. It is a prerequisite for Beta6.

| DEF | What | Where |
|---|---|---|
| DEF-5 | Rate limiting (`slowapi`), and the PQR1-8 decision on the unused `slowapi` and `resend` dependencies. Waits on "the first anonymous endpoint". | `c10-wiring-and-guard-rails.md` "Deferred" (C10-DF2) |
| DEF-48 | Authenticating `/docs`; per-user identity, sessions and CSRF protection. Waits on the community edit and flag endpoints. | `c10-wiring-and-guard-rails.md` "Not doing" |
| DEF-52 | PQR1-5's id-list length cap, deliberately not done in the alpha. | `issues/pqr1-5-id-bounds-and-error-shape.md` |
| DEF-51 (part) | **PQR1-21:** the fetch trusts `venue.calendar_url` completely (a value that doesn't start with `http` is read as a local file path). Rated Medium, High before community edits. **PQR1-22** (the prompt-injection edge that remains) is a candidate to join it; see §6. | `review/2026-11-06-python-code-quality-review.md` §8 |

### Beta6 — Community edits and flags (Product, with Platform)

| DEF | What | Where |
|---|---|---|
| DEF-11 | Public edit and flag endpoints, with Turnstile and Resend; the `contributor`, `flag` and `venue_submission` tables. | `arch-initial.md` §11; `alpha-deployment-plan.md` §8 |
| DEF-14 | Per-record protection tiers and a contributor trust tier. Waits on verification and edits existing. | `arch-initial.md` §11; `data-model-initial.md` §5 |

### Beta7 — Run health and review queues (Admin)

| DEF | What | Where |
|---|---|---|
| DEF-21 | Production run-health monitoring in the admin app, from label-free signals: escalations, churn, withheld removals, `needs_review`. | `arch-initial.md` §11 |
| DEF-22 | A review flag and surface for uncertain act splits ("Flange August Back to Back"). Planned with DEF-21. | `arch-initial.md` §11; `c6-hosted-inference.md`; `c7-pipeline-eval.md` |
| DEF-23 | A `needs_review` queue for reconcile's flagged decisions. Planned with DEF-21. | `a5-reconcile.md`, `a6-commit.md` "Not doing" |

### Beta8 — Release and environment tooling (Operations)

| DEF | What | Where |
|---|---|---|
| DEF-8 | Automating the promotion and its proofs (C11-DF3, five parts): `make promote SHA=…`, `make verify-env ENV=…`, a CI job that upgrades a Postgres seeded at the previous revision, and two more in the runbook. | `c11-go-live.md` "Deferred" |
| DEF-7 | Resetting staging's data from production (C11-DF2). It needs C3's whole "Neon roles" sequence after the reset. | `c11-go-live.md` "Deferred" |
| DEF-46 | Run B6's end-to-end suite against a deployed staging. The harness is built for the local stack only. | `alpha-deployment-plan.md` §8; `b6-accessibility-and-e2e.md` |
| DEF-16 | C10-U3: what a lifespan startup failure does to a Railway deploy. The local half is confirmed; the Railway half is unverified. | `c10-wiring-and-guard-rails.md`; `environments.md` |

### Beta9 — Code quality and conventions (Quality)

| DEF | What | Where |
|---|---|---|
| DEF-51 (the rest) | The open Python review findings other than PQR1-21: PQR1-6, 9, 10, 13, 14, 16, 18, 19, 20 and 22 (PQR1-8 is with DEF-5 in Beta5). PQR1-10, comment density and internal plan IDs, is Ari's decision and touches almost every file. | `review/2026-11-06-python-code-quality-review.md` §8 |
| DEF-54 | American spelling `labeled`: step B (prose and comments) and step C (everything, with a re-baseline). | `arch-initial.md` §11 |

## 4. Cross-workstream dependencies

Each row is a place where one workstream has to wait for, or coordinate with, another. "Confirm" means I read it as likely but did not verify it.

| # | From | Needs | Why |
|---|---|---|---|
| 1 | Beta6 (Product) | Beta5 (Platform) first | DEF-5 waits on "the first anonymous endpoint", DEF-48 on the community edit and flag endpoints, and PQR1-21 (fetch hardening) must land **before** venues become community-editable. |
| 2 | Beta3 (Product, Pipeline) | The generated contract rebuilt | A change to `app/schemas.py` regenerates `lib/api-types.ts` and the fixtures. `AGENTS.md` says to keep schema changes in their own early PR so the frontend branches can rebase onto them. Beta3 changes the schema for DEF-9, DEF-10 and DEF-16, and likely a migration. |
| 3 | Beta3 and Beta2 (both Pipeline) | Sequencing, not parallel | DEF-67's fixes (date validation, lineup churn, removals) and Beta3's new fields both change extraction, validation and reconcile. The alpha ran A5 and A6 one at a time for the same reason (`AGENTS.md`). Confirm. |
| 4 | Beta3 (DEF-39) and Beta4 (DEF-30) | Shared detail-page fetch | DEF-30 notes it overlaps DEF-9's detail-page fetch (First Avenue detail pages), so one fetch design should serve both. |
| 5 | Beta3 and Beta4 | Beta2's measurement (DEF-61) | New fields and new venues need the labeled sample to show whether accuracy held. DEF-61's own trigger names "Beta's venue additions". |
| 6 | Beta4 (Pipeline) | Operations: worker image and cost | DEF-31 needs a Chromium in the worker image (C8-D2 left one out), which changes the image the `Worker image` CI check builds. DEF-29 adds one vision call per poster to the DeepInfra bill. Confirm both against C8 and `arch-initial.md` §10. |
| 7 | Beta7 (Admin) | An authenticated admin surface | `apps/admin/` is an untouched template with no v1 role (`arch-initial.md` §7), and it would show run history. That needs the identity and sessions in DEF-48 (Beta5), or a simpler gate chosen on purpose. Decision for Ari. |
| 8 | Beta7 (Admin) | Beta6's flags, possibly | Community flags (DEF-11) may want to land in the same review queue as DEF-23. Confirm; it decides whether the queue is built once or twice. |
| 9 | Beta6 (Product) | External accounts | Turnstile and Resend need accounts and keys on Vercel and Railway. These are steps only Ari can do. |
| 10 | Beta8 (DEF-46, DEF-7) | Each other | The e2e suite runs on sample data. If DEF-7 puts production data on staging, the suite's assumptions change. Confirm. |
| 11 | Beta9 (DEF-54, PQR1-10) | A quiet repo | Step C of the spelling change renames identifiers repo-wide, and PQR1-10 touches comments in almost every file. Any branch open at the time conflicts. Run them when no other milestone is mid-flight. |
| 12 | Beta1 (DEF-64) | Cost of the rest | Whether the $5 Neon add-on stays decides the compute budget for adding venues (Beta4) and community writes (Beta6). Soft dependency. |

## 5. A possible order (proposal, not decided)

1. **Beta1** on its dates, alongside whatever starts first.
2. **Beta9's repo-wide steps** (DEF-54, PQR1-10) at the very start, while nothing else is in flight, or at a boundary later (dependency 11).
3. **Beta2**, with DEF-61 first so everything after it can be measured (dependency 5).
4. **Beta3** and **Beta4** next, then Beta8 in parallel since it is Operations (dependency 4).
5. **Beta5**, then **Beta6** (dependency 1). Beta7 after the admin access decision (dependency 7).

## 6. Open points for Ari

- **DEF-51 is split.** PQR1-21 goes to Beta5 because it must land before community edits. Should **PQR1-22** (the prompt-injection edge) join it? Venue HTML becomes less trusted once venues are community-submitted. Do you want PQR1-20 (unpaginated list endpoints) there too?
- **DEF-60 and DEF-64 are still under "Dated" in the register**, as you asked for no register change. They are also Beta1 here. Want the register to say so?
- **Beta3 holds five items.** DEF-10 and DEF-33 could each be split out. Say if you want smaller milestones.
- **Beta7's admin access (dependency 7).** Authenticated admin with real sessions, or a simple gate first?
- **The order in §5** is mine. It is built from the dependencies, not from what matters most to you.

## 7. To be written

- Decisions (`Beta-D…`) and each milestone's own plan file
- Test approach
- Which items are [fill-in] and which are [written]
- Verification
