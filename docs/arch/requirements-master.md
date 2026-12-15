# Agentic Live Music Calendar — Requirements (current)

**Status:** The alpha backfill is complete (§5): every requirement in `requirements-initial.md` has a row here, with
its state. Ari reads Beta's changes against these rows. Awaiting Ari's review of the backfilled states.

**Date:** December 14, 2026 (first written December 4, 2026)

**Author model:** Claude Sonnet 5.5

**What this document is:** the one place that says what the app **must do now**. When this document and any other
disagree about a requirement, this one wins and the other is corrected. The alpha's requirements are frozen in
`requirements-initial.md`, which is the record of what v0.1 was built against. This document starts from it and carries
every change after it, with the old wording kept in the change log (§4).

**What it is not:** the vision and the problem statement live in `project-overview.md`. The *how* lives in
`arch-initial.md`, `data-model-initial.md` and `api-contract.md`. The reasoning behind a decision lives in the plan
that made it. A requirement here is one statement a reader could test, plus a one-line why where the reason isn't obvious.

## 1. How requirements are identified

- **Scope:** `Req` (this document), registered in `docs/dev/conventions.md`.
- **Form:** `Req-<CAP>-<n>`, where `<CAP>` is a capability's three-letter code (the table below), for example `Req-CAL-3`. Inside this document the scope is dropped (`CAL-3`), as with every
  other designation. Everywhere else (plans, code, tests, comments, other docs) write the whole token. Cite it with a
  gloss, like `[Req-GLB-2: WCAG 2.2 AA on every screen]`.
- **The gloss is stored here, once.** Every requirement row and every change-log row has a `Gloss` column, the second
  column, before the text it summarises. A citation anywhere copies the gloss exactly, and `scripts/check_glosses.py`
  compares them (conventions.md, "Glosses"). Reword a gloss here and the citations that no longer match show up as
  mismatches, so fix them in the same change.
- **Granularity:** one ID per feature-level requirement, not per sentence. A requirement that grows a second testable
  rule keeps its ID and gets a new row in the change log.
- **Numbers are given in the order requirements are backfilled or added**, not in the order of the alpha document, so a
  gap in a capability's numbers is normal until the backfill finishes.
- **IDs are never reused or renumbered.** A retired requirement keeps its ID and shows as `Superseded` or `Dropped`.
  One exception, made once: the four trial rows were re-coded on December 5, 2026, when the agent requirements were
  regrouped into capabilities. It was done before this document first merged, so nothing cited the old IDs.

### Capabilities

A **capability** is something the app can do or guarantee: show a calendar, keep stored shows current, limit abuse.
Requirements are grouped by capability, whether or not an agent or a model does the work, because a requirement
should survive a change in how it is built.

- **A capability is not a workstream.** A capability says *what* the app must do. A workstream
  (`conventions.md`, "Terms") says *where* the work happens: an area of the code and the services around it. Both are
  meant to last past Beta. They slice the app differently, so one requirement can span workstreams, and a requirement
  never records its workstream. The reason is that a requirement's ID is permanent, while the mapping from a
  requirement to the code that builds it changes whenever the code or its services are reorganized. To find a
  requirement's workstream, follow the row's `Built by` milestone to that milestone's workstream.
- **A requirement lives under the capability where its observable behavior is.** A rule about what the extractor
  returns is `EXT`; the same feature's rule about what a visitor sees is `SHW`.
- **Capabilities are grouped when one has no use without the other.** Fetching a page is only useful for extracting
  from it, so both are `EXT`. Validation has its own capability because more than the extractor needs it (Beta's
  community edits will).
- **The scheme is not fixed.** A new capability is added to this table in the same change that first uses it.
  `scripts/check_glosses.py` reads the codes from this table, so there is no second list to update.

| Code | Capability | What it covers | Alpha source sections |
|---|---|---|---|
| `GLB` | Global | Responsive layout, accessibility | Global Requirements |
| `NAV` | Views and URL scheme | Which views exist and their URLs | Main Views & URL Scheme |
| `CAL` | Calendar | The calendar, its filters, the day view | Calendar; /Day view |
| `VEN` | Venues | Venue pages and data, which venues are covered, and suggesting a new venue | Venue; Venues; New Venue Submission Workflow |
| `ART` | Artists | Artist pages and data, and how artist records are created and matched | Artist; Artists; Agent Artist Creation & Matching |
| `SHW` | Shows | Show fields, and how a show is displayed | Show |
| `EVT` | Events | Events (festivals) | Event |
| `MET` | Metro | The metro area a calendar covers | Metro |
| `EXT` | Extraction | Starting data, fetching venue pages, extracting shows: fields, one show or several, accuracy, what counts as a show, recurring listings | Agentic Workflow Requirements (v1); Agent Starting Data; Agent Fetch Behavior; Agent Extraction (three sections); Agent Handling of Entries that don't have performing artists; Agent Handling of Recurring Listings |
| `VAL` | Show validation | Checks on a show before it is written (completeness, plausibility, internal consistency), bounded retry, and flagging for review | Agent Validation |
| `REC` | Show reconciliation | Keeping stored shows current: add, update, remove or leave alone when a venue's page changes | Agent Reconciliation |
| `AUD` | Audit trail | Every automatic or manual action is recorded, tied to its run | Manual & Flagged Re-processing (its last bullet) |
| `SEC` | Access and abuse protection | Keeping anonymous visitors, and what venue pages say, from doing harm: rate limits, safe fetching and rendering, bot checks, identity and sessions. No alpha requirements; Beta5 and Beta9 bring them | — |
| `CMT` | Community edits and flags | Visitor corrections to shows, checked against the venue's page before they are applied. Beta9 brings them; flags and direct venue and artist edits wait | Manual & Flagged Re-processing (the flag bullet); `project-overview.md` |
| `ADM` | Operator tools | Triggering and re-running runs, run health, review queues. Beta4 brings a read-only dashboard and review list; editing records stays deferred | Manual & Flagged Re-processing (the admin bullet) |
| `OPS` | Scheduled runs, hosting and release | The daily run, and how releases reach production; Beta1 brings the promotion command, the environment proof and the hotfix lane | Agentic Workflow Requirements (v1) ("run once a day") |
| `ANL` | Usage analytics | Measuring how visitors use the app and how the pages perform: page views, visitors, clicks, which venues and artists get attention, and Core Web Vitals. Beta3 brings it | — |

`LOG` is not a capability: it is the form of a change-log row (§4).

## 2. What each requirement row carries

| Column | Meaning |
|---|---|
| **ID** | `<CAP>-<n>` |
| **Gloss** | A short noun phrase, about 3 to 7 words, saying what the requirement is about. Written here only; citations copy it. |
| **Requirement** | One testable statement, in the product's words. |
| **Version** | The version it is built in, or planned for: `v0.1` (alpha), `v0.2` (Beta), `v1`. With State `Built`, it is the version that shipped it. With `Planned`, it is the version it is planned for, and empty if not yet mapped to a phase of the roadmap. Empty for `Deferred`. When a requirement was first asked for is in `Source`. |
| **State** | One of the words below. |
| **Built by** | The milestone or plan that built it, or the one that will (`Beta6`, `C6.1`). Empty if not planned. |
| **Source** | Where the wording came from: an alpha section (`requirements-initial.md`, "Show"), or a dated decision (Ari, date) and the change-log ID. |

**State words**

| State | Means |
|---|---|
| `Built` | In production or staging today, and the requirement matches what is built. With Beta's staged production drops, `Built` can mean staging only; the build plan's §5 says which drop put a requirement in production. |
| `Planned` | Required for a named version, not built. The row names the milestone. |
| `Deferred` | Wanted, decided to wait. The row cites its `DEF-<n>` in `deferred.md`. |
| `Superseded` | Replaced by another requirement. The row names it, and the old wording is in the change log. |
| `Dropped` | No longer wanted, with no replacement. The reason is in the change log. |

A requirement the alpha built but that Beta changes stays `Built` at its old wording until the change is built. The
new wording goes in as a new row (state `Planned`) and the change-log entry links the two, so the doc never claims
something the app doesn't do yet.

## 3. Requirements

One table per capability, in the order of the capability table in §1, each with the columns in §2. Citations of plan
items in the tables are written scoped, with the gloss the plan stores, as `conventions.md` asks.

### GLB: Global

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| GLB-1 | responsive layout across devices | The UI is responsive and works across phone, tablet and desktop browsers. | v0.1 | Built | B3 | `requirements-initial.md`, Global Requirements |
| GLB-2 | WCAG 2.2 AA on every screen | Every screen meets WCAG 2.2 Level AA: keyboard use, screen-reader names and structure, text and non-text color contrast, visible focus (not covered by sticky headers), and reflow at phone width. | v0.1 | Built | B6 | Ari, October 17, 2026, added after the initial requirements were written (`requirements-initial.md`, Global Requirements) |

### NAV: Views and URL scheme

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| NAV-1 | home page is a four-week calendar | The home page is a calendar focused on today and the next four weeks. | v0.1 | Built | B3 | `requirements-initial.md`, Main Views & URL Scheme |
| NAV-2 | the main views and their URLs | The app has a calendar, a day view, a venue page, an artist page and a show page (a single live music show), each at its own URL. | v0.1 | Built | B4 | `requirements-initial.md`, Main Views & URL Scheme |
| NAV-3 | calendar filters saved in the URL | A calendar view saves its filter settings in its URL, so a filtered calendar can be bookmarked and shared. | v0.1 | Built | B2 | `requirements-initial.md`, Main Views & URL Scheme |

### CAL: Calendar

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| CAL-1 | dates down, venues across | The calendar is a vertically scrolling list of dates with the venues scrolling horizontally. Each venue is a column of its own that holds one or two shows, each shown as a block. | v0.1 | Built | B3 | `requirements-initial.md`, Calendar (Including Home Page) |
| CAL-2 | filter by venue and artist | A header area filters the calendar by venue and by artist. Each is a multi-select list that can be typed into to narrow the choices. | v0.1 | Built | B3 | `requirements-initial.md`, Calendar (Including Home Page) |
| CAL-3 | month menu with only future months | A drop-down selects a month. It lists only future months, and only those for which the database has shows. | v0.1 | Built | B3 | `requirements-initial.md`, Calendar (Including Home Page) |
| CAL-4 | empty filter result with reset | A filter selection that matches nothing says so ("No matches found") and offers a link or button that resets the filter. | v0.1 | Built | B3 | `requirements-initial.md`, Calendar (Including Home Page) |
| CAL-5 | day, venue and artist names are links | A day links to the day view. A venue or artist name links to that entity's page. | v0.1 | Built | B3 | `requirements-initial.md`, Calendar (Including Home Page) |
| CAL-6 | day view with three orderings | The day view lists one day's shows and lets the reader choose how: by venue alphabetically (the default), by venue by time, or by artist alphabetically. The venue modes show blocks; the artist mode lists each artist with the venue and time. | v0.1 | Built | B4 | `requirements-initial.md`, Calendar, "/Day view" |
| CAL-7 | past dates, genre and text filters | The calendar has a toggle for looking at past dates, a genre filter, and a text filter that searches metadata from all other fields (indoor or outdoor, all ages, artist members). | | Deferred | | `requirements-initial.md`, Calendar (each marked "later"); [DEF-18: Past-dates toggle, genre filter and text search on the calendar]; Ari, December 11, 2026: the toggle shows past shows already in the database (past events are not fetched), perhaps in v1 |
| CAL-8 | the artist filter offers artists playing in view | The calendar's artist filter lists only the artists with a show in the dates being viewed, and says that any other artist is found on the Artists page. An artist already selected stays in the list even when the dates move. | v0.2 | Planned | Beta5 | Ari, December 15, 2026; [CAL-2: filter by venue and artist]; [SEC-4: list endpoints are bounded] |

### VEN: Venues

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| VEN-1 | venue page shows its details | A venue page shows the venue's name and calendar URL (both required), photo link, address, phone numbers, emails, website, age restriction, whether it serves alcohol, type, setting, seating and metro. | v0.1 | Built | B4 | `requirements-initial.md`, Venue |
| VEN-2 | venue social accounts by type | A venue can have many social accounts, each with a type (Instagram, YouTube, TikTok and so on). | | Deferred | | `requirements-initial.md`, Venue; [DEF-12: Genre, instrument and member vocabularies, and socials on venues and artists] |
| VEN-3 | venue page includes its calendar | A venue page contains the default calendar filtered to that venue. Doing more than moving back and forth in time on it means leaving for the calendar page. | v0.1 | Built | B4 | `requirements-initial.md`, Venue |
| VEN-4 | venues list sorted by name | A venues page lists all venues alphabetically by name, each linking to its venue page. | v0.1 | Built | B2 | `requirements-initial.md`, Venues |
| VEN-5 | any visitor can suggest a venue | Any user can suggest a new venue, with at least a name and a live music calendar URL. A suggestion is reviewed by the operator and is never added automatically. |  | Deferred |  | [LOG-4: venue submissions become suggestions]; `requirements-initial.md`, Venue and New Venue Submission Workflow; [LOG-8: venue suggestions deferred]; [DEF-75: Venue suggestions, checked by an agent] |
| VEN-6 | suggestion fetched and checked for the operator | When a venue is suggested, the system fetches its URL and reports whether it contains show listings, to help the operator decide. The attempt has its own audit trail entries and likely its own review queue. |  | Deferred |  | [LOG-4: venue submissions become suggestions]; `requirements-initial.md`, New Venue Submission Workflow; [LOG-8: venue suggestions deferred]; [DEF-75: Venue suggestions, checked by an agent] |
| VEN-7 | venue lists its rooms | A venue can list its rooms, each with a name and optionally a capacity, seating, setting and age restriction. | v0.2 | Planned | Beta6 | Ari, November 4, 2026 (`beta-build-plan.md`, Beta6); [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing]; Ari, December 11, 2026: room lists are entered through the seed file for now |
| VEN-8 | venues chosen by the operator | The venues on the calendar are selected by the operator by hand, not added automatically. | v0.1 | Built | A1 | Ari, December 8, 2026 (`requirements-initial.md`, Agent Starting Data, already works this way) |
| VEN-9 | a venue needs a website with a calendar page | A venue is added only if it has its own website with a calendar page. A venue known only through Facebook or Instagram is not added, for now. | v0.1 | Built | A1 | Ari, December 8, 2026. The curated list follows it today, since VEN-1 makes the calendar URL required |
| VEN-10 | the calendar covers the metro's selected venues | The calendar covers all the live music venues the operator has selected for the metro, so a visitor can find shows across the metro. | v0.2 | Planned | Beta7 | Ari, December 8, 2026; `beta-build-plan.md`, Beta7 |
| VEN-11 | a venue with no readable calendar is still listed | A venue whose calendar the system can't read stays on the venues list, with a note that its calendar can't be read by AI agents. None of its shows appear on the calendar, so a visitor reaches it only through the venues list. | v0.2 | Deferred | | Ari, December 8, 2026; [LOG-18: unreadable venues deferred]; [DEF-79: Pausing one venue's fetch, and listing a venue whose calendar can't be read] |
| VEN-12 | a suggested venue's rooms are determined | When a venue is added through the onboarding process, the system works out whether the venue has several rooms and what they are. For the Beta venues the operator enters each venue's rooms by hand. | | Deferred | | Ari, December 11, 2026; [DEF-74: Telling whether a venue has several rooms, during venue onboarding] |

### ART: Artists

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| ART-1 | artist page shows its details | An artist page shows the artist's name (required), photo link, website, hometown (free text, not a reference to a metro), format (solo, duo, trio, band: about the artist, not how they play a given night) and repertoire (original, cover or both). | v0.1 | Built | B4 | `requirements-initial.md`, Artist |
| ART-2 | artist genres, socials, members, instruments | An artist can carry genre tags (several allowed), social accounts with a type, members (a table of its own, so one person can belong to several artists, and a solo artist can have members of a backing band) and instrumentation (instruments with counts; users adding instruments is nice to have). | | Deferred | | `requirements-initial.md`, Artist; [DEF-12: Genre, instrument and member vocabularies, and socials on venues and artists] |
| ART-3 | artist page lists upcoming shows | An artist page contains the list view of that artist's upcoming shows. | v0.1 | Built | B4 | `requirements-initial.md`, Artist |
| ART-4 | artists list | An artists page lists all artists, like the venues page. | v0.1 | Built | B2 | `requirements-initial.md`, Artists |
| ART-5 | new artists created with name only | When an act named on a venue's calendar is not in the database, a new artist record is created automatically with the name only, and every other field is left blank for a human. | v0.1 | Built | A6 | `requirements-initial.md`, Agent Artist Creation & Matching |
| ART-6 | similar artist names go to review | Before creating an artist the system checks whether the act exists. Clear matches and clear non-matches resolve automatically; ambiguous ones (similar but not identical names) go through a review step, not a fixed rule. Matching is not limited to the metro, because the artist database is shared by all metros. | v0.1 | Built | A5 | `requirements-initial.md`, Agent Artist Creation & Matching |
| ART-7 | unenriched artist stubs and merging duplicates | An agent-created artist is visibly marked as not yet filled in (a "stub" state), and two artist records for the same act can be merged after a human notices the duplicate. | | Deferred | | `requirements-initial.md`, Agent Artist Creation & Matching (both marked "possible v2"); [DEF-13: Artist stub state, and artist merge or de-duplication] |
| ART-8 | artist image filled in and shown on its page | An artist can have a dedicated image, shown only on that artist's own page. Where the image comes from is not decided: the artist's photo link is stored and shown today, but nothing fills it in. | | Deferred | | Ari, December 11, 2026; [DEF-73: Where an artist's image comes from] |
| ART-9 | a suggestion can change a show's artists | A suggestion may add, replace or remove artists on a show. A new name is matched to existing artists as extraction does ([ART-6: similar artist names go to review]), and creates an artist only if it matches none. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; [CMT-1: any visitor can suggest a correction to a show] |
| ART-10 | a replaced artist with no other show is assumed invalid | When a confirmed suggestion replaces an artist on a show and that was the artist's only show, the old artist is marked assumed invalid, not deleted, and is no longer shown. An artist that a person has filled in is never marked this way. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; [ART-9: a suggestion can change a show's artists] |
| ART-11 | an artist is listed only with an existing show in the metro | An artist is listed in a metro, and its page is available, only if it has at least one existing show at a venue in that metro, past or future. A show exists unless it was removed: a cancelled or postponed show still exists, and is displayed with its status. Any other artist's page answers "not found". | v0.2 | Planned | Beta9 | Ari, December 12, 2026; [LOG-11: artists listed only with a valid show]; [ART-4: artists list] |
| ART-12 | acts sharing a name are told apart | Two different acts with the same name, in one metro or across metros, are kept as separate artists, each shown with a short label when the name alone is ambiguous. A touring act that plays several metros is one artist. | | Deferred | | Ari, December 15, 2026; [DEF-86: Telling apart acts that share a name across metros]; [ART-6: similar artist names go to review]; [ART-7: unenriched artist stubs and merging duplicates] |

### SHW: Shows

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| SHW-1 | cancelled shows displayed with status | A cancelled or postponed show appears everywhere any other show does (the calendar, the day view, a venue page and an artist page), with a label saying it is cancelled or postponed. | v0.2 | Planned | Beta6 | [LOG-1: cancelled shows move from hidden to shown]; Ari, December 7, 2026; [DEF-10: Showing cancelled and postponed shows with their status] |
| SHW-2 | one show: one date, one venue, some artists | A show is a single live music event with exactly one date, one venue and one or more artists, and optional start and end times. A multi-day festival is an event, not a show. | v0.1 | Built | A1 | `requirements-initial.md`, Show |
| SHW-3 | each artist's own time and order | Each artist in a show can have its own start time and a sequence number saying the order they perform in. | v0.1 | Built | A1 | `requirements-initial.md`, Show |
| SHW-4 | show details inherited from the venue | A show's age restriction, alcohol service, setting and seating default to the venue's and can be overridden. The database leaves them empty unless the show differs from its venue. | v0.1 | Built | A1 | `requirements-initial.md`, Show |
| SHW-5 | admission prices and the free flag | A show has an advance admission price, a day-of admission price and a free-admission flag. Free cannot be true while either price is set, and a missing price does not by itself mean free. | v0.1 | Built | A1 | `requirements-initial.md`, Show |
| SHW-6 | poster image and original page | A show can have a poster image (a link to an image hosted elsewhere) and records the web page it was last extracted from. | v0.1 | Built | A1 | `requirements-initial.md`, Show |
| SHW-7 | times before 5 AM belong to the night before | A show belongs to the night the venue lists it under, its date. A start or end time before 5:00 AM is after midnight of that night: the show sorts after that evening's shows and displays with the next day ("1:00 AM Sat"). An end time earlier than its start is the next morning. The extractor must not depend on the venue showing the next calendar date. | v0.1 | Built | B3 | Ari, October 10 and decided October 11, 2026 (`requirements-initial.md`, Show) |
| SHW-8 | each show block leads with venue and artist | A show is shown as a block of its fields, with the venue and the artist name as the focus. | v0.1 | Built | B3 | `requirements-initial.md`, Calendar (Including Home Page) |
| SHW-9 | artist text shown as the venue wrote it | A listing such as "ABC ft. DEF" is associated with both artists but displayed as the venue wrote it, with each artist name inside the text linking to that artist. This needs a `display_artists` field and the extractor capturing the verbatim artist text. | v0.2 | Planned | Beta6 | Ari, October 10, 2026, a possible enhancement "not adopted yet" (`requirements-initial.md`, Show); [DEF-16: The display_artists field: artist text as written]. Ari put it in Beta (December 3, 2026): DEF-16 |
| SHW-10 | ticket link shown | A show links to the page where its ticket can be bought. This is not the venue page the show was found on. | v0.2 | Planned | Beta6 | Ari, November 4, 2026 (`beta-build-plan.md`, Beta6); [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing] |
| SHW-11 | door time shown | A show displays when doors open, separately from when the music starts. | v0.2 | Planned | Beta6 | Ari, November 4 and 5, 2026 (`beta-build-plan.md`, Beta6); DEF-9 |
| SHW-12 | listing description shown | A show displays the listing's own description, in the venue's words and not a summary. The show's own page displays all of it; a calendar view may cut an extremely long one short. | v0.2 | Planned | Beta6 | Ari, November 4, 2026 (`beta-build-plan.md`, Beta6); DEF-9 ; [LOG-5: description shown in full on the show page] |
| SHW-13 | room shown inside the venue's column | A show displays the room it is in, as part of the show's own display. A room never gets its own calendar column, so every venue is laid out the same way. | v0.2 | Planned | Beta6 | Ari, December 7, 2026; DEF-9 |
| SHW-14 | show details inherited from room, then venue | A show's age restriction, alcohol service, setting and seating default to its room's and then to its venue's, and can be overridden. The database leaves them empty unless the show differs. Replaces [SHW-4: show details inherited from the venue] once built. | v0.2 | Planned | Beta6 | [LOG-3: show details inherited from room, then venue]; DEF-9 |
| SHW-15 | pricing shown as the venue wrote it | A show displays the venue's pricing text as written, alongside its advance, day-of and free fields. | v0.2 | Planned | Beta6 | Ari, December 7, 2026 (pricing detail joins Beta6); DEF-9 |
| SHW-16 | pricing shown as tiers | A show whose venue prices by ticket type and by where it is bought can show those tiers: each has prices by channel (box office, online, door), timing and an optional seat limit. The advance and day-of prices stay and are filled from the tiers by a stated headline rule. | v0.2 | Planned | Beta6 | Ari, December 7, 2026 (pricing detail joins Beta6); DEF-9 |
| SHW-17 | postponed show links to its new date | A postponed show links to the rescheduled show. | | Deferred | | Ari, December 7, 2026; [DEF-70: Linking a postponed show to its rescheduled show] |
| SHW-18 | show name shown | A show can have a name the venue gives it, such as a themed night or a tour, kept separate from its artists and from its description. It is displayed with the show. | v0.2 | Planned | Beta6 | Ari, December 11, 2026; [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing] |
| SHW-19 | poster shown within a size limit | A show's poster image is displayed, within a size limit so that posters of any dimensions fit the layout. Today the poster link is stored and shown on the show page only. | v0.2 | Planned | Beta6 | Ari, December 11, 2026; [SHW-6: poster image and original page] |

### EVT: Events

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| EVT-1 | festival events group several shows | An event is the parent of several shows (a festival, or anything spanning venues or days). It has a name and a start day and end day taken automatically from its earliest and latest show, and needs more than one show to exist. Its page is not high priority ("perhaps v2"). | | Deferred | | `requirements-initial.md`, Event; [DEF-15: Event (festival) pages and event rows] |

### MET: Metro

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| MET-1 | metro with a name and a time zone | A metro is the parent location of each tenant of the system, with a name and a time zone. The metro's page is the home page for that city. | v0.1 | Built | C4 | `requirements-initial.md`, Metro |
| MET-2 | show times kept as the venue's local clock | Every show date and time is the venue's local clock in the metro's time zone. What a listing says ("8 pm") is stored as written, and a source that gives times in another zone (UTC, an offset) is converted into the metro's. | v0.1 | Built | C6.1 | `requirements-initial.md`, Metro |

### EXT: Extraction

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| EXT-1 | ignore listings with no artist | A listing with no identifiable performing artist (for example "Karaoke night", "Party", "Open mic") is ignored and not entered as a show. "Hosted by" alone is not an artist performance. | v0.1 | Built | A5 | `requirements-initial.md`, Agent Handling of Entries that don't have performing artists |
| EXT-2 | named hosts count as acts | In a live music show or series, its named hosts are acts: an "acoustic night" hosted by musicians is a show with those musicians on it. Being hosted by someone does not make an open mic or comedy night a show. (Qualifies [EXT-1: ignore listings with no artist].) | v0.1 | Built | A5 | Ari, October 11, 2026, an amendment inside the same alpha section |
| EXT-3 | agents leave metadata and events alone | Agents read venue pages and keep show listings current. They do not discover or fill in venue metadata or artist metadata (genre, format, repertoire, members, social links), and they do not detect or assemble events. The show fields inherited from the venue (age restriction, alcohol, setting, seating) stay blank until a human enters venue defaults. | v0.1 | Built | A5 | `requirements-initial.md`, Agentic Workflow Requirements (v1) and Agent Extraction: Fields |
| EXT-4 | start from one metro and curated venues | At launch the agents are given one metro and a manually curated list of venues, each with a live music calendar URL. No other venue or artist data is assumed to exist. | v0.1 | Built | A1 | `requirements-initial.md`, Agent Starting Data |
| EXT-5 | each fetch keeps a snapshot of the page | Each fetch captures a point-in-time snapshot of the page content. | v0.1 | Built | C9 | `requirements-initial.md`, Agent Fetch Behavior |
| EXT-6 | read as far ahead as the page goes | The fetch tries to reach as far into the future as the venue's calendar allows, following the "load more" or "next" links that pages use to show later days. Today a plain fetch reads what the page returns; pages that need a click are waiting on browser fetching. It becomes `Planned` for Beta7 if the survey finds a venue that needs it. | | Deferred | | `requirements-initial.md`, Agent Fetch Behavior; [DEF-83: Reading further ahead through load-more pages]; [DEF-31: Browser fetching, and a sanctioned route for Midway] |
| EXT-7 | date, times and artists from the page | Each show's date (required), start time, end time (blank if unclear) and performing artists are filled from the venue's page where it gives them, with each artist's own start time and performance order. When the listing doesn't say who plays first, the order is the order the artists are listed. | v0.1 | Built | A2 | `requirements-initial.md`, Agent Extraction: Fields |
| EXT-8 | times with no AM or PM are PM | A time with no AM or PM is read as PM, because live music is overwhelmingly afternoon and evening and a morning listing says AM. This covers an artist's start time and the end time too. | v0.1 | Built | A2 | `requirements-initial.md`, Agent Extraction: Fields |
| EXT-9 | how admission prices are filled | A price the page labels advance goes in Admission Advance only, and one it labels door or day of show goes in Admission Day only. A price shown as an online ticket price ("Buy now $15.24") goes in Admission Advance. A single unlabeled price goes in Admission Day, and also in Admission Advance when the listing has a ticket or order link. Free Admission is true only if the listing explicitly says free. Leaving prices and the free flag empty is fine. | v0.1 | Built | C6.1 | Ari, October 10 and November 5, 2026 (`requirements-initial.md`, Agent Extraction: Fields) |
| EXT-10 | show poster, never an artist photo | The show's poster link is extracted. The artist's image link is not. | v0.1 | Built | A2 | `requirements-initial.md`, Agent Extraction: Fields |
| EXT-11 | one ticket link is one show | A listing under one time or one ticket link is one multi-artist show, even if it gives several start times. Separately timed or separately ticketed listings are distinct shows. | v0.1 | Built | A2.1 | `requirements-initial.md`, Agent Extraction: One Show or Several? |
| EXT-12 | extraction accuracy standard | Every run on every gate venue must meet this standard, since an average over runs doesn't count. **Shows:** every show the venue lists is found, and no show is made up, ever. A non-music entry slipping in about once a month per venue is tolerated. **Date:** right on every show. **Artists:** at most 1 act in 20 missed or wrong across a venue's run, and a show's headliner (the first-billed act) is never dropped or wrong. **Stability:** reading the same page twice gives the same lineup, so no update is written for a change the page did not make. **Every other field** (start, end and door times, each artist's start time, prices and pricing text, free admission, status, room, ticket link, show name, description, artist text as written, poster and image): a missed value is tolerated up to about 1 time in 10, a wrong value never. "Wrong" is judged against the page as printed, and a show whose weekday disagrees with its date is held back ([VAL-9: a weekday that disagrees with its date holds the show back]), not scored. | v0.2 | Planned | Beta8 | Ari, October 10, 2026 (`requirements-initial.md`, Agent Extraction: Accuracy Standards), reworded December 11, 2026 for Beta6's fields ([LOG-6: accuracy standard reworded for Beta6's fields]); not met today, and Ari accepted the miss ([DEF-67: The accuracy standard is not met], [DEF-61: The labeled accuracy sample, and the snapshot sampler]) |
| EXT-13 | when in doubt, include the listing | When it is unclear whether a listing is a show, include it, since a missed show hurts the calendar more than a stray non-music listing. A listing that names a performing artist is a show even if it also mentions karaoke, a party or a series. | v0.1 | Built | A2.1 | Ari, October 11, 2026 (`requirements-initial.md`, Agent Extraction: Accuracy Standards) |
| EXT-14 | recurring listings need no special case | A weekly slot is extracted like any listing: each fetch takes what the page shows for that date, so a recurring slot produces a fresh show each time it is seen. There is no recurring-event concept. | v0.1 | Built | A5 | `requirements-initial.md`, Agent Handling of Recurring Listings |
| EXT-15 | ticket link extracted | The extractor fills a show's ticket link from the listing, from the page's structured data where it has any. | v0.2 | Planned | Beta6 | `beta-build-plan.md`, Beta6; [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing] |
| EXT-16 | door time only from an explicit field | Door time is read only from a field the page marks as doors. It is never inferred from a date that is earlier than the start time, since on another site that value can be a publish or on-sale time. | v0.2 | Planned | Beta6 | Ari, November 5, 2026 (`beta-build-plan.md`, Beta6); DEF-9 |
| EXT-17 | description copied, not summarized | The extractor copies the listing's description in the page's own words. | v0.2 | Planned | Beta6 | `beta-build-plan.md`, Beta6; DEF-9 |
| EXT-18 | room chosen from the venue's own list | A show's room is chosen from the rooms its venue lists. A room not on the list is rejected, never invented. | v0.2 | Planned | Beta6 | `beta-build-plan.md`, Beta6; DEF-9 |
| EXT-19 | pricing words copied as written | The extractor copies the page's pricing text as written. | v0.2 | Planned | Beta6 | Ari, December 7, 2026; DEF-9 |
| EXT-20 | pricing tiers only where the text states them | The extractor fills pricing tiers only from what the page's pricing text states. A tier the text doesn't state is left out, never guessed. | v0.2 | Planned | Beta6 | Ari, December 7, 2026; DEF-9 |
| EXT-21 | a listing's detail page followed for richer fields | On every fetch, the fetch follows the detail page of each upcoming listing to read the richer fields, so a change that appears only on a detail page is not missed. The model reads a followed page only when the page's text, the extraction prompt and schema version, or the venue's approved hints have changed since the last read. Only a link on the same host as the venue's own calendar address is followed. A page keeps its own snapshot when it has changed. | v0.2 | Planned | Beta6 | `beta-build-plan.md`, Beta6; [DEF-39: The detail-page fetch]; [LOG-13: detail pages followed on every fetch] |
| EXT-22 | per-act start times on every route | Each artist's own start time is extracted whichever route read the page, including the route that splits a title into acts, which loses them today. | v0.2 | Planned | Beta6 | [LOG-2: per-act times lost on the title-split route]; [DEF-33: Per-act start times on the title-split route] |
| EXT-23 | artist text captured as the venue wrote it | The extractor captures the listing's artist text exactly as written, including line breaks, alongside the artists it associates with the show. | v0.2 | Planned | Beta6 | `beta-build-plan.md`, Beta6; [DEF-16: The display_artists field: artist text as written] |
| EXT-24 | show name copied as the venue wrote it | The extractor captures the show's name exactly as the venue wrote it, apart from the artists and the description, and leaves it empty when the listing gives none. A name is never made up from the artists. | v0.2 | Planned | Beta6 | Ari, December 11, 2026; [SHW-18: show name shown] |
| EXT-25 | poster link extracted from every source that has one | The show's poster link is extracted wherever the venue publishes one: the calendar page, the page's structured data or the show's detail page, including for a venue whose listings are pictures in place of text. | v0.2 | Planned | Beta6 | Ari, December 11, 2026; [EXT-10: show poster, never an artist photo] |
| EXT-26 | a confirmed correction can leave the extractor a hint | When a confirmed suggestion shows that the extractor got a venue's field wrong or missed it, the validation agent writes a hint for that venue saying how to read it. The extractor takes the venue's approved hints into account on later fetches. A hint is written by the agent from what it verified, never copied from visitor text, and an operator approves it before the extractor uses it. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; [CMT-4: a suggestion is checked against the venue's page] |
| EXT-27 | every hint is traceable and can be switched off | A hint records the suggestion it came from and can be switched off without being deleted. Each extraction run records which hints it used. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; [EXT-26: a confirmed correction can leave the extractor a hint] |

### VAL: Show validation

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| VAL-1 | every show checked before it is written | Every extracted show is checked before it is written to the calendar for completeness (required fields present), plausibility (the date and times are reasonable) and internal consistency (for example, Free Admission true together with a price is an error, while a missing price does not mean free). | v0.1 | Built | A3 | `requirements-initial.md`, Agent Validation |
| VAL-2 | date window around the fetch | A date up to 31 days before the fetch date is plausible, because pages keep last week's shows. An earlier date, or one more than 366 days ahead, is not. A structured source's implausible event is left out with a warning; a model's implausible date fails the page and is retried. | v0.1 | Built | A3 | A3, October 12, 2026 (`requirements-initial.md`, Agent Validation) |
| VAL-3 | end times that don't make sense are dropped | An end time equal to the start time is dropped (a zero-length show), and so is an end time with no start time. An end time earlier than the start is the next morning and stays. A value that fails verification is dropped, never moved or rewritten: missing is tolerated, wrong is not. | v0.1 | Built | A3 | A3, October 12, 2026 (`requirements-initial.md`, Agent Validation) |
| VAL-4 | no act, no show | A listing that names no act isn't a show, so it is left out of what is written and reported as a warning, not as a failure. Left out does not mean confirmed not music, so each one is recorded with its title for a person to look at. | v0.1 | Built | A3 | A3, October 12, 2026 (`requirements-initial.md`, Agent Validation) |
| VAL-5 | ambiguity never fails a page | `is_ambiguous` means "a person may want to look". It never changes whether a page passes. | v0.1 | Built | A3 | A3, October 12, 2026 (`requirements-initial.md`, Agent Validation) |
| VAL-6 | an empty page isn't trusted when dates appear | A page the model calls readable with no shows, whose text names three or more upcoming dates, is not a confirmed empty calendar, because an empty list would make reconciliation remove every stored show. | v0.1 | Built | A3 | A3, October 12, 2026 (`requirements-initial.md`, Agent Validation) |
| VAL-7 | a failing page is retried, then escalated | When validation fails, the system retries a bounded number of times, then escalates rather than writing the failing result. | v0.1 | Built | A3 | `requirements-initial.md`, Agent Validation |
| VAL-8 | a failed show is never silently dropped | A show that fails validation is flagged for human review in the review list as needing attention, and the dashboard counts the failures, so a person is told without opening a run. **Beta builds only the first half:** a failure is recorded in the audit trail with its reason and is visible on the admin app's run page ([ADM-15: the admin app shows a run's and a show's history]), where a person has to go looking. The flag and the count are what is deferred. | | Deferred | | `requirements-initial.md`, Agent Validation; [DEF-84: Flagging every validation failure for review]; [DEF-22: Review flag and surface for uncertain act splits], [DEF-23: needs_review queue for reconcile's flagged decisions] |
| VAL-9 | a weekday that disagrees with its date holds the show back | A show whose listed weekday does not match its date is not written to the calendar and is reported as a warning on the run, because a show must never be displayed with a wrong date. Extraction cannot tell whether the venue mistyped the weekday or the date, so someone has to look. A held-back show does not make reconcile remove the stored show it would have matched. | v0.2 | Planned | Beta8 | Ari, December 11, 2026; [DEF-67: The accuracy standard is not met] (fault 4) |

### REC: Show reconciliation

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| REC-1 | cancelled listings extracted, not displayed | A listing the page marks cancelled or postponed is not a show to display, but it is still extracted with its status, so the agent can match it to the stored record from an earlier scan and update it. Only on a venue's very first scan can a cancelled listing simply be ignored. | v0.1 | Built, until [SHW-1: cancelled shows displayed with status] is built | A5 | Ari, October 10, 2026 (`requirements-initial.md`, "no performing artists" section). Stored by reusing `removed` [A5-D6: cancelled or postponed shows stored as removed] |
| REC-2 | each fetch adds, updates or leaves a show | On each fetch every show on the venue's page is compared with what is stored for that venue. A show that matches and hasn't changed is left alone, one that matches with different details (time, lineup) updates that record, and one with no match is added as new. | v0.1 | Built | A5 | `requirements-initial.md`, Agent Reconciliation |
| REC-3 | vanished shows are marked removed | A stored show that is no longer on the page, and falls within the date range that fetch actually covered, is marked removed. It is not deleted, so the record and its history are kept. | v0.1 | Built | A5 | `requirements-initial.md`, Agent Reconciliation |
| REC-4 | a show is the same show by date and time | A show is matched to a stored one by date and time first, not by its exact set of artists. The same date and time with a different lineup updates the show. A time that changes reads as the old show removed and a new one added. | v0.1 | Built | A5 | `requirements-initial.md`, Agent Reconciliation |
| REC-5 | a correction survives the nightly fetch | A value a visitor's correction put on a show stays through the following fetches for as long as the extractor still reads what it read when the correction was applied. When the page changes what the extractor reads, the page's value replaces the correction and the replacement is recorded. | v0.2 | Planned | Beta9 | Ari, December 14, 2026; [CMT-4: a suggestion is checked against the venue's page]; `beta-build-plan.md`, Beta9 |

### AUD: Audit trail

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| AUD-1 | every agent action recorded under its run | Every agent action, automatic or manually triggered, is recorded in the audit trail and tied to the specific run that produced it. | v0.1 | Built | A4 | `requirements-initial.md`, Manual & Flagged Re-processing |

### SEC: Access and abuse protection

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| SEC-1 | the API limits requests per client | The API limits how often one visitor can call it, as the calendar's server reports the visitor's address, and answers "too many requests" past the limit. A site-wide ceiling sits under it. | v0.2 | Planned | Beta5 | `arch-initial.md` §5; [DEF-5: Rate limiting, and the unused dependencies] |
| SEC-2 | fetches go only to public web addresses | Every reader fetches only `http` or `https` addresses that resolve to public addresses, never a private, loopback or link-local one, and caps the size of what it reads. A local file is read only in local mode. This holds for every reader, including the iCal, DICE and browser readers, and for the scan of a suggested venue. | v0.2 | Planned | Beta5 | [PQR1-21: The fetch trusts venue.calendar_url completely]; Ari, December 12, 2026 |
| SEC-3 | every extracted URL is checked as http or https | Every URL extracted from a venue page, by any reader, is accepted only if it is `http` or `https`. The check is in the extraction schema, so the guarantee does not depend on the frontend. | v0.2 | Planned | Beta5 | [PQR1-22: Prompt injection is accepted by design, with one edge remaining]; Ari, December 12, 2026 |
| SEC-4 | list endpoints are bounded | The list parameters have a length cap, and the Artists page is paginated. | v0.2 | Planned | Beta5 | [DEF-52: PQR1-5's id-list length cap]; [PQR1-20: List endpoints are unpaginated and sorted in Python] |
| SEC-5 | the site discloses little to the third-party hosts it links to | A visitor's browser sends third-party hosts, such as the ones that serve hotlinked posters, no referrer, and the site's security headers allow images only from where it means to. | v0.2 | Planned | Beta5 | Ari, December 12, 2026 (hotlinked posters, [SHW-19: poster shown within a size limit]) |
| SEC-6 | validation runs are limited per show | A suggestion's validation run, which fetches the venue's site and calls the model, is limited per show, with a global daily cap on all such runs. A visitor, by the address the calendar's server reports, is also limited in how many suggestions they can submit. | v0.2 | Planned | Beta9 | `arch-initial.md` §7; [DEF-5: Rate limiting, and the unused dependencies]; [LOG-10: identity and limits narrowed to show corrections] |
| SEC-7 | anonymous writes need a human check | A suggestion is accepted only with a valid Cloudflare Turnstile token, which the API verifies with Cloudflare. Reading the calendar never needs one. | v0.2 | Planned | Beta9 | `arch-initial.md` §7; [DEF-11: Visitor corrections to shows, with Turnstile]; Ari, December 12, 2026 |
| SEC-8 | anonymous visitors protected without an identity | A visitor is given no cookie and no session. Anonymous writes are protected by the human check, a limit per visitor address, the framework's origin check against cross-site forgery and a site-wide ceiling. Identity waits for the email identity. | v0.2 | Planned | Beta9 | `arch-initial.md` §5, §7; [DEF-48: Authenticating /docs: identity, sessions and CSRF]; [LOG-10: identity and limits narrowed to show corrections] |
| SEC-9 | email identity with verification and a contribution history | A visitor can attach an email to their identity. A verification link unlocks a contribution history and a later magic-link login. | | Deferred | | `arch-initial.md` §7; Ari, December 12, 2026; [LOG-10: identity and limits narrowed to show corrections]; [DEF-76: Email identity, verification and contribution history] |

### CMT: Community edits and flags

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| CMT-1 | any visitor can suggest a correction to a show | Any visitor can open a show's page in edit mode and suggest a correction: change a field, add a value to a field that has none, or change the artists listed. | v0.2 | Planned | Beta9 | `requirements-initial.md`, Main Views & URL Scheme, Venue; [LOG-9: visitors suggest show corrections instead of editing records]; [DEF-11: Visitor corrections to shows, with Turnstile] |
| CMT-2 | visitor flags build toward a re-fetch | Any user can flag a specific show or venue as incorrect. Flags accumulate toward triggering a re-fetch and re-extraction of that item, without an admin acting. | | Deferred | | `requirements-initial.md`, Manual & Flagged Re-processing; [LOG-12: visitor flags deferred]; [DEF-78: Visitor flags on shows] |
| CMT-3 | a suggestion never changes the show directly | A suggestion is stored apart from the show and changes nothing until it has been checked against the venue's page. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; [DEF-11: Visitor corrections to shows, with Turnstile] |
| CMT-4 | a suggestion is checked against the venue's page | A validation agent reads the venue's source page again and compares it with the suggestion. A suggestion the page confirms is applied to the show, and the agent must quote the passage of the page it rests on, which the system checks is really there. One the page contradicts is rejected. One the page neither confirms nor contradicts is applied when it changes only the start time, end time, door time, room or pricing, and goes to a person to look at afterward. One that touches the show name, the description, a link or the lineup is not applied and waits for a person. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; DEF-11 |
| CMT-5 | every suggestion and its outcome are in the audit trail | A suggestion is recorded when it is submitted, and again when it is applied or rejected, with the previous and new values. An applied value is recorded as coming from a visitor. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; DEF-11 |
| CMT-6 | the submitter sees their own suggestion at once | After submitting, the visitor sees their suggested values on the show, marked as edited and pending validation, in the browser that submitted. The marking clears when the show next changes, after a few days, or when the show's date has passed. Other visitors see the show unchanged. A suggestion that is rejected shows its submitter no message. | v0.2 | Planned | Beta9 | Ari, December 12, 2026; DEF-11 |
| CMT-7 | suggested text is plain and bounded | Suggested text is plain text with length limits, and a suggested URL is accepted only as `http` or `https` ([SEC-3: every extracted URL is checked as http or https]). | v0.2 | Planned | Beta9 | Ari, December 12, 2026; DEF-11 |
| CMT-8 | visitors can edit venues and artists directly | A visitor can edit the fields of a venue or an artist from its own page. | | Deferred | | Ari, December 12, 2026; [LOG-9: visitors suggest show corrections instead of editing records]; [DEF-77: Direct edits of venues and artists] |

### ADM: Operator tools

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| ADM-1 | admin can trigger a full run | An admin can trigger a full run on demand. Today that is a command (`--trigger manual`), not an admin screen. | v0.1 | Built | C8 | `requirements-initial.md`, Manual & Flagged Re-processing; [DEF-20: The MCP admin server, and the purpose of apps/admin] for the screen |
| ADM-2 | admin can re-run a specific attempt | An admin can re-run a specific prior attempt on demand. | | Deferred | | `requirements-initial.md`, Manual & Flagged Re-processing; [DEF-81: Re-running a specific attempt from the admin app]; [DEF-20: The MCP admin server, and the purpose of apps/admin] |
| ADM-3 | admin pages need a password | Every admin page asks for a password (HTTP basic auth). The password is an environment variable, never in the repository. There are no accounts and no sessions: one shared credential for the operator. | v0.2 | Planned | Beta4 | Ari, December 4 and 14, 2026; `beta-build-plan.md` (Beta4); [DEF-20: The MCP admin server, and the purpose of apps/admin] |
| ADM-4 | admin data comes from read-only admin endpoints | The admin app reads run and show-change data from API endpoints that can only read, need an admin secret of their own (not the one the public site uses), and are bounded like every list endpoint ([SEC-4: list endpoints are bounded]). | v0.2 | Planned | Beta4 | `beta-build-plan.md` (Beta4); `api-contract.md` |
| ADM-5 | the admin app shows each day's run result | The admin app shows, for each day, how many shows the run found and how many it added, updated, marked cancelled, marked postponed and removed, as a chart, so a quiet or a violent day stands out. | v0.2 | Planned | Beta4 | Ari, December 14, 2026; [DEF-21: Production run-health monitoring in the admin app] |
| ADM-6 | the admin app shows each venue's latest run | The admin app shows, for each venue, the result of its latest run (found, added, updated, status changes, removed), and marks a venue whose run failed, never finished or found no shows. | v0.2 | Planned | Beta4 | Ari, December 14, 2026; [DEF-21: Production run-health monitoring in the admin app] |
| ADM-7 | the admin app lists every change to a show | The admin app lists every change a run made to a show: each addition, update, cancellation, postponement and removal, newest first, with the venue, the show's date, the run, and a colour and a word for the kind of change. A show that was removed and came back appears as two entries, so the pair is easy to spot. | v0.2 | Planned | Beta4 | Ari, December 14, 2026 |
| ADM-8 | the admin app flags runs and venues that need attention | The admin app flags runs that did not finish, writes that failed, removals the guard held back and decisions reconcile marked for review. | v0.2 | Planned | Beta4 | [DEF-21: Production run-health monitoring in the admin app]; `audit-queries.sql` |
| ADM-9 | the admin app lists items that need review | The admin app lists the items a person should look at, with a status of open, seen or dismissed. The list only displays: an item is changed in the database for now. | v0.2 | Planned | Beta4 | [DEF-23: needs_review queue for reconcile's flagged decisions]; Ari, December 14, 2026 |
| ADM-10 | the admin app shows the drop stop checks | The admin app shows whether each of a production drop's stop checks passes (a run finished, no venue lost its shows, no venue dropped far below its usual count, removals held back), so the days after a drop are a glance and not an investigation. | v0.2 | Planned | Beta4 | `beta-build-plan.md` §5; Ari, December 14, 2026 |
| ADM-11 | the admin app lists visitor suggestions | The admin app lists each visitor suggestion with its show, its venue and whether it was confirmed, rejected or left unsettled, and the share confirmed per venue, as a signal of how accurate each venue's extraction is. | v0.2 | Planned | Beta9 | Ari, December 14, 2026; [CMT-1: any visitor can suggest a correction to a show] |
| ADM-12 | admin can edit records | An admin can correct a show, a venue or an artist from the admin app. Today that is done in the database. | | Deferred | | Ari, December 14, 2026; [DEF-85: Editing shows, venues and artists from the admin app] |
| ADM-13 | the admin app is served at its own address | The admin app is served at its own address, `admin.pebblebeats.com`, behind the password. Beta4 first checks that this fits the Vercel Hobby plan and the hosting; if it does not, the app runs on the operator's machine, and this requirement is dropped from Beta4 and becomes `Deferred`. | v0.2 | Planned | Beta4 | Ari, December 14, 2026; [DEF-20: The MCP admin server, and the purpose of apps/admin]; [DEF-62: Moving the frontend off Vercel's Hobby plan] |
| ADM-14 | an MCP server answers admin questions | A read-only MCP server lets Claude ask questions of the run and show-change data. It is Beta4's last, optional step, built only if there is room, and otherwise `Deferred`. | v0.2 | Planned | Beta4 | `arch-initial.md` §7; Ari, December 14, 2026; DEF-20 |
| ADM-15 | the admin app shows a run's and a show's history | The admin app has a page for one run, showing each step the run took (fetch, extract, validate, reconcile, commit) with its details, and a page for one show, showing every change ever made to it, so a flag on the dashboard can be explained without opening the database. | v0.2 | Planned | Beta4 | Ari's question, December 14, 2026; `docs/dev/audit-queries.sql` (run history, show history) |

### OPS: Scheduled runs, hosting and release

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| OPS-1 | every venue fetched daily | Agents run once a day (about 4 AM local time), fetching every venue that has a live music calendar URL. | v0.1 | Built | C8 | `requirements-initial.md`, Agentic Workflow Requirements (v1), Agent Fetch Behavior. Production runs it at 10:00 UTC (`c11-go-live.md`); [DEF-26: Metro-aware fetch scheduling] covers a second metro's time zone |
| OPS-2 | promotion refuses an unsafe moment | The command that promotes a commit to production refuses when CI is not green on the commit, when staging is not serving it, when a run is in progress or when the daily run is about to start. If it cannot tell whether a run is in progress, it refuses unless the operator states that they checked by hand. It also refuses an edit to a migration already applied, and prints the rehearsal command when a migration is new. | v0.2 | Planned | Beta1 | Ari, December 14, 2026; [DEF-8: Automating the promotion and its proofs] |
| OPS-3 | environment proof script | One script proves an environment's settings (secrets present and working, the guard refusing an unauthenticated call) without printing any secret, and runs on every staging deploy so it does not rot. | v0.2 | Planned | Beta1 | [DEF-8: Automating the promotion and its proofs] (part 2) |
| OPS-4 | hotfix lane to production | A fix can reach production between drops from a branch cut from `production`, through a pull request into `production` so CI runs, with no migration in it, and is then merged back into `main` with a merge commit, never a squash. | v0.2 | Planned | Beta1 | Ari, December 12, 2026; `beta-build-plan.md` §5 |
| OPS-7 | non-additive migrations are flagged | A CI script flags a migration that drops or renames a column or table or removes an enum value, and the promotion command prints a confirmation line the operator answers, so a drop's migrations stay additive. | v0.2 | Planned | Beta1 | Plan review round 1 (Beta-PR1-1); Ari, December 14, 2026; `beta-build-plan.md` §5 |
| OPS-5 | CI upgrades a populated database | A CI job upgrades a database seeded at production's current revision through every migration the branch adds, so a migration over a populated table is exercised before it reaches production. | v0.2 | Planned | Beta1 | [DEF-8: Automating the promotion and its proofs] (part 3) |
| OPS-6 | promotion workflow with approval | A promotion can be started from GitHub behind an approval step. | | Deferred | | [DEF-8: Automating the promotion and its proofs] (part 5); [DEF-82: A promotion workflow behind an approval step]; Ari, December 14, 2026 |

### ANL: Usage analytics

| ID | Gloss | Requirement | Version | State | Built by | Source |
|---|---|---|---|---|---|---|
| ANL-1 | visitor usage measured | The app measures how visitors use it with standard web analytics: page views, visitors, referrers and device types. | v0.2 | Planned | Beta3 | Ari, December 8, 2026 |
| ANL-2 | every clickable element tracked | Every clickable element on screen is tracked individually, so each click can be counted and told apart from the others. | v0.2 | Planned | Beta3 | Ari, December 8, 2026 |
| ANL-3 | venue and artist attention counted | How often each venue and each artist is viewed and clicked is counted, so it is known which ones are getting attention. | v0.2 | Planned | Beta3 | Ari, December 8, 2026 |
| ANL-4 | analytics privacy stance | **Wording: Ari** (confirmed December 14, 2026 as the Beta design; cookies and richer tracking come later, [DEF-80: Richer analytics with cookies]). The analytics collect counts only: no cookies, no personal data about a visitor, no following of one visitor across visits or sites, and no consent banner. A service that cannot meet this is not used. | v0.2 | Planned | Beta3 | Ari, December 8, 2026 |
| ANL-5 | Core Web Vitals measured | The app's Core Web Vitals (Google's loading, interaction and layout-stability measures) are measured on real visits, so a slow or shifting page shows up as a number. | v0.2 | Planned | Beta3 | Ari, December 11, 2026 |
| ANL-6 | richer analytics with cookies | Visitors are followed across visits with cookies, so returning visitors, funnels and cohorts can be told apart. | | Deferred | | [DEF-80: Richer analytics with cookies]; Ari, December 14, 2026 |


## 4. Change log

*Beta milestone numbers in this document follow the build order and were renumbered on December 12, 2026, including in the dated rows below (`beta-build-plan.md` §2, "Formerly" column, has the old numbers).*

Every change to a requirement's meaning gets a row here, newest at the bottom. Wording fixes that don't change
meaning don't. Old wording is quoted, so history is readable without git.

| ID | Gloss | Date | Decided by | Requirement | Was | Now | Why |
|---|---|---|---|---|---|---|---|
| LOG-1 | cancelled shows move from hidden to shown | December 4, 2026 | Ari put [DEF-10: Showing cancelled and postponed shows with their status] in Beta (December 3, 2026); Ari set the wording December 7, 2026 | [REC-1: cancelled listings extracted, not displayed], [SHW-1: cancelled shows displayed with status] | "Cancelled or postponed listings … are not shows to display, but they are still extracted, with their status" | Shown everywhere any other show is, with a label saying cancelled or postponed. A postponed show linking to its rescheduled show is a separate, deferred requirement [SHW-17: postponed show links to its new date] | Today a cancelled show is stored as `removed` and the read API hides it; visitors can't see that a show was cancelled (`beta-build-plan.md`, DEF-10) |
| LOG-2 | per-act times lost on the title-split route | December 7, 2026 | Ari put [DEF-33: Per-act start times on the title-split route] in Beta6 (December 4, 2026) and agreed to state it (December 7, 2026) | [EXT-7: date, times and artists from the page], [EXT-22: per-act start times on every route] | "… with each artist's own start time and performance order" | EXT-7 is unchanged. EXT-22 says it holds on every route | EXT-7 was marked `Built`, but the route that splits a title into acts returns no per-act times, which Ari accepted for the alpha (`beta-build-plan.md`, DEF-33). EXT-7 stays `Built` for the routes where it is true |
| LOG-3 | show details inherited from room, then venue | December 7, 2026 | Ari, in Beta6 scoping | [SHW-4: show details inherited from the venue], [SHW-14: show details inherited from room, then venue] | "The fields below are inherited by default from venue but can be overridden" | A show takes them from its room, then from its venue | A venue's rooms differ in seating, setting and age restriction, so a show in a room should take its room's values before the venue's. SHW-4 stays `Built` until SHW-14 is built, then becomes `Superseded` |
| LOG-4 | venue submissions become suggestions | December 8, 2026 | Ari, in Beta scoping: relevant venues are always manually selected | [VEN-5: any visitor can suggest a venue], [VEN-6: suggestion fetched and checked for the operator] | "Any user can submit a new venue … If the agent scan of the live music URL produces credible Shows, automatically add to our DB. If not, we mark the submission as invalid." | A user suggests a venue and the operator reviews it. A scan result helps the decision but never adds the venue | Venues are chosen by hand (VEN-8), and each needs a website with a calendar page (VEN-9). Both rows were `Planned` and never built, so they were edited in place. The Beta9 text on `venue_submission` statuses and the automatic acceptance is updated (`beta-build-plan.md`, DEF-11) |
| LOG-5 | description shown in full on the show page | December 11, 2026 | Ari, in Beta6 scoping | [SHW-12: listing description shown] | "A show displays the listing's own description, in the venue's words and not a summary." | The same, and the show's own page displays all of it; a calendar view may cut an extremely long one short | The venue's words are preserved where a show is read in full. Only a crowded view needs a limit |
| LOG-6 | accuracy standard reworded for Beta6's fields | December 11, 2026 | Ari, in Beta8 scoping | [EXT-12: extraction accuracy standard] | "Every run on the sample venues must meet this standard, since an average over runs doesn't count. Date and artists: every show the venue lists is found, 100%, with the right date and artists. No made-up shows, ever. Other fields (start and end time, prices, free admission, image, status): a missed value is tolerated up to about 1 time in 10, a wrong value never. A non-music entry slipping in about once a month per venue is tolerated." | The new text of EXT-12: artists get a small tolerance with the headliner always right, every other field is "missing tolerated, wrong never" including Beta6's new fields, and the same page must give the same lineup | Beta6 adds fields the alpha standard did not name, and artist names are the hardest field. The row was `Deferred` and never built, so it was edited in place and is now `Planned` for Beta8 |
| LOG-7 | the detail-page fetch follows only same-host links | December 12, 2026 | Ari, in Beta5 scoping | [EXT-21: a listing's detail page followed for richer fields] | "For a show that is new or changed, the fetch follows the listing's own detail page to read the richer fields. Each page followed keeps its own snapshot." | The same text, limited to links on the same host as the venue's own calendar address | The detail-page fetch follows addresses found in venue HTML and arrives in Beta6, so it needs its own host rule whatever Beta5's fetch hardening covers. The row was `Planned` and never built, so it was edited in place |
| LOG-8 | venue suggestions deferred | December 12, 2026 | Ari, in Beta9 scoping | [VEN-5: any visitor can suggest a venue], [VEN-6: suggestion fetched and checked for the operator] | `Planned` for Beta9 | `Deferred`, with the wording unchanged | Ari wants an agentic process that validates a suggested venue, and Beta is useful to real users without it ([DEF-75: Venue suggestions, checked by an agent]) |
| LOG-9 | visitors suggest show corrections instead of editing records | December 12, 2026 | Ari, in Beta9 scoping | [CMT-1: any visitor can suggest a correction to a show], [CMT-8: visitors can edit venues and artists directly] | "Any user can edit the fields of a venue or an artist page and save." | A visitor suggests a correction to a show, and the suggestion is validated against the venue's page before it changes anything. Direct edits of venues and artists are deferred | Visitors are mainly there to correct the extraction's errors, so the changes go through a check against the source and teach the extractor ([DEF-77: Direct edits of venues and artists]). CMT-1 was `Planned` and never built, so it was edited in place |
| LOG-10 | identity and limits narrowed to show corrections | December 12, 2026 | Ari, in Beta9 scoping | [SEC-6: validation runs are limited per show], [SEC-8: anonymous visitors protected without an identity], [SEC-9: email identity with verification and a contribution history] | SEC-6: "A re-run is limited per record, not per visitor, with a global daily cap on all re-runs, and sending email is limited separately." SEC-8: "… An email is optional and never blocks an edit, and verifying it unlocks a contribution history and a later magic-link login. …" | SEC-6 limits validation runs per show, with a per-visitor limit on suggestions. SEC-8 keeps the anonymous session only, and the email part is the deferred SEC-9 | Flags and email are out of Beta, and what costs money now is a validation run ([DEF-76: Email identity, verification and contribution history]). Both rows were `Planned` and never built, so they were edited in place |
| LOG-11 | artists listed only with a valid show | December 12, 2026 | Ari, in Beta9 scoping | [ART-11: an artist is listed only with an existing show in the metro] | [ART-4: artists list] (Built): "An artists page lists all artists, like the venues page." | An artist is listed in a metro only if it has at least one valid show there, past or future | An artist created from a misspelled name would otherwise stay listed after a correction. ART-4 stays `Built` at its old wording until ART-11 is built, then becomes `Superseded` |
| LOG-12 | visitor flags deferred | December 12, 2026 | Ari, in Beta9 scoping | [CMT-2: visitor flags build toward a re-fetch] | `Planned` for Beta9 | `Deferred`, with the wording unchanged | The early app will not have enough visitors for flags to be useful, and a correction carries more information than a flag ([DEF-78: Visitor flags on shows]) |
| LOG-13 | detail pages followed on every fetch | December 14, 2026 | Ari, in the Beta6 read-through | [EXT-21: a listing's detail page followed for richer fields] | "For a show that is new or changed, the fetch follows the listing's own detail page to read the richer fields. Only a link on the same host as the venue's own calendar address is followed. Each page followed keeps its own snapshot." | Every upcoming listing's detail page is followed on every fetch, and the model reads it only when its text has changed. A page keeps a snapshot only when it has changed | A change that shows only on a detail page (a price, a ticket link, a description) leaves the calendar entry unchanged, so following only new or changed shows would miss it. Skipping the model on an unchanged page keeps the model cost tied to real change. It also removes the forced pass over existing shows that drop B would have needed. The row was `Planned` and never built, so it was edited in place |
| LOG-14 | analytics privacy stance drafted | December 14, 2026 | Ari, in the Beta3 read-through | [ANL-4: analytics privacy stance] | "**Wording: Ari** (open). What the analytics may collect about a visitor, and whether it needs a consent notice, is decided when the analytics service is chosen." | Counts only: no cookies, no personal data about a visitor, no following of one visitor across visits or sites, no consent banner, and a service that cannot meet this is not used. The wording stays Ari's to confirm | The stance had been left open until a service was chosen. Fixing it first narrows the choice to services that fit it, and the milestone checks each candidate against it. The row was `Planned` and never built, so it was edited in place |
| LOG-15 | CI upgrade starts at production's revision | December 14, 2026 | Plan review round 1 (Beta-PR1-7), accepted by Claude | [OPS-5: CI upgrades a populated database] | "A CI job upgrades a database seeded at the previous revision, so a migration over a populated table is exercised before it reaches production." | The database is seeded at production's current revision and upgraded through every migration the branch adds | A drop carries a chain of migrations, and seeding one revision back exercises only the last one. The row was `Planned` and never built, so it was edited in place |
| LOG-16 | the API's client is the calendar's server | December 14, 2026 | Ari, resolving plan review blocker Beta-PR1-2 | [SEC-1: the API limits requests per client] | "The API limits how often one client can call it, and answers \"too many requests\" past the limit." | The limit is per visitor address as the calendar's server reports it, with a site-wide ceiling under it | The browser never reaches the API, so a limit keyed on the caller's address would see only Vercel's servers. The row was `Planned` and never built, so it was edited in place |
| LOG-17 | no cookie and no session in Beta | December 14, 2026 | Ari, resolving plan review blocker Beta-PR1-2 | [SEC-8: anonymous visitors protected without an identity] | "A visitor gets an anonymous session identity, which attributes their suggestions and limits them, and state-changing requests are protected against cross-site forgery." | No cookie and no session: the human check, a limit per visitor address, the framework's origin check and a site-wide ceiling. Identity waits for [DEF-76: Email identity, verification and contribution history] | Traffic will be low at first and a cookie brings privacy duties, so Ari chose crude protection with no privacy implications over a design built before it is justified. The row was `Planned` and never built, so it was edited in place (the gloss changed with it) |
| LOG-18 | unreadable venues deferred | December 14, 2026 | Ari, resolving plan review row Beta-PR1-3 | [VEN-11: a venue with no readable calendar is still listed] | `Planned` for Beta7 | `Deferred`, with the wording unchanged ([DEF-79: Pausing one venue's fetch, and listing a venue whose calendar can't be read]) | Ari does not expect to list a venue that no reader can parse, every Beta venue is added by hand, and listing one would need a per-venue fetch switch that nothing else in Beta needs |
| LOG-19 | hotfix goes through CI | December 14, 2026 | Plan review round 1 (Beta-PR1-6), accepted by Ari | [OPS-4: hotfix lane to production] | "A fix can reach production between drops from a branch cut from `production`, and is then merged back into `main`." | The fix goes through a pull request into `production`, carries no migration, and is merged back with a merge commit | Staging deploys from `main` and CI runs only on pull requests and pushes to `main`, so a hotfix branch would skip both. A migration would fork Alembic's chain, and a squash would stop `production` being an ancestor of `main`. The row was `Planned` and never built, so it was edited in place |
| LOG-20 | an artist needs an existing show | December 14, 2026 | Ari, resolving plan review row Beta-PR1-9 | [ART-11: an artist is listed only with an existing show in the metro] | "A valid show is not cancelled, postponed or removed." | A show exists unless it was removed, so a cancelled or postponed show still counts. The gloss changed from "valid show" to "existing show" | Ari chose "exists" over "valid" or "active" for cancelled and postponed shows, which are displayed. Without this, an artist whose only show is cancelled would be linked from a visible show to a page that answers "not found". The row was `Planned` and never built, so it was edited in place |
| LOG-21 | the detail-page skip includes the prompt and hints | December 14, 2026 | Plan review round 1 (Beta-PR1-8), accepted by Ari | [EXT-21: a listing's detail page followed for richer fields] | "The model reads a followed page only when the page's text has changed since the last fetch." | The model also reads a page again when the extraction prompt or schema version, or the venue's approved hints, have changed | Otherwise a prompt fix or an approved hint never reaches a detail page whose text is unchanged, which is most upcoming shows for weeks. The cost is one model call per upcoming detail page (per venue for a hint change), estimated in the milestone plan. The row was `Planned` and never built, so it was edited in place |
| LOG-22 | an unsettled correction is trusted for low-risk fields | December 14, 2026 | Ari, resolving plan review row Beta-PR1-10 | [CMT-3: a suggestion never changes the show directly], [CMT-4: a suggestion is checked against the venue's page], [CMT-5: every suggestion and its outcome are in the audit trail], [CMT-6: the submitter sees their own suggestion at once] | CMT-3: "…changes nothing until it has been validated." CMT-4: "One the page neither confirms nor contradicts is not applied and goes to a person to look at." CMT-5: "…with the session that made it and the previous and new values." CMT-6: "A suggestion that is rejected or cannot be settled shows its submitter no message." | A suggestion the page can't settle is applied at once for start time, end time, door time, room and pricing, and reviewed afterward; names, descriptions, links and lineups wait for a person. CMT-5 no longer names a session, and CMT-6 mentions rejection only | Ari leans toward trusting the visitor over the AI, and may not get to inspect every suggestion. Links and lineups are kept out because a wrong one sends visitors somewhere or changes artist records. CMT-5's session wording was left over from before `Beta-D6` (no session). The rows were `Planned` and never built, so they were edited in place |
| LOG-23 | the admin app's served address and MCP server are planned; VAL-8 says what is deferred | December 14, 2026 | Plan review round 1 (Beta-PR1-12), accepted by Ari | [ADM-13: the admin app is served at its own address], [ADM-14: an MCP server answers admin questions], [VAL-8: a failed show is never silently dropped] | ADM-13 and ADM-14: `Deferred`. VAL-8: "A show that fails validation is always visible somewhere as needing attention and flagged for human review. Today a failure is recorded in the audit trail only, with no review screen." | ADM-13 and ADM-14 are `Planned` for Beta4 (ADM-13 conditional on the feasibility check, ADM-14 optional and last). VAL-8 stays `Deferred` and says that the flag and the count are what is deferred, while the audit trail and the run page are built | Beta4 plans both steps, so `Deferred` contradicted the plan. VAL-8's old wording said "no review screen", which Beta4's run page makes untrue, and did not say which half is deferred. The rows had never been built, so they were edited in place |
| LOG-24 | the artist filter is bounded by the viewed dates | December 15, 2026 | Plan review round 1 (Beta-PR1-13), accepted by Ari | [SEC-4: list endpoints are bounded] | "The list parameters have a length cap, and the artist list is paginated." | "…and the Artists page is paginated." The calendar's artist filter is not paginated: it lists only artists with a show in the viewed dates ([CAL-8: the artist filter offers artists playing in view]) | Paginating the one artist list would break the filter, which loads every artist into a multi-select, and a type-ahead search would need a new public route. An artist with no show in view gives an empty calendar anyway. The row was `Planned` and never built, so it was edited in place |

**ID form:** `Req-LOG-<n>`, numbered in order, with a gloss like any requirement. **When a requirement is overwritten:** (1) add a row here with the old
wording quoted; (2) either edit the requirement in place (same ID, the row's `Source` cites the
`Req-LOG-<n>`), or, when the meaning is different enough that the old ID would mislead, add a new ID and mark the old
one `Superseded`; (3) follow the ripple checklist in §6.

## 5. Backfill status

The alpha requirements move in from `requirements-initial.md` in slices. A slice is done when every requirement in its
sections has an ID, a state and a source, and `requirements-initial.md` is not edited to match.

| Slice | Alpha sections | State |
|---|---|---|
| Trial | Global Requirements; the "no performing artists" section (the "hosted by" amendment and the cancelled-listings paragraph) | Done December 4, 2026, reviewed by Ari |
| Rest | Every other section of `requirements-initial.md` | Done December 7, 2026, awaiting Ari's review of the states |

**Where each state came from.** Built means the app does it today, checked against the code and the plan that built it
(routes and components, columns, the worker's options). The `Built by` milestone is where to look, not a test. Anything
the app doesn't do yet is `Planned` (a Beta milestone is named) or `Deferred` (a `DEF-<n>` is named). Rows whose
state is a judgment, so worth Ari's check:

- [EXT-6: read as far ahead as the page goes] is `Deferred`: a plain fetch reads what the page returns, and click-driven "load more" waits on browser fetching ([DEF-31: Browser fetching, and a sanctioned route for Midway]).
- [VAL-8: a failed show is never silently dropped] is `Deferred`: a failure is in the audit trail and visible on Beta4's run page, but nothing flags it or counts it ([DEF-84: Flagging every validation failure for review]).
- [ADM-1: admin can trigger a full run] is `Built` as a command; [ADM-2: admin can re-run a specific attempt] is `Deferred`, as the worker has no option for re-running one attempt.
- The alpha's "later", "possible v2" and "perhaps v2" items are rows too, `Deferred` to their `DEF-<n>`: [CAL-7: past dates, genre and text filters], [ART-7: unenriched artist stubs and merging duplicates], [EVT-1: festival events group several shows], [SHW-9: artist text shown as the venue wrote it].
- Statements that were not requirements (for example "we may do a city directory page down the road") have no row.

**What the trial found** (to settle before the rest runs):

- **An inline dated amendment became its own row** ([EXT-2: named hosts count as acts]), because it qualifies another requirement and has its own
  source. A date inside a row's `Source` was enough for [GLB-2: WCAG 2.2 AA on every screen].
- **A paragraph with several clauses** (cancelled listings) fit one row, because the clauses are one rule. The "first scan
  only" exception stayed in the row, since splitting it would give an ID to something nobody tests alone.
- **A Beta change** needed the pair [REC-1: cancelled listings extracted, not displayed] and [SHW-1: cancelled shows displayed with status] and one log row, as designed. The pair sits in two capabilities, since one is agent behavior and the other what a visitor sees. Without the stub row the doc would
  claim cancelled shows are displayed.
- **Built-by** is only as reliable as the plan it names. [GLB-1: responsive layout across devices] cites B3 because B3's responsive-layout item built the
  date-row scroller. Nobody has checked every viewport claim, so treat it as "where to look", not a test.
- **The `Req-LOG-<n>` form** is written `LOG-1` inside the doc, as `Req-LOG-1` elsewhere.
- **Regrouping:** the trial first put its rows under one `AGT` area. Ari asked for capabilities instead, grouped by use
  (fetch with extraction, validation named for what it checks), and the rows were re-coded the same day.
- **Gloss column:** writing 7 short labels was quick, and the checker caught the one paraphrase of a plan's gloss
  ([A5-D6: cancelled or postponed shows stored as removed]'s). The labels for the other alpha sections should be written as each slice runs, not afterwards.

The backfill is finished, so a change to any alpha requirement is made here: edit or supersede its row and add a
`Req-LOG-<n>` row (§4).

## 6. Ripple checklist: when a requirement changes

A changed requirement usually has consequences in other documents. Check each and write down the ones that apply
(in the change-log row, or the plan that carries the work):

- [ ] `arch-initial.md`: does the design still deliver it?
- [ ] `data-model-initial.md`: a new field, constraint or table?
- [ ] `api-contract.md` and `app/schemas.py`: a changed response shape (then `make types`)?
- [ ] `deferred.md`: does it close or reopen a `DEF-<n>`?
- [ ] The build plan or milestone plan that builds it: does it cite the `Req-` ID with a gloss?
- [ ] The evaluation labels and accuracy standard, if it changes what counts as a correct extraction.
- [ ] `project-overview.md`: only if the vision itself moved.
