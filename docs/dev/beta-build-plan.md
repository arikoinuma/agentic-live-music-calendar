# Beta Build Plan — from a live alpha to production use

**Status:** Draft. Scope list only; Ari is adding the detail. No milestones, decisions or test approach yet, so this is not ready for plan review.

**Date:** December 3, 2026

**Author model:** Claude Sonnet 5.5

**Version:** v0.2 (Beta). The alpha was v0.1 (`alpha-build-plan.md`, `alpha-deployment-plan.md`).

**Designations:** the plan's own IDs (decisions, deferred items) use the scope `Beta` (`Beta-D1`, `Beta-DF1`), as `Dep` does for the deployment plan. Each milestone, when planned, gets its own scope `BT<n>` (`BT1-D2`). Bare IDs appear only inside the document that defines them. See `conventions.md`.

**Purpose:** The alpha is live at `msp.pebblebeats.com` and its worker runs daily. Beta adds the functionality that makes the application ready to start production usage.

Read `alpha-deployment-plan.md` §2 ("Outcome at sign-off") for what the alpha left open, and `deferred.md` for the register this scope was chosen from.

## 1. How the scope was chosen

- On December 3, 2026 Ari went through the deferred register and marked the rows below as **Beta**. Each keeps its `DEF-<n>` ID, and its row in `deferred.md` stays the index entry; this plan owns the detail.
- Rows not listed here stay in the register under their own horizon. Nothing here is final until Ari adds the detail and approves the plan.
- New features the app does not have yet are still to be added to this scope (Ari's note, December 3, 2026).

## 2. Scope (from the register)

### Product

| ID | Item | Where | Why it was deferred |
|---|---|---|---|
| DEF-9 | Richer listings: ticket link, doors time, description, room, pricing detail (one milestone, after C6's gate settled) | `arch-initial.md` §11; `data-model-initial.md` §5 (the same text, duplicated; arch §11 is the owner) | After C6's gate passed or was accepted (Dep-D13: accepted November 6), when planned |
| DEF-10 | Showing cancelled and postponed shows with their status (C2-D11) | `arch-initial.md` §11; `api-contract.md`; `c2-api-reads-database.md` | Ari's call; needs a stored reason, an API field, a badge and labels |
| DEF-11 | Public edit and flag endpoints, with Turnstile and Resend; the `contributor`, `flag` and `venue_submission` tables | `alpha-deployment-plan.md` §8; `arch-initial.md` §11; `alpha-build-plan.md` §8; `env-setup.md` | The app accommodates an anonymous public user |
| DEF-14 | Per-record protection tiers and a contributor trust tier | `arch-initial.md` §11; `data-model-initial.md` §5 | Once verification and edits exist |
| DEF-16 | `show.display_artists`, the listing's verbatim artist text shown as written (A2.1-E14) | `requirements-initial.md`; `a2.1-extraction-reliability.md` | Ari: "good enough to move forward"; no trigger recorded |
| DEF-21 | Production run-health monitoring in the admin app (label-free signals: escalations, churn, withheld removals, `needs_review`) | `arch-initial.md` §11 | The hosted alpha has run on a schedule for about a week |
| DEF-22 | A review flag and surface for uncertain act splits ("Flange August Back to Back") | `arch-initial.md` §11; `c6-hosted-inference.md`; `c7-pipeline-eval.md` | With the run-health work (DEF-21) |
| DEF-23 | A `needs_review` queue for reconcile's flagged decisions | `a5-reconcile.md`, `a6-commit.md` "Not doing" | With DEF-21 |

### Pipeline

| ID | Item | Where | Why it was deferred |
|---|---|---|---|
| DEF-29 | Image-based show listings, a third route (find and fetch posters, one vision call each, merge, validate) | `arch-initial.md` §11; `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8 | More venues turn out to need it (Ari, October 11) |
| DEF-30 | Deeper venue sources: First Avenue detail pages (A2.1-E9), Mortimer's Wix data (A2.1-E10), an iCal reader (A2.1-E11) | `alpha-deployment-plan.md` §8; `a2.1-extraction-reliability.md` | Ari's call; no trigger recorded. Overlaps DEF-9's detail-page fetch |
| DEF-31 | Browser fetching (Playwright) for Zhora (A2.1-E12); a sanctioned route for Midway (A2.1-E13) | `alpha-deployment-plan.md` §8; `a2.1-extraction-reliability.md` | A venue that needs it and a Chromium image (C8-D2 left a browser out) |
| DEF-33 | Per-act start times on the title-split route | `alpha-deployment-plan.md` C6 (the one unchecked box); `c6-hosted-inference.md` (C6-D7: "defer again") | A page that states per-act times; C6 noted it was not re-checked against the Icehouse and Dakota pages |
| DEF-35 | A2.1's remaining explorations: date-then-lines grouping (A2.1-E6), chunking and two-pass extraction (A2.1-E8), schema-constrained output (A2.1-E5) | `a2.1-extraction-reliability.md` "Deferred explorations" | A2.1-E6: another venue with Terminal Bar's layout. A2.1-E8: very long pages. A2.1-E5: parse failures |
| DEF-38 | Revisit confidence-based routing (Ari accepted C7's R1 readings and will revisit later) | `c7-pipeline-eval.md` status; `alpha-deployment-plan.md` C7 | No trigger recorded |
| DEF-39 | Following each listing's detail page lazily for richer fields (the fetch half of DEF-9) | `arch-initial.md` §11 | With DEF-9 |
| DEF-61 | **C11-DF4**: the labeled accuracy sample from production's stored pages, and the snapshot sampler (C11-D1) it needed | `c11-go-live.md` (C11-DF4); `alpha-deployment-plan.md` §2 point 4 | Beta's venue additions or accuracy work, or a discrepancy that the source page and audit trail cannot explain. One page can be read without the sampler: download the object named by the fetch row's `snapshot_key` from R2's dashboard |
| DEF-67 | **The accuracy standard is not met** (definition of done §2 point 4; Ari accepted the miss, Dep-D13): production faults in GitHub issue #129 (date typos becoming past-dated shows, lineups flipping between runs so an `update` is not always a real change, a show removed while still upcoming) | GitHub issue #129; `alpha-deployment-plan.md` C11 status and §2; `notes.md` (three C11 burn-in entries) | Beta accuracy work (also DEF-61). Dep-D13 made the result not a gate |

### Infrastructure

| ID | Item | Where | Why it was deferred |
|---|---|---|---|
| DEF-5 | C10-DF2: rate limiting (`slowapi`), and the PQR1-8 decision on the unused `slowapi` and `resend` dependencies | `c10-wiring-and-guard-rails.md` "Deferred" | The first anonymous endpoint |
| DEF-7 | C11-DF2: resetting staging's data from production (kept deferred by Ari at C11 Step 12, December 3, 2026) | `c11-go-live.md` "Deferred" | After the burn-in, if staging has drifted enough to matter for a rehearsal |
| DEF-8 | C11-DF3: automating the promotion and its proofs (five parts) (kept deferred by Ari at C11 Step 12, December 3, 2026) | `c11-go-live.md` "Deferred" | After the first promotion, from the log of which steps were slow or manual |
| DEF-46 | Run B6's end-to-end suite against a deployed staging | `alpha-deployment-plan.md` §8; `b6-accessibility-and-e2e.md` | The hosted phase wants it; the harness is built for the local stack only |
| DEF-48 | Authenticating `/docs`; per-user identity, sessions and CSRF protection | `c10-wiring-and-guard-rails.md` "Not doing" | The community edit and flag endpoints (DEF-11) |

### Quality & process

| ID | Item | Where | Why it was deferred |
|---|---|---|---|
| DEF-51 | Python code review findings still open: PQR1-6, 8, 9, 10, 13, 14, 16, 18, 19, 20, 21, 22 | `review/2026-11-06-python-code-quality-review.md` §8 (the tracker) | PQR1-21 (fetch hardening) must land **before** venues become community-editable; PQR1-10 is Ari's decision |
| DEF-52 | PQR1-5's id-list length cap (deliberately not done) | Review tracker; `issues/pqr1-5-id-bounds-and-error-shape.md` | Ari decided: deferred |
| DEF-54 | American spelling `labeled` across the codebase: step B (prose and comments) and step C (everything, with a re-baseline) | `arch-initial.md` §11 | A re-baseline is happening anyway, or the remaining `labelled` bothers a reader |

## 3. Open points

Decided December 3, 2026 (Ari): **DEF-21** (run-health monitoring) joins Beta because DEF-22 and DEF-23 build on it, and **DEF-5, DEF-14 and DEF-48** join because the public edit and flag endpoints (DEF-11) trigger them.

Seen while collecting the scope; none is decided.

- **Ordering around DEF-11.** DEF-5 (rate limiting) waits on "the first anonymous endpoint", DEF-48 (`/docs` authentication, sessions, CSRF) on the community edit and flag endpoints, and DEF-14 (protection tiers) on verification and edits. DEF-51 (the PQR1-21 fetch hardening) must land **before** venues become community-editable.
- **DEF-9, DEF-30 and DEF-39 overlap.** DEF-9 is the richer listing fields, DEF-39 is the detail-page fetch that feeds it, and DEF-30 is the per-venue sources that overlap that fetch.
- **DEF-61 and DEF-67 are both about accuracy.** DEF-67 is the standard the alpha missed (GitHub issue #129); DEF-61 is the labeled sample that measures it.

## 4. To be written

- Milestones and their order
- Decisions
- Test approach
- Which items are [fill-in] and which are [written]
- Verification
