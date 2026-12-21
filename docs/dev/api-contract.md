# Read API contract

**Status:** Implemented — the read API is built (`apps/api/app/routers/`); `apps/api/app/schemas.py` is the source of truth where the two differ
**Date:** September 28, 2026 (drafted); Status updated December 3, 2026
**Purpose:** The interface between FastAPI and Next.js, fixed up front so the Python track and the frontend track can move independently. This is Track 0 of `alpha-build-plan.md`.

**Source of truth:** `apps/api/app/schemas.py`. This document explains the shapes and the reasoning; the Pydantic models *are* the shapes. Where the two disagree, the code is right and this file is stale.

Scope is **reads only**. Edit, flag, and submit endpoints are a later phase with their own shapes — see [Inherited fields](#inherited-fields) for the one place where read and write genuinely need to differ.

---

## 1. Why the contract comes first

The two tracks meet here and nowhere else. Fixing the shapes up front means the calendar UI can be built against realistic data before a single read endpoint exists, and the endpoints can be written against a known target rather than being reverse-engineered from whatever the UI ended up calling.

The mechanism is `apps/calendar/lib/fixtures/` — JSON files **generated from the Pydantic models**, not hand-written beside them. That distinction is the point. A hand-maintained fixture drifts, and a UI built on a drifted fixture looks finished right up until it's pointed at the real API.

```
make fixtures     # regenerate after any change to app/schemas.py
```

The generator is `apps/api/scripts/generate_fixtures.py`. Its data is invented but deliberately untidy — shows with no listed start time, multi-act bills, a free show, a day with nothing on it, one artist at two venues. A calendar built against only clean rows gets built assuming clean rows.

---

## 2. Endpoints

Listed here as the agreed surface; each lands with its milestone. All routes exist and, since C2, read Postgres (`app/queries.py`); the "Milestone" column records when each shape landed. (`/metro` shipped in B2.)

| Method | Path | Returns | Serves | Milestone |
|---|---|---|---|---|
| GET | `/shows?start=&end=&venue_id=&artist_id=` | `ShowListResponse` | Home calendar, `/day/[date]`, the calendar embedded on venue and artist pages | A-track; DB-backed in C2 |
| GET | `/shows/{id}` | `ShowDetail` | `/show/[id]` | A-track; DB-backed in C2 |
| GET | `/venues` | `VenueListResponse` | `/venues`, and the calendar's venue filter | A-track; DB-backed in C2 |
| GET | `/venues/{id}` | `VenueDetail` | `/venue/[id]` | A-track; DB-backed in C2 |
| GET | `/artists` | `ArtistListResponse` | `/artists`, and the calendar's artist filter | A-track; DB-backed in C2 |
| GET | `/artists/{id}` | `ArtistDetail` | `/artist/[id]` | A-track; DB-backed in C2 |
| POST | `/shows/{id}/suggestions` | `SuggestionResponse` | A show page's edit mode (Beta9, planned: carries a Turnstile token; stores a suggestion and changes nothing) | Beta9 |
| GET | `/calendar/months` | `CalendarMonthsResponse` | The month dropdown | A-track; DB-backed in C2 |
| GET | `/admin/runs`, `/admin/runs/{id}`, `/admin/venues`, `/admin/changes`, `/admin/attention`, `/admin/review-items`, `/admin/stop-checks`, `/admin/shows/{id}/history` | Admin response models (planned) | The admin dashboard's run chart, venue table, change list, attention flags, review list and stop checks (Beta4, planned: read-only, bounded, need `X-Admin-Secret`) | Beta4 |
| GET | `/metro` | `MetroSummary` | The root layout: footer metro name and the `description` metadata; the proxy's host check and the canonical URLs read its `slug` ([C4-D3: metro slug column rules], `C4-D4`) | B2 (DB-backed since C2; `slug` since C4) |

**Filtering.** `venue_id` and `artist_id` repeat for multi-select (`?venue_id=1&venue_id=3`). Both filters are AND-ed with the date range and OR-ed within themselves — picking two venues means "either venue," which is what a multi-select visibly implies.

**Open-ended ranges: `start` alone, and `upcoming`.** `start` without `end` means "the default window from `start`" (the
venue page's Earlier/Later paging sends only a `start`, so the window length stays the server's decision). `upcoming=true`
(B4) means "every show from the server's today on, with no upper limit" — the artist page's list. It is refused with a
422 when combined with `start` or `end` (an explicit range contradicts it) and when neither `venue_id` nor `artist_id`
is given (every show in the metro with no upper bound is the unbounded scan `MAX_RANGE` exists to prevent). The response
is still a `ShowListResponse`: `start` is today, `end` is the date of the last show returned, or `start` when there is
none, so the echoed range is always valid. `upcoming=false` is the same as leaving it out.

**Metro scoping.** Every response is implicitly scoped to the single live metro. No `metro_id` parameter exists yet; adding one later is additive. `arch-initial.md` Section 11 already tracks multi-metro enforcement as deferred.

**Pagination.** None. One metro has tens of venues and hundreds of artists, and a four-week window has a bounded number of shows. The envelope shapes leave room to add it without a breaking change — see below.

**Beta4 changes (planned, December 14, 2026).** The `/admin/` routes above are for the admin app only. They are read-only (no `POST`, no write), return bounded, paged lists ([Req-SEC-4: list endpoints are bounded]), and are guarded by a separate header, `X-Admin-Secret`, checked like the public secret in `app/security.py`, so the public site's secret does not open them ([Req-ADM-4: admin data comes from read-only admin endpoints]). Their response shapes are written when Beta4 is planned and join the generated types. The change list is built from the show-write audit rows (the reconcile action and reason), and the endpoints are not part of the public calendar's contract.

**Beta5 changes (planned, December 14, 2026).** List endpoints become bounded and paged ([Req-SEC-4: list endpoints are bounded]) and text fields get length caps. `/artists` is paged for the Artists page (a page size and a page number). The calendar's artist filter does not use that paging: `GET /artists` also takes a date range and then returns the artists with a show in it, which is bounded by the window (`Beta-PR1-13`, decided December 15, 2026;). Page size, the parameter names and the paged envelope are settled in Beta5's plan.

**Beta6 changes (planned, December 14, 2026).** Show responses gain the new fields listed in the build plan's DEF-9 table (name, description, ticket link, door time, room and pricing text and tiers), and a show's `status` gains `cancelled` and `postponed` beside `active` and `removed` (the `show_status` enum gets two values, `Beta-D5`). A code rollback runs a data step first that sets those rows back to `removed`, because the previous code cannot read the new values (`Beta-D2`). These are public-contract changes, so they go in the early schema PR.

**Beta9 changes (planned, December 12, 2026).** (1) Show responses gain `updated_at`, which the browser compares with the time it saved a pending suggestion ([Req-CMT-6: the submitter sees their own suggestion at once]); it is a contract change, so it goes in the early schema PR. (2) `/artists` lists only artists with at least one existing show (a show exists unless removed, so cancelled and postponed shows count, past or future) at a venue in the metro, and `/artists/{id}` answers 404 for any other, including one marked assumed invalid ([Req-ART-11: an artist is listed only with an existing show in the metro]). (3) The suggestion endpoint above, which returns the stored suggestion so the browser can overlay it.

**Soft-deleted shows.** `status = 'removed'` rows never appear in read responses: not in `/shows` or `/calendar/months`, and `/shows/{id}` answers 404 for one. The status column exists for the audit trail and for reconcile, not for the reader. (Showing cancelled and postponed shows with their status is deferred, `arch-initial.md` §11. **Beta6 amends this (planned):** `cancelled` and `postponed` rows are shown with their status, and only `removed` stays hidden.)

---

## 3. Conventions

### Summary vs. Detail

A `*Summary` is what a link or a list row needs. A `*Detail` is a whole entity page.

The calendar renders on the order of a hundred shows at once. If `ShowSummary` embedded a full `VenueDetail` for each, the same venue's address, phone numbers, and hours would ship dozens of times over for a block that displays a name.

`ShowDetail` extends `ShowSummary` rather than restating it, so a show's fields can't diverge between the two views.

### Envelopes, not bare arrays

List endpoints return `{"shows": [...]}`, not `[...]`.

A bare top-level array has nowhere to put a total count, a pagination cursor, or an echoed query range without changing the response's type. Nothing needs those today; the envelope is what keeps adding them cheap. `ShowListResponse` already uses the room — it echoes `start` and `end`.

### The server owns "now"

`ShowListResponse` echoes back the date range it actually served rather than trusting the client to remember what it asked for.

This matters most for the home page's four-week window. The browser's clock and timezone aren't the metro's, so "the next four weeks" is a question only the server can answer correctly. Concretely (C2): "today" is the instant the API's clock reads, converted to the metro's timezone and truncated to a date (`app/clock.py`, `metro_today`), not the UTC date: at 22:30 in Minneapolis on October 7 it is already October 8 in UTC. The default window, `upcoming` and `/calendar/months` all start from it. `MetroSummary.timezone` (an IANA name like `America/Chicago`) is carried for the same reason: a Friday show at a Minneapolis venue is Friday regardless of where the reader is sitting. `MetroSummary.slug` (`msp`) is the metro's short code in its web address (`msp.<domain>`); `GET /metro` is how the frontend learns it. Scoping queries by the host's slug stays deferred ([C4-D9: current metro stays lowest-id row]): the API still serves the one live metro.

Render with `Temporal.PlainDate` / `Temporal.PlainTime`. Not `new Date("2026-09-28")` — that parses as UTC midnight and renders as the 27th anywhere west of Greenwich, which is the one bug a calendar can least afford.

### Authentication (C10)

Every route except `GET /health` needs the header `X-Api-Secret: <the shared secret>`. The only caller is the Next.js server,
which sends it from `API_SHARED_SECRET` (`apps/calendar/lib/api.ts`). The header is **not** in the OpenAPI document and does not appear
in the generated types: it is a deployment concern, checked by a dependency that reads the request directly (`app/security.py`, [C10-D8: check lives in security.py]). A missing, a
wrong and an unreadable value are refused identically, so a caller cannot tell them apart. An API with no secret configured on a laptop
(`APP_ENV=local`) serves openly. `/docs`, `/redoc` and `/openapi.json` exist on a laptop and in dev only. See `docs/dev/environments.md`,
"The shared secret (C10)".

### Errors

| Status | Body | When |
|---|---|---|
| 401 | `{"detail": "Missing or invalid API secret"}` | The `X-Api-Secret` header is missing, wrong or unreadable. Checked **before** anything else, so a request that would also be a 422 is a 401; not declared in the routes' `responses` ([C10-D8: check lives in security.py]) |
| 404 | `{"detail": "<string>"}` | A detail route (`/shows/{id}`, `/venues/{id}`, `/artists/{id}`) with a valid id that matches no row, including a removed show |
| 422 | `{"detail": [{"type", "loc", "msg", "input", "ctx"?}]}` | The request is invalid. **Always this list shape**, whoever found the problem (the `HTTPValidationError` in the OpenAPI document and `api-types.ts`) |
| 503 | `{"detail": "<string>"}` | A migrated but unseeded database has no metro (`app/dependencies.py`); an operational failure, not declared in the routes' `responses` |

- **A 422 has one shape (`PQR1-5-D1`).** The router's own rules (`end` before `start`, a range wider than 366 days, `upcoming`
  combined with `start` or `end`, `upcoming` with no `venue_id` or `artist_id`) raise FastAPI's `RequestValidationError`
  with one item each, instead of `HTTPException(422, detail="...")`. That keeps the body the same as FastAPI's own
  validation errors, and `loc` names the parameter the rule is about: `["query","end"]` for the two range rules (with `end`
  alone, `start` is the server's default, so it is not named), `["query","upcoming"]` for the two `upcoming` rules. `ctx`
  appears only on items FastAPI raised (for example `{"le": 2147483647}`); a rule the router checks has none. The `input`
  of a router-raised item is JSON-encoded (`true`, `"2025-01-01"`), where FastAPI echoes the raw string.
- **Ids are bounded (`PQR1-5-D2`).** A path id or a `venue_id` / `artist_id` filter value outside 1..2,147,483,647 (the
  database's `integer`) is a 422, not a 500; `/shows/0` and `/shows/-1` are 422 too (they were 404). For a repeated filter the `loc` of a bad
  value ends with its position in the list: the second `venue_id` in `?venue_id=1&venue_id=0` is `["query","venue_id",1]`, so
  match on the first two elements. The id lists have **no
  length cap**: the metro is nowhere near a size where one is needed, and the URL length already limits a request. Revisit
  if a "select all" appears in the filter UI or artists reach the hundreds.
- 404 and 503 keep a string `detail`. Only the 422 is unified; making every error one shape is a separate decision.

---

## 4. Serialization notes

Three places where the JSON isn't the obvious thing.

**Dates and times are ISO strings.** `date` → `"2026-09-28"`, `time` → `"20:00:00"`. There's no date type in JSON. Parse at the edge, keep strings everywhere else.

**`Decimal` is a string, not a number.** `admission_advance` arrives as `"15.00"`. Pydantic does this deliberately, to avoid the float rounding that makes money arithmetic wrong. Format it for display; don't `parseFloat` it, and don't do arithmetic on it without a decimal library.

**Null means "not stated."** This is load-bearing for admission specifically. All three of `admission_advance`, `admission_day`, and `free_admission` being null means the venue's page didn't say what it costs. It does **not** mean free. `free_admission` is true only when the listing says so explicitly — `requirements-initial.md` is direct about this, and rendering an unpriced show as free is a wrong answer the reader acts on.

---

## 5. Inherited fields

`show.age_restriction`, `serves_alcohol`, `setting`, and `seating` are null in the database when the show doesn't override its venue's value.

**The read API returns the resolved value.** If the show's column is null, the API substitutes the venue's, and doesn't say which one it used.

Nothing that renders a show cares about the difference — an all-ages show is all-ages whether that was set on the show or inherited. Pushing the inheritance rule to the frontend would mean every consumer reimplementing it, and having the venue on hand to do so.

**The write API will care**, because "clear this override" and "set this to the same value the venue happens to have" are different actions that behave differently when the venue later changes. That's a real reason the write shape differs from the read shape, and a good argument against reusing one model for both out of habit.

---

## 6. What's deliberately absent

Fields that a reading of `requirements-initial.md` would expect, left out on purpose:

| Missing | Why |
|---|---|
| `VenueDetail.socials`, `ArtistDetail.socials` | The `venue_social` / `artist_social` tables are deferred (`alpha-build-plan.md` §8) |
| `ArtistDetail.genres`, `.members`, `.instrumentation` | Same — the vocabulary and join tables are deferred |
| `VenueDetail.map_url` | Constructed from `address` by the frontend. It's a link format, not data; changing it shouldn't need a backend deploy (`arch-initial.md` §4) |
| Slugs in URLs | Routes are `/venue/[id]` per `requirements-initial.md`. `/venue/3-zhora-darling` would be better for SEO and is cheap to add later, since the id stays the lookup key either way. Worth revisiting before launch, not now |

The first two are absent rather than present-and-always-empty on purpose. A consumer can't tell "this venue has no Instagram" from "this feature doesn't exist yet," and a field that's always `[]` teaches the UI to render an empty state that isn't real. Adding a field later is backward-compatible; removing one isn't.

---

## 7. Keeping the two sides in sync

**Decided: generated from FastAPI's OpenAPI schema.**

```
apps/api/app/schemas.py       Pydantic models — the source of truth
  -> FastAPI                  builds an OpenAPI document from each
                              route's return-type annotation
  -> apps/api/openapi.json    dumped without a server, git-ignored
  -> openapi-typescript       reads the standard, emits TypeScript
  -> apps/calendar/lib/api-types.ts    generated, committed, never edited
  -> apps/calendar/lib/types.ts        ~30 lines of friendly aliases
```

```
make types            # regenerate after changing schemas.py or a router
make contract-check   # fail if the committed output is stale
```

`make contract-check` also runs as its own CI job and is part of `make check`. It snapshots the generated files, regenerates, and diffs — deliberately not `git diff`, so it works on untracked files and outside a checkout. A failing run leaves the regenerated output in place, so the fix is to review the diff and commit it.

**Why a route's return type annotation matters more than it looks.** `def list_venues() -> VenueListResponse` is what puts `VenueListResponse`, and `VenueSummary` nested inside it, into `components.schemas`. FastAPI derives the schema from **routes**, not from the existence of models — a Pydantic model no route references doesn't appear. `response_model=` in the decorator does the same job; prefer the annotation, since mypy can see it too. There's a test (`test_openapi_exposes_the_response_schemas`) guarding this, because a dropped annotation otherwise surfaces as a missing frontend type long after the change that caused it.

**Why not zod.** Generation keeps the two definitions in sync at build time. Zod would additionally check at runtime that the data actually matches — which catches a deployed backend that changed shape without a frontend rebuild, something generation can't. They're complementary, not alternatives. Not adding it now because there's one deployment of each and no independent release cycle to drift between them; zod arrives with the edit forms (`arch-initial.md` §4 already picks it for `react-hook-form`), and that's the moment to reconsider using it at the API boundary too.

**One consequence worth knowing.** Pydantic fields with defaults are not in OpenAPI's `required` list, so they generate as **optional**: `start_time?: string | null`, not `start_time: string | null`. FastAPI does serialize them all, so at runtime they're present-and-null — but the type says `string | null | undefined` and all three need handling. If that gets tiresome, the fix is on the Python side: drop the `= None` defaults so the fields become required-but-nullable, at the cost of verbosity when constructing them.

---

## 8. Fixtures

| File | Shape |
|---|---|
| `metro.json` | `MetroSummary` |
| `shows.json` | `ShowListResponse` — 25 shows across 2026-09-28 → 2026-10-25, the default window (B3 appended four on 2026-10-07: two at one venue, one ending after midnight, one at 1:00 AM). The sample data holds a 26th show, 2026-10-29, which B4 added so `?upcoming=true` has something to reach; the generator keeps it out of this fixture because it is outside the range the fixture claims |
| `show-detail.json` | `ShowDetail` |
| `venues.json` | `VenueListResponse` — the four Phase 5 venues, alphabetical |
| `venue-detail.json` | `VenueDetail` |
| `artists.json` | `ArtistListResponse` — ten artists, alphabetical |
| `artist-detail.json` | `ArtistDetail` |
| `calendar-months.json` | `CalendarMonthsResponse` |

The venues are the same four the Phase 5 extraction fixtures came from. Since C2 they are the sample world's own (`app/testing/sample_data.py`), loaded into the test and end-to-end databases; the seed script (`app/db/seed.py`) carries the real venue list, which is a different set ([C2-D8: seed's provisional venue list]), so the fixtures no longer line up with a seeded database.

The fixtures are written from the sample world's pure builders (`app/testing/sample_data.py`, `fixture_payloads()`), with no database, and the sample's dates are fixed rather than `date.today()`, so regenerating produces an empty diff unless the contract actually changed. The real endpoint computes the window from the metro's current local date; `test_fixtures_agree.py` loads the same world into Postgres, pins the API's clock to the sample's start, and requires each route to return exactly what its fixture holds, so the two paths can't drift. `shows.json` is stored in the order the API returns shows.
