# Deferred register

One list of everything the project has decided to come back to, so "what is deferred?" has one answer. Built
December 3, 2026 from an audit of every document in `docs/`, and restructured the same day: open items first,
sorted by when they matter, and a closed list at the bottom.

## How to read this

- **This is an index, not the reasoning.** Each row points at the document that holds the why and the reopen
  condition. When the two disagree, the owner document wins; fix the row.
- **"Deferred" means: decided to come back to, and not built.** A permanent non-goal ("we will not get past
  Midway's bot challenge", [A2.1-D3: unreachable venues stay out of A2.1]) is not here, and neither is anything already done when it was first written
  down.
- **IDs are `DEF-<n>`** (scope `DEF`, `conventions.md`). They were numbered once, on December 3, 2026, when the
  register took its present shape. From then on a logged item keeps its ID for good: IDs are only added, never
  renumbered, never reused and never deleted. Gaps in the sequence are normal, and an ID says nothing about
  priority or horizon.
- **Plan-level IDs keep their own scope** ([C9-DF1: end-of-run retry pass deferred], [A2.1-E4: thinking off or on], [C6-D7: per-act start times accepted as lost]). The row's "Where" column gives the home.
- **The "Workstream" column** is one of the six workstreams defined in `conventions.md` ("Terms"): Pipeline, Product,
  Platform, Operations, Admin or Quality. A row has one, the workstream where most of its work lands. A milestone in
  `beta-build-plan.md` can name a second one ("Product, with Pipeline"), and a row can differ from its milestone's
  primary workstream for that reason. The Closed list has no such column.
- **Two lists.** *Open* holds what is still deferred, grouped by horizon. *Closed* (at the bottom) holds what was
  logged as deferred and later done, decided against or dropped.

**Horizons** (the sub-headings under Open):

| Horizon | Meaning |
|---|---|
| Dated | Has a calendar date: a check or decision due on or after a day. |
| Beta | Chosen for Beta scope. The Beta plan owns the detail; the row points at it. |
| Triggered | Waits for a named event. The "Reopens when" column says which. |
| Someday | No date and no trigger. May end as "Won't do" in the Closed list. |
| Untriaged | A temporary holding place for rows nobody has placed yet. It should be empty once the triage pass is done. |

**Maintenance**

- **Adding an item:** add its row here, in the same change that records it in the owner document, under the horizon
  that fits (or Untriaged), with a new ID taken from the top of the sequence. Say in "Reopens when" what would
  bring it back. A row that says "no trigger recorded" is a gap in its owner document: add the trigger there, then here.
- **Changing horizon:** move the row to the new sub-heading. The ID stays.
- **Closing an item:** move the row to the Closed list with the date and how it ended (`Done`, `Decided against`,
  `Won't do`), and keep the ID and the row's "Where".

## Open

### Dated

| ID | Gloss | Workstream | Item | Due | Where | What to check |
| --- | --- | --- | --- | --- | --- | --- |
| DEF-64 | Re-reading Neon's compute hours in mid-December | Operations | Re-read Neon's compute hours in mid-December: the 10.19 CU-hours of 250 reading is **not understood** (an earlier reading was higher) | Mid-December 2026 | `c11-go-live.md` row 11(c), ([C11-D4: Neon plan before promotion]); `arch-initial.md` §10 | About 5 hours a day times the days elapsed confirms or refutes the inference; decides whether the $5 add-on stays |

### Beta

Chosen for the Beta scope on December 3, 2026 (the goal: what the app needs before it starts real production use). The Beta plan, `beta-build-plan.md`, owns the detail; "Reopens when" is kept as the reason the item was deferred.

| ID | Gloss | Workstream | Item | Where | Reopens when |
| --- | --- | --- | --- | --- | --- |
| DEF-5 | Rate limiting, and the unused dependencies | Platform | [C10-DF2: rate limiting deferred]: rate limiting (`slowapi`), and the [PQR1-8: Declared but unused runtime dependencies] decision on the unused `slowapi` and `resend` dependencies | `c10-wiring-and-guard-rails.md` "Deferred" | The first anonymous endpoint |
| DEF-7 | Resetting staging's data from production | Operations | [C11-DF2: staging reset from production deferred]: resetting staging's data from production (kept deferred by Ari at C11 Step 12, December 3, 2026) | `c11-go-live.md` "Deferred" | After the burn-in, if staging has drifted enough to matter for a rehearsal |
| DEF-8 | Automating the promotion and its proofs | Operations | [C11-DF3: automating promotion deferred]: automating the promotion and its proofs (five parts) (kept deferred by Ari at C11 Step 12, December 3, 2026) | `c11-go-live.md` "Deferred" | After the first promotion, from the log of which steps were slow or manual |
| DEF-9 | Richer listing fields: ticket link, doors time, description, room, pricing | Product | Richer listings: ticket link, doors time, description, room, pricing detail (one milestone, after C6's gate settled) | `arch-initial.md` §11; `data-model-initial.md` §5 (the same text, duplicated; arch §11 is the owner) | After C6's gate passed or was accepted ([Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60]: accepted November 6), when planned |
| DEF-10 | Showing cancelled and postponed shows with their status | Product | Showing cancelled and postponed shows with their status ([C2-D11: cancelled shows display deferred]) | `arch-initial.md` §11; `api-contract.md`; `c2-api-reads-database.md` | Ari's call; needs a stored reason, an API field, a badge and labels |
| DEF-11 | Public edit and flag endpoints, with Turnstile and Resend | Product | Public edit and flag endpoints, with Turnstile and Resend; the `contributor`, `flag` and `venue_submission` tables | `alpha-deployment-plan.md` §8; `arch-initial.md` §11; `alpha-build-plan.md` §8; `env-setup.md` | The app accommodates an anonymous public user |
| DEF-14 | Protection tiers and a contributor trust tier | Product | Per-record protection tiers and a contributor trust tier | `arch-initial.md` §11; `data-model-initial.md` §5 | Once verification and edits exist |
| DEF-16 | The display_artists field: artist text as written | Product | `show.display_artists`, the listing's verbatim artist text shown as written ([A2.1-E14: artist display text vs associations]) | `requirements-initial.md`; `a2.1-extraction-reliability.md` | Ari: "good enough to move forward"; no trigger recorded |
| DEF-21 | Production run-health monitoring in the admin app | Admin | Production run-health monitoring in the admin app (label-free signals: escalations, churn, withheld removals, `needs_review`) | `arch-initial.md` §11 | The hosted alpha has run on a schedule for about a week |
| DEF-22 | Review flag and surface for uncertain act splits | Admin | A review flag and surface for uncertain act splits ("Flange August Back to Back") | `arch-initial.md` §11; `c6-hosted-inference.md`; `c7-pipeline-eval.md` | With the run-health work ([DEF-21: Production run-health monitoring in the admin app]) |
| DEF-23 | needs_review queue for reconcile's flagged decisions | Admin | A `needs_review` queue for reconcile's flagged decisions | `a5-reconcile.md`, `a6-commit.md` "Not doing" | With DEF-21 |
| DEF-29 | Image-based show listings, a third route | Pipeline | Image-based show listings, a third route (find and fetch posters, one vision call each, merge, validate) | `arch-initial.md` §11; `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8 | More venues turn out to need it (Ari, October 11) |
| DEF-30 | Deeper venue sources: detail pages, Mortimer's data, an iCal reader | Pipeline | Deeper venue sources: First Avenue detail pages ([A2.1-E9: First Avenue detail pages for times]), Mortimer's Wix data ([A2.1-E10: Mortimer's Wix event data]), an iCal reader ([A2.1-E11: iCal reader for calendar feeds]) | `alpha-deployment-plan.md` §8; `a2.1-extraction-reliability.md` | Ari's call; no trigger recorded. Overlaps [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing]'s detail-page fetch |
| DEF-31 | Browser fetching, and a sanctioned route for Midway | Pipeline | Browser fetching (Playwright) for Zhora ([A2.1-E12: browser fetching with Playwright]); a sanctioned route for Midway ([A2.1-E13: a sanctioned route for Midway]) | `alpha-deployment-plan.md` §8; `a2.1-extraction-reliability.md` | A venue that needs it and a Chromium image ([C8-D2: base image from Playwright] left a browser out) |
| DEF-33 | Per-act start times on the title-split route | Pipeline | Per-act start times on the title-split route | `alpha-deployment-plan.md` C6 (the one unchecked box); `c6-hosted-inference.md` ([C6-D7: per-act start times accepted as lost]: "defer again") | A page that states per-act times; C6 noted it was not re-checked against the Icehouse and Dakota pages |
| DEF-35 | A2.1's remaining explorations | Pipeline | A2.1's remaining explorations: date-then-lines grouping ([A2.1-E6: group a date's lines before the model]), chunking and two-pass extraction ([A2.1-E8: chunking long pages]), schema-constrained output ([A2.1-E5: schema-constrained output]) | `a2.1-extraction-reliability.md` "Deferred explorations" | A2.1-E6: another venue with Terminal Bar's layout. A2.1-E8: very long pages. A2.1-E5: parse failures |
| DEF-38 | Revisiting confidence-based routing | Pipeline | Revisit confidence-based routing (Ari accepted C7's R1 readings and will revisit later) | `c7-pipeline-eval.md` status; `alpha-deployment-plan.md` C7 | No trigger recorded |
| DEF-39 | The detail-page fetch | Pipeline | Following each listing's detail page lazily for richer fields (the fetch half of DEF-9) | `arch-initial.md` §11 | With DEF-9 |
| DEF-46 | Running B6's end-to-end suite against a deployed staging | Operations | Run B6's end-to-end suite against a deployed staging | `alpha-deployment-plan.md` §8; `b6-accessibility-and-e2e.md` | The hosted phase wants it; the harness is built for the local stack only |
| DEF-48 | Authenticating /docs: identity, sessions and CSRF | Platform | Authenticating `/docs`; per-user identity, sessions and CSRF protection | `c10-wiring-and-guard-rails.md` "Not doing" | The community edit and flag endpoints ([DEF-11: Public edit and flag endpoints, with Turnstile and Resend]) |
| DEF-51 | Review findings that belong before anonymous users | Quality | Python code review findings still open: [PQR1-6: Four modules break the every-module-has-a-docstring rule], 8, 9, 10, 13, 14, 16, 18, 19, 20, 21, 22 | `review/2026-11-06-python-code-quality-review.md` §8 (the tracker) | [PQR1-21: The fetch trusts venue.calendar_url completely] (fetch hardening) must land **before** venues become community-editable; [PQR1-10: Comment density and internal plan IDs make the code hard to read] is Ari's decision |
| DEF-52 | PQR1-5's id-list length cap | Platform | [PQR1-5: An out-of-range id is a 500, not a 404 or 422]'s id-list length cap (deliberately not done) | Review tracker; `issues/pqr1-5-id-bounds-and-error-shape.md` | Ari decided: deferred |
| DEF-54 | American spelling: labeled | Quality | American spelling `labeled` across the codebase: step B (prose and comments) and step C (everything, with a re-baseline) | `arch-initial.md` §11 | A re-baseline is happening anyway, or the remaining `labelled` bothers a reader |
| DEF-61 | The labeled accuracy sample, and the snapshot sampler | Pipeline | **[C11-DF4: labeled accuracy sample deferred]**: the labeled accuracy sample from production's stored pages, and the snapshot sampler ([C11-D1: what C11 builds]) it needed | `c11-go-live.md` (C11-DF4); `alpha-deployment-plan.md` §2 point 4 | Beta's venue additions or accuracy work, or a discrepancy that the source page and audit trail cannot explain. One page can be read without the sampler: download the object named by the fetch row's `snapshot_key` from R2's dashboard |
| DEF-67 | The accuracy standard is not met | Pipeline | **The accuracy standard is not met** (definition of done §2 point 4; Ari accepted the miss, Dep-D13): production faults in GitHub issue #129 (date typos becoming past-dated shows, lineups flipping between runs so an `update` is not always a real change, a show removed while still upcoming) | GitHub issue #129; `alpha-deployment-plan.md` C11 status and §2; `notes.md` (three C11 burn-in entries) | Beta accuracy work (also [DEF-61: The labeled accuracy sample, and the snapshot sampler]). Dep-D13 made the result not a gate |
| DEF-71 | A reader for DICE venue pages | Pipeline | A reader for the schema.org events on DICE's venue pages, for Cloudland, Zhora Darling and Underground (added December 8, 2026, Ari) | `beta-build-plan.md` (DEF-71); `implementations/beta/beta2-add-venues.md` | New for Beta2: the venue survey found these three read through DICE |
| DEF-72 | Calendar pages that overrun the model's output limit | Pipeline | Long calendar pages that use all the model's output tokens before the list ends, so the fetch fails (Dubliner, Berlin) | `beta-build-plan.md` (DEF-72); `notes.md` | New for Beta2: found by the venue survey, December 8, 2026 |

### Triggered

None yet. Placed during the triage pass.

### Someday

None yet. Placed during the triage pass.

### Untriaged

Every other open item, in ID order. Nothing here has been judged yet.

| ID | Gloss | Workstream | Item | Where | Reopens when |
| --- | --- | --- | --- | --- | --- |
| DEF-1 | Lifespan startup failure on a Railway deploy (unverified) | Operations | [C10-U3: lifespan failure keeps old deployment]: what a lifespan startup failure does to a Railway deploy (optional check, not run; the local half is confirmed, the Railway half is unverified) | `c10-wiring-and-guard-rails.md`; `environments.md` ("Checks recorded", C10) | "Until someone does it": delete the secret on staging and watch the redeploy fail while the old deploy keeps serving. No owner |
| DEF-2 | Circuit breaker for R2 failures | Pipeline | [C9-DF2: circuit breaker deferred]: a circuit breaker for R2 failures | `c9-r2-snapshots.md` "Deferred" | Venue count well past a dozen, or run time starting to matter |
| DEF-3 | Staging outbox for pages R2 refused | Pipeline | [C9-DF3: staging outbox deferred]: a staging outbox for pages R2 refused | `c9-r2-snapshots.md` "Deferred" | R2 outages costing more than one stale day, or a missed day mattering to a visitor |
| DEF-4 | Two-value overlap for rotating the API shared secret | Operations | [C10-DF1: overlap for secret rotation deferred]: a two-value overlap for rotating `API_SHARED_SECRET` | `c10-wiring-and-guard-rails.md` "Deferred" | The first rotation after production is live |
| DEF-6 | Production worker-shell | Operations | [C11-DF1: production worker shell deferred]: a production `worker-shell` (kept deferred by Ari at C11 Step 12, December 3, 2026) | `c11-go-live.md` "Deferred" | A run that needs Railway's network and cannot be reproduced from the laptop |
| DEF-12 | Genre, instrument and member vocabularies, and socials on venues and artists | Product | The genre, instrument and member vocabularies and join tables; `socials` on venues and artists | `alpha-build-plan.md` §8; `api-contract.md` §6 | No UI edits them yet |
| DEF-13 | Artist stub state, and artist merge or de-duplication | Product | Artist "stub" state, and artist merge or de-duplication (a decision memory for ambiguous artists) | `requirements-initial.md`; `data-model-initial.md` §5; `a5-reconcile.md` "Not doing" | Possible v2; no trigger recorded |
| DEF-15 | Event (festival) pages and event rows | Product | Event (festival) pages and `event` rows | `requirements-initial.md` ("perhaps v2"); `a6-commit.md` | No trigger recorded |
| DEF-17 | Revert as a user-facing action | Product | Revert as a user-facing action (the snapshots exist) | `alpha-build-plan.md` §8; `a6-commit.md` | No trigger recorded |
| DEF-18 | Past-dates toggle, genre filter and text search on the calendar | Product | Past-dates toggle, genre filter and text search on the calendar. Ari (December 11, 2026): the toggle should show past shows already in the database, not fetch past events, and may be v1 and not Beta | `b3-the-calendar.md` "Not doing"; `requirements-initial.md` ("later") | No trigger recorded |
| DEF-19 | Chat search and vector storage | Product | Chat search, vector storage (Upstash Vector) | `alpha-deployment-plan.md` §8; `arch-initial.md` §11 | Chat search is built |
| DEF-20 | The MCP admin server, and the purpose of apps/admin | Admin | The MCP admin server; the purpose of `apps/admin` | `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8 | The pipeline is finished and an operational interface is wanted |
| DEF-24 | What a URL with no metro slug shows: a metro chooser and GET /metros | Product | What a visitor sees at a URL with no metro slug: a metro chooser and `GET /metros` | `arch-initial.md` §11; `c4-metro-hosts.md` ([C4-D5: apex chooser is a redirect]) | A second metro goes live |
| DEF-25 | Scoping queries by metro, metro aliases, and multi-region | Product | Scoping every query by metro; metro aliases (`chicago`); multi-region | `alpha-deployment-plan.md` §8; `arch-initial.md` §11; `data-model-initial.md` §5 | A second metro area |
| DEF-26 | Metro-aware fetch scheduling | Pipeline | Metro-aware fetch scheduling | `arch-initial.md` §11; `c8-worker-on-railway.md` ([C8-D5: cron expression in UTC]) | A second metro in a different timezone |
| DEF-27 | Calendar data loading and caching | Product | Calendar data loading and caching (load the whole future calendar once, filter client-side) | `arch-initial.md` §11; `b2-routes-and-data-loading.md` ([B2-D1: no persistent caching in B2]) | Ari: worth building deliberately; no date |
| DEF-28 | Event, artist-page and day-view extras | Product | Event, artist-page and day-view extras: JSON-LD on the artist page, previous and next day links, "The"-insensitive venue sort | `b4-detail-pages.md` "Not doing" | No trigger recorded |
| DEF-32 | Metro-timezone browser fetch, compared with the rendered page | Pipeline | Fetch through a metro-timezone browser, compare extraction with the rendered page, and a screenshot audit | `arch-initial.md` §11 (cited as §10 elsewhere until December 3) | A second venue shows a rendering-dependent error the embedded-events reader does not cover |
| DEF-34 | Thinking on and off for the splitter or page model | Pipeline | Thinking on and off for the splitter or page model ([A2.1-E4: thinking off or on]), never compared | `a2.1-extraction-reliability.md`; `alpha-deployment-plan.md` C6 ("not compared") | Latency or cost starting to matter; a one-flag experiment |
| DEF-36 | Promote ACT_NOT_IN_TITLE from a warning to an error | Pipeline | Promote `ACT_NOT_IN_TITLE` from a warning to an error | `c6-hosted-inference.md` Step 10; `c7-pipeline-eval.md` ([C7-D8: validation ideas handed on from C5]) | Evidence it is reliable; no trigger recorded |
| DEF-37 | Replaying extraction from saved snapshots | Pipeline | Replay extraction from saved snapshots, so dev and staging need not refetch venue sites | `alpha-deployment-plan.md` C9 ("idea, not scoped"); `c9-r2-snapshots.md` "Not doing" | No trigger recorded |
| DEF-40 | Ephemeral PR environments on Railway and Neon | Operations | Ephemeral PR environments on Railway and Neon; the Neon–Vercel integration ([Dep-D14: Neon–Vercel preview-branch integration skipped for now]) | `alpha-deployment-plan.md` §8; `env-setup.md` | Revisit for ephemeral previews |
| DEF-41 | A dev Railway service, dev worker and dev R2 bucket | Operations | A `dev` Railway service, a `dev` worker, a `dev` R2 bucket, and seeding `dev` | `c3-environments-and-deploy.md` ([C3-D1: cost finding and its effect]); `c8-worker-on-railway.md` ([C8-D1: which environments get a worker now]); `c9-r2-snapshots.md` ([C9-D3: which buckets now]); `c10-wiring-and-guard-rails.md` | `dev` is needed for a hosted trial; "on demand" |
| DEF-42 | A custom domain for the API | Operations | A custom domain for the API (the browser never calls it) | `alpha-deployment-plan.md` §8 | Something needs it |
| DEF-43 | Database-backed and vendor feature flags | Operations | Database-backed, Vercel and vendor feature flags ([Dep-D17: Feature flags as typed, per-environment variables behind one interface]) | `alpha-deployment-plan.md` §8; `c3.1-feature-flags.md` | C3.1 lists what brings each back |
| DEF-44 | Automating the steps of adding a feature flag | Operations | Automating the steps of adding a feature flag (generated inventory, `make flags-new`) | `alpha-deployment-plan.md` §8 | Needs a milestone number or an issue record when picked up |
| DEF-45 | Vercel's treatment of the FLAG_* wildcard in turbo.json | Operations | Check Vercel's treatment of the `FLAG_*` wildcard in `turbo.json` | `environments.md`; `c3.1-feature-flags.md` log | The first web-readable feature flag is added and its variable set on Vercel |
| DEF-47 | CI job for the evaluation harness, and CodeQL as a required check | Operations | A CI job for the evaluation harness; CodeQL as a required check; a check on the `production` ruleset | `c10-wiring-and-guard-rails.md` "Not doing" ([C10-D4: required check joins main ruleset]) | The harness stops needing Ollama and gitignored fixtures; no trigger recorded for the other two |
| DEF-49 | Dedicated log aggregation, and micro-frontend federation | Operations | Dedicated log aggregation; true micro-frontend federation | `arch-initial.md` §11 | Platform dashboards stop being enough; a second frontend surface |
| DEF-50 | Neon archive and wake-cost measurement | Operations | A Neon archive and wake-cost measurement (C3 Step 3 note) | `c3-environments-and-deploy.md` | No trigger recorded |
| DEF-55 | Committed sanitized venue fixtures, so CI runs the skipped real-page tests | Quality | Committing sanitized venue fixtures so CI can run the 14 real-page tests that skip in the cloud | `a7-testing.md` "Not doing" ("A8 or the hosted phase") | Neither the evaluation nor the hosted phase picked it up; a copyright and maintenance call |
| DEF-56 | Coverage gate, mutation testing and stricter mypy | Quality | A coverage gate, mutation testing over the whole suite, stricter mypy | `a7-testing.md` "Not doing" | No trigger recorded |
| DEF-57 | Frontend test extras: visual snapshots, other browsers, dark mode, offline states | Quality | Frontend test extras: visual snapshots, Firefox and WebKit, dark mode, throttled and offline states, API-down detail pages | `b5-frontend-testing.md`; `b6-accessibility-and-e2e.md` "Not doing" | Dark mode is added; the proxy's `__fail` mode makes the rest cheap |
| DEF-58 | A5 and A6 mechanics: artist similarity, pagination-aware coverage, concurrency, stale-plan detection | Pipeline | A5 and A6 mechanics: `pg_trgm` or `rapidfuzz` for artist similarity, pagination-aware coverage, concurrency control between workers, stale-plan detection | `a5-reconcile.md`, `a6-commit.md` "Not doing" | The artist table grows; fetch paginates; human edits exist |
| DEF-59 | The three learning write-ups | Quality | The three learning write-ups: agent orchestration, validating agentic output, auditability | `alpha-build-plan.md` §7; `AGENTS.md` ("Current phase") | Written "as the work lands": two are overdue by their own markers. "Validating agentic output" waited on C7, which is signed off |
| DEF-62 | Moving the frontend off Vercel's Hobby plan | Operations | **[C11-DF5: moving frontend off Hobby deferred]**: move the frontend off Vercel's Hobby plan before PebbleBeats earns money (Hobby is non-commercial) | `c11-go-live.md` (C11-DF5); `arch-initial.md` §3; `notes.md` | **Before** the first commercial feature (ads, sponsorship, payments, affiliate links): re-read the terms, then compare Pro (about $20 a month) with other hosts. A move has to carry the wildcard metro subdomains, `production` branch deploys, gated staging hosts and per-environment variables |
| DEF-63 | Automated purge of old page snapshots | Pipeline | **[C11-DF6: automated purge of snapshots deferred]**: an automated purge of old page snapshots ([C9-DF4: retention rule deferred] decided: no rule now) | `c11-go-live.md` (C11-DF6); `c9-r2-snapshots.md` "Deferred" | Beta, or sooner if venue count makes storage grow quickly (about 50 venues is about 6 GB a year). The design must say how long a page is kept and what a purged page means for its audit row |
| DEF-65 | What reaching Railway's hard usage limit does | Operations | What reaching Railway's hard usage limit does (expected: the workspace's services, production's API included, go offline) | `environments.md` "Not done or not verified"; `c11-go-live.md` ([C11-D10: cost guards before first scheduled run]) | Untested by choice; the limit is $10 against about $3 a month used |
| DEF-66 | What a failed migration on production does, and its rollback | Operations | A failed migration on production: what happens to a deploy, and the rollback | `environments.md` "Not done or not verified" | Not verified; reopens with the next migration promotion |
| DEF-68 | /gate answers 200 with a password form on production | Platform | `/gate` answers 200 with a password form on production, which has no password, and is an indexable page ([C4-CR1-2: gate page indexable in production]; only crawlers are not sent to it) | `c11-go-live.md` row 9(e); `issues/gh-130-robots-and-sitemap.md` "Noticed, not in scope" | No trigger recorded; unlinked and disallowed in `robots.txt` |
| DEF-69 | /robots.txt on staging and dev sits behind the gate | Platform | `/robots.txt` on staging and dev is behind the gate; letting it through would change `request-plan.ts`'s order of checks ([C4-K2: proxy decision order]) | `issues/gh-130-robots-and-sitemap.md` "Noticed, not in scope" | Only if a crawler ever reaches a gated host |
| DEF-70 | Linking a postponed show to its rescheduled show | Product | A postponed show links to the show it was rescheduled to. Beta1 shows cancelled and postponed shows with a label only (Ari, December 7, 2026) | `requirements-master.md` ([Req-SHW-17: postponed show links to its new date]); `beta-build-plan.md` (DEF-10) | Beta1 has shipped, and a venue's page names the new date of a postponed show |
| DEF-73 | Where an artist's image comes from | Product | An artist can have a dedicated image, shown only on the artist's own page. The photo link is stored and shown today, but the extractor never fills it in ([Req-EXT-10: show poster, never an artist photo]), so something else must: an editor, or a later extraction | `requirements-master.md` ([Req-ART-8: artist image filled in and shown on its page]) | Beta5's edit surface exists, or Ari wants artist pages to carry pictures |
| DEF-74 | Telling whether a venue has several rooms, during venue onboarding | Pipeline | When a venue is added through the onboarding process, work out whether it has several rooms and what they are. For the Beta venues the operator enters them by hand, through the seed file (Ari, December 11, 2026) | `requirements-master.md` ([Req-VEN-12: a suggested venue's rooms are determined]); [Req-VEN-7: venue lists its rooms] | The agentic venue-onboarding process is designed |

## Closed

Items logged as deferred that later ended. Nothing yet: rows that were already closed when this register was
written were left out, because they were never deferred items.

| ID | Gloss | Item | Closed (date, how) | Where |
| --- | --- | --- | --- | --- |
| DEF-60 | Reading the first scheduled fetch's cron run | **[C11-DF7: read of December 4 cron run]**: read the December 4, 10:00 UTC cron run, the first scheduled fetch on the libraries promoted on December 3 | Done (December 4, 2026): the run ended `failed=0`, and each of the four venues has a finished `scheduled` run row with a snapshot key on its fetch. No rollback | `c11-go-live.md` (C11-DF7, log row "DF7 read") |
| DEF-53 | Triage of the open Dependabot alerts | Triage the open Dependabot alerts (23 on November 6) | Done (December 3, 2026, Ari): the `/dependabot-triage` skill is the standing process. The November 6 alert list itself was not re-read | `review/2026-11-06-python-code-quality-review.md` §6; `.claude/skills/dependabot-triage/` |
