# Agentic Live Music Calendar — Requirements (current)

**Status:** Trial backfill done for three slices (§5); the rest of the alpha requirements are still read from
`requirements-initial.md`. The structure, ID scheme and change rules are set. Ari reviewed the trial, then regrouped
the agent requirements into capabilities (December 5, 2026).

**Date:** December 5, 2026 (first written December 4, 2026)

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
| `VEN` | Venues | Venue pages and data, and submitting a new venue | Venue; Venues; New Venue Submission Workflow |
| `ART` | Artists | Artist pages and data, and how artist records are created and matched | Artist; Artists; Agent Artist Creation & Matching |
| `SHW` | Shows | Show fields, and how a show is displayed | Show |
| `EVT` | Events | Events (festivals) | Event |
| `MET` | Metro | The metro area a calendar covers | Metro |
| `EXT` | Extraction | Starting data, fetching venue pages, extracting shows: fields, one show or several, accuracy, what counts as a show, recurring listings | Agentic Workflow Requirements (v1); Agent Starting Data; Agent Fetch Behavior; Agent Extraction (three sections); Agent Handling of Entries that don't have performing artists; Agent Handling of Recurring Listings |
| `VAL` | Show validation | Checks on a show before it is written (completeness, plausibility, internal consistency), bounded retry, and flagging for review | Agent Validation |
| `REC` | Show reconciliation | Keeping stored shows current: add, update, remove or leave alone when a venue's page changes | Agent Reconciliation |
| `AUD` | Audit trail | Every automatic or manual action is recorded, tied to its run | Manual & Flagged Re-processing (its last bullet) |
| `SEC` | Access and abuse protection | Rate limiting, identity and sessions for anonymous visitors. No alpha requirements; Beta4 brings them | — |
| `CMT` | Community edits and flags | Public edits and flags, protection tiers, flags that trigger a re-fetch. Beta5 brings them | Manual & Flagged Re-processing (the flag bullet); `project-overview.md` |
| `ADM` | Operator tools | Triggering and re-running runs, run health, review queues. Beta6 brings the rest | Manual & Flagged Re-processing (the admin bullet) |
| `OPS` | Scheduled runs, hosting and release | The daily run, and how releases reach production | Agentic Workflow Requirements (v1) ("run once a day") |

`LOG` is not a capability: it is the form of a change-log row (§4).

## 2. What each requirement row carries

| Column | Meaning |
|---|---|
| **ID** | `<CAP>-<n>` |
| **Gloss** | A short noun phrase, about 3 to 7 words, saying what the requirement is about. Written here only; citations copy it. |
| **Requirement** | One testable statement, in the product's words. |
| **Since** | The version that first required it: `v0.1` (alpha), `v0.2` (Beta), `v1`. |
| **State** | One of the words below. |
| **Built by** | The milestone or plan that built it, or the one that will (`Beta1`, `C6.1`). Empty if not planned. |
| **Source** | Where the wording came from: an alpha section (`requirements-initial.md`, "Show"), or a dated decision (Ari, date) and the change-log ID. |

**State words**

| State | Means |
|---|---|
| `Built` | In production or staging today, and the requirement matches what is built. |
| `Planned` | Required for a named version, not built. The row names the milestone. |
| `Deferred` | Wanted, decided to wait. The row cites its `DEF-<n>` in `deferred.md`. |
| `Superseded` | Replaced by another requirement. The row names it, and the old wording is in the change log. |
| `Dropped` | No longer wanted, with no replacement. The reason is in the change log. |

A requirement the alpha built but that Beta changes stays `Built` at its old wording until the change is built. The
new wording goes in as a new row (state `Planned`) and the change-log entry links the two, so the doc never claims
something the app doesn't do yet.

## 3. Requirements

One table per capability, in the order of the capability table in §1, each with the columns in §2. Capabilities with no backfilled rows yet
are omitted; their requirements are in `requirements-initial.md`. Citations of plan items in the tables are written
scoped, with the gloss the plan stores, as `conventions.md` asks.

### GLB: Global

| ID | Gloss | Requirement | Since | State | Built by | Source |
|---|---|---|---|---|---|---|
| GLB-1 | responsive layout across devices | The UI is responsive and works across phone, tablet and desktop browsers. | v0.1 | Built | B3 | `requirements-initial.md`, Global Requirements |
| GLB-2 | WCAG 2.2 AA on every screen | Every screen meets WCAG 2.2 Level AA: keyboard use, screen-reader names and structure, text and non-text color contrast, visible focus (not covered by sticky headers), and reflow at phone width. | v0.1 | Built | B6 | Ari, October 17, 2026, added after the initial requirements were written (`requirements-initial.md`, Global Requirements) |

### SHW: Shows

| ID | Gloss | Requirement | Since | State | Built by | Source |
|---|---|---|---|---|---|---|
| SHW-1 | cancelled shows displayed with status | Cancelled and postponed shows are displayed, with their status. **Wording: Ari** (stub). | v0.2 | Planned | Beta1 | [LOG-1: cancelled shows move from hidden to shown]; `beta-build-plan.md`, DEF-10 |

### EXT: Extraction

| ID | Gloss | Requirement | Since | State | Built by | Source |
|---|---|---|---|---|---|---|
| EXT-1 | ignore listings with no artist | A listing with no identifiable performing artist (for example "Karaoke night", "Party", "Open mic") is ignored and not entered as a show. "Hosted by" alone is not an artist performance. | v0.1 | Built | A5 | `requirements-initial.md`, Agent Handling of Entries that don't have performing artists |
| EXT-2 | named hosts count as acts | In a live music show or series, its named hosts are acts: an "acoustic night" hosted by musicians is a show with those musicians on it. Being hosted by someone does not make an open mic or comedy night a show. (Qualifies [EXT-1: ignore listings with no artist].) | v0.1 | Built | A5 | Ari, October 11, 2026, an amendment inside the same alpha section |

### REC: Show reconciliation

| ID | Gloss | Requirement | Since | State | Built by | Source |
|---|---|---|---|---|---|---|
| REC-1 | cancelled listings extracted, not displayed | A listing the page marks cancelled or postponed is not a show to display, but it is still extracted with its status, so the agent can match it to the stored record from an earlier scan and update it. Only on a venue's very first scan can a cancelled listing simply be ignored. | v0.1 | Built, until [SHW-1: cancelled shows displayed with status] is built | A5 | Ari, October 10, 2026 (`requirements-initial.md`, "no performing artists" section). Stored by reusing `removed` [A5-D6: cancelled or postponed shows stored as removed] |

**Reading REC-1 and SHW-1.** They are the supersession pattern (§2) across two capabilities, because one is about what
the agent does with a cancelled listing and the other about what a visitor sees. [REC-1: cancelled listings extracted, not displayed]
stays `Built` at its old wording until SHW-1 is built, and then becomes `Superseded`. The wording of SHW-1 is a stub because it is Ari's to set.

## 4. Change log

Every change to a requirement's meaning gets a row here, newest at the bottom. Wording fixes that don't change
meaning don't. Old wording is quoted, so history is readable without git.

| ID | Gloss | Date | Decided by | Requirement | Was | Now | Why |
|---|---|---|---|---|---|---|---|
| LOG-1 | cancelled shows move from hidden to shown | December 4, 2026 | Ari put DEF-10 in Beta (December 3, 2026); the new wording is not set | [REC-1: cancelled listings extracted, not displayed], [SHW-1: cancelled shows displayed with status] | "Cancelled or postponed listings … are not shows to display, but they are still extracted, with their status" | Shown with their status. **Wording: Ari** (stub) | Today a cancelled show is stored as `removed` and the read API hides it; visitors can't see that a show was cancelled (`beta-build-plan.md`, DEF-10) |

**ID form:** `Req-LOG-<n>`, numbered in order, with a gloss like any requirement. **When a requirement is overwritten:** (1) add a row here with the old
wording quoted; (2) either edit the requirement in place (same ID, `Since` unchanged, the row's `Source` cites the
`Req-LOG-<n>`), or, when the meaning is different enough that the old ID would mislead, add a new ID and mark the old
one `Superseded`; (3) follow the ripple checklist in §6.

## 5. Backfill status

The alpha requirements move in from `requirements-initial.md` in slices. A slice is done when every requirement in its
sections has an ID, a state and a source, and `requirements-initial.md` is not edited to match.

| Slice | Alpha sections | State |
|---|---|---|
| Trial | Global Requirements; the "no performing artists" section (the "hosted by" amendment and the cancelled-listings paragraph) | Done December 4, 2026, awaiting Ari's review |
| Rest | Everything else, in the order of §1 | Not started |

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
  (A5-D6's). The labels for the other alpha sections should be written as each slice runs, not afterwards.

Until a section is backfilled, its requirements are still in force and are read from `requirements-initial.md`. The
change log (§4) applies to them already: a change made before its section is backfilled gets a `Req-LOG-<n>` row that
cites the alpha section, and the requirement gets its ID when the slice runs.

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
