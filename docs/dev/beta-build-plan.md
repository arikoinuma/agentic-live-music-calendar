# Beta Build Plan — from a live alpha to production use

**Status:** Draft. The scope is grouped into milestones, each milestone carries the detail of the deferred items it covers (copied from the documents that first recorded them), and the cross-workstream dependencies are listed. No decisions, test approach or step lists yet, so this is not ready for plan review.

**Date:** December 8, 2026 (first drafted December 3, 2026)

**Author model:** Claude Sonnet 5.5

**Version:** v0.2 (Beta). The alpha was v0.1 (`alpha-build-plan.md`, `alpha-deployment-plan.md`).

**Designations:** the plan's own IDs (decisions, deferred items) use the scope `Beta` (`Beta-D1`, `Beta-DF1`), as `Dep` does for the deployment plan. Each milestone, when planned, gets its own scope `Beta<n>` (`Beta1-D2`, `Beta3-K1`); the hyphen tells the two apart. Bare IDs appear only inside the document that defines them. See `conventions.md`.

**Requirements:** Beta's requirement changes are recorded in `docs/arch/requirements-master.md` (the one current requirements document, with `Req-` IDs and a change log), not in this plan. A milestone here cites the requirement it builds as `Req-<AREA>-<n>` with a gloss, and does not restate it. `requirements-initial.md` is frozen.

**Purpose:** The alpha is live at `msp.pebblebeats.com` and its worker runs daily. Beta adds the functionality that makes the application ready to start production usage.

Read `alpha-deployment-plan.md` §2 ("Outcome at sign-off") for what the alpha left open, and `deferred.md` for the register this scope was chosen from.

## 1. How the scope was chosen

- On December 3, 2026 Ari went through the deferred register and marked 25 rows as Beta. On December 4 the two dated chores ([DEF-60: Reading the first scheduled fetch's cron run], the December 4 cron read, and [DEF-64: Re-reading Neon's compute hours in mid-December], the mid-December Neon re-read) were taken back out: nothing in Beta depends on them, and they stay managed on the register's Dated list.
- The plan groups the 25 rows into **milestones**, one per piece of work that hangs together. A milestone cites every `DEF-<n>` it covers. The register row stays the index entry; this plan now carries the working detail, **copied from the documents that first recorded each item** so that nobody has to open them to plan or build. The copies are not kept in sync with the originals: where the two disagree after today, this plan is the one to correct, and each item names its source in case a reader wants the surrounding context. Where one register row spans two milestones, the row is split here and the text says so ([DEF-51: Review findings that belong before anonymous users]).
- **The strategy (Ari, December 4, 2026, changed December 8, 2026):** accuracy is a major theme through Beta1 to Beta3. Beta1 adds fields and closes the known gaps. Beta2 adds the metro's venues, building only the readers those sites need. Beta3 then measures and improves accuracy across all the fields and all the venues at once. On December 4 the order was accuracy before venues; Ari swapped them because every added venue needs its own accuracy work, so it is cheaper to do that once, at the end. What cannot be perfected in extraction is covered by what Beta4 and Beta5 add: public edits and flags let visitors correct what the pipeline gets wrong.
- The `Beta<n>` numbers follow the proposed order of the first milestones. §5 has the whole order, and it is a proposal.
- New features the app does not have yet are still to be added (Ari's note, December 3, 2026).

## 2. Workstreams and milestones

A **workstream** is an area of the code and the services around it. The six workstreams (Pipeline, Product, Platform, Operations, Admin, Quality), what each one is and where it lives are defined in `conventions.md` ("Terms"), because they outlast Beta and other documents use them. This plan assigns each milestone to the workstream where most of its work lands, with a secondary one where it reaches into another. Milestones in different workstreams can run in parallel, except where §4 says they can't.

A workstream is not a requirement **capability** (`requirements-master.md`, "Capabilities"): a capability says what the app must do, a workstream says where the work happens, and one requirement can span workstreams. A requirement never records its workstream, because its ID is permanent while the code that builds it can be reorganized; follow its `Built by` milestone to the table below.

| Milestone | Name | Workstream | Covers |
|---|---|---|---|
| Beta1 | Richer listings | Product, with Pipeline | [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing], [DEF-39: The detail-page fetch], [DEF-16: The display_artists field: artist text as written], [DEF-33: Per-act start times on the title-split route], [DEF-10: Showing cancelled and postponed shows with their status] |
| Beta2 | Venue coverage | Pipeline, with Operations | [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader], [DEF-31: Browser fetching, and a sanctioned route for Midway], [DEF-29: Image-based show listings, a third route], [DEF-71: A reader for DICE venue pages], [DEF-72: Calendar pages that overrun the model's output limit] |
| Beta3 | Extraction accuracy | Pipeline | [DEF-67: The accuracy standard is not met], [DEF-61: The labeled accuracy sample, and the snapshot sampler], [DEF-38: Revisiting confidence-based routing], [DEF-35: A2.1's remaining explorations] |
| Beta4 | Hardening for anonymous users | Platform | [DEF-5: Rate limiting, and the unused dependencies], [DEF-52: PQR1-5's id-list length cap], [DEF-51: Review findings that belong before anonymous users] (part: [PQR1-20: List endpoints are unpaginated and sorted in Python], [PQR1-21: The fetch trusts venue.calendar_url completely], [PQR1-22: Prompt injection is accepted by design, with one edge remaining]) |
| Beta5 | Community edits and flags | Product, with Platform | [DEF-11: Public edit and flag endpoints, with Turnstile and Resend], [DEF-48: Authenticating /docs: identity, sessions and CSRF], [DEF-14: Protection tiers and a contributor trust tier] |
| Beta6 | Run health and review queues | Admin | [DEF-21: Production run-health monitoring in the admin app], [DEF-22: Review flag and surface for uncertain act splits], [DEF-23: needs_review queue for reconcile's flagged decisions] |
| Beta7 | Release and environment tooling | Operations | [DEF-7: Resetting staging's data from production], [DEF-8: Automating the promotion and its proofs], [DEF-1: Lifespan startup failure on a Railway deploy (unverified)], [DEF-46: Running B6's end-to-end suite against a deployed staging] |
| Beta8 | Code quality and conventions | Quality | DEF-51 (the rest), [DEF-54: American spelling: labeled] |
| Beta9 | Usage analytics and Core Web Vitals | Operations | None from the deferred register: new features (Ari, December 8 and 11, 2026) |

## 3. Milestones

Each item gives what it is, the detail copied from its source, and what reopens it. "Source" names where it was first written down, for provenance.

### Beta1 — Richer listings (Product, with Pipeline)

Several things Ari wants shown to visitors (a ticket link, door time, a description, the room, the full pricing) are mostly **not on the calendar page**: they are on each show's detail page. Hook & Ladder is the second venue where that is so, after First Avenue's 7th St Entry ([A2.1-E9: First Avenue detail pages for times]), and both are platform sites, so one reader may serve several venues. The Beta2 venue survey (December 8, 2026) found it is not two venues: the First Avenue family (four venues counting 7th St Entry) has no times without detail pages, Cedar's door time and seating and Dakota's and Ginkgo's prices are there too, and Amsterdam, Icehouse and Berlin carry JSON-LD on their detail pages. **Plan it as one milestone, not field by field**, because the fields and the fetch are one design. Added November 4, 2026 (Ari), extended after Hook & Ladder; Ari chose not to split it (December 4, 2026).

**Requirements (Ari, December 7, 2026).** Beta1 changes or adds these rows in `requirements-master.md`; the design detail below stays here, and each row names the item that carries it.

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

- **Why it waited.** Adding any of these changes the extraction schema and prompt. A2.1's 56 of 60 and C5's baseline were measured on the current ones, so C6's accuracy gate would no longer compare like with like, and C6's gate had to settle first. It has (Ari accepted the miss under [Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60], November 6, 2026). **The consequence for Beta:** once the fields exist, the baselines are no longer comparable, so Beta3 takes new ones (see §4).
- **What a field costs.** A migration and the `show` model; the extraction schema (`agent_worker/schemas.py`) and its prompt; the API contract and regenerated frontend types; reconcile (is a changed ticket link an update?); new labeled values in `model_eval/labels.py` and a new entry in the scorer's field list (`model_eval/scoring.py`), since **a field the scorer does not count is not measured**; and the UI.
- **Order, cheapest first:** the ticket link, then door time, the room (needs a per-venue list of spaces), then pricing detail (verbatim text before structure), then description (free text, the hardest to keep to "wrong never").
- **Decided December 7, 2026 (Ari).** Both pricing parts, `admission_text` and `admission_options`, are in Beta1. A room does not get its own calendar column, so every venue lays out the same way: the room is part of the show's own display. This settles where a room is shown.
- **Decided December 11, 2026 (Ari).**
  - **Description is kept whole.** The show's own page shows the venue's full text. Only a calendar view may cut an extremely long one short ([Req-SHW-12: listing description shown]).
  - **A show name is its own field,** apart from the artists and from the description ([Req-SHW-18: show name shown], [Req-EXT-24: show name copied as the venue wrote it]). A venue often names a night or a tour, and the labeling conventions for acts keep such a name out of the artists ([A2.1-D5: labelling conventions for acts]), so today it is dropped.
  - **The poster is a Beta1 field.** The link is already stored and extracted where the page text carries it, and the show page displays it, but the calendar views do not, and cleaning drops image links in practice. Beta1 extracts it from every source and displays it within a size limit ([Req-EXT-25: poster link extracted from every source that has one], [Req-SHW-19: poster shown within a size limit]). It changes the UX design, so where it appears is for the milestone's plan to propose. Ari's leaning (December 11, 2026) is a small version on the calendar page, with the performance cost in mind: the images are not stored, so 25 posters on the calendar page are 25 requests to other hosts, and the plan has to weigh that (lazy loading, a fixed box, or thumbnails only where it is cheap).
  - **Posters stay links to the venue's image** (hotlinked, not copied to our storage), so the venue's host serves them.
  - **Beta1's size is revisited when it is planned,** not before; it was not split on December 4 and now also holds the poster and the show name.
  - **Room lists go in through the seed file for now.** Working out a new venue's rooms during onboarding waits for that process ([DEF-74: Telling whether a venue has several rooms, during venue onboarding]).
  - **The First Avenue venues are four venues, not rooms** of one: 7th St Entry, Fine Line, Turf Club and First Avenue each have their own row. DEF-30 also names the Palace, which is not on Ari's list.
  - **Not in Beta1:** an artist's image ([DEF-73: Where an artist's image comes from]) and a toggle for past shows ([DEF-18: Past-dates toggle, genre filter and text search on the calendar], perhaps v1).
- **Until the fields exist,** labels describe what the captured calendar page states, which is also what the pipeline reads.
- **The five candidates:**

| Field | What it is | Notes |
|---|---|---|
| `show.ticket_url` (Text, nullable) | The page where a ticket can be bought, distinct from `original_url`, which is the calendar page the show was found on. | Likely the cheapest, because calendar plugins publish it as structured data (schema.org `offers.url`), which the JSON-LD route can read in code with no model ([A2.1-D4: structured data first, model as fallback]). It also bears on show identity: `requirements-initial.md` says listings under one time or ticket link are a single multi-artist show, a rule the extraction can't apply by link today. |
| `show.doors_time` (Time, nullable) | When doors open, as opposed to `start_time`, when the music starts. | The extraction schema deliberately tells the model that `time` is "not when doors open" (a listing like "Doors 7 / Show 8" is common), so doors are ignored today rather than missing. A new field needs the model to tell the two apart reliably. See "Door time" below. |
| `show.description` (Text, nullable) | The listing's own text about the show. | The riskiest under the accuracy standard (wrong never). If built, it should copy the page's words and not summarise them. Today descriptions are read for judgements such as cancelled status and then dropped. |
| Rooms: a `venue_space` table and `show.space_id` | A venue lists its spaces (name, optional capacity, seating, setting, age restriction) and a show points at one. `NULL` means the whole venue or none stated. | Hook & Ladder has a Theater, a Zen Arcade and Under The Canopy; Underground Music Cafe has several spaces. Hook & Ladder lists its "Sleepy Weekend" in "The Hook and Ladder Event Center", the whole building. The existing inherit-from-venue rule gains a level: a show takes seating, setting and age from its space, then from its venue. A known list per venue lets validation reject an invented room, which a free-text `show.room` could not, and the rooms differ in seating, so the defaults matter. **Not chosen:** free-text `show.room` (display only, no defaults, nothing to validate against). Simultaneous shows in two rooms already reconcile, because pairing is by shared acts and not by `(date, time)` alone (`reconcile.match_shows`, [A5-K1: composite-key match of listings to stored shows]). **Open question for the UI:** a separate calendar column per room, or a label inside the venue's column (`requirements-initial.md`, the calendar layout). |
| Pricing: keep `admission_advance`, `admission_day` and `free_admission`; add `show.admission_text` first and `show.admission_options` later | `admission_text` (Text) copies the page's words and is displayed as written, with no parsing risk. `admission_options` (JSONB, versioned, validated by a Pydantic model because Postgres will not check it) would hold tiers, each with prices by channel (box office, online, door), timing (advance or day) and an optional seat limit. | The scalars power filters and sorting and the free-versus-price CHECK, and the October 10 rule in `requirements-initial.md` maps onto them. Hook & Ladder prices by ticket type and by where you buy, with a seat limit ("RESERVED SEAT: $32 ADV (Box Office) / $36 ADV (Online) / $39 DOOR (limited to 48 seats); GA: $22 / $25 / $29"), which two numbers cannot hold. JSONB follows `data-model-initial.md` §1's rule that speculative fields land in JSONB before they graduate; `show` has no `extra_metadata` column yet. Needs a headline rule when built (recommended: the cheapest tier's online advance price and its door price fill the scalars). A structured parse of messy pricing text risks a wrong value under the accuracy standard, which is why the verbatim text goes first. |

- **Door time, found on Hook & Ladder (November 5, 2026; Ari).** The page prints the *doors* time (6:30 pm), and its embedded events carry both an explicit `doorTime` (equal to the printed `date` on all 41 events) and a `startTime` (30 or 60 minutes later on most shows). C6.1 stores the `startTime` as the show's time ([C6.1-D3: which time is the start time]), and the 27 Hook & Ladder labels were relabeled to match, so door time is currently dropped. When this milestone adds `show.doors_time`, **read it only from an explicit field such as `doorTime`; do not infer doors from a `date` that is earlier than `startTime`**, since on another feed that value may be a publish or on-sale time (Ari agreed, November 5). The reader (`sources/embedded_events.py`) then needs the field carried through, the labels need a door-time column and the scorer a field entry.

#### DEF-39 — The detail-page fetch

**Gloss:** The detail-page fetch
*Source: `arch-initial.md` §11 (this is the fetch half of [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing]).*

- **A second level of fetch that follows each listing's link, lazily.** Reconcile already knows which shows are new or changed, so only those are followed: a first run of a 41-event page is about 41 requests, and afterwards a handful a day.
- **Each page followed gets its own R2 snapshot,** as every page traversed does (`arch-initial.md` §7).
- **Structured data first.** Hook & Ladder's detail pages carry JSON-LD (Ari, November 4), so price, ticket link and description may be readable in code with no model, as the calendar JSON-LD route is ([A2.1-D4: structured data first, model as fallback]).
- **Shared with [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader].** First Avenue's detail pages ([A2.1-E9: First Avenue detail pages for times]) are the other case; see Beta2.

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
- **Decided December 7, 2026 (Ari).** A cancelled or postponed show appears everywhere a regular show does, with a label saying cancelled or postponed. Linking a postponed show to its rescheduled show is not in Beta1 ([DEF-70: Linking a postponed show to its rescheduled show]). The requirement is [Req-SHW-1: cancelled shows displayed with status]; [Req-REC-1: cancelled listings extracted, not displayed] stays in force until this is built.

### Beta2 — Venue coverage (Pipeline, with Operations)

Venues the alpha's fetch and extraction can't read yet. A2.1 found each case in October 2026.

**Scope (Ari, December 8, 2026).** Beta2 adds every venue on the list below, 31 so far, because Ari checked by hand that each has live music on a regular basis. It builds only the readers those sites need. The items below stay as written, but each is built only when a venue on the list needs it. Rules for the list, from the requirements ([Req-VEN-8: venues chosen by the operator], [Req-VEN-9: a venue needs a website with a calendar page]): venues are selected by hand, each needs its own website with a calendar page, and a venue known only through Facebook or Instagram is out for now. The list is a one-time job: for another metro, venues would come in through suggestions ([Req-VEN-5: any visitor can suggest a venue]) and the agentic process, not a list like this one.

- **First task: a survey, in a local session.** It captures each venue's page and records what reading it takes (plain fetch, structured data, detail pages, a browser, images, an age-verification gate). The procedure and the results table are in the milestone's plan file, `docs/dev/implementations/beta/beta2-add-venues.md`.
- **A venue that can't be read.** The plan makes a reasonable effort to read each site. If a site can't be read, Ari may still include the venue: it appears on the venues list with a note that its calendar can't be read by AI agents, and none of its shows appear on the calendar ([Req-VEN-11: a venue with no readable calendar is still listed]).
- **Accuracy is not checked venue by venue.** Accuracy work waits for Beta3, and Beta3 gates on the harder sites, with the simpler lower-tier venues assumed accurate enough (see Beta3). This milestone only has to get each venue reading.

**The venue list, the survey procedure and its results** are in the milestone's plan file, `docs/dev/implementations/beta/beta2-add-venues.md`. The list has 31 venues in 10 categories (the category is a guess from Ari's notes until the survey), and Ari chose which of them gate Beta3's accuracy check: one or two per category, with First Avenue's three covered by 7th St Entry.

**What Beta2 builds (Ari, December 8, 2026, after the survey).** 17 of the 31 venues are read by the pipeline as it stands. The other 14 need the following. The evidence is in the milestone's plan file.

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
| A2.1-E9: First Avenue detail pages for show times | 7th St Entry's missing times, and the same reader would cover First Ave, Turf Club, Fine Line and the Palace: one reader, five venues | A deeper fetch (following links); times are a tolerated-missing field. **Overlaps [DEF-39: The detail-page fetch]'s detail-page fetch** (Beta1). Beta1 builds it, First Avenue's show times included (Ari, December 11, 2026); Beta2 builds only the iCal part of this item. |
| [A2.1-E10: Mortimer's Wix event data]: Mortimer's Wix event data (the JSON behind "More info") | Mortimer's times, and its listings exactly | A platform-specific reader; deferred until the basic case passes. |
| A2.1-E11: an iCal reader for public calendar feeds | The Uptown Art House (its Google Calendar feed is captured as a fixture) | Deferred by Ari (October 10) as a distraction from the basic case. |

No trigger was recorded; it is Ari's call, and Beta is the trigger.

#### DEF-31 — Browser fetching, and a sanctioned route for Midway

**Gloss:** Browser fetching, and a sanctioned route for Midway
*Source: `a2.1-extraction-reliability.md` ([A2.1-E12: browser fetching with Playwright], [A2.1-E13: a sanctioned route for Midway]); `alpha-build-plan.md` §8; `c8-worker-on-railway.md` ([C8-D2: base image from Playwright]).*

- **A2.1-E12, Playwright fetching, for Zhora.**
  **Gloss:** browser fetching with Playwright

  A2.1 found (October 10) that Zhora's listings, and its schema.org data, are drawn client-side by the DICE widget, so a plain fetch gets none of them. `venue.fetch_strategy` exists as a column from A1, with only the `http` path implemented. A browser would also serve whichever venue needs click-driven pagination.
- **A2.1-E13, a sanctioned route for Midway.**
  **Gloss:** a sanctioned route for Midway

  Midway answers the plain fetch with a Cloudflare bot challenge, which this project will not try to get past ([A2.1-D3: unreachable venues stay out of A2.1]). The way back is a sanctioned route: asking the venue, or a public feed.
- **After the Beta2 survey (December 8, 2026).** Zhora no longer needs a browser ([DEF-71: A reader for DICE venue pages]), and Midway answered a plain fetch with a 200 and no bot challenge, though its listings are drawn by script. Ari chose one browser reader for Green Room, Crooners, Aster Cafe, Midway, Schooner and Blues Saloon.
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
- **Reopened (December 8, 2026).** The Beta2 survey found two venues whose listings are only pictures, Schooner and Blues Saloon, and Ari wants both read. The picture can come from the browser reader's screenshot.
- **Reopens when** (the condition that was recorded) more venues turn out to need it (Ari, October 11, 2026), which is what Beta's venue additions will show. Evidence: [A2.1-E6: group a date's lines before the model] and [A2.1-E7: shows listed only in images] in `a2.1-extraction-reliability.md`.

#### DEF-71 — DICE venue pages

**Gloss:** A reader for DICE venue pages
*Source: `implementations/beta/beta2-add-venues.md`, decision 2.*

- **The problem.** Cloudland, Zhora Darling and Underground show their listings through DICE, so their own pages give a plain fetch no usable shows.
- **The build.** DICE's venue page (`dice.fm/venue/...`) lists the events as schema.org data under a `Place` object's `event` key, which `sources/jsonld.py` does not look into. Underground has two pages, one per room.
- **Decided (Ari, December 8, 2026):** the worker may read dice.fm instead of the venue's own site. DICE's `robots.txt` allows the pages to a general user agent. Its terms of use were not read (behind a bot check).

#### DEF-72 — Long answers

**Gloss:** Calendar pages that overrun the model's output limit
*Source: `implementations/beta/beta2-add-venues.md`, "How the survey was run"; `notes.md`.*

- **The problem.** Dubliner and Berlin fail with `IncompleteOutputException`: all 16,000 output tokens (`RequestOptions.max_tokens`) are used after 49 and 44 listings. Cedar and Dakota have longer pages and were not tried.
- **First step:** find out what uses the limit, since those answers are far shorter than 16,000 tokens should give. The fix is not designed.

### Beta3 — Extraction accuracy (Pipeline)

The alpha accepted an accuracy miss ([Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60]). This milestone measures it across the fields Beta1 added and the venues Beta2 added, and works on it. **Which venues gate it (Ari, December 8, 2026).** Not every venue needs to pass an accuracy check. The more complex sites are the gate; for lower-tier venues, whose sites are simple, accuracy is assumed to be good enough. The gate is two sets of venues (Ari, December 11, 2026):

- **The alpha's gated set:** White Squirrel, 7th St Entry (which stands for the First Avenue family), Mortimer's, Ginkgo, Hook & Ladder and Turf Club. Terminal Bar stays informational, as in the alpha.
- **The 11 Beta2 gate venues:** Cloudland, Driftwood, 331 Club, Green Room, Amsterdam, Hook & Ladder, Zhora Darling, MetroNOME, Dakota, Icehouse and Cedar (chosen December 8, 2026; the list and the four held-out pages are in `docs/dev/implementations/beta/beta2-add-venues.md`, "Held-out pages").

A held-out page is scored once, before any tuning, and a page tuned on afterwards is burned (the C6 rule for keeping the held-out set held out). Ari accepted that the four held-out pages (331 Club, Amsterdam, Cedar, Dakota) are burned by the end of Beta, because the pool of venues is finite.

**Done means** (Ari, December 11, 2026; the standard itself is [Req-EXT-12: extraction accuracy standard], reworded for the fields Beta1 adds): every gate venue meets the standard on N consecutive runs, a named list records any accepted misses, and the milestone is time-boxed. N and the time box are set when the milestone is planned.

#### DEF-67 — The accuracy standard is not met

**Gloss:** The accuracy standard is not met
*Source: GitHub issue #129 (opened from the C11 burn-in); `alpha-deployment-plan.md` C11 status and §2; `notes.md` (three C11 burn-in entries).*

- **What is not met.** Definition of done §2 point 4 (the accuracy standard). Ari accepted the miss under [Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60], so it was not a gate for the alpha.
- **Fault 1: the act before "w/" is sometimes dropped.** Seen in the C11 burn-in (production worker, model `google/gemma-4-26B-A4B-it`, November 25 to December 1, 2026). Mortimer's December 18, "Gully Boys 10 Year Anniversary Tour w/ Jooliette", was stored without Gully Boys. Mortimer's December 12, "PV$$¥ CNTRL W/ DJ SHANNON BLOWTORCH + SOPHIA ERIS", drops and restores "PV$$¥ CNTRL" from run to run (show 49).
- **Fault 2: lineups flip between runs, so an `update` is not always a real change.** From the audit rows of the cron runs (runs 10 to 29): show 44 (Mortimer's December 4) is "EMMA | AUGGIE" in one run and "EMMA AND AUGGIE" in another (the page prints one string, "EMMA AND AUGGIE"); show 57 (Terminal Bar, November 24) is "Bobby J’s West Bank" or "Bobby J’s". To tell this from a venue edit, read `previous_value` and `new_value` of the same show's `audit_log` rows in order: a value that returns to what it was is the model varying, not the page.
- **Validation does not see any of this.** Every cron run on November 26 to 30 finished `EXITED` with `failed=0`, `attempts=1` and `escalated=false`, because a lineup with one act missing is still a valid lineup.
- **Fault 3: a show can be removed while it is still upcoming.** Mortimer's December 1 listing was soft-removed on November 28 (run 20) as "absent from the page", and the page on November 30 lists only "PENNY'S BIRTHDAY PARTY" for December 1. Whether show 41 was that listing (wrongly removed by extraction) or something the venue took down is **not known yet**: its artists have not been read. The removal guard protects against mass removals, not against one listing the model skips. A single page can be settled by downloading the object named by that fetch row's `snapshot_key` from R2's dashboard.
- **Fault 4 (not the model's): a venue's date typo becomes a past-dated show, and the real night goes missing.** On November 30 the first run after The Terminal Bar's page rolled over to December inserted a show dated November 12. The page itself prints "Saturday November 12th" between December 11 and 18 (December 12 is that Saturday; November 12 is a Thursday). The extraction was faithful, so look at the venue's page before blaming the model for an odd date. The effect is two-sided: a row dated in the past, and nothing listed on December 12.
- **Still unverified (from the issue), and the first local reading task of Beta3:** whether the name variants ("EMMA | AUGGIE" vs "EMMA AND AUGGIE") leave extra `artist` rows behind, and whether the Terminal Bar listings that were not stored ("The Get-Up Mondays" December 5, "Flips For Tips" December 11, "M.O. 1962" December 26) are extraction misses or something else.
- **Why it matters.** A dropped headliner is a wrong listing that looks right, and a flip writes a real `update` and an audit row for a change that did not happen.
- **Fault 4's fix is a validation rule, not a model change (Ari, December 11, 2026).** A show whose weekday disagrees with its date is held back from the calendar and reported as a warning ([Req-VAL-9: a weekday that disagrees with its date holds the show back]), because a show must never be displayed with a wrong date. Two things the milestone plan has to settle: a held-back show must not make reconcile remove the stored show it would have matched (otherwise the venue's real night disappears), and who sees the warning before Beta6's review queue exists ([Req-VAL-8: a failed show is never silently dropped] is Deferred).
- **Ideas to test, each against the pages above as fixtures** (the issue calls this "not a plan yet"): a rule for "X w/ Y" and "X + Y" titles that keeps the act before the "w/" as a headliner; keep a title like "EMMA AND AUGGIE" as the venue prints it, or normalize both forms to one before reconcile compares lineups; a validation check or an eval case that fails when the title text contains a name the extracted lineup lacks.
- **Constraints.** The fix touches the extraction prompt or splitter (the worker run path), and it needs a **local session**, because it calls the model and the venue pages (cloud sessions have no model and no route to venue sites).

#### DEF-61 — The labeled accuracy sample, and the snapshot sampler

**Gloss:** The labeled accuracy sample, and the snapshot sampler
*Source: `c11-go-live.md` ([C11-DF4: labeled accuracy sample deferred], Ari's decision, December 3, 2026; [C11-D1: what C11 builds]).*

- **What.** A labeled accuracy sample drawn from production's stored pages, and the snapshot sampler that makes it possible.
- **Why it was deferred.** Ari's visual QA of the extraction against the venue sites is a few minutes with four venues, and Beta adds many venues with accuracy work of their own, so a measured figure would not certify the alpha. [Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60] had already made the result not a gate.
- **The sampler's design problem (C11-D1).** `Settings` refuses a `-prod` `R2_BUCKET` on `APP_ENV=local` ([C9-D9: fifth environment check for buckets]), so a laptop sampler must run as `APP_ENV=prod` with production's whole variable set, bypass `Settings`, or use a separate **read-only** token. Any of those moves a production credential to a laptop, so the sampler is a Tier 2 issue under `docs/dev/issues/README.md` (a security design choice: a plan, a plan review and Ari's approval).
- **Without the sampler,** one page can be read: download the object named by the fetch row's `snapshot_key` from R2's dashboard.
- **Reopened (December 11, 2026).** Beta2's venue additions and Beta3's accuracy work have begun, so the labeled sample is back in scope. The sampler is **not built** (Ari, December 11, 2026): the sample is labeled from freshly captured fixtures, and the sampler stays deferred until production shows a discrepancy that a fixture and the audit trail cannot explain.
- **Reopens when** Beta's venue additions or accuracy work begin, or a discrepancy that the live source page and the audit trail cannot explain.

#### DEF-38 — Revisit confidence-based routing

**Gloss:** Revisiting confidence-based routing
*Source: `c7-pipeline-eval.md` status; `alpha-deployment-plan.md` C7.*

- **What was decided (November 6, 2026).** C7 measured and Ari decided: threshold kept at 0.8 (inert on the shipped model), the retry cap lowered from 3 to 2, no escalation model (`google/gemma-4-31B-it` did not pass the pre-registered rule). Confidence did not separate right from wrong rows (no table read "yes"), so it is not used to route.
- **The evidence.** [C7-F4: confidence does not mark errors]: on Icehouse (model route, 47 shows) all 255 show-instances are 1.0, and 98 of the shows returned with acts carry an error; Turf Club's two wrong shows are 0.9, as are 15 correct ones. [C7-R1: The reading for Q4, confidence against correctness] read "not enough evidence" on one pass (17 wrong rows outside the largest contributor, where 20 were needed) and "no" on another.
- **What Ari accepted.** Ari accepted the C7-R1 readings and said he will revisit confidence scoring later. No trigger was recorded.
- **In Beta3 (Ari, December 11, 2026).** Kept in the milestone. The outcome may be to stop using confidence scores altogether, if the new measurements show they do not help.

#### DEF-35 — A2.1's remaining explorations

**Gloss:** A2.1's remaining explorations
*Source: `a2.1-extraction-reliability.md` ("Deferred explorations").*

| Exploration | Addresses | Why deferred / what it needs |
|---|---|---|
| [A2.1-E6: group a date's lines before the model]: grouping a date's lines before the model sees them (e.g. "Saturday October 17th: Customers Band / Lone Sum / Nancy Gross") | Terminal Bar's layout, a date line and then one line per act, where the model takes the first line as the act and turns the rest into extra shows. A layout rule in words (`a21-conventions-headings`) did not change it. | Ari moved Terminal Bar to informational as an outlier (October 11). Worth revisiting if another venue uses that layout. |
| [A2.1-E8: chunking long pages]: chunking long pages ([A2-S5: chunk the page]) and two-pass listing extraction beyond titles ([A2-S6: two passes: list entries, then parse]'s full form) | Very long pages; speed | Not needed at the current page sizes. Beta2's long-answer fix ([DEF-72: Calendar pages that overrun the model's output limit]) is new evidence about chunking and schema-constrained output, so read it before deciding. |
| [A2.1-E5: schema-constrained output]: schema-constrained output ([A2-S12: constrain output to the JSON schema]) | Parse failures, already rare | Not needed so far. DEF-72's evidence (a long answer cut off) may reopen it. |

### Beta4 — Hardening for anonymous users (Platform)

What the API and the app need before the first anonymous write exists. It is a prerequisite for Beta5.

**Nothing in Beta4 has a user interface (Ari, December 12, 2026).** So what needs a form or a table waits for Beta5 and is built with them: Cloudflare Turnstile ([Req-SEC-7: anonymous writes need a human check]), anonymous identity, sessions and CSRF ([Req-SEC-8: anonymous identity without an account]; DEF-48 moved to Beta5), and the per-record re-run limit, which needs flags ([Req-SEC-6: re-runs are limited per record]). Beta4 is the part that can be built and tested through the API alone: [Req-SEC-1: the API limits requests per client], [Req-SEC-2: fetches go only to public web addresses], [Req-SEC-3: every extracted URL is checked as http or https], [Req-SEC-4: list endpoints are bounded] and [Req-SEC-5: the site discloses little to the third-party hosts it links to].

**Done means** (Ari, December 12, 2026): one automated test per abuse case. A request over the limit gets "too many requests"; a private address or a file path is refused by every reader; a `javascript:` URL in any extracted field is rejected; an oversized list parameter is rejected.

**Two rules go into Beta1 now** (Ari, December 12, 2026), because Beta1 adds new fetch and URL paths before this milestone exists: the detail-page fetch follows only same-host links ([Req-EXT-21: a listing's detail page followed for richer fields], [Req-LOG-7: the detail-page fetch follows only same-host links]), and the http or https check applies to every URL field Beta1 adds ([Req-SEC-3: every extracted URL is checked as http or https]). Beta4 builds the shared check for every field and reader.

**One shared fetch gate.** [PQR1-21: The fetch trusts venue.calendar_url completely]'s fix is one gate that every reader passes through, including Beta2's iCal, DICE and browser readers, not a copy in each. It is also needed for the scan of a suggested venue ([Req-VEN-6: suggestion fetched and checked for the operator]), which fetches an address a stranger typed, before any venue edit endpoint exists. The browser reader runs a venue's own JavaScript, so the milestone plan has to say how that browser is contained.

**Security headers (new, Ari, December 12, 2026).** Posters are hotlinked, so a visitor's browser asks the venue's host for each image and sends its address and, by default, a referrer. A referrer policy and an image-source rule in a Content-Security-Policy limit that ([Req-SEC-5: the site discloses little to the third-party hosts it links to]). It also bears on [Req-ANL-4: analytics privacy stance], whose wording is open.

#### DEF-5 — Rate limiting, and the unused dependencies

**Gloss:** Rate limiting, and the unused dependencies
*Source: `c10-wiring-and-guard-rails.md` ("Deferred", [C10-DF2: rate limiting deferred]); the [PQR1-8: Declared but unused runtime dependencies] row in the Python code review's tracker.*

- **Rate limiting** with `slowapi` (`arch-initial.md` §5). Reopened by the first anonymous endpoint: the community edit and flag routes. Beta4 builds the general limit on the API ([Req-SEC-1: the API limits requests per client]); the per-record re-run limit and the email-send limit need flags and Resend, so they are Beta5's ([Req-SEC-6: re-runs are limited per record]).
- **The PQR1-8 decision.** (Beta2's browser reader may use Python `playwright`, so that one cannot be settled as "remove" until Beta2's design is known.) `boto3`, `resend`, `slowapi` and `playwright` (Python) are in `[project.dependencies]` but imported nowhere (a grep across `app`, `agent_worker`, `scripts` and `migrations`). C10 left it open: the `slowapi` and `resend` decision waits for the first anonymous endpoint.
- **How rate limiting is meant to work for re-runs** (`arch-initial.md` §7): re-running the pipeline is a different risk tier (real inference cost, a real request to the venue's own site), so it is rate-limited **per record**, not per user, since per-user limits don't stop distributed anonymous abuse, with a global daily cap on total runs underneath. The Resend send action is rate-limited separately.

#### DEF-52 — PQR1-5's id-list length cap

**Gloss:** PQR1-5's id-list length cap
*Source: `issues/pqr1-5-id-bounds-and-error-shape.md` (PQR1-5-D2); the review tracker.*

- **What was fixed.** The out-of-range id bug: a value above 2,147,483,647 passed validation and came back as a 500 from asyncpg. The fix keeps ids inside int32 range and answers a 4xx.
- **What was deliberately not done.** The `/shows` list parameters (`venue_id`, `artist_id` as `list[int]`) have **no length cap**. The review says "a list of 5,000 `venue_id` values was accepted" (taken from the review, not reproduced in the issue). Ari decided not to cap it (PQR1-5-D2).
- **Why it joins hardening.** A cap is cheap abuse protection once anonymous users arrive.

#### DEF-51 (part) — Review findings that belong before anonymous users

**Gloss:** Review findings that belong before anonymous users
*Source: `review/2026-11-06-python-code-quality-review.md` §8.*

- **[PQR1-21: The fetch trusts venue.calendar_url completely], the fetch trusts `venue.calendar_url` completely** (rated Medium; **High before community edits**; size M). A value that doesn't start with `http` is read as a **local file path** (`Path(state.calendar_url).read_text()`), and an `http` URL can point anywhere, including private addresses and cloud metadata endpoints (`agent_worker/nodes.py:140-148`). Today only the seed writes venues. Once a public user can edit a venue, this becomes arbitrary file read plus SSRF (OWASP API7:2023). **A second trigger (December 12, 2026):** the scan of a suggested venue ([Req-VEN-6: suggestion fetched and checked for the operator]) fetches an address a stranger typed, so it needs the fix too. **The fix, before any venue edit endpoint or venue suggestion ships:** production fetch accepts only `https?` URLs; refuse private, loopback and link-local addresses after DNS resolution; cap the response size; move the local-file mode behind an explicit test or local flag (for example `fetch_strategy == FILE`, refused when `app_env != "local"`).
- **[PQR1-22: Prompt injection is accepted by design, with one edge remaining], prompt injection is accepted by design, and mitigated well; one edge remains** (Low; size M). The venue's HTML goes to the model (OWASP LLM01); the model has no tools and its output is schema-validated, which limits the damage to "wrong listings". `image_url` must appear verbatim on the page, but its *scheme* isn't checked in Python (`agent_worker/validation.py:316-347`; `agent_worker/schemas.py:176`, `image_url: str`; the frontend guards `original_url` with `httpUrlOrNull`). **Widened (December 12, 2026):** the check covers every URL extracted from a venue page, by any reader, including the ticket and poster links Beta1 adds and the addresses the iCal and DICE readers take from structured data ([Req-SEC-3: every extracted URL is checked as http or https]). Whether the rule that a URL must appear verbatim on the page also covers the new links is a check for the milestone plan. **The fix:** validate extracted URLs as `http`/`https` in the extraction schema (Pydantic `HttpUrl`, or a validator), so the guarantee doesn't depend on the frontend. Ari added it to Beta4 on December 4, 2026, because venue HTML becomes less trusted once venues are community-submitted.
- **[PQR1-20: List endpoints are unpaginated and sorted in Python], list endpoints are unpaginated and sorted in Python** (Low; size L). `queries.list_artists` loads every artist row; ordering in Python is deliberate (collation, documented in the module docstring). Fine at tens or hundreds of rows, already acknowledged in the route docstring. **The fix, when artists reach the thousands:** keyset pagination in the existing envelope, plus an explicit `COLLATE "C"` or ICU collation if sorting moves to SQL. Ari added it to Beta4 on December 4, 2026. (`api-contract.md` §2 currently says no pagination; the contract changes with it.)

### Beta5 — Community edits and flags (Product, with Platform)

#### DEF-11 — Public edit and flag endpoints, Turnstile and Resend, and their tables

**Gloss:** Public edit and flag endpoints, with Turnstile and Resend
*Source: `arch-initial.md` §5, §7, §11; `data-model-initial.md` §3; `alpha-deployment-plan.md` §8; `alpha-build-plan.md` §8.*

- **The design** (`arch-initial.md` §7):
  - **Public edit.** Direct edits to venue, act and show records are open to anyone, no account required. (Event exists as a data entity but isn't necessarily a v1 UI surface.) Edits are cheap and instantly revertable, so audit-trail visibility does the work access control would otherwise do.
  - **Flags.** Flagging a listing as wrong is free and open. The actual re-run fires once a listing crosses a small flag threshold or its cooldown allows it, with a global daily cap on total runs underneath both paths. Re-runs are rate-limited per record, not per user (see [DEF-5: Rate limiting, and the unused dependencies]).
  - **Turnstile** gates edits and flags against bots. Any self-reported identifier a contributor provides is attribution only, not part of the abuse-prevention logic.
  - **New venue submissions.** Any user can submit a venue and its calendar URL. The submission runs through the same fetch, extract and validate stages as a scheduled run, scoped to just that URL. A scan that produces credible shows (ones that pass validation), and one that produces nothing, are both recorded in the audit trail and shown to the operator to help the decision. **Changed December 8, 2026 (Ari): the venues on the calendar are always selected by hand, so a submission is a suggestion the operator reviews and the pipeline never adds a venue by itself** ([Req-VEN-5: any visitor can suggest a venue], [Req-VEN-6: suggestion fetched and checked for the operator], [Req-LOG-4: venue submissions become suggestions]). The `venue_submission` statuses `accepted` and `invalid` therefore record the operator's decision, not the pipeline's. **This is why [PQR1-21: The fetch trusts venue.calendar_url completely] (Beta4) must land first.**
  - **Revert** is a first-class action, as easy as making the edit (the snapshots exist). The register tracks it separately as [DEF-17: Revert as a user-facing action] (Untriaged; `alpha-build-plan.md` §8 lists it beside this item).
  - **Identity.** An email is optional at edit time. The first time an address is used, a verification link is sent; the edit applies immediately regardless of whether the link is clicked. Verification unlocks a contribution-history page and a later magic-link login. Until then the address is a pending, unconfirmed attribution visible only in the audit trail. Resend sends the verification and login links, and that send is rate-limited separately.
- **The tables** (`data-model-initial.md` §3, not built; `agent_run.triggered_by` and `audit_log.contributor_id` are omitted until `contributor` exists and are added with it):
  - `contributor`: `id`, `session_hash` (unique, hashed anonymous session identifier, the durable key), `email` (nullable), `email_verified_at` (nullable), `created_at`.
  - `venue_submission`: `id`, `name`, `calendar_url`, `status` (`pending`, `accepted`, `invalid`; default `pending`), `submitted_by` (FK to `contributor`), `run_id` (FK to `agent_run`, the run that assessed it), `resulting_venue_id` (FK to `venue`, set once accepted), `created_at`.
  - `flag`: `id`, `entity_type` (`venue` or `show` only), `entity_id`, `reason`, `flagged_by` (FK to `contributor`), `consumed_by_run_id` (FK to `agent_run`, set once accumulated flags cross the threshold and fire a run, so the same flags aren't counted twice), `created_at`.
- **External accounts.** Neither Turnstile nor Resend is provisioned; "not needed until the app actually accommodates an anonymous public user" (`arch-initial.md` §11). Only Ari can create the accounts and keys.
- **Reopens when** the app accommodates an anonymous public user, which Beta decides.

#### DEF-48 — Authenticating `/docs`; identity, sessions and CSRF

**Gloss:** Authenticating /docs: identity, sessions and CSRF
*Source: `c10-wiring-and-guard-rails.md` ("Not doing"); `arch-initial.md` §5, §7.*

- **`/docs`.** [C10-D2: guard also turns off public docs] turns the API docs off outside `local` and `dev` instead of authenticating them; a protected docs page would need a header a browser cannot send.
- **Per-user identity, sessions and CSRF protection** are "the community edit and flag endpoints' own milestone", which is this one: they need the forms and the `contributor` table that Beta5 builds, so they cannot be exercised earlier (Ari, December 12, 2026; [Req-SEC-8: anonymous identity without an account]). The design in `arch-initial.md` is: anonymous session identity through Starlette's `SessionMiddleware`; an optional email at edit time with a verification link that does not block the edit; verification unlocks a contribution-history page and a later magic-link login that re-establishes the same session in a confirmed state. Resend sends the links. The edit and flag endpoints are gated by Cloudflare Turnstile.
- **Shared-secret note.** Private networking or an IP allowlist instead of the shared secret was ruled out in C10: Vercel's Hobby functions have no fixed egress address and cannot join Railway's private network.

#### DEF-14 — Protection tiers and a contributor trust tier

**Gloss:** Protection tiers and a contributor trust tier
*Source: `arch-initial.md` §11; `data-model-initial.md` §5.*

- **Per-record protection tiers.** A record repeatedly vandalized could require identification or admin-only editing. Not built, "but worth reserving a field for now" (`data-model-initial.md`: "worth reserving a column for later").
- **Contributor trust tier.** Verified contributors with an established track record could unlock small capabilities, such as their flags counting more toward the re-trigger threshold. A natural extension of `contributor.email_verified_at`; not built.
- **Reopens when** verification and edits exist (the previous items in this milestone).

### Beta6 — Run health and review queues (Admin)

Ari decided on December 4, 2026 that the admin surface starts with **a simple gate**, not real sessions. What the gate is, is a decision for this milestone's plan.

#### DEF-21 — Production run-health monitoring in the admin app

**Gloss:** Production run-health monitoring in the admin app
*Source: `arch-initial.md` §11 (added November 5, 2026, Ari; deferred out of C5, the on-demand evaluation harness, which does not watch production).*

- **Today.** A scheduled run leaves evidence and flags nothing: the audit trail (`agent_run`, `audit_log`, the MongoDB staging documents) and six saved queries in `docs/dev/audit-queries.sql` (run history, escalated runs, unfinished runs, failed commits, artist-match decisions, show history), plus a log line per venue run. Nothing is pushed and there is no dashboard.
- **Signals with no query at all:** the removal guard holding back a mass removal (`withheld`), reconcile's `needs_review` flags, and **run-to-run instability of the model**, which should appear as churn (shows removed and re-inserted, reason `reappeared`, high update counts on an unchanged page) but is read by no query. ([DEF-67: The accuracy standard is not met]'s lineup flips are exactly this.)
- **The intended surface** is `apps/admin`, which has no v1 role yet (`arch-initial.md` §7): a dashboard of possible issues per venue and per run.
- **Candidate signals, all computable without labels:** escalations and their reasons, retry rate, confidence trend per venue, churn per venue, withheld removals, `needs_review` counts, runs that never finished, `all_failed` commits.
- **The smallest first step** is a few more saved queries over the audit data; a weekly digest and push alerts come after.
- **What C5 contributes:** the aggregate's definitions of retry rate and escalation (`model_eval/saved_run_reports/aggregate_scores.py`) can be reused, but its accuracy numbers need hand-written labels and cannot run in production, so production monitoring relies on label-free signals.
- **Reopens when** the hosted alpha has run on a schedule for about a week of real runs. It has.

#### DEF-22 — A review flag and surface for uncertain act splits

**Gloss:** Review flag and surface for uncertain act splits
*Source: `arch-initial.md` §11 (added November 5, 2026, Ari; deferred out of C6); `c6-hosted-inference.md` log round 7; `c7-pipeline-eval.md`.*

- **The case.** "Flange August Back to Back" names two different EDM artists, Flange and August, performing "back to back" (one after another; Ari's correction the same day). No model can tell them apart from the title alone, and a rule can't catch it, since "back to back" is rare phrasing and many shows have several acts playing in turn. The right outcome is a low-confidence flag that sends the show to a human, not a guess.
- **Today nothing carries that signal.** The act splitter returns no confidence, the JSON-LD route stamps a placeholder `1.0`, `is_ambiguous` is about listing order and timing and never routes ([A3-D3: is_ambiguous is a warning, never a route]), and nothing shows a human a flagged show.
- **What it needs:** a per-title uncertainty field on the splitter (or a deterministic check), and a review surface, which belongs with the run-health work above.
- **Not planned:** a heavier alternative, a web search that works out which artist identities are most plausible, "is a project in itself".
- **Related.** Confidence does not separate right from wrong rows on the shipped model ([DEF-38: Revisiting confidence-based routing], [C7-F4: confidence does not mark errors]), so a splitter uncertainty field has to be a new signal and not the existing confidence.

#### DEF-23 — A `needs_review` queue for reconcile's flagged decisions

**Gloss:** needs_review queue for reconcile's flagged decisions
*Source: `a5-reconcile.md` and `a6-commit.md` ("Not doing"; "Settled details").*

- **Today.** `needs_review` is set only where a guess was involved (for example, null times in the unmatched leftovers on a date, or a tie settled by tie-break), and it lives in the audit row only. A6 writes it to the audit row; no review queue exists.
- **What it needs.** A review UI or queue, "a later feature". It shares a surface with [DEF-21: Production run-health monitoring in the admin app] (the counts) and [DEF-22: Review flag and surface for uncertain act splits] (uncertain splits); Beta5's flags may feed the same queue (§4).

### Beta7 — Release and environment tooling (Operations)

#### DEF-8 — Automating the promotion and its proofs (C11-DF3)

**Gloss:** Automating the promotion and its proofs
*Source: `c11-go-live.md` ("Deferred", [C11-DF3: automating promotion deferred]).*

- **The five parts, in order of value for effort:**
  1. `make promote SHA=…`: pin the SHA, check CI is green on it and that staging serves it, run the migration-diff check, refuse near 10:00 UTC, print the rehearsal command when a migration is new, push `<sha>:production`.
  2. `make verify-env ENV=<staging or prod>`: Steps 4(d) and 9(e)'s proof lines as one script that reads the secret from the environment and never prints it, run on every staging deploy so it does not rot.
  3. A CI job that upgrades a Postgres seeded at the previous revision, so a migration over a populated table (as `c4a1e5b7d903` is) is exercised without Neon credentials.
  4. A `make burnin-check` for Step 8's morning reads (needs a read-only database credential, which is Ari's call).
  5. A `workflow_dispatch` promotion workflow behind a GitHub Environment that needs Ari's approval.
- **Not automated:** secrets, dashboard settings (Railway has no config file), DNS, billing, and the rehearsal in CI (it would put a database role password into GitHub secrets).
- **Why it waited.** C11 was a runbook and the first run was done by hand (Ari's call, November 24, 2026); nothing was known about which steps repeat or cost time.
- **Reopens when:** after the first promotion, decide from the Implementation log's record of which steps were manual and slow, and open one `/resolve-issue` record per item chosen. (The first promotion has happened, December 3, 2026.)

#### DEF-7 — Resetting staging's data from production (C11-DF2)

**Gloss:** Resetting staging's data from production
*Source: `c11-go-live.md` ("Deferred", [C11-DF2: staging reset from production deferred]; [Dep-D16: One venue list for every environment, production's], [C3-D10: lower environments get data differently]).*

- **What.** "Reset from parent once production holds real data": staging holds the seed, and production's data has only just arrived.
- **The cost.** A reset drops the staging role and needs C3's whole "Neon roles" sequence after it.
- **Reopens when** the burn-in is over and staging's data has drifted from production's enough to matter for a rehearsal. Ari kept it deferred at C11 Step 12 (December 3, 2026).

#### DEF-46 — Run B6's end-to-end suite against a deployed staging

**Gloss:** Running B6's end-to-end suite against a deployed staging
*Source: `alpha-deployment-plan.md` §8; `b6-accessibility-and-e2e.md` ("Follow-ups").*

- **What.** The hosted phase "may want the same suite against a deployed preview". The harness takes `E2E_BASE_URL`-style configuration, but B6 built it for the local stack only: the real FastAPI app serving `sample_data.py`, started by Playwright's `webServer` on dedicated ports (API 8101, proxy 8102, Next 3100), with a pinned test clock.
- **Open point.** The suite relies on deterministic sample data, so what a deployed staging must hold for it to pass is part of this item (see §4).

#### DEF-1 — C10-U3: a lifespan startup failure on Railway

**Gloss:** Lifespan startup failure on a Railway deploy (unverified)
*Source: `c10-wiring-and-guard-rails.md` ([C10-U3: lifespan failure keeps old deployment]); `environments.md`.*

- **The check.** Delete `API_SHARED_SECRET` on staging and watch the redeploy fail while the old deploy keeps serving.
- **State.** Not run. The lifespan refusal is covered locally by `test_api_guard.py` ([C10-T6: lifespan refuses hosted start without secret]); the Railway half stays unverified "until someone does it". It has no owner.

### Beta8 — Code quality and conventions (Quality)

#### DEF-51 (the rest) — Open Python review findings

**Gloss:** Review findings that belong before anonymous users
*Source: `review/2026-11-06-python-code-quality-review.md` §8 (the tracker). [PQR1-8: Declared but unused runtime dependencies] is with [DEF-5: Rate limiting, and the unused dependencies] (Beta4); [PQR1-20: List endpoints are unpaginated and sorted in Python], [PQR1-21: The fetch trusts venue.calendar_url completely] and [PQR1-22: Prompt injection is accepted by design, with one edge remaining] are in Beta4.*

| Finding | Gloss | Severity, size | What and where | Suggested fix |
| --- | --- | --- | --- | --- |
| PQR1-6 | Four modules break the every-module-has-a-docstring rule | Medium, S | Four modules break the repo's own "every module opens with a docstring" rule: `app/main.py`, `agent_worker/graph.py`, `agent_worker/state.py`, `agent_worker/constants.py`. `constants.py` also has oddly indented docstrings with trailing whitespace and "Same as above". | Add the docstrings; rewrite the `constants.py` docstrings in PEP 257 form. |
| PQR1-9 | Small duplications of one concept | Medium, S | Small duplications of one concept: `metro_today` exists twice with different signatures (`app/clock.py:19`, `agent_worker/nodes.py:75`); the local-host set `("localhost", "127.0.0.1", "::1")` appears five times; `state.fetched_on or metro_today(state.metro_timezone)` repeats in `nodes.py` (twice) and `trace.py`. | Have the worker call `app.clock.metro_today(datetime.now(UTC), tz)` or share one helper; one `LOCAL_HOSTS` constant with an `is_local_host()` helper; one `effective_fetch_date(state)`. |
| PQR1-10 | Comment density and internal plan IDs make the code hard to read | Medium, L | **Ari's decision.** Comment density and internal plan IDs make the code hard to read for someone outside the project: 1,260 scoped plan references in non-test code, and many comments narrate history. `AGENTS.md` deliberately chose comment density for a learning project. | A middle path: keep every *why* sentence; move "what used to be here" notes to the plan files; replace a run of IDs with one pointer per module docstring. Do it gradually, file by file, as a comment-only pass. |
| PQR1-13 | No lifespan hook, and import-time side effects | Low, S | No lifespan hook and import-time side effects (`Settings()`, the engine, the OpenAI clients and the compiled graph are created at import). C10 added a lifespan holding only the start-up check and left engine disposal for its own change ([C10-PR1-11: engine disposal excluded from scope]), because disposing the process-wide engine on exit adds a database side effect to every test that enters the lifespan. | `FastAPI(lifespan=…)` that runs `await engine.dispose()` on shutdown. Keep the import-time settings (they fail fast, deliberately, [C3-D4: refuse versus warn on mismatch]). |
| PQR1-14 | Model-call timeout and retries are implicit | Medium, S | Model-call timeout and retries are implicit: the OpenAI client has no `timeout=` (SDK default 10 minutes) or `max_retries=` (SDK default 2), and instructor adds its own `max_retries=1` (`agent_worker/llm.py`). On a hosted per-token provider, a hung or retried call costs money and time unseen. | Pass `timeout=` and `max_retries=` from `Settings`, and document how the retry layers stack (tenacity for fetch, the SDK, instructor, `policy.py` attempts). |
| PQR1-16 | The first migration's filename has no date prefix | Low, S | The first migration's filename has no date prefix (`migrations/versions/db2aedec0bb9_create_metro_and_venue_tables.py`). | Leave it alone (applied history) or rename the file only (Alembic keys on the revision id); mention it in `notes.md` if left. |
| PQR1-18 | Single-letter l as a variable name | Low, S | Single-letter `l` as a variable name, 13 times, in `agent_worker/reconcile.py` (ruff E741). <!-- designation-ok --> | Rename to `listing`. |
| PQR1-19 | Graph nodes mutate the state in place and return the whole object | Low, M | Graph nodes mutate the state in place and return the whole object (`agent_worker/nodes.py`; `trace.py` runs them in a thread and rebinds `state`). LangGraph's idiom is a partial update dict. Safe today because runs are sequential. | Not urgent: if nodes are touched again, return `{"field": value}` updates or `state.model_copy(update=…)`. |

#### DEF-54 — American spelling `labeled`

**Gloss:** American spelling: labeled
*Source: `arch-initial.md` §11 (added November 5, 2026, Ari; deferred out of C5.1, which spells only the names it introduced `labeled`).*

- **Where it stands.** The rest of the repository still writes `labelled` (558 times in 57 files outside the frontend). The `AGENTS.md` rule is that new text uses "labeled".
- **Step B, prose and comments:** docstrings, comments, documents and test names, leaving every stored name alone. Low risk, no stored data touched, though the codebase would still mix both spellings in a few identifiers.
- **Step C, everything:** B plus `PageScore.labelled`, the key `"labelled"` in the four committed baselines (`docs/dev/eval-baselines/c5-*.json`, 165 occurrences) and in every raw results file on Ari's laptop, and `labels.py`.
- **The cost of C is a re-baseline.** `labels_sha` is the SHA-256 of the whole of `labels.py` and is recorded in those baselines, so any edit to that file, a comment included, makes the next run look incomparable with them (`notes.md`). If C is ever done, do it **together with a deliberate re-baseline** (new baselines on the same model, recorded as such), or make the readers accept both keys; do not do it quietly.
- **Fit with Beta3.** Beta1 adds fields to `labels.py` and Beta3 re-baselines anyway, so C's cost can be paid once there (§4).
- **Reopens when** a re-baseline is happening anyway, or the remaining `labelled` bothers a reader more than the cost of B.

### Beta9 — Usage analytics and Core Web Vitals (Operations)

A new feature, not from the deferred register (Ari, December 8, 2026, the first of the "new features the app does not have yet" in §1). It goes last so it measures the finished Beta app.

- **What Ari wants.** Standard analytics, picked as a service and implemented. It must track granularly: every clickable element on screen, and which venues and artists are getting hit.
- **Requirements.** [Req-ANL-1: visitor usage measured], [Req-ANL-2: every clickable element tracked], [Req-ANL-3: venue and artist attention counted], [Req-ANL-4: analytics privacy stance], whose wording is open, and [Req-ANL-5: Core Web Vitals measured].
- **Core Web Vitals (Ari, December 11, 2026).** Ari wants them measured in the last Beta milestone, which is this one. The service chosen for analytics may already report them, which is a reason to choose the two together. One thing to design for earlier: `RemoteImage` reserves no space for a poster, so the layout shifts as it loads (accepted in B4, `alpha/b4-detail-pages.md`), and layout shift is one of the three measures. Beta1's poster work should give a poster a fixed box.
- **Open: privacy and the service.** Ari: privacy is a real question and is settled when the analytics service is chosen. What counts as acceptable collection (no cookies and no personal data, or consent) narrows which services are possible. Choosing the service is a decision for this milestone's plan.
- **A constraint to check.** The frontend is on Vercel's Hobby plan, which is non-commercial ([DEF-62: Moving the frontend off Vercel's Hobby plan]), and a host's own analytics has plan limits.
- **What tracking every clickable costs.** An event on each link and control in `apps/calendar/`. The service and its setup are Operations, but most of the code lands in the public calendar's components, which the Product workstream owns.

## 4. Cross-workstream dependencies

Each row is a place where one workstream has to wait for, or coordinate with, another. "Confirm" means I read it as likely but did not verify it.

| # | From | Needs | Why |
|---|---|---|---|
| 1 | Beta5 (Product) | Beta4 (Platform) first | [DEF-5: Rate limiting, and the unused dependencies] waits on "the first anonymous endpoint", and [PQR1-21: The fetch trusts venue.calendar_url completely] (fetch hardening) must land **before** venues become community-editable or suggestible. [DEF-48: Authenticating /docs: identity, sessions and CSRF] and Turnstile moved into Beta5 itself on December 12, 2026, because they need its forms. |
| 2 | Beta1 (Product, Pipeline) | The generated contract rebuilt | A change to `app/schemas.py` regenerates `lib/api-types.ts` and the fixtures. `AGENTS.md` says to keep schema changes in their own early PR so the frontend branches can rebase onto them. Beta1 changes the schema for [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing], [DEF-10: Showing cancelled and postponed shows with their status] and [DEF-16: The display_artists field: artist text as written] (and likely needs a migration). |
| 3 | Beta3 (Pipeline) | Beta1 and Beta2 first, then new baselines | The fields in Beta1 change the extraction schema and prompt, so the A2.1 and C5 baselines stop being comparable (`arch-initial.md` §11). Beta2's new venues add pages the old baselines never covered. Beta3 therefore takes new baselines **after** Beta1 and Beta2, with labels for every new field and every new venue in `model_eval/labels.py` and entries in `model_eval/scoring.py` (a field the scorer does not count is not measured). Any edit to `labels.py` changes `labels_sha`, so the label work should be batched. This is the reason for the order Ari chose (December 8, 2026: venues before accuracy, so each venue's accuracy work is done once, at the end). |
| 4 | Beta1 ([DEF-39: The detail-page fetch]) and Beta2 ([DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader]) | Shared detail-page fetch | DEF-30 overlaps DEF-9's detail-page fetch (First Avenue detail pages). Beta1 builds that fetch, including First Avenue's times, and Beta2 builds only the iCal part of DEF-30, so Beta2's venues reuse what Beta1 builds (Ari, December 11, 2026). |
| 5 | Beta3 | Beta2's venues, then the measurement ([DEF-61: The labeled accuracy sample, and the snapshot sampler]) | The labeled sample covers the gate venues (the complex sites Ari picks), so it is built after the venues are added. DEF-61's own trigger names "Beta's venue additions". Beta2 captures each new venue's page while it surveys what the site needs; labeling those captures is Beta3's work. |
| 6 | Beta2 (Pipeline) | Operations: worker image and cost | [DEF-31: Browser fetching, and a sanctioned route for Midway] needs a Chromium in the worker image ([C8-D2: base image from Playwright] left one out), which changes the image the `Worker image` CI check builds. [DEF-29: Image-based show listings, a third route] adds one vision call per poster to the DeepInfra bill. Confirm both against C8 and `arch-initial.md` §10. |
| 7 | Beta6 (Admin) | A gate, no sessions | Decided: a simple gate. `apps/admin/` is an untouched template with no v1 role (`arch-initial.md` §7), so what the gate is, and whether the MCP admin server (which `arch-initial.md` §7 says is served over the same service-to-service auth) or the Next.js admin app is the surface, are for Beta6's plan. It does **not** wait on Beta4's sessions. |
| 8 | Beta6 (Admin) | Beta5's flags, possibly | Community flags ([DEF-11: Public edit and flag endpoints, with Turnstile and Resend]) may want to land in the same review queue as [DEF-23: needs_review queue for reconcile's flagged decisions]. Confirm; it decides whether the queue is built once or twice. |
| 9 | Beta5 (Product) | External accounts | Turnstile and Resend need accounts and keys on Vercel and Railway. These are steps only Ari can do. |
| 10 | Beta7 ([DEF-46: Running B6's end-to-end suite against a deployed staging], [DEF-7: Resetting staging's data from production]) | Each other | The e2e suite runs on sample data. If DEF-7 puts production data on staging, the suite's assumptions change. Confirm. |
| 11 | Beta8 ([DEF-54: American spelling: labeled], [PQR1-10: Comment density and internal plan IDs make the code hard to read]) | A quiet repo | Step C of the spelling change renames identifiers repo-wide, and PQR1-10 touches comments in almost every file. Any branch open at the time conflicts. Run them when no other milestone is mid-flight, ideally combined with Beta3's re-baseline for step C. |
| 12 | Beta1, Beta2, Beta3 | A local session | Anything that calls the model, captures venue pages or runs the evaluation harness cannot run in a cloud session (no model, no route to venue sites). `AGENTS.md` ("Cloud sessions") has the list. The schema, API, reconcile and frontend halves of Beta1 are cloud-suited; extraction, labeling and the measurement in Beta3 are local. |

## 5. A possible order (proposal, not decided)

Ari's order for the first three is Beta1, Beta2, Beta3 (December 8, 2026; on December 4 it was accuracy before venues). The rest is mine, built from the dependencies in §4.

1. **Beta1** first: the fields. Their baselines wait for Beta3 (dependency 3). Its schema change goes in its own early PR (dependency 2). **A caveat:** the GitHub #129 faults (a show removed while still upcoming, a dropped headliner) are in production data now. Waiting for Beta3 is a choice, and a fix for any of them that cannot wait could go through `/resolve-issue` ahead of Beta1.
2. **Beta2**, the venues, reusing Beta1's detail-page fetch (dependency 4). It starts with a survey of what each new site needs.
3. **Beta3**, with [DEF-61: The labeled accuracy sample, and the snapshot sampler] first so everything after it can be measured (dependency 5).
4. **Beta7** in parallel with any of the above, since it is Operations.
5. **Beta4**, then **Beta5** (dependency 1), then **Beta6**, which only needs its gate (dependency 7).
6. **Beta8's repo-wide steps** at a boundary where no other milestone is in flight (dependency 11); its smaller findings can go any time.
7. **Beta9** last, so it measures the finished Beta app (Ari, December 8, 2026). Its service choice can be settled earlier.

## 6. Decisions and open points

**Decided by Ari, December 12, 2026:**

- Beta4 has no user interface, so Turnstile, anonymous identity, sessions and CSRF ([DEF-48: Authenticating /docs: identity, sessions and CSRF]) and the per-record re-run limit move to Beta5. Beta4 is [Req-SEC-1: the API limits requests per client] to [Req-SEC-5: the site discloses little to the third-party hosts it links to].
- Two cheap rules go into Beta1: same-host links for the detail-page fetch, and the http or https check on Beta1's new URL fields. The shared fetch gate stays in Beta4.
- A security-headers item (referrer policy, image-source rule) is added to Beta4 for the hotlinked posters.
- Beta4 is done when each abuse case has an automated test.

**Decided by Ari, December 11, 2026:**

- Beta3: the gate is the alpha's gated set plus the 11 Beta2 gate venues, and "done" is every gate venue meeting the reworded [Req-EXT-12: extraction accuracy standard] on N consecutive runs. The reworded standard gives artists a small tolerance (at most 1 act in 20, headliner always right), keeps "missing tolerated, wrong never" for every other field, and requires the same lineup from the same page. A show with a weekday that disagrees with its date is held back ([Req-VAL-9: a weekday that disagrees with its date holds the show back]). The sampler is not built. Confidence routing ([DEF-38: Revisiting confidence-based routing]) stays in Beta3 and may end with confidence scores retired.
- Beta1 delivers First Avenue's show times through the detail-page fetch, and Beta2 builds only the iCal part of DEF-30.
- A description is shown whole on the show page and may be cut only on calendar views. A show name is a separate field. The poster is a Beta1 field. Room lists come from the seed file. The details are in the DEF-9 section.
- Not in Beta1: an artist's image (DEF-73) and a toggle for past shows (DEF-18, perhaps v1). Venue onboarding's room detection is DEF-74.
- Core Web Vitals join Beta9, the last Beta milestone.

**Decided by Ari, December 4, 2026:**

- [DEF-60: Reading the first scheduled fetch's cron run] and [DEF-64: Re-reading Neon's compute hours in mid-December] leave Beta (dated chores, managed on the register's Dated list; nothing in Beta depends on them).
- Richer listings comes **before** extraction accuracy, so accuracy is checked and improved after the new fields exist.
- [PQR1-22: Prompt injection is accepted by design, with one edge remaining] and [PQR1-20: List endpoints are unpaginated and sorted in Python] join Beta4.
- Richer listings is **not** split.
- [DEF-33: Per-act start times on the title-split route] is in Beta1, because it adds a field to the extraction.
- The new Beta1 fields fall under [Req-EXT-12: extraction accuracy standard]'s "other fields" rule (a missed value is tolerated, a wrong one never). Ari: "generally yes", and the accuracy rule itself is to be revisited (December 8, 2026).
- Beta2 and Beta3 swapped: venues are added before the accuracy work, so each venue's accuracy is handled once, at the end (December 8, 2026). A new Beta9 covers usage analytics. Venue submissions from visitors are suggestions the operator reviews, never automatic additions.
- Beta1's requirements are written as rows in `requirements-master.md`, one statement a reader could test, with the design detail kept in this plan (December 7, 2026).
- Beta2's readers, after its venue survey (December 8, 2026): an iCal reader, a DICE venue-page reader and one browser reader, which also has to read the two venues whose listings are pictures.
- Beta6's admin access starts with a simple gate.
- The details of each deferred item are copied into this plan.
- Requirements live in one current document, `docs/arch/requirements-master.md`, with the alpha's frozen in `requirements-initial.md` and every change logged with the old wording quoted.

**Decided December 3, 2026:** [DEF-21: Production run-health monitoring in the admin app] joins Beta ([DEF-22: Review flag and surface for uncertain act splits] and [DEF-23: needs_review queue for reconcile's flagged decisions] build on it); [DEF-5: Rate limiting, and the unused dependencies], [DEF-14: Protection tiers and a contributor trust tier] and [DEF-48: Authenticating /docs: identity, sessions and CSRF] join Beta (the public edit and flag endpoints trigger them).

**Open points (none decided):**

- **[PQR1-14: Model-call timeout and retries are implicit] (model-call timeouts)** is in Beta8 but touches the worker's model client, which Beta3 also changes.
- **Revert ([DEF-17: Revert as a user-facing action]).** Revert as a user-facing action is still Untriaged in the register, but the community-edit design assumes it ("restoring a prior version needs to be as easy as making the edit"). Decide whether Beta5 includes it.

## 7. To be written

- Decisions (`Beta-D…`) and each milestone's own plan file
- Test approach
- Which items are [fill-in] and which are [written]
- Verification
