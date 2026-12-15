# C2 — the API reads from the database

**Status:** Done (Ari sign-off, October 28, 2026; the root `AGENTS.md` edits are reviewed in the pull request)
**Revised:** October 27, 2026, after Ari's answers on the decisions (see "Ari's answers, October 27"); no new review round, Ari to decide whether one is wanted
**Date:** October 23, 2026
**Author model:** Claude Sonnet 5.5
**Reviewer model:** Claude Opus 5.5 (plan review round 1, October 23, 2026); Claude Opus 5.5 (code review round 1, October 27, 2026)
**Spec:** `docs/dev/alpha-deployment-plan.md` §6 C2 (and §1.1 rows "API data source", "Sample window", "What C2 changes", "E2E stack", "Schema on Neon"; §5.2 traps "Merging C2 before Neon is migrated" and "C2 breaking B6's end-to-end job"; [Dep-D12: Production shows an empty calendar until a worker run fills it], [Dep-D15: TODO(Ari) gaps only where key code needs Ari's review], [Dep-D16: One venue list for every environment, production's]), `docs/dev/alpha-build-plan.md` §2 points 2 and 4 and the A1b pointer, `docs/dev/api-contract.md` §2–§5 and §8, `docs/dev/implementations/alpha/b6-accessibility-and-e2e.md` "Follow-ups for other milestones", `docs/dev/implementations/alpha/c1-env-revalidation.md` (Neon), `docs/arch/data-model-initial.md` (show, soft delete), `docs/references/fastapi-style-guide.md`, `apps/api/AGENTS.md`

**Designations.** Inside this plan the decisions are [D1: sample world stays typed Python]–[D11: cancelled shows display deferred] and the mutation checks [M1: removed-show filter drop breaks tests]–[M10: e2e database name not guarded], and the fill-in key points [K1: shows filter predicate gap] (the `/shows` filter predicate) and [K2: eager loads gap] (the eager loads). Elsewhere they are written `C2-D1`, `C2-M1`, `C2-K1` and so on (`docs/dev/conventions.md`); code, tests, comments and other documents must use the scoped form, and the build step copies from this file, so copy the scoped form. Review items are `C2-PR<round>-<n>` for the plan review and `C2-CR<round>-<n>` for the code review. The `TODO(Ari)` blocks cite their key point as `C2-K1` / `C2-K2`. The deployment plan's decisions keep their own scope (`Dep-D12`), the build plan's catalogue is `v0.1-G<n>`, and other plans' IDs carry theirs ([B6-D2: test-only clock preload pins time], [A6-M2: audit rows roll back with the write]).

## Context

Every router in `apps/api/app/routers/` still answers from `app/sample_data.py`: an in-memory world of four venues, ten artists and 26 invented shows, with the window pinned to the sample (`start = data.START`, September 28 – October 25). That was always a stand-in. The alpha's definition of done (`alpha-build-plan.md` §2 points 2 and 4) cannot be met until the calendar renders rows the worker wrote, and C1 found that Neon holds no tables at all.

C2 swaps the bodies for queries and keeps what a client can see: every URL, response model, parameter and error code (`api-contract.md` §2). Four things make that bigger than a find-and-replace:

1. **The API's clock becomes real.** `shows.py` reads `data.START` today. Once the window is "the metro's today plus 27 days" the date cliff B6 disproved for the sample arrives for real (B6 "Follow-ups"), and the end-to-end job, which pins only the *Next* server's clock, needs a way to pin the API's ([D2: clock injected, not frozen by env]).
2. **The sample data keeps three consumers** that are not the routes: the frontend fixtures (`generate_fixtures.py`), the route tests, and B6's end-to-end job. All three need a deterministic, known set of shows. Deleting `sample_data.py` outright would orphan them; [D1: sample world stays typed Python] decides what replaces it as their source.
3. **The end-to-end job needs a database.** [B6-D1: real FastAPI app serves test data] chose the real API on sample data with no Postgres. After C2 the job needs a Postgres service in CI, a database the harness creates and loads itself, and a guard that stops it ever touching a real one ([D7: e2e job gets own database]).
4. **Production's Neon must be migrated and seeded before the merge** (`alpha-deployment-plan.md` §5.2). Railway deploys `main` on push; merging first would put the production API on tables that do not exist. That is an Ari step against a hosted service, outside the cloud sandbox's reach.

### What C2 delivers

| Piece | Where | What changes |
|---|---|---|
| Queries | `app/queries.py` (new) | One function per read, ORM rows to the existing `schemas.py` models in one place. Routers become thin: parameter rules (422), misses (404), then a call. |
| Routers | `app/routers/*.py` | `async def` against `Annotated[AsyncSession, Depends(get_db)]`. Signatures, response models, parameter names, `NOT_FOUND`, the `upcoming` and `MAX_RANGE` rules: unchanged. |
| Dependencies | `app/db/session.py`, `app/clock.py`, `app/dependencies.py` (new) | `get_db`; `get_now` and the pure `metro_today`; `current_metro`. |
| Relationships | `app/db/models/calendar.py` | `Show.venue`, `Show.event` (for `ShowDetail.event`), `Show.lineup`, `ShowArtist.artist`, `Venue.metro`: read-only, never lazy ([D4: relationships read-only, lazy raise]). |
| Sample world | `app/testing/sample_data.py` (moved) | Becomes test and e2e data, plus a loader into Postgres and the fixture payload builder ([D1: sample world stays typed Python]). Deleted from `app/` proper. |
| Seed | `app/db/seed.py` | [Dep-D16: One venue list for every environment, production's]'s venue list ([D8: seed's provisional venue list]). |
| End-to-end job | `app/testing/e2e_database.py`, `app/testing/e2e_app.py` (new), `playwright.config.ts`, `e2e/support/clock.ts`, `ci.yml`, `Makefile` | A Postgres service, a throwaway `calendar_e2e` database loaded with the sample world, and a frozen API clock ([D2: clock injected, not frozen by env], [D7: e2e job gets own database]). |
| Tests | `app/tests/` | `test_routers.py` moves to `httpx.AsyncClient` + `ASGITransport` with `dependency_overrides`, onto a real database. |
| Worker harness | `agent_worker/local_test.py` | Accepts a fixture path and a fetch date, so Ari's laptop can replay two captures of one venue ([D10: local verification replays two captures]). |
| Neon and local verification | Ari | Migrate and seed Neon before the merge; run the worker twice and look at the calendar. |

What C2 does **not** change: `schemas.py` and the OpenAPI document (so `lib/api-types.ts` must come out of `make types` unchanged, [D3: contract untouched]), the frontend, migrations (the tables exist), the worker's write path.

## Decisions

Recommended; Ari approves them by approving the plan. Ari answered the open ones on October 27 (below); **[D1: sample world stays typed Python], [D2: clock injected, not frozen by env], [D8: seed's provisional venue list], [D9: two fill-in steps with gaps], [D10: local verification replays two captures] and [D11: cancelled shows display deferred] are settled by those answers**, and the rest stand unless Ari objects at approval.

| ID | Gloss | Decision | Reason | Alternative and cost |
| --- | --- | --- | --- | --- |
| **D1** | sample world stays typed Python | **The sample world stays as typed Python at `app/testing/sample_data.py`.** The fixtures keep being generated from it, with no database (`make fixtures` and the `contract` CI job keep their shape; `shows.json` is reordered once, into the API's order, see [T4: routes agree with fixtures]). A loader writes it into Postgres for the route tests and the e2e job. One keystone test (below, T4) loads it, calls the real routes, and asserts each response equals the matching fixture file. | This answers the deployment plan's "keep a sample-data source" question. The world is defined once, as `schemas.py` objects. The two things that could drift apart (the pure builders behind the fixtures, and the routes plus database behind the API) are pinned to each other by a test instead of by a hope. The `contract` job stays free of Postgres. The stem `sample_data` is kept so about fifteen comments in the frontend and docs need a path change, not a rename. | *Generate the fixtures from the real API over a loaded database.* One less implementation of the response shapes, but `make fixtures`, `make contract-check` and the `contract` CI job then need Postgres and the migration run, and a failing database becomes a "stale contract" message. Not chosen, and not ruled out later. |
| **D2** | clock injected, not frozen by env | **The API reads its clock through an injected dependency** (`get_now`), never through a "freeze" environment variable that production code honours. The e2e job starts the API through a separate entry module (`app/testing/e2e_app.py`) that overrides `get_now` with the instant in `E2E_API_FROZEN_NOW` and refuses to start without it. **The API is pinned to 12:00 on September 28 (the sample's `START`) while the Next server stays pinned to October 7.** | A production process that obeys `FROZEN_NOW` is a hazard with no upside; a dependency override lives only where tests put it. Pinning the API to `START` keeps the served window at September 28 – October 25, byte for byte what B6's 17 specs and `lib/fixtures` were written against, and keeps "Today" in the middle of the window, which is the only place the Today row can be tested. | *Pin both to October 7.* One honest clock, but the API window becomes October 7 – November 3, every day before the 7th leaves the home page, and the specs' counts and the fixtures' range all change: a B6-sized rewrite. The cost of the recommendation: the e2e job runs the API nine days "earlier" than Next, which production never does. The Python tests ([T1: clock tests, no database], [T3: route tests against database]) cover the real single-clock behaviour instead. |
| D3 | contract untouched | **The contract is untouched.** No change to `schemas.py`, any route's parameters, or the OpenAPI document. A database with no metro row answers 503 with a plain `detail`; the 503 is **not** declared in `responses=`. | Declaring it would change the OpenAPI document and force a `make types` diff in the generated TypeScript for an operational failure the frontend can do nothing different about. `make types` giving an empty diff is a verification step. | Declare it. More honest documentation; a generated-file change for no consumer. |
| D4 | relationships read-only, lazy raise | **Relationships are `viewonly=True` and `lazy="raise"`.** No cascades are configured. | The product never deletes a row (`Show.status` is a soft delete), and the worker writes through explicit foreign keys (A6). A read-only relationship cannot change what the worker writes, so adding them cannot regress A5 or A6; and `lazy="raise"` turns an accidental lazy load under asyncio (a `MissingGreenlet` in production) into an error in the first test. Every query names what it loads (`joinedload` / `selectinload`). This is the cascade choice the milestone asks for. | *Writable relationships with `cascade="all, delete-orphan"`.* The first thing that wants object-graph writes (an admin edit API) revisits it; until then it is dead code with a footgun. |
| D5 | read rules for show queries | **Read rules** (below). | Each is a decision the contract leaves open or the sample data hid. | Per row. |
| D6 | inherited fields resolved with is None | **Inherited fields are resolved in Python with `is None`**, not truthiness and not `or`. | `serves_alcohol=False` on a show overriding a venue's `True` is the case `show.x or venue.x` gets wrong (it falls through to the venue). `api-contract.md` §5 is explicit that the resolved value is returned. | `COALESCE` in SQL is also correct; Python keeps the rule in one named helper that a test can call. |
| D7 | e2e job gets own database | **The e2e job gets its own database, `calendar_e2e`**, dropped, created, migrated and loaded on every run by `python -m app.testing.e2e_database`, run as the first half of the API's `webServer` command. Its guard refuses any URL whose database is not `calendar_e2e` or whose host is not local; `e2e_app` repeats the name check at import. Playwright passes `DATABASE_URL` explicitly, so a developer's `apps/api/.env` (which may point at Neon, `c1-env-revalidation.md`) is never read. | The same reasoning as `app/testing/db.py` (`calendar_test`): a fixed name that no mistyped variable can redirect a `DROP DATABASE` at something real. A separate database from `calendar_test` lets `make check` run pytest and Playwright without either dropping the other's. | Reuse `calendar_dev`: wipes the developer's data. Reuse `calendar_test`: two suites contend for one database. |
| **D8** | seed's provisional venue list | **The seed's venue list** (Dep-D16), provisionally: The White Squirrel Bar, 7th St Entry, Mortimer's, The Terminal Bar, in that insert order. The Midway Saloon and Zhora Darling leave the list. Ari's further venues are added as rows to `VENUES` by Ari or by a one-line request. | Dep-D16: one list for every environment; Midway and Zhora wait for a route because the venue table has no active flag, so a seeded venue would be fetched by the worker and listed by the API. Terminal Bar is Ari's call (Dep-D16); the plan keeps it so the list is not smaller than the one already extracted. **What Ari must supply or confirm:** the two new rows' `fetch_strategy` (the plan assumes `http` for both and has not checked: the cloud cannot reach venue sites, so confirm with a plain GET as `seed.py`'s Midway comment did), whether Terminal Bar stays, and the further venues and URLs. URLs for the two new rows are already in the repo: `https://first-avenue.com/shows/?venues=59161` and `https://www.mortimerscalendar.com/` (`agent_worker/eval/labels.py`). | A list Ari assembles later is the same one-line-per-venue edit; C2 does not wait for it. |
| D9 | two fill-in steps with gaps | **Two `[fill-in]` steps with `TODO(Ari)` gaps: [C2-K1: shows filter predicate gap] and [C2-K2: eager loads gap]** (Ari, October 27: "they are fine"). Everything else is `[written]`. | Dep-D15 expects most infrastructure milestones to have none; these two are where the concept lives. **K1**, the `/shows` filter predicate: OR within one filter type, AND across types, an artist anywhere in the lineup via `EXISTS`. **K2**, the eager loads: naming what each query loads so there is no N+1 and no `MissingGreenlet` under asyncio ([D4: relationships read-only, lazy raise]). Details under "`TODO(Ari)` gaps". The cost: the scaffold ships with the tests for those two red, and C2 cannot merge until Ari fills them. | `[written]` throughout. Rejected by Ari. |
| D10 | local verification replays two captures | **Local verification replays White Squirrel's two captures and reads them back through the month filter; update and soft delete are covered by A5's and A6's tests plus a hand-edit-and-re-run on the laptop. Live runs against the venue pages wait until the accuracy gap is closed** (Ari, October 27). | Captures are predictable input: the laptop model does not pass the accuracy gate (`alpha-deployment-plan.md` §1.3) and the hosted model is untested, so a live run would mix extraction noise into a check whose subject is the plumbing from database to API to page. The two captures cover disjoint windows (August 17–22, October 10–14), so replaying both is inserts only ([C2-PR1-4: update and soft delete claim impossible]); the captures are from August and October and the home page starts at the real today, so the rows are reached with `/?month=2026-08` (a hand-edited past month shows what it says, [B2-D2: month in URL, dropdown later]). Two live runs show inserts then no-ops (`a6-commit.md`). A live-run check is added to C8's verification (the hosted worker, after C6's gate). | Live runs now: it is what the definition of done literally says, but it tests the model as much as the plumbing. Rely on A5's and A6's tests alone: allowed by the deployment plan; the plan adds the hand-edit re-run for live evidence. |
| D11 | cancelled shows display deferred | **Showing cancelled and postponed shows with their status is deferred** (Ari, October 27). C2 keeps `removed` shows out of every read. | The October 10 requirement ("not shows to display") was an off-hand call, not a considered one. Showing them needs a stored reason (today `removed` conflates cancelled, postponed and vanished-from-the-page; the reason lives only in the audit trail, [A5-D6: cancelled or postponed shows stored as removed]), an API field, a badge, a reconcile change and labels for the accuracy gate: a milestone of its own, not a side effect of moving the routes. It is additive, so C2 does not block it. Recorded in `arch-initial.md` §11 (step 9). | Do it in C2: widens the contract, `schemas.py`, the OpenAPI document and the extraction schema in the milestone that is meant to leave all of them alone. |

### Ari's answers, October 27

| Question | Answer | Where it landed |
|---|---|---|
| Keep the e2e anchor (API at September 28, Next at October 7)? | Keep it for now. | [D2: clock injected, not frozen by env] stands. The year-boundary and DST cases are inline Python tests instead ([T1: clock tests, no database], [T3: route tests against database]), as recommended. |
| Which two gaps? | [K1: shows filter predicate gap] and [K2: eager loads gap] are fine. | [D9: two fill-in steps with gaps]. |
| Live listings or captures for the laptop check? | Live is preferable, but the laptop model fails the accuracy gate and the hosted one is untested, so captures until the gap is closed. | [D10: local verification replays two captures]. |
| Cancelled and postponed shows? | The October 10 note was off-hand; defer. | [D11: cancelled shows display deferred]. |
| [D8: seed's provisional venue list]'s venues? | Fine for now; more to come. | D8: adding a venue is one `VENUES` row, then `make seed` against each database (the seed inserts what is missing). |

### D5 — the read rules

**Gloss:** read rules for show queries
| Question | Rule | Why |
|---|---|---|
| Which metro? | The lowest-id `metro` row (`current_metro`); every venue, show and month query is scoped to it. Artists are global. No metro row: 503, `detail` says to run the seed. | `api-contract.md` §2: every response is implicitly scoped to the single live metro. Scoping now means C4's slug adds a lookup instead of rewriting every query. |
| "Today"? | `get_now()` converted to the metro's timezone, `.date()` (`metro_today`). Not UTC's date. | At 22:30 in Minneapolis on October 7 it is already October 8 in UTC; a UTC date shows tomorrow's window on every evening show-goer's phone. |
| Removed shows? | (Showing cancelled and postponed ones is deferred, [D11: cancelled shows display deferred].) `status != 'active'` never appears: not in `/shows`, not in `/calendar/months`, and `/shows/{id}` answers 404. | `api-contract.md` §2, "Soft-deleted shows". The detail route is not mentioned there; 404 is the only answer that does not leak a row the reader is told does not exist. |
| Months? | Months that have at least one active show on or after the metro's today; `show_count` counts those same upcoming shows. Sorted by (year, month). | Requirements: "future facing, only months with shows". The count is not rendered anywhere (`show_count` appears only in the generated types), so the stricter reading costs nothing. |
| Order of shows? | The existing `_ordering` key (date, then no-time last, then time, then venue name), plus the show id as the last tie-break, applied in Python to the fetched rows. This departs from the style guide's "SQL-first, Pydantic-second" on purpose. | Postgres collation differs between a laptop's Docker image, the cloud sandbox (Postgres 16), CI (18) and Neon, and none is verified to sort like Python. A key the tests state in Python is the same everywhere. The row count is bounded by `MAX_RANGE`. |
| Order of lists? | `/venues` and `/artists`: `(name.casefold(), id)` in Python. The test's expectation changes from `sorted(names)` to the same key. | Same collation reason, plus "alphabetical" should not put `iPhone` after `Zebra`. |
| Order of a lineup? | `sequence_number` ascending, nulls last, then `artist_id`. In Python. | The sample numbers every act, but the worker leaves it null when a listing gives no order (`schemas.py`). |
| NULL arrays and JSON? | `phone_numbers` / `emails` NULL → `[]`; `extra_metadata` NULL → `{}`. | The response models default to `[]` / `{}`; the columns are nullable. |
| `original_url`? | The `show.original_url` column, as stored. | `data-model-initial.md`: the page the show was most recently extracted from. |
| An unknown id? | 404 for a venue not in the live metro, as for a missing one. | Metro scoping, above. |

## Test approach (written first, watched fail, then made green)

Tests first (`alpha-build-plan.md` §3). The new Python tests are the bulk; the frontend gets one changed unit test and the existing browser suite, unchanged. Where the expected values come from is stated per group: **hand-derived from the rows in `sample_data.py`** (as `test_routers.py` already does), never read back from the code under test.

The DB tests run on `calendar_test` through the existing fixtures (`db_session`, rolled back per test). `pytest-asyncio` runs tests and fixtures on one session-scoped loop (`pyproject.toml`), which is what lets the app's `AsyncSession` and the test's session share a connection.

### The route-test fixture (`app/tests/conftest.py`, new)

`sample_client`: per test, load the sample world into `db_session` (flush, no commit), override `get_db` to yield that session and `get_now` to return a fixed instant (`2026-09-28T17:00:00Z`, noon in Minneapolis, the sample's `START`), build `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")`, and clear the overrides afterwards. Tests that need a different clock or an emptier database build their own client from the same pieces (a small `make_client(session, now)` helper).

**After loading, both call `session.expunge_all()`** ([C2-PR1-2: shared session between route tests and C2-T4]). The routes read through the same session the loader wrote with, so without it they would be handed the loader's in-memory objects (`Decimal('10')`, not what Postgres stores, `Decimal('10.00')`) and no test would exercise the column types. Expunging forces every route to re-select. A [T3: route tests against database] case that changes a row mutates it through the ORM and flushes, or expires the session afterwards.

### T0. Production code does not import the sample world (`test_no_testing_imports.py`, no database)

**Gloss:** production code never imports sample world
Proves: no module under `app/` outside `app/tests/` and `app/testing/`, and none under `agent_worker/` outside its tests and `local_test.py` (the worker is production code too, [C2-PR1-9: C2-T0 scan misses worker]), imports anything from `app.testing` (parsed with `ast`, not grepped). This is the regression C2 exists to prevent: a router that quietly falls back to sample data would pass every route test, because the route tests run on the sample world. Fails if any router adds `from app.testing import sample_data`. ([M7: sample world imported from router].)

### T1. The clock (`test_clock.py`, no database)

**Gloss:** clock tests, no database
`metro_today(now, timezone)`:
- `2026-10-08T03:30Z` in `America/Chicago` is October 7 (the UTC date is the 8th). The test that separates "metro-local" from "UTC". ([M3: today from UTC date].)
- `2026-10-08T05:00Z` is October 8 (midnight CDT exactly).
- A winter instant (`2027-01-15T05:59Z`, CST, UTC−6) is January 14: the offset is read from the zone, not hard-coded to −5.
- `2027-01-01T05:59Z` is December 31 and `2027-01-01T06:00Z` is January 1 (the year turn, UTC−6).
- `2026-11-02T05:59Z` is November 1: daylight time ended that morning, so the offset is −6, and a hard-coded −5 would say November 2 (the DST turn).
- A naive datetime is rejected (`ValueError`) rather than silently treated as local or UTC.

Expected values: arithmetic from the stated UTC offsets (CDT −5 until November 1, 2026; CST −6 after).

### T2. The loader and the seed (`test_sample_data_loader.py`, `test_seed.py`; database)

**Gloss:** loader and seed tests
Loader, against an empty migrated database:
- Row counts: 1 metro, 4 venues, 10 artists, 26 shows, and one `show_artist` row per lineup entry (the sum of the sample's lineup lengths, worked out from `_SHOW_ROWS`).
- Ids equal the sample's (`venue 3` is Zhora Darling, `show 2` is its September 30 show). The loader inserts explicit ids because the fixtures and e2e specs name them.
- **The sequences are advanced**: inserting one more venue then one more show through the ORM gets id 5 and id 27, not a unique-violation on 1. ([M8: sequence reset skipped in loader].)
- Venue 3 and artist 1 carry the detail the sample writes out; venue 1 carries the on-the-fly values the sample invents (`https://example.com/1/calendar`).
- Loading into a database that already has any metro, venue, artist or show row raises, so the loader cannot top up a real database.

`test_seed.py` (updated): `EXPECTED_VENUES` is the [D8: seed's provisional venue list] list, typed out in the test as an independent statement of it; Midway and Zhora are absent; running twice changes nothing. The docstring's claim that seed ids line up with the fixtures is removed: they no longer do, and nothing depends on it (the fixtures' world is the sample world's, not the seed's).

### T3. The routes (`test_routers.py`, migrated; database)

**Gloss:** route tests against database
**Ported unchanged in meaning** (all 22 current tests): envelopes, alphabetical lists (key per [D5: read rules for show queries]), unknown id 404 (999 and 99 stay above every sample id), non-integer id 422, the detail routes return the asked-for record, inherited-field resolution for show 2, date-range echo, repeated filters OR-ed, different filters AND-ed, artist anywhere in the lineup, order by date then time, invalid ranges 422, the OpenAPI checks, `/metro`, and the seven `upcoming` tests. The one that monkeypatches `data.START` (`test_upcoming_starts_from_the_servers_today`) now overrides `get_now` instead; `test_upcoming_starts_from_the_servers_today` keeps proving the lower bound is the server's today. The module docstring's "these cover shape and status code, not data correctness" is rewritten: with a database behind it, they now also cover data.

**New, each with its own hand-derived expectation:**
- *A removed show is invisible everywhere.* Mark show 2 `removed`: gone from `/shows`, `/shows/2` is 404, and its month count drops by one. A second case removes the only show of a month and the month disappears from `/calendar/months`. ([M1: removed-show filter drop breaks tests].)
- *The default window starts at the metro's today.* With the clock at `2026-09-29T03:30Z` (still September 28 in Minneapolis), the echoed `start` is `2026-09-28`, not the 29th. ([M3: today from UTC date].)
- *The year turn.* With the clock at `2026-12-28T18:00Z` and shows on December 30 and January 2: the default window is December 28 – January 24 and holds both; `/calendar/months` lists December 2026 then January 2027, in that order; the echoed `end` is `2027-01-24`. Expected dates are calendar arithmetic written out in the test.
- *Months are future-facing.* With the clock at `2026-10-20T17:00Z`, September is absent and October's count covers only shows from the 20th on.
- *Inheritance.* A show with `serves_alcohol=False` at a venue with `True` returns `False`; a show with `NULL` returns the venue's; both `NULL` returns `null`. Same shape for `age_restriction`, `setting`, `seating`. ([M2: inheritance resolved by wrong field].)
- *The event.* A show with `event_id` set returns `event: {id, name}` in `/shows/{id}`; a show without one returns `null` ([C2-PR1-3: ShowDetail event field unaddressed]). Expected values are the two rows the test inserts.
- *Missing array columns.* A venue with `phone_numbers`, `emails` and `extra_metadata` all `NULL` returns `[]`, `[]`, `{}`.
- *Metro scoping.* A second metro with a venue and a show: neither appears in `/venues`, `/shows`, `/calendar/months`, and `/venues/{its id}` and `/shows/{its id}` are 404. ([M5: metro scope dropped from reads].)
- *An empty database.* No metro row: every metro-scoped route answers 503 with a `detail` that names the seed; `/health` is unaffected.
- *Ordering.* A show with no time sorts after the timed shows on its date; two shows at the same time sort by venue name, then id. Lineup entries with a null `sequence_number` follow the numbered ones. ([M4: skipped sort breaks ordering tests].)
- *Collation-proof lists.* Venues named `Zebra Room`, `apple hall`, `Mortimer's` come back as `apple hall`, `Mortimer's`, `Zebra Room`.
- *No N+1.* The number of SQL statements for `GET /shows` is the same for the 26-show world and for a world with 200 more shows (counted with a `before_cursor_execute` listener on the test connection). With `lazy="raise"` ([D4: relationships read-only, lazy raise]) a missed eager load fails the first route test instead. ([M6: eager-load removed breaks lazy check].)

### T4. The keystone: the routes agree with the fixtures (`test_fixtures_agree.py`; database)

**Gloss:** routes agree with fixtures
For each fixture the generator writes (`metro`, `shows`, `show-detail`, `venues`, `venue-detail`, `artists`, `artist-detail`, `calendar-months`), call the real route on the loaded sample world (clock at `START`) and assert the JSON equals `fixture_payloads()[name].model_dump(mode="json")`. Expected values come from the pure builders in `sample_data.py`; the actual values come from the routes and the database. Neither side is read from the other, so a drift in either (a route that orders differently, a loader that drops a field, a builder edit) fails here. This is what justifies [D1: sample world stays typed Python]. It also covers the one place the sample's rules and the database's could differ without any other test noticing: `Decimal` and `time` round-tripping through `Numeric(10, 2)` and `Time`, which only holds because `sample_client` expunges the session after loading.

**Order ([C2-PR1-1: C2-T4 cannot pass for shows as written]).** Today `shows.json` lists shows in id order (shows 22–25, all on October 7, come last), while `GET /shows` answers in the router's order, so a strict comparison cannot pass. The comparison stays strict (an order-insensitive one would stop catching a route that orders differently) and `fixture_payloads()` sorts the shows, by a key written out separately from the router's (date, no-time last, time, venue name, id). That is a **one-time reorder of `lib/fixtures/shows.json`**, a planned generated-file diff and the only one. A fixture is a response body, so it belongs in the order the API returns. The build checks that the Vitest suite (which reads the fixture) still passes; the frontend re-sorts each night itself (`inNightOrder`), and a test that depended on id order would be a finding.

### T5. The end-to-end harness's own guards (`test_e2e_guards.py`; no database)

**Gloss:** end-to-end harness guards
- `check_e2e_database_url`: refuses a database not named `calendar_e2e`, and refuses a non-local host; accepts `127.0.0.1` and `localhost` (the mirror of `check_test_database_url`'s tests).
- `e2e_app` refuses to import without `E2E_API_FROZEN_NOW`, and when `DATABASE_URL` names a database other than `calendar_e2e`.

### T6. The browser suite (`apps/calendar`)

**Gloss:** browser suite in calendar app
`e2e/support/clock.test.ts` (Vitest) changes: it now guards **two** pins. The API pin's metro-local date must equal `shows.start` in `lib/fixtures/shows.json` (so the served window is the fixture's), and the Next pin must still fall inside the window on a day that has shows. Proves: moving the sample's `START` without moving the API pin, or the reverse, goes red the same day. The 17 Playwright specs and `screens.ts` are not edited: that they pass unchanged on the database-backed API is the test. Run `--repeat-each=3` once (the "three green runs" rule, `b6` plan).

### Mutation checks (`C2-M<n>`; each run during the build and logged)

A deliberate break of the code under test that a named test must catch. A mutation that no test catches means a missing test.

| # | Gloss | Break | Test that must go red |
| --- | --- | --- | --- |
| M1 | removed-show filter drop breaks tests | Drop the `status == ACTIVE` filter from one query | the removed-show tests (list, detail, months) |
| M2 | inheritance resolved by wrong field | Resolve an inherited field with `show.x or venue.x` | the `serves_alcohol=False` inheritance test |
| M3 | today from UTC date | Take today from the UTC date | [T1: clock tests, no database] first case; the default-window test |
| M4 | skipped sort breaks ordering tests | Skip the lineup / show sort | the ordering tests |
| M5 | metro scope dropped from reads | Drop the metro scope from `/venues` or `/shows` | the second-metro test |
| M6 | eager-load removed breaks lazy check | Remove an eager-load option | the first route test (`lazy="raise"`), and the statement-count test |
| M7 | sample world imported from router | Import the sample world from a router | [T0: production code never imports sample world] |
| M8 | sequence reset skipped in loader | Skip the sequence reset in the loader | the loader's next-id test |
| M9 | OR across venue ids becomes AND | Turn the OR across `venue_id` values into AND | `test_repeated_filter_values_are_or_ed` |
| M10 | e2e database name not guarded | Point `e2e_database` at a non-`calendar_e2e` name | [T5: end-to-end harness guards] |

## Implementation steps

Branch `c2-api-reads-database` (matches the plan file, `AGENTS.md` "Branches and PRs"). Everything is `[written]` except the two gaps in step 4 ([D9: two fill-in steps with gaps]). Tests for a step are written and watched fail before the step's code.

### 1. The sample world moves, and gains a loader — `[written]`

- `git mv apps/api/app/sample_data.py apps/api/app/testing/sample_data.py`. Rewrite the docstring: it no longer "stands in for the database" or is "TEMPORARY"; it is the one deterministic world that the fixtures, the route tests and the e2e job share ([D1: sample world stays typed Python]), and nothing under `app/` outside `app/testing/` may import it ([T0: production code never imports sample world]).
- Add `fixture_payloads() -> dict[str, BaseModel]` (the eight fixture bodies, moved out of `generate_fixtures.py`'s `main`, including the in-window filter and its B4 comment, and now sorting the shows into API order, [T4: routes agree with fixtures]) and `async load_sample_data(session)` (explicit ids, sequence reset with `setval(pg_get_serial_sequence(...))`, refuses a non-empty database). Show `original_url` is set to the venue's `calendar_url`, as the sample's `show_detail` already returns it.
- `scripts/generate_fixtures.py` becomes a thin writer over `fixture_payloads()`.
- A comment-only pass over the live files that name `apps/api/app/sample_data.py` (frontend tests, `e2e/support/*`, `playwright.config.ts`, and the two specs `e2e/home.spec.ts` and `e2e/day-view.spec.ts`, comment edits only, no code), plus the current docs (`api-contract.md`, `notes.md`, `README.md`, `.github/pull_request_template.md`): the path gains `testing/`. **Closed implementation plans stay as history and are not edited** ([C2-PR1-8: rename pass touches wrong spec files]). Verified as a comment-only change (syntax trees before and after, `AGENTS.md` "Comment-only passes"). The routers and `test_routers.py` are rewritten in later steps, not edited here.

### 2. Relationships — `[written]`

`app/db/models/calendar.py`: `Show.venue`, `Show.event`, `Show.lineup` (to `ShowArtist`), `ShowArtist.artist`, `Venue.metro`, each `viewonly=True, lazy="raise"` ([D4: relationships read-only, lazy raise]). Update the module docstring's "No `relationship()`s" paragraph to say what was added, by which consumer, and why read-only. No migration (relationships are not schema); `test_db_metadata.py` and the autogenerate drift test stay green.

### 3. The clock and the dependencies — `[written]`

- `app/clock.py`: `get_now()` (the aware UTC instant; the only place the process clock is read) and `metro_today(now, timezone)` ([T1: clock tests, no database]).
- `app/db/session.py`: `get_db()`, yielding one `SessionFactory()` session per request. Update the docstring that said no `get_db` exists yet.
- `app/dependencies.py`: `current_metro` (the lowest-id metro, 503 when absent) and the `Annotated` aliases the routers use.

### 4. Queries and routers — `[written]`, except `C2-K1` and `C2-K2` (`[fill-in]`)

- `app/queries.py`: `list_venues`, `get_venue`, `list_artists`, `get_artist`, `list_shows`, `get_show`, `list_months`, each taking the session (and metro and today where they need them) and returning `schemas.py` models. One `_summary(show)` builder is the single place an ORM show becomes a `ShowSummary`; `resolve_inherited` is the [D6: inherited fields resolved with is None] helper. Loads are explicit, in a helper `_show_loads()` (**gap [K2: eager loads gap]**). The `venue_id` / `artist_id` predicate is the OR-within, AND-across rule from the contract, in a helper `_apply_filters()` (**gap [K1: shows filter predicate gap]**). Both helpers are written as a signature, a docstring and a `TODO(Ari)` block that raises, and are called from `list_shows` / `get_show`; everything around them is complete.
- Each router: `async def`, signature and `responses=NOT_FOUND` unchanged, the `upcoming` and `MAX_RANGE` rules kept where they are (they are request validation, not data), `data.START` replaced by `today`. Docstrings lose "TEMPORARY IMPLEMENTATION".
- `app/main.py` and `/health/db`: unchanged ([D3: contract untouched]; the schema-aware health check is C3's, with `APP_ENV`).

### 5. Route tests migrate — `[written]`

`test_routers.py` moves to the `sample_client` fixture and `httpx.AsyncClient`, per [T3: route tests against database]. The `StarletteDeprecationWarning` that `apps/api/AGENTS.md` names disappears with `TestClient`; delete that divergence row. New files: `test_clock.py`, `test_no_testing_imports.py`, `test_sample_data_loader.py`, `test_fixtures_agree.py`, `test_e2e_guards.py`; `test_seed.py` updated.

### 6. The seed list — `[written]`

`app/db/seed.py`: `VENUES` becomes the [D8: seed's provisional venue list] list, with a comment per entry saying where its URL and strategy came from and what is unverified (the two new rows' strategy). Update the "same four venues as sample_data" paragraph and the `make seed` description in `apps/api/AGENTS.md`, and say there that the seed only inserts: re-seeding an existing database (`calendar_dev`, any pre-C2 database) keeps Midway and Zhora and the worker keeps fetching them, so `make db-reset` is how a developer gets the new list ([C2-PR1-12: insert-only seed misses existing databases]).

### 7. The end-to-end job — `[written]`

- `app/testing/e2e_database.py`: `check_e2e_database_url`, then drop, create, `alembic upgrade head`, `load_sample_data`; runnable as `python -m app.testing.e2e_database`. The migration runs through `run_alembic` on an injected connection (`app/testing/db.py`, trap 2 in its docstring: stock `migrations/env.py` calls `asyncio.run`, which fails inside the running loop that `load_sample_data` needs), not through the stock `alembic` path.
- `app/testing/e2e_app.py`: imports `app.main.app`, checks the database name, reads `E2E_API_FROZEN_NOW`, overrides `get_now`, exposes `app`.
- `e2e/support/clock.ts`: add `E2E_API_NOW = "2026-09-28T17:00:00Z"` beside `E2E_NOW`, each with its reason ([D2: clock injected, not frozen by env]). `clock.test.ts` per [T6: browser suite in calendar app].
- `playwright.config.ts`: the API entry's command becomes `uv run python -m app.testing.e2e_database && exec uv run uvicorn app.testing.e2e_app:app --host 127.0.0.1 --port ${API_PORT}`, with `DATABASE_URL` set to the `calendar_e2e` URL (overridable by `E2E_DATABASE_URL` for a different local port or credentials; the guard still demands a local host and the name `calendar_e2e`) and `E2E_API_FROZEN_NOW`. `exec` is kept so uvicorn replaces the shell and the process tree matches the other two servers'. Playwright 1.64.1 spawns the command with `shell: true` and, on shutdown, signals the whole process group, so `exec` is not what stops an orphan ([C2-PR1-6: exec reasoning wrong for webServer]); the `ss -ltn` check in Verification is what does.
- `ci.yml`: the `e2e` job gains the `postgres:18` service the `python` job uses and its health check; its comments ("No Postgres", "sample data") are rewritten.
- `Makefile`: the `e2e` comment drops "needs no Postgres"; the target fails early with the fix in its message when Postgres is unreachable (the guard's connection error already says `make db-up`).

### 8. The local-verification harness — `[written]`

`agent_worker/local_test.py` takes `--fixture PATH` and `--fetched-on YYYY-MM-DD`, defaulting to today's constants so `uv run python -m agent_worker.local_test` behaves as before. Not collected by pytest (its name, `AGENTS.md` / `apps/api/AGENTS.md`). One small test for the argument parsing if the parsing is separable; the run itself needs Ollama and is Ari's.

### 9. Docs and plan bookkeeping — `[written]`

- `api-contract.md`: §2 intro and the "Milestone" column (the routes read the database; `/metro` too); §3 "The server owns now" gains the concrete rule ([D5: read rules for show queries]: the metro's timezone); §8 says where the fixtures' source now lives ([D1: sample world stays typed Python]) and that the window is the sample's because the fixture test pins the clock to `START`.
- `notes.md`: rewrite the B6-owned section "Only the 'Today' row follows the real clock" (the API's clock is real now; the e2e job pins both, deliberately apart, [D2: clock injected, not frozen by env]). Add the entries this milestone earns once the build has: `viewonly`/`lazy="raise"`, collation-proof ordering, and anything the build finds.
- `docs/dev/conventions.md`: add the `C2` scope row. `alpha-build-plan.md`: the A1b pointer says done. `alpha-deployment-plan.md`: tick C2's boxes and update the §1.1 rows "API data source", "Sample window", "What C2 changes" and "E2E stack" to their new state.
- `arch-initial.md` §11 (deferred decisions): add "Showing cancelled and postponed shows with their status" ([D11: cancelled shows display deferred]), noting that `requirements-initial.md`'s October 10 paragraph ("not shows to display") is the current rule only until then. The requirement itself is Ari's to reword.
- `c1-env-revalidation.md`: append a dated "C2" line under Neon recording what Ari found and did (it is the document `AGENTS.md` points at for what hosted services look like today).
- **`AGENTS.md` (Ari approves):** the "Never hand-edit" paragraph names `app/sample_data.py` (now `app/testing/sample_data.py`); the Cloud sessions paragraph says `make e2e` "needs no Postgres, because the API it starts serves the sample data" (now it needs Postgres, which the sandbox has); "Suited to cloud" already lists "routes onto the DB" and stays. These change project instructions, so the build proposes the edit and Ari signs it off, as C1 did.

### 10. Ari: Neon, before the merge (not a cloud task)

Ordered; the merge waits for all of it.

1. **Reset the Neon database password and update Railway's `DATABASE_URL`** (`c1-env-revalidation.md`: the password was pasted into a chat during C1). Never paste a connection string or password into a chat, a doc or a commit.
2. From `apps/api`, with the one-command override (never edit `apps/api/.env`): `DATABASE_URL='postgresql+asyncpg://…' uv run alembic upgrade head`, then `DATABASE_URL=… uv run python -m scripts.seed`. The URL has no `sslmode` or `channel_binding` parameters (`notes.md`).
3. Run this branch's API against it: `DATABASE_URL=… uv run uvicorn app.main:app --port 8000`, and check every route (Verification, Ari step 1).
4. Record the result in the implementation log and in `c1-env-revalidation.md`.

The Neon branch in question is whichever branch the *current* production Railway service uses (the default branch today); C3 later splits environments.

### 11. Ari: local verification — see Verification.

## `TODO(Ari)` gaps

Two ([D9: two fill-in steps with gaps]). Per `AGENTS.md`, the build delivers the scaffold, the tests for both stay red, and it stops: the PR description lists each gap as a file:line link with its one-line lesson and the test command. The build does not fill them. After Ari fills them, the lesson blocks are rewritten as plain why-comments (a comment-only pass, verified as one).

### K1. The `/shows` filter predicate (`app/queries.py`, `_apply_filters`)

**Gloss:** shows filter predicate gap
- **Lesson:** filters are OR-ed within one type and AND-ed across types (`api-contract.md` §2, "Filtering"), and an artist matches if *any* act on the bill does. In SQL that is `IN (…)` for the venue, and an `EXISTS` subquery over the lineup for the artist, because joining the lineup would repeat a show once per matching act.
- **Code:**
  ```python
  if venue_ids:
      stmt = stmt.where(Show.venue_id.in_(venue_ids))
  if artist_ids:
      stmt = stmt.where(Show.lineup.any(ShowArtist.artist_id.in_(artist_ids)))
  return stmt
  ```
- **Placeholder:** `raise NotImplementedError("TODO(Ari)")`, reached only when a filter is present, so the unfiltered tests stay green and only the filtered ones are red.
- **Check:** `pytest app/tests/test_routers.py -k "filter or artist or upcoming"`. Mutation [M9: OR across venue ids becomes AND] (OR turned into AND) and the existing OR / AND / lineup tests. Likeliest mistake: joining `ShowArtist` instead of `any()`, which returns a show twice when two of its acts match.

### K2. The eager loads (`app/queries.py`, `_show_loads`)

**Gloss:** eager loads gap
- **Lesson:** under asyncio a relationship cannot load itself on access ([D4: relationships read-only, lazy raise], `lazy="raise"`), so each query names what it loads. A to-one side (venue, event, an entry's artist) is a `joinedload`, one query with a join; a to-many side (the lineup) is a `selectinload`, a second query for the whole batch, because a join on the many side multiplies rows. The statement count then does not grow with the number of shows.
- **Code:**
  ```python
  return (
      joinedload(Show.venue),
      joinedload(Show.event),
      selectinload(Show.lineup).joinedload(ShowArtist.artist),
  )
  ```
- **Placeholder:** `raise NotImplementedError("TODO(Ari)")`. Every show route is red until it is filled.
- **Check:** `pytest app/tests/test_routers.py` (every show route) and the statement-count test, which compares 26 shows with 226 and requires the same number of statements. Mutation [M6: eager-load removed breaks lazy check]. Likeliest mistake: a `joinedload` on the lineup, which duplicates parent rows and needs `.unique()` on the result.

## Critical files

| File | Why |
|---|---|
| `apps/api/app/routers/{shows,venues,artists,calendar,metro}.py` | Bodies replaced; signatures and error codes held |
| `apps/api/app/queries.py` (new) | Where ORM rows become `schemas.py` models |
| `apps/api/app/clock.py`, `app/dependencies.py`, `app/db/session.py` | The clock, the metro, `get_db` |
| `apps/api/app/db/models/calendar.py` | Relationships |
| `apps/api/app/testing/sample_data.py` (moved), `app/testing/e2e_database.py`, `app/testing/e2e_app.py` | The shared world and the harness that loads it |
| `apps/api/app/db/seed.py` | [Dep-D16: One venue list for every environment, production's]'s list |
| `apps/api/app/tests/*` | The migrated and new tests |
| `apps/api/scripts/generate_fixtures.py` | Becomes a writer over `fixture_payloads()` |
| `apps/calendar/playwright.config.ts`, `e2e/support/clock.ts`, `clock.test.ts` | The API's start command and the two pins |
| `.github/workflows/ci.yml`, `Makefile` | Postgres for the e2e job |
| `apps/api/agent_worker/local_test.py` | Replay two captures |
| `docs/dev/api-contract.md`, `notes.md`, `conventions.md`, `alpha-*-plan.md`, `c1-env-revalidation.md`, `AGENTS.md` | Bookkeeping (step 9) |

## Verification

**In the cloud (and what the build records):**

1. `make check` green: ruff, mypy, pytest with `REQUIRE_DB=1`, vitest, `contract-check`, `designation-check`, and the Playwright suite on the database-backed API.
2. `make types` produces an **empty diff** ([D3: contract untouched]). `make fixtures` produces **only the planned reorder of `shows.json`** ([T4: routes agree with fixtures]); every other fixture is byte-identical ([D1: sample world stays typed Python]). After that commit, both are empty.
3. The mutation table: each M run, red as stated, reverted.
4. `make e2e E2E_ARGS="--repeat-each=3"` once, then `ss -ltn | grep -E ':(8101|8102|3100)\b'` shows no listener left behind.
5. The Neon and local steps below are *not* run here: no route to Neon, Ollama or the venue sites.

**Ari, step 1 — Neon (before the merge).** After the migration and seed, against the locally run API pointed at Neon:

| Request | Expect |
|---|---|
| `GET /health/db` | 200 |
| `GET /metro` | 200, `Minneapolis/St. Paul`, `America/Chicago` |
| `GET /venues` | 200, the [D8: seed's provisional venue list] list, alphabetical |
| `GET /venues/{id of a seeded venue}` | 200 |
| `GET /shows` | 200, `shows: []`, `start` = today in Minneapolis ([Dep-D12: Production shows an empty calendar until a worker run fills it]: empty until a worker run) |
| `GET /calendar/months` | 200, `months: []` |
| `GET /artists` | 200, `artists: []` |
| `GET /venues/9999`, `/artists/9999`, `/shows/9999` | 404 |
| `alembic current` | the latest revision (`67609c405218`) |

**Ari, step 2 — local, the worker on the laptop (needs Ollama and Docker; the captures are replayed from disk, so no venue site is fetched).** `make db-reset` for a clean `calendar_dev`, then replay the White Squirrel captures under `agent_worker/eval/fixtures/` (names and dates from `agent_worker/eval/labels.py`, [C2-PR1-4: update and soft delete claim impossible]):

1. `uv run python -m agent_worker.local_test --fixture "agent_worker/eval/fixtures/Archives_ Events - The White Squirrel Bar.html" --fetched-on 2026-08-17` (the August capture, shows August 17–22).
2. The same with `--fixture agent_worker/eval/fixtures/white_squirrel-2026-10-10.html --fetched-on 2026-10-10` (shows October 10–14).

**These two cannot produce an update or a soft delete.** Reconcile only updates or removes stored shows inside the window the new page covers ([A5-K2: the soft delete and its guard]), and the two windows are disjoint, so the second run is inserts only. The plan therefore treats update and soft delete as covered by A5's and A6's database tests (`a5-reconcile.md`, `a6-commit.md`), as the deployment plan allows, and gets the live evidence the way `local_test.py` documents (its comment near line 82): after the second run, change one stored show by hand with `make db-shell` (its start time, then its status), re-run the October capture, and read the audit trail to see reconcile put it back (update) and restore or re-remove it. State in the implementation log which of these Ari actually did.

- **Live runs wait ([D10: local verification replays two captures]).** Once C6's gate has closed the accuracy gap, the same check against the live pages belongs to C8's verification (the hosted worker); add it there when C8 is planned.
- Read the audit trail with the queries in `docs/dev/audit-queries.sql`: each run's decisions per show.
- `make dev`, then open `/?month=2026-08` and `/?month=2026-10` (the home page's default window starts at the real today, and the captures are from August and October). The venue, show and artist pages open through their links.
- Two things this will show that are not bugs: `show.original_url` is the fixture's file path (`local_test` passes it as the URL), so the "source" link is a path; and the page shows a whole month, not four weeks.

**After the merge:** Railway deploys; `GET /health/db` and `GET /shows` on the Railway URL answer as in step 1; the Vercel production page loads (an empty calendar, Dep-D12) rather than an error page.

## Not doing in C2

- Showing cancelled and postponed shows with their status ([D11: cancelled shows display deferred], deferred; recorded in `arch-initial.md` §11).
- A schema-aware `/health/db`, `APP_ENV`, migrations on deploy, and environments (C3). Merging C2 does not make future migrations run themselves.
- An index on `show(date)` or `show(status)`. The window query filters by date across venues and `show(venue_id, date)` leads with `venue_id`; at tens of venues and tens of shows a month a sequential scan is cheap. Add one when a measurement says so.
- Pagination, caching (`arch-initial.md` §11), any new endpoint or parameter, the venue "active" flag, the metro slug (C4).
- Editing any of the 17 Playwright specs, `lib/fixtures/` or `lib/api-types.ts` by hand.
- A route-smoke script. The Neon table above is nine requests; C3 and C8 are where a reusable one would earn its place.
- Running the worker's write path through the new relationships (they are read-only).

## Unverified, stated plainly

- The two new venues' `fetch_strategy` ([D8: seed's provisional venue list]): assumed `http`, not checked, because the cloud cannot reach venue sites.
- That Playwright's `webServer` runs a `&&` command through a shell and that `exec` leaves no orphan (step 7). Checked during the build, not assumed.
- Whether the hand-edit procedure in Verification step 2 shows an update and a removal cleanly on Ari's laptop; the captures' names and windows are known (`labels.py`), and they are disjoint.
- Neon's current state after the password reset: C1 recorded no tables; this plan assumes that is still true and treats `alembic upgrade head` as the first migration, not a catch-up.
- That Python-side sorting and collation-free queries agree across Postgres 16 (the sandbox), 18 (CI, Docker) and Neon: the design avoids relying on any of them ([D5: read rules for show queries]), and [T3: route tests against database]'s collation test is what would catch a regression.

## Plan review

### Round 1 — Claude Opus 5.5, October 23, 2026

**Scope:** the plan as it stands (untracked, on `claude/vibrant-ride-l8zja3` at `2eae2e4`); no code yet.

**Read:** `AGENTS.md` ("[fill-in] tasks", "Implementation plans", Conventions, "Cloud sessions"); `docs/references/fastapi-style-guide.md` (Database, Testing, Anti-patterns); `apps/api/AGENTS.md`; `alpha-deployment-plan.md` §1.1, §3, §5.2 and §6 C2; `api-contract.md` §2, §3, §5; `b6-accessibility-and-e2e.md` "Follow-ups for other milestones"; `c1-env-revalidation.md` (Neon). Code: `app/sample_data.py`, every router, `app/schemas.py`, `app/db/models/calendar.py`, `app/db/session.py`, `app/db/seed.py`, `app/testing/db.py`, `conftest.py`, `app/tests/test_routers.py`, `test_seed.py`, `scripts/generate_fixtures.py`, `agent_worker/local_test.py`, `agent_worker/eval/labels.py`, `agent_worker/reconcile.py` (window and removal), `migrations/versions/`, `apps/calendar/playwright.config.ts`, `e2e/support/clock{,.test}.ts`, `lib/fixtures/{shows,calendar-months}.json`, `Makefile`, `.github/workflows/ci.yml`, and Playwright 1.64.1's webServer launcher (`node_modules/.pnpm/playwright@1.64.1/.../lib/runner/index.js`).

**Run:** a throwaway `git worktree` at `HEAD` (removed afterwards; `git worktree list` shows only the main tree) with a probe test on the existing `db_session` fixture against the sandbox's Postgres: (a) insert a `Show` with `admission_day=Decimal("10")`, flush, re-select it in the same session: it comes back as the *same object* with `Decimal('10')`; after `expire_all()` the re-select gives `Decimal('10.00')`; (b) `setval` on `venue_id_seq` inside one test's rolled-back transaction is still `500` in the next test. Also: `grep -c` of test functions in `test_routers.py` (22, matches the plan), the order of ids in `lib/fixtures/shows.json`, the capture dates in `labels.py`, and `alembic` revisions (`67609c405218` is head, matches). Nothing in the repo was written except this round and the header lines.

**What holds up:** [D2: clock injected, not frozen by env]'s split pins are the status quo (the API is pinned to `START` today and Next to October 7), so B6's specs really are unaffected; [D4: relationships read-only, lazy raise], [D6: inherited fields resolved with is None] and the [D5: read rules for show queries] rules match the contract; the test approach is test-first with stated sources and a mutation table; the Neon steps match `c1-env-revalidation.md` (no tables, password reset first); no `TODO(Ari)` gap is the right call under [Dep-D15: TODO(Ari) gaps only where key code needs Ari's review], and the named fallback candidate is where the concept lives.

**Counts:** 1 blocker, 3 should-fix, 8 nits. **Verdict:** proceed after fixes.

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
| --- | --- | --- | --- | --- | --- | --- |
| PR1-1 | C2-T4 cannot pass for shows as written | blocker | [T4: routes agree with fixtures] cannot pass as written for `shows`, and the plan's other invariants forbid the obvious fix. `shows.json` lists shows in **id order** (the builder's `in_window` list is not sorted), while `GET /shows` returns them in `_ordering` order. Ids 22–25 are all on October 7 and sit at the end of the fixture, so route JSON ≠ fixture JSON. Making them equal means either sorting in `fixture_payloads()` (a `shows.json` diff, contradicting [D1: sample world stays typed Python]'s "fixtures unchanged" and Verification 2's empty `make fixtures` diff) or comparing order-insensitively (T4 then no longer catches "a route that orders differently", which the plan names as one of its jobs). The plan has to pick one and say so. | CONFIRMED: `lib/fixtures/shows.json` ids are `1…21, 22, 23, 24, 25` with 22–25 dated `2026-10-07`; `scripts/generate_fixtures.py` `in_window = [s for s in data.SHOWS if …]`, unsorted; `routers/shows.py` `sorted(shows, key=_ordering)`. | The keystone test that "justifies D1" goes red on the first run, and the build either silently weakens it or ships an unplanned generated-file diff. Suggest: sort in `fixture_payloads()` by an independently stated key, accept a one-time `shows.json` reorder (the frontend re-sorts with `inNightOrder`, but check the Vitest suite), and amend Verification 2 to "empty diff after the one planned reorder". | **Fixed.** T4 stays strict; `fixture_payloads()` sorts the shows by an independently stated key, a one-time reorder of `lib/fixtures/shows.json`. D1, T4, step 1 and Verification 2 say so; the build checks the Vitest suite against the reordered fixture. |
| PR1-2 | shared session between route tests and C2-T4 | should-fix | The route tests and T4 load the sample world into **the same session** the routes then read through, so the routes see the loader's in-memory objects, not what Postgres stored. T4's claim to cover "`Decimal` and `time` round-tripping through `Numeric(10, 2)` and `Time`" is false as designed, and any [T3: route tests against database] case that changes a row with Core/SQL (`update(Show)…`) instead of the ORM would read a stale attribute. | CONFIRMED (worktree probe): same-session re-select returns the identical object with `Decimal('10')`; after `db_session.expire_all()` it returns `Decimal('10.00')`. | A loader or column type that loses precision or a value passes T4 and every route test, and shows up only in the e2e job or in production. Fix: `sample_client` (and `make_client`) calls `session.expunge_all()` (or `expire_all()`) after loading, the plan says why, and T3 cases mutate via the ORM plus flush or expire afterwards. | **Fixed.** `sample_client` and `make_client` call `session.expunge_all()` after loading, with the reason; T3 cases mutate via the ORM and flush or expire (route-test fixture section). T4's claim now depends on it. |
| PR1-3 | ShowDetail event field unaddressed | should-fix | `ShowDetail.event` (`EventSummary \ | None`) is not addressed anywhere: no `Show.event` relationship in D4/step 2, no D5 rule, no test. The easy implementation always returns `null` even for a show with `event_id` set. | CONFIRMED: `schemas.py` `ShowDetail.event: EventSummary \ | None`; `models/calendar.py` `Show.event_id` FK to `event`; plan D4 lists only `Show.venue`, `Show.lineup`, `ShowArtist.artist`, `Venue.metro`. | A contract field silently goes unpopulated when the first festival show lands. Add `Show.event` (`viewonly`, `lazy="raise"`), load it in `get_show`, and a T3 case: a show with an event returns `{id, name}`, a show without returns `null`. | **Fixed.** `Show.event` added to the relationships (D4 step 2, deliverables table), loaded in `get_show`; T3 gains an event case (`{id, name}` and `null`). |
| PR1-4 | update and soft delete claim impossible | should-fix | [D10: local verification replays two captures]'s "two different captures can show an update or a soft delete" cannot happen with these captures. Reconcile only updates or removes stored shows inside the new page's covered window ([A5-K2: the soft delete and its guard]), and the two White Squirrel captures cover **August 17–22** and **October 10–14**: disjoint, so the second replay is inserts only. Also, the capture names are not unknown: they are in `labels.py`. | CONFIRMED: `agent_worker/eval/labels.py` lines 125 (`"Archives_ Events - The White Squirrel Bar.html"`, `AUGUST_CAPTURE` 2026-08-17, show dates Aug 17–22) and 149 (`"white_squirrel-2026-10-10.html"`, `OCTOBER_CAPTURE`, Oct 10–14); `reconcile.py` `removed_by_absence(... coverage ...)`, `coverage.contains(s.date)`. | Ari runs a laptop session designed to prove update and soft delete that can only show inserts, then has to fall back anyway. Either plan the fallback as the expected path, or use the method `local_test.py` already documents (line 82: replay one capture, then edit a stored show by hand with `make db-shell` to see an update or a removal). Put the real file names and `--fetched-on` dates in Verification step 2 and drop the "not visible from the cloud" line in "Unverified". | **Fixed.** Verification step 2 uses the real capture names and dates from `labels.py`, states that the two windows are disjoint (inserts only), treats update and soft delete as covered by A5's and A6's tests, and adds the hand-edit-and-re-run method from `local_test.py`. D10 and "Unverified" rewritten. |
| PR1-5 | DATABASE_URL override wording | nit | Step 7 says `DATABASE_URL` is "overridable by `E2E_DATABASE_URL` for a different Postgres host", but [D7: e2e job gets own database]'s guard refuses any host that is not local. | CONFIRMED: plan D7 vs step 7 (Playwright bullet). | Either the override is useless for its stated purpose or the guard gets loosened during the build. Say "a different local port or credentials", or define what the explicit override relaxes (as `check_test_database_url(derived=False)` does). | **Fixed.** Step 7: the override is for a different local port or credentials; the guard still demands a local host and `calendar_e2e`. |
| PR1-6 | exec reasoning wrong for webServer | nit | The "`exec` matters" reasoning is wrong. Playwright spawns `webServer.command` with `shell: true`, `detached`, and on graceful shutdown sends the signal to the **whole process group** (`process.kill(-pid, signal)`), so the shell and uvicorn both get SIGTERM with or without `exec`. | CONFIRMED in Playwright 1.64.1 (the repo's version): `lib/runner/index.js` contains `shell: true` and `process.kill(-launchedProcess.pid, signal)`. | Harmless code, but a wrong "why" comment would teach the wrong thing and send a future debugger looking in the wrong place. Keep `exec` if wanted, give the real reason (or none), and keep the `ss -ltn` check. | **Fixed.** Step 7 keeps `exec` but gives the real reason and says it is not what prevents an orphan; the `ss -ltn` check stays. Removed the wrong claim and its `notes.md` pointer. |
| PR1-7 | monkeypatch count wrong | nit | T3 says "the two that monkeypatch `data.START`"; there is one (`test_upcoming_starts_from_the_servers_today`). | CONFIRMED: `grep -n monkeypatch app/tests/test_routers.py` gives one test. | A builder hunting for a second one. | **Fixed.** T3 now says one test, by name. |
| PR1-8 | rename pass touches wrong spec files | nit | Step 1's path-rename pass touches `e2e/home.spec.ts` and `e2e/day-view.spec.ts` (both name `app/sample_data.py`), while [T6: browser suite in calendar app] and "Not doing" say the 17 specs are not edited. The `sample_data` grep also hits ten closed implementation plans and `README.md` / `.github/pull_request_template.md`, which "roughly fifteen files" doesn't decide. | CONFIRMED: `grep -rl sample_data` (31 files, listed in this review's run). | Ambiguity about which files the build may touch. Say "specs get comment-only path edits, no code", and that closed implementation plans stay as history. | **Fixed.** Step 1 lists the files the pass may touch (the two specs get comment-only edits, plus current docs) and says closed implementation plans stay as history. |
| PR1-9 | C2-T0 scan misses worker | nit | [T0: production code never imports sample world] scans only `app/`. The worker (`agent_worker/`, outside its tests and `local_test.py`) is production code too and could equally import the sample world. | PLAUSIBLE: `pyproject.toml` `testpaths = ["app", "agent_worker"]`; nothing in `agent_worker/` imports `app.testing` today (grep). | A cheap widening of a guard the plan already builds. | **Fixed.** T0 also covers `agent_worker/` outside its tests and `local_test.py`. |
| PR1-10 | async e2e database also runs migrations | nit | `e2e_database` will be an async program (it awaits `load_sample_data`) that also runs `alembic upgrade head`. Stock `migrations/env.py` calls `asyncio.run`, which fails inside a running loop. That is trap 2 in `app/testing/db.py`. | CONFIRMED by reading `app/testing/db.py` docstring point 2 and `run_alembic`. | A first-run failure the build will hit. Name the approach in step 7: reuse `run_alembic` on an injected connection, or run the migration before entering the loop. | **Fixed.** Step 7 names `run_alembic` on an injected connection for the migration. |
| PR1-11 | Python sort departs from style guide | nit | D5 sorts in Python, which departs from the style guide's "SQL-first, Pydantic-second" without saying so. `AGENTS.md` asks for deliberate departures to be cited. | CONFIRMED: `fastapi-style-guide.md` "Database — SQLAlchemy 2.0 async", "SQL-first, Pydantic-second". | A code reviewer flags it later as an anti-pattern. One clause in D5 ("departs from the style guide because …") settles it. | **Fixed.** D5's ordering row states the departure from "SQL-first, Pydantic-second" is deliberate. |
| PR1-12 | insert-only seed misses existing databases | nit | The seed is insert-only, so an existing `calendar_dev` (or any database seeded before C2) keeps Midway and Zhora after `make seed`, and the worker keeps fetching them. [D8: seed's provisional venue list] implies they "leave the list" everywhere. | CONFIRMED: `app/db/seed.py` only inserts missing venues. | A developer who doesn't run `make db-reset` sees the old venues and assumes D8 didn't land. One sentence in step 6 / `apps/api/AGENTS.md`: re-seeding doesn't remove venues, so reset. | **Fixed.** Step 6 says the seed only inserts and `make db-reset` is how an existing database gets the new list; to go into `apps/api/AGENTS.md`. |

**Rejected:** none. No row was rejected, so no finding needs Ari's attention as a disagreement; the blocker ([PR1-1: C2-T4 cannot pass for shows as written]) did change a planned generated file (`shows.json`, one-time reorder), which Ari should know before approving.

## Implementation log

### Round 1 — Claude Sonnet 5.5, October 27, 2026

**Scope:** `git diff 668cc88` on the working tree (nothing committed yet; `668cc88` is the commit the plan was approved on). Files touched, by group:
- API: `app/queries.py`, `app/clock.py`, `app/dependencies.py` (new); `app/db/session.py` (`get_db`), `app/db/models/calendar.py` (relationships), `app/db/seed.py` (venue list); the five `app/routers/*.py`; `app/sample_data.py` moved to `app/testing/sample_data.py` (+ loader, `fixture_payloads`); `app/testing/api_client.py`, `app/testing/e2e_database.py`, `app/testing/e2e_app.py` (new); `scripts/generate_fixtures.py`; `agent_worker/local_test.py`.
- API tests: `app/tests/conftest.py`, `test_clock.py`, `test_no_testing_imports.py`, `test_sample_data_loader.py`, `test_fixtures_agree.py`, `test_e2e_guards.py` (new); `test_routers.py`, `test_seed.py`, `test_health.py` (migrated); `agent_worker/tests/test_local_test_args.py` (new).
- Browser side: `playwright.config.ts`, `e2e/support/clock.ts`, `clock.test.ts`, `lib/fixtures/shows.json` (one-time reorder, generated), comment-only path edits in eight test and spec files, `turbo.json`.
- CI and docs: `.github/workflows/ci.yml` (Postgres service in the `e2e` job), `Makefile`, `AGENTS.md`, `apps/api/AGENTS.md`, `README.md`, `.github/pull_request_template.md`, `docs/dev/{api-contract,notes,conventions,alpha-build-plan,alpha-deployment-plan}.md`, `docs/arch/arch-initial.md` (§11).

**Departures from the plan, each with its reason:**
1. *Tests first was not strict for the e2e guards.* `test_e2e_guards.py` and its two modules were written in one step, so those tests were never seen red; the mutation check [C2-M10: e2e database name not guarded] (guard name changed, 5 tests fail) stands in for it. Everything else was written test-first or, for the route tests, before `queries.py` existed.
2. *Added `app/testing/api_client.py`* (the `api_client` context manager). The plan named a `make_client(session, now)` helper; this is it, as a module so tests in several files import one definition.
3. *Added a test, `test_a_two_act_match_returns_the_show_once`,* for the [K1: shows filter predicate gap] duplicate-row trap; and `test_artists_are_global_not_metro_scoped`. Neither was listed.
4. *Migrated `test_health.py` to the async client.* Not in the plan; it was the last user of `TestClient`, and the divergence row in `apps/api/AGENTS.md` could not be deleted while it remained.
5. *`turbo.json` declares `E2E_DATABASE_URL`* (eslint-plugin-turbo, `--max-warnings 0`, rejected the undeclared read in `playwright.config.ts`).
6. *`apps/api/AGENTS.md` gained a "The read API (C2)" section* (four rules a later author needs), beyond the two edits the plan names.
7. *`list_shows` does not call `.unique()`* on its result, so that the likeliest [K2: eager loads gap] mistake (a `joinedload` on the lineup) fails loudly with SQLAlchemy's "unique() must be invoked" message rather than silently working; verified.
8. *The `alpha-deployment-plan.md` §1.1 rows and C2 boxes are updated as "on the branch, not merged".* The Neon bullet, the local-verification bullet and "Done when" are untouched: they are Ari's.
9. *Not done, by design:* the dated "C2" line under Neon in `c1-env-revalidation.md` (it records what Ari finds in step 10), and any use of `/health/db`.
10. *Root `AGENTS.md` was edited and **awaits Ari's sign-off*** (plan step 9, [C2-CR1-1: AGENTS.md edit approval wording]): the generated-files path (`app/sample_data.py` -> `app/testing/sample_data.py`, two places) and the Cloud sessions paragraph (`make e2e` needs the sandbox's Postgres, no longer "needs no Postgres"). Project instructions change, so Ari approves them.

**`TODO(Ari)` gaps:** both **open**, not filled by this round.
- `C2-K1`:
  **Gloss:** shows filter predicate gap

  `app/queries.py:80` (`_apply_filters`, the OR-within / AND-across filter predicate, `EXISTS` over the lineup). Tests: `uv run pytest app/tests/test_routers.py -k "filter or artist or upcoming"`.
- `C2-K2`:
  **Gloss:** eager loads gap

  `app/queries.py:54` (`_show_loads`, the eager loads). Tests: `uv run pytest app/tests/test_routers.py` and `test_the_statement_count_does_not_grow_with_the_number_of_shows`.
Review the code as it stands; open gaps are not findings. Both placeholders raise `NotImplementedError("TODO(Ari)")`, and K2 sits on every show route, so 26 tests are red (below).

**Verification (commands and results):**
- Baseline before any change: `REQUIRE_DB=1 uv run pytest` 881 passed, 15 skipped.
- **With the gaps filled in a scratch copy** (restored byte-identically afterwards with `cp`, `grep -c 'NotImplementedError("TODO(Ari)")' app/queries.py` = 2): `pytest app/tests` 124 passed; `make e2e E2E_ARGS="--repeat-each=3"` **312 passed** (104 specs x 3) on the database-backed API with the frozen clock; `ss -ltn` showed no listener left on 8101, 8102 or 3100. The e2e job was **not** run on the final tree, because the open gaps make every show page fail; the three runs above are its evidence.
- **Final tree** (gaps open): `uv run pytest`: 915 passed, 15 skipped, **26 failed**, every one `NotImplementedError: TODO(Ari)` (checked: no other error text); `ruff`, `mypy` (117 files), `make lint`, `pnpm turbo run check-types test` (358 Vitest tests) green; `make contract-check` current; `make types` leaves `lib/api-types.ts` unchanged, `make fixtures` changes only `shows.json`, and that change is a pure reorder (same shows, same `start`/`end`; checked by sorting by id); `make designation-check BASE=668cc88` exits 0. So `make check` as a whole is red, by design, until the gaps are filled.
- Comment-only pass (paths in eight TS test and spec files): `git diff -U0` shows only comment lines changed, and TypeScript's `transpileModule` with `removeComments` gives identical output before and after for all eight; Vitest green.
- Mutations (plan table), each applied, run, reverted: [M1: removed-show filter drop breaks tests], [M2: inheritance resolved by wrong field], [M3: today from UTC date], [M4: skipped sort breaks ordering tests] (both halves), [M5: metro scope dropped from reads] (both queries), [M6: eager-load removed breaks lazy check], [M7: sample world imported from router], [M8: sequence reset skipped in loader], [M9: OR across venue ids becomes AND], M10 all turn the named test red. M6 was shown with the first-route test; the statement-count test cannot be reached by removing a load (it fails earlier under `lazy="raise"`), so its own assertion is not independently exercised.
- Verified by experiment: a `joinedload` on the lineup fails with "The unique() method must be invoked on this Result" (the K2 scaffold's stated mistake). **Not verified:** K1's stated mistake (a join on `show_artist` repeats a show per act); `test_a_two_act_match_returns_the_show_once` should catch it, but was not run against that mutation.
- Not run here (no route to them): the `e2e` job on GitHub Actions' Postgres 18 (the sandbox runs Postgres 16), anything against Neon, the laptop verification.

**Where to look hardest:**
1. `app/queries.py`: `list_months` (count semantics, [C2-D5: read rules for show queries]), `_visible_shows` (the metro scope through `Show.venue.has(...)`), and that `get_show` hides a removed show.
2. `load_sample_data` (`app/testing/sample_data.py`): the `setval` loop builds SQL from four constant table names with an f-string; the empty-database refusal; explicit ids.
3. The e2e start command in `playwright.config.ts` (`a && exec b` under Playwright's shell) and the new `e2e` job in `ci.yml`, which could only be tried locally.
4. `test_e2e_guards.py::test_the_e2e_app_will_not_start_*`: they import `app.testing.e2e_app`, whose module-level checks must raise before touching the shared `app`; if that order ever changed, the import would leave a `get_now` override behind for later tests.
5. Whether `_settle` / `expunge_all` in the tests is used everywhere a test edits a row then calls a route.

### Round 2 — Claude Sonnet 5.5, October 28, 2026 (closing the gaps and recording the hosted and laptop checks)

**Scope:** `ec0c818..HEAD`: Ari's commit `5faa62b` (the two gaps filled) and the cleanup pass that follows it; `79831e8` (the C1 doc line) and this round's doc edits. Files: `apps/api/app/queries.py`, `docs/dev/implementations/alpha/c1-env-revalidation.md`, `docs/dev/alpha-deployment-plan.md`, this plan.

**`TODO(Ari)` gaps:** both **filled by Ari** (`5faa62b`, "reviewed the key points in code"): [C2-K1: shows filter predicate gap] (`_apply_filters`) and [C2-K2: eager loads gap] (`_show_loads`) have the plan's code. The cleanup pass (`AGENTS.md`, "[fill-in] tasks", step 4) is done: the last `TODO(Ari)` markers (the module docstring and a section header) now cite `C2-K1` / `C2-K2`, the lesson comments inside the two functions are plain why-comments, and the "likeliest mistake" detail survives as a sentence of rationale (the lineup join and `.unique()`). Verified as a comment-only pass: `ast.dump` of `queries.py` before and after, docstrings stripped, is identical.

**Verification:** `make check BASE=ec0c818` exits **0**: ruff and mypy; 941 pytest passed, 15 skipped; 358 Vitest; `contract-check` current; `designation-check` clean; Playwright 104 passed on the database-backed API. This is the first run of the whole suite on the tree as it will merge.

**Hosted and laptop checks, reported by Ari (not run by the author):**
- *Neon (plan step 10):* `alembic upgrade head` ran the three migrations in order (`db2aedec0bb9`, `5e652b75cd03`, `67609c405218`); the venue query returned **four** venues; this branch's API run locally against Neon answered as expected; the password was reset and Railway's `DATABASE_URL` updated. Recorded in `c1-env-revalidation.md`.
- *Laptop replay ([D10: local verification replays two captures]):* `local_test` ran for the August and the October capture. Then two hand edits against `calendar_dev`: (1) a changed start time: on the next run the row with the edited time became `removed`, and the show with the original time from the source file was inserted as a new row; (2) a status set to `removed` by hand: the next run set that show back to `active`. Ari judged both as expected.
- *What that does and does not show.* It is the soft delete (the edited-time row was absent from the page, so it was removed) and the reactivation of a removed show listed again ([A5-D7: re-listed removed show returns its row]). A time change is a removal plus an insert, not an update, because the show's identity includes its start time ([A5-K1: composite-key match of listings to stored shows]: match on venue, date and time, never fuzzy); so an **update of a show's other fields in place** (a price, an act) was not exercised live. That case rests on A5's and A6's database tests, as the plan allows (D10).
- *The cancelled / postponed question* Ari raised again after seeing this: `removed` conflates "cancelled", "postponed" and "vanished from the page". It is already recorded as deferred ([C2-D11: cancelled shows display deferred], `arch-initial.md` section 11); nothing here changes it.

**Departures / things not done:** none new. The root `AGENTS.md` edit from round 1 (departure 10) still **awaits Ari's sign-off**, as does the status itself.

### Round 3 — Claude Sonnet 5.5, October 28, 2026 (after sign-off: typing fixes for a full dependency upgrade)

**Scope:** `app/queries.py` (three `Select[...]` annotations), `agent_worker/tests/fakes.py` (`connection_error()`), `test_graph.py` and `test_graph_audit.py` (use it), `docs/dev/notes.md`. Found when Ari ran a full local `uv lock --upgrade` (SQLAlchemy 2.0.52 -> 2.1.6, openai 2.54 -> 3.3.0) and `make typecheck` reported 15 errors.

**Cause and fix:** 13 errors were SQLAlchemy 2.1 typing `select(Show)` as `Select[Show]` where 2.0 says `Select[tuple[Show]]`; the annotations are now `Select[Any]`, accepted by both. Two were openai 3.x building its errors from `httpx2.Request`; the tests now build the error in one helper that passes the request as `Any`. Runtime was never affected (941 passed on the upgraded set before the fix).

**Verification:** locked set (the lockfile as committed) and a fully upgraded set in a throwaway worktree (removed): `ruff` clean, `mypy` clean (117 files), `pytest` 941 passed, 15 skipped, on both. The Playwright suite was not re-run: the change is type annotations and a test helper. `make designation-check BASE=668cc88` clean. The open dependabot bumps (FastAPI 0.162.0, Playwright 1.64.1, boto3) were each tried on top of the lockfile and also pass.

## Code review

### Round 1 — Claude Opus 5.5, October 27, 2026

**Scope:** Implementation log round 1: `git diff 668cc88` plus the untracked files, 52 files, `app/sample_data.py` moved to `app/testing/sample_data.py`. While this review ran, the author's session committed that tree as `dd1aa73` ("C2: the API reads from the database (scaffold …)"). I compared every file in `git diff --name-only 668cc88 dd1aa73` byte for byte against the copy I had reviewed, and all of them match, so this round covers `668cc88..dd1aa73`. The open gaps [C2-K1: shows filter predicate gap] and [C2-K2: eager loads gap] are not findings.

**Read:** `AGENTS.md` ("[fill-in] tasks", "Implementation plans", Conventions); `apps/api/AGENTS.md`; `docs/references/fastapi-style-guide.md` (Anti-patterns); this plan in full. All of the diff: `app/queries.py`, `app/clock.py`, `app/dependencies.py`, `app/db/session.py`, `app/db/models/calendar.py`, `app/db/seed.py`, the five routers, `app/testing/{sample_data,api_client,e2e_database,e2e_app}.py`, `scripts/generate_fixtures.py`, `agent_worker/local_test.py`, every new or changed test, `playwright.config.ts`, `e2e/support/clock{,.test}.ts`, `ci.yml`, `Makefile`, `turbo.json`, and the doc diffs (`AGENTS.md`, `api-contract.md`, `notes.md`, `conventions.md`, `alpha-build-plan.md`, `alpha-deployment-plan.md`, `arch-initial.md`).

**Run:** in a throwaway `git worktree` at `668cc88`, with the reviewed files copied in and checked identical (`cmp`). Its own `uv sync`, `pnpm install --offline` and a copy of `apps/api/.env`. I removed it afterwards, and `git worktree list` now shows only the main tree.
- Gaps open: `REQUIRE_DB=1 uv run pytest`: **26 failed, 915 passed, 15 skipped**. Every failure is `NotImplementedError: TODO(Ari)`, which matches the log. CONFIRMED.
- Gaps filled with the plan's exact K1/K2 code: `pytest` **941 passed, 15 skipped**; `ruff` clean; `mypy` clean (117 files); **`make check` exit 0**: lint, typecheck, 358 Vitest tests, `contract-check` current (so `make types` gives an empty diff and the fixtures are current), `designation-check`, and Playwright **104 passed** on the database-backed API. No listener was left on 8101, 8102 or 3100 afterwards (`/proc/net/tcp`; this sandbox has no `ss`) and no uvicorn or next process remained. CONFIRMED.
- K1's stated mistake, which the log marked unverified: replacing the `any()` with `join(ShowArtist).where(ShowArtist.artist_id.in_(…))` makes `test_a_two_act_match_returns_the_show_once` fail at `test_routers.py:192` (duplicate ids), and only that test. CONFIRMED.
- Statement-count test: I printed `small` and `large`. Both are **3** (metro, shows with joins, lineup selectin), so the listener is attached to the connection the routes use and the test is not vacuous today. CONFIRMED.
- `make designation-check BASE=668cc88` in the main tree: exit 0, no output. The script includes untracked files (`scripts/check_designations.py:64`). CONFIRMED.
- The main tree is untouched apart from this round and the two header lines.

**What holds up:**
- The routers keep every signature, `responses=NOT_FOUND` and 422 rule, and the OpenAPI document is unchanged.
- `queries.py` has the shape the plan promised: one `_summary`, `_inherit` with `is None`, ordering in Python with the departure stated, and `_visible_shows` as the single base for the status and metro scope.
- `current_metro`'s 503 is not declared in `responses` ([D3: contract untouched]).
- The `get_now` override exists only in `app/testing/`, and [T0: production code never imports sample world] guards it.
- The e2e guard checks the name and the local host, and `e2e_app` checks before it imports the app.
- `run_alembic` is used for the migration ([C2-PR1-10: async e2e database also runs migrations]).
- `expunge_all` / `_settle` appears after every row edit in the route tests that I traced (log item 5).
- The seed's insert order matches [D8: seed's provisional venue list]. `local_test` keeps its defaults.
- Both `TODO(Ari)` blocks have the Lesson / Code / Check form, cite the scoped `C2-K1` / `C2-K2`, and sit where the concept lives.
- Nothing matches the style guide's Anti-patterns table.

**Counts:** 0 blockers, 1 should-fix, 8 nits. **Verdict:** proceed after fixes.

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
| --- | --- | --- | --- | --- | --- | --- |
| CR1-1 | AGENTS.md edit approval wording | should-fix | Plan step 9 says the `AGENTS.md` edit is one that "the build proposes and Ari signs off, as C1 did" (it changes project instructions). The edit is in the commit, but the Implementation log lists `AGENTS.md` only among the files touched. It is not under Departures and not marked for Ari's attention. | CONFIRMED: `git diff 668cc88 dd1aa73 -- AGENTS.md` (three path and Postgres wording changes, lines 59, 306–307 and 328); plan step 9, last bullet; log "Scope" and "Departures". | Ari approves at sign-off without knowing that the project instructions changed under him, which is exactly the gate the plan set. The edits themselves look correct. Name them in the log (and the PR description) as awaiting Ari's sign-off. | **Fixed.** Departure 10 added to the Implementation log: the edits to root `AGENTS.md` (the generated-files path in two places, and the Cloud sessions paragraph on `make e2e` needing Postgres) are project instructions and **await Ari's sign-off**; also stated at the top of the handoff. Nothing else in `AGENTS.md` changed. |
| CR1-2 | stale comments in shows router | nit | Two comments in `routers/shows.py` still describe the sample-data world: the `MAX_RANGE` rationale ("Pointless against an in-memory list … once this is a real query", lines 25–30) and the "Against sample data that's a pinned constant; the real version reads the metro's local date" sentence (lines 80–82). | CONFIRMED: `grep -n` on the file. | Production code explains itself with a state that no longer exists, so a reader looks for a pinned constant. | **Fixed.** Both comments in `routers/shows.py` rewritten: `MAX_RANGE` explains the bound for a real query, and the "now" comment names `today` and the injected clock. |
| CR1-3 | api-contract still says four venues | nit | `api-contract.md:167` still says "The venues are the same four … the A1 seed script and these frontend fixtures describe one world". After D8 the seed's list differs, and [T2: loader and seed tests] / `test_seed.py` explicitly retract that claim. | CONFIRMED: `grep -n "same four" docs/dev/api-contract.md`; `test_seed.py` docstring. | A current doc contradicts the code and its own test docstring. | **Fixed.** `api-contract.md` §8 now says the fixtures' venues are the sample world's own and no longer line up with a seeded database (C2-D8). |
| CR1-4 | test comments wrong about bills | nit | Two test texts are wrong. In `test_routers.py:187`, the comment says "Show 7's bill is Jaedyn James, Tarnation and Beasthead", but that bill is show **8** (the eighth `_SHOW_ROWS` entry, offset 9), and line 193 correctly asserts `8 in ids`. In `test_routers.py:596–599`, the docstring of `test_months_are_future_facing` is garbled ("the three week-four rows (offsets 22, 23 and 24 are the 20th, 21st and 22nd... see below) and the 26th …"). | CONFIRMED: `_SHOW_ROWS` in `app/testing/sample_data.py` (rows 1–6 week one, row 7 Midway offset 7, row 8 Terminal offset 9). The count of 5 itself is right. | The "where expected values come from" text is the point of these comments. A wrong id sends the next reader to the wrong row. | **Fixed.** The comment says show 8; the `test_months_are_future_facing` docstring rewritten around the day offsets (22, 23, 24, 26, 31 -> five shows). |
| CR1-5 | statement-count test lacks size assert | nit | `test_the_statement_count_does_not_grow_with_the_number_of_shows` has no `assert small > 0`, and its docstring says "Catches mutation [C2-M6: eager-load removed breaks lazy check]", which the log admits it cannot (removing a load fails earlier under `lazy="raise"`). | CONFIRMED: `small == large == 3` today (probe above); `test_routers.py:634–672`; log "Mutations". | If the listener ever stops seeing the route's connection (a fixture change that gives the app its own connection), the test passes as 0 == 0. Add the guard, and make the docstring say what the test can catch (a loader that queries per show), not M6. | **Fixed.** `assert small > 0` added, and the docstring now says what the test adds (a per-show loader) and that a missing load is C2-M6's, caught earlier by `lazy="raise"`. Run with the gaps filled in scratch: passes. |
| CR1-6 | type ignore has no reason | nit | `load_sample_data` has `# type: ignore[union-attr]` with no reason beside it. | CONFIRMED: `app/testing/sample_data.py:413`; `apps/api/AGENTS.md` ("A `# type: ignore[code]` needs the reason beside it"). | It breaks the repo rule. The loop above it already uses `assert v is not None`, which would remove the ignore. | **Fixed.** The `type: ignore` is gone: the loop uses `assert detail is not None` with its reason beside it. |
| CR1-7 | deployment plan ticks unfinished item | nit | `alpha-deployment-plan.md:208` ticks the "Replace the bodies in `app/routers/` with queries" box (`[x]`), and its own note says the two gaps are open. Every show route raises `NotImplementedError` on this tree. | CONFIRMED: line 208 of that file; the 26 failures above. | A ticked box reads as done in a plan that tracks hosted readiness. Leave it `[ ]` with the note until Ari fills K1/K2. | **Fixed.** The box in `alpha-deployment-plan.md` is unticked, with a note that it stays open until Ari fills K1 and K2. |
| CR1-8 | notes section stale on clocks | nit | `notes.md` (the rewritten clock section and the "Browser tests (B6, C2) pin both clocks" line) still points readers to `alpha-build-plan.md`, B6, "Standing rule: the test clock". That paragraph (line 379) still says "The API's window does not follow the clock: `shows.py` starts it at `data.START`". The A1b pointer (line 155) also still ends "The routes still serve `app/sample_data.py` until C2 lands". | CONFIRMED: `grep -n` on both files. | The pointer leads to a statement that C2 made false. A dated one-line "superseded by C2, see notes.md" beside the standing rule (append-only, as `AGENTS.md` asks for that file) would close it. | **Fixed.** `alpha-build-plan.md`: a dated "superseded in part by C2" note appended to the standing-rule paragraph, pointing at `notes.md`, and the A1b pointer's last sentence updated (append-only). |
| CR1-9 | ambient DATABASE_URL in a test | nit | `test_the_e2e_app_will_not_start_on_another_database` relies on the ambient `DATABASE_URL` not naming `calendar_e2e`. If it ever does (a developer exporting the e2e URL in their shell), the import succeeds and leaves `app.dependency_overrides[get_now]` pinned for every later test in the session. | PLAUSIBLE: `test_e2e_guards.py:66–73` only sets `E2E_API_FROZEN_NOW`; `e2e_app.py` reads the already-built `settings.database_url`. | A later route test runs on a frozen clock it didn't ask for, which is a confusing, order-dependent failure. Monkeypatch `settings.database_url` to a non-e2e URL in the test, or clear the override in a `finally`. | **Fixed.** The test monkeypatches `settings.database_url` to a non-e2e URL, and an autouse fixture removes any `get_now` override and the module from `sys.modules`. Shown independent of the shell: `DATABASE_URL=…/calendar_e2e pytest app/tests/test_e2e_guards.py` gives 17 passed. |

**Rejected:** none.

**Result after the fixes (gaps still open):** `REQUIRE_DB=1 uv run pytest`: 26 failed, 915 passed, 15 skipped, every failure `NotImplementedError: TODO(Ari)`; with the gaps filled in a scratch copy (restored byte-identically, `app/queries.py` has no diff afterwards) 941 passed, 15 skipped. `ruff`, `mypy` (117 files), `make lint`, `pnpm turbo run check-types test`, `make contract-check` and `make designation-check BASE=668cc88` all green. The Playwright suite was not re-run after these fixes: they touch comments, two tests, a docstring and one loader assertion, none of it read by the browser; the reviewer ran `make check` with the plan's K1/K2 code and got exit 0 including 104 Playwright specs.
