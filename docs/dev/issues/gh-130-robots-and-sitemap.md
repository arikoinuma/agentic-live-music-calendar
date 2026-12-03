# GH-130: production has no `robots.txt` and no `sitemap.xml`

**Status:** PR open
**Date:** December 2, 2026
**Scope:** GH-130
**Sources:** GH-130 → https://github.com/arikoinuma/agentic-live-music-calendar/issues/130 (no comments); found by C11 D1 and
Step 9, `docs/dev/implementations/c11-go-live.md` (D1, Step 9(a) and 9(e), C11-PR1-8 (b) and (c))
**Tier:** T1 — a contained behavior change in one area (two new metadata routes and the pure function behind them); no
change to `app/schemas.py` or the API contract, no migration, no security design choice (a public crawl policy), and no
repo-wide convention
**Author model:** Claude Sonnet 5.5 (record, tests, code and docs, December 2, 2026; local session, branch cut from
`origin/main` so `c11-go-live` is untouched)
**Reviewer model:** Claude Opus 5.5 (code review round 1, December 2, 2026)
**Branch / PR:** `issue-gh-130-robots-and-sitemap` / [PR 131](https://github.com/arikoinuma/agentic-live-music-calendar/pull/131)

**Designations.** Review items here are bare (`CR1-2`). Outside this record they are `GH-130-CR1-2`
(`docs/dev/issues/README.md`, `docs/dev/conventions.md`). This record's own decisions are bare `D1`–`D6` inside it and
`GH-130-D1`–`GH-130-D6` everywhere else.

## Issues

### GH-130: no crawl policy and no sitemap for the public calendar

**What's wrong.** `apps/calendar/app/` has no `robots` or `sitemap` route, so the calendar publishes neither. A missing
`robots.txt` means "allow all", and `www.pebblebeats.com` has been public and crawlable since November 2, so nothing is
broken today. But C11 Step 9 attaches the real domain, which is the moment to publish a policy and a sitemap of the
`msp.` URLs (`arch-initial.md` §4: every event, venue and artist has a server-rendered detail page *so that it can be
indexed*; without a sitemap a crawler finds them only by following links).

**Evidence** (from the issue and the code): `apps/calendar/app/` holds no `robots.ts` or `sitemap.ts` (CONFIRMED by
`ls`); the only crawl signal today is the `X-Robots-Tag: noindex, nofollow` header and the layout's `robots` metadata,
both set only for non-production (`lib/site-url.ts`, `lib/proxy-handler.ts`, C4-D7).

**What "fixed" means** (the issue): a Next.js `robots` route and a `sitemap` route in `apps/calendar`, tests first, that
define three behaviors:
1. **Production with `SITE_ZONE` set:** `robots.txt` allows crawling and names the sitemap; `sitemap.xml` lists real
   `https://msp.pebblebeats.com/…` URLs (absolute URLs come from the zone, C4-D8), not merely an answer of 200.
2. **`SITE_ZONE` unset** (production's state until Step 9(d), so this ships to production in this state): C4-D8 says no
   absolute URL is emitted. The record chooses what is served instead (D2).
3. **Non-production:** a `Disallow: /` beside the existing `X-Robots-Tag` (D3).

**Not in scope.** Attaching the domain, setting `SITE_ZONE` and promoting `production` (C11 Steps 9 and "Later
promotions": Ari's, in the C11 session); the C11 plan's own text. Whether this item gates go-live is Ari's call (D1).

## Approach

**Tier T1, with the reason above.** The policy is two pure functions in a new `lib/crawl-policy.ts`, so it can be tested
as a table without a server (the repo's pattern: `request-plan.ts`, `site-url.ts`); `app/robots.ts` and `app/sitemap.ts`
are thin glue that read the site's context and the API and call them.

**Decisions.** Bare inside this record; scoped outside it.

| # | Decision | Reason |
|---|---|---|
| **D1** | **This record does not decide whether it gates go-live.** The issue and C11-D1 leave that to Ari; the plan recommends it gates (Step 9(a)), and running this record is read as him choosing to do it before Step 9. The record stays the same either way: it ships to `main`, and reaches production by C11's "Later promotions". | The code is identical under both answers; only the order of C11's steps differs. |
| **D2** | **`SITE_ZONE` unset serves a policy with no `Sitemap:` line and an empty sitemap.** `robots.txt` is still served (a production site with no zone has the same crawl policy), but it names no sitemap, and `sitemap.xml` is a valid, empty `<urlset>`. | C4-D8: with no zone there is no origin, so nothing is emitted "rather than something wrong". An empty `<urlset>` is valid XML a crawler reads as "no URLs"; a 404 would also work, but it would make this route behave differently from every other state. Production runs in this state between the promotion and Step 9(d). |
| **D3** | **Non-production serves `Disallow: /` and no sitemap, in every state.** A staging sitemap would advertise URLs that sit behind the password gate. | The issue's third behavior. The route is **not** exempted from the gate (`request-plan.ts` is untouched): on `staging` and `dev` the proxy redirects `/robots.txt` to `/gate` like every other path (as C4's own check recorded), so a crawler never reads the `Disallow`; the header and the layout's `noindex` do that work there. The `Disallow` is served on `local`, and with the gate cookie elsewhere. See "Noticed, not in scope". |
| **D4** | **Production allows everything except `/gate`.** The gate page is a "Password required" form that posts to a 404 in production (`C4-CR1-2`), so there is nothing a crawler should list. | One line of crawl policy that belongs in the file that is the crawl policy. The page itself is `C4-CR1-2`, left as it is. |
| **D5** | **The sitemap lists the three index pages (`/`, `/venues`, `/artists`), each venue (`/venue/<id>`), each artist (`/artist/<id>`) and each show in the API's default window (`/show/<id>`).** Day pages (`/day/<date>`) and past shows are left out. | Venue, artist and show pages are the ones with their own content and the `schema.org` Event JSON-LD (`arch-initial.md` §4); a day page repeats what the home page already lists. The default window is the weeks the home page opens on. It is **not** every reachable show: later months and each artist's upcoming list link further, and a crawler finds those by following links. Asking for every upcoming show is refused by the API (`upcoming` needs a venue or artist, 422; api-contract.md §2), and one call per venue is more work than the gain justifies today. (Reason rewritten after code review CR1-3.) |
| **D6** | **An API failure makes the sitemap answer 500; it does not return a shrunken list.** | A crawler retries a 5xx. A sitemap that silently dropped every venue and show during an outage would look like a deliberate change. (`robots.txt` needs no API call, so it is always up.) |
| **D7** | **A test makes every page under `app/` carry a sitemap decision** (`lib/sitemap-routes.test.ts`: listed, or the reason it is left out), with a pointer in `apps/calendar/AGENTS.md`. Added on December 3, 2026, after the first review, when Ari asked how a later page (an About page) would be remembered and chose "both". | The sitemap's path list is written by hand, so a new page would be silently missing with every check green. A written instruction alone depends on being read; the test does not. It goes slightly past the issue's text, with Ari's yes. |


**The code.**
- `lib/crawl-policy.ts`: `robotsPolicy({ env, origin })` returns Next's `MetadataRoute.Robots` shape;
  `sitemapEntries({ env, origin, venues, artists, shows })` returns `MetadataRoute.Sitemap` (a list of `{ url }`), `[]`
  when `env` is not `prod` (D3) or `origin` is null (D2). Both treat an unreadable environment (`env` null) as
  non-production, the rule everywhere else (C4-PR1-16).
- `app/robots.ts`: reads `getSiteContext()` and returns `robotsPolicy`. No API call.
- `app/sitemap.ts`: reads `getSiteContext()`; when the policy would list nothing it does not call the API at all;
  otherwise `Promise.all` of `getVenues()`, `getArtists()` and `getShows()`, then `sitemapEntries`.

**Tests first.**
- `lib/crawl-policy.test.ts` (unit, a table with literal expected values from the decisions above): robots per
  environment and zone (D2, D3, D4); the sitemap's exact URL list for a fixture (D5); empty for every non-production
  environment and for an unreadable one; empty with no origin; URLs built from the origin, never from anything else.
- `e2e/crawl-policy.spec.ts`: against the real server (`APP_ENV=local`, no zone): `/robots.txt` answers 200 as plain
  text with `Disallow: /` and no `Sitemap:` line; `/sitemap.xml` answers 200 as XML with no `<loc>`. This proves the
  route files exist, the proxy lets them through, and the metadata-route wiring works, which the unit tests cannot.
- What neither can prove (a production build with `SITE_ZONE` set, serving `msp.` URLs) is C11 Step 9(e), read with
  `curl` on the real site. It is marked **local check pending** below.

**Files.** New: `lib/crawl-policy.ts`, `lib/crawl-policy.test.ts`, `app/robots.ts`, `app/sitemap.ts`,
`e2e/crawl-policy.spec.ts`. Edited: `docs/dev/environments.md` (the C4 "Hosts" section gains what the two routes serve),
and this record.

**Noticed, not in scope.**
- On `staging` and `dev`, `/robots.txt` is behind the gate (see D3). Letting it through unauthenticated would change
  `request-plan.ts`'s order of checks (C4-K2), which is C4's design. It is not needed for the issue; suggested as its own
  task only if a crawler ever reaches a gated host.
- `/gate` is still an indexable page in production (`C4-CR1-2`); D4 only keeps crawlers from being sent to it.

## Plan review

(T1: skipped, no plan review.)

## Implementation log

### Round 1

- **Scope:** diff base `e1469f3b56742a79ddb2b79c38a3d238266541fb` (`origin/main`), uncommitted working tree on
  `issue-gh-130-robots-and-sitemap` until the commit in step 7. Files: new `apps/calendar/lib/crawl-policy.ts`,
  `apps/calendar/lib/crawl-policy.test.ts`, `apps/calendar/app/robots.ts`, `apps/calendar/app/sitemap.ts`,
  `apps/calendar/e2e/crawl-policy.spec.ts`, this record; edited `docs/dev/environments.md` (one paragraph under C4's
  "Hosts" section).
- **Per issue (GH-130):** the two routes and the pure policy behind them, as the Approach says (D1 to D6). **Failed first:**
  `lib/crawl-policy.test.ts` failed with the module missing (vitest: no tests, import of `./crawl-policy` unresolved), and
  `e2e/crawl-policy.spec.ts` failed both tests with the routes moved aside (`/robots.txt` and `/sitemap.xml` answered 404).
  **Passes now:** 13 unit tests; the 2 e2e tests (`make e2e E2E_ARGS="e2e/crawl-policy.spec.ts"`, 2 passed).
- **Departures from the approach**, each with its reason:
  1. **A third exported function, `sitemapIsEmpty`.** The Approach says `app/sitemap.ts` skips the API when the answer is
     known to be empty; sharing that condition between the glue and `sitemapEntries` keeps one definition of "empty"
     (non-production, or no origin) instead of two copies that could drift.
  2. **`robotsPolicy` uses `isNoindex(env)` from `lib/site-url.ts`** rather than its own `env !== "prod"`, so the rule
     "who is kept out of search" has one definition (C4-D7).
- **Verification:**
  - `pnpm check-types` and `pnpm lint` in `apps/calendar`: clean.
  - `make check`: see the line added at the end of this round.
  - `make designation-check BASE=e1469f3`: see the same line.
  - The first `next build` of each `make e2e` run stopped with a `SecurityFatalError` from the installed Next 16.4.1
    ("affected by a known security vulnerability"; it recommends `next upgrade --agent=security`) and passed on an
    immediate retry of the same command. Not caused by this change; recorded because it reappears on every build.
  - **Local check pending (C11 Step 9(e)):** the production-with-a-zone behavior is proven by the unit tests only. Nothing
    here has run `APP_ENV=prod` with `SITE_ZONE` set against a real API. On the real site after the promotion and Step 9(d):
    `curl -s https://msp.pebblebeats.com/robots.txt` must name `https://msp.pebblebeats.com/sitemap.xml`, and
    `curl -s https://msp.pebblebeats.com/sitemap.xml` must contain `<loc>https://msp.pebblebeats.com/venue/…</loc>` lines.
- **Where to look hardest:** (1) `app/sitemap.ts`, the one piece of glue with no test of its non-empty path: the `.venues`,
  `.artists`, `.shows` property names are checked only by the type checker. (2) D5's choice to list shows from the API's
  default window: is that the right set, or does a crawler want more? (3) D3's decision to leave `request-plan.ts`
  alone, so `/robots.txt` stays behind the gate on `staging` and `dev`. (4) Whether `Disallow: /gate` (D4) belongs in
  this change.

**Verification results (added after the log above).** `make check`: **passes** (exit 0; 1813 pytest, 644 Vitest, 113
Playwright, designation check included). `make designation-check BASE=e1469f3`: exit 0. It took three runs: the first
failed only at the designation check (26 bare `D<n>` and one `CR1-2` in the new code comments, since scoped; comments
only), the second stopped at the e2e build on the Next.js `SecurityFatalError` above, the third passed.

### Round 2

- **Scope:** the commit that adds this round, on top of `6ad2f7a` and the record's PR-link commit. Files: new
  `apps/calendar/lib/sitemap-routes.test.ts`; edited `apps/calendar/AGENTS.md` (one bullet), one comment line in
  `apps/calendar/lib/crawl-policy.ts`, this record. No change to what either route serves.
- **Per issue (GH-130):** D7, the guard. **Failed first:** with a throwaway `app/about/page.tsx` the one-row-per-page test
  failed; with `/venues` removed from `sitemapEntries` the `/venues` row failed. Both changes were then undone; 11 pass.
- **Departures from the approach:** D7 itself is an addition to it, made on Ari's request.
- **Verification:** `pnpm check-types` and `pnpm lint` clean; `make check` exit 0 (1813 pytest, 661 Vitest in 40 files, 113
  Playwright, contract and designation checks); `make designation-check BASE=e1469f3` exit 0. One earlier attempt
  stopped at the e2e build on the Next.js `SecurityFatalError` and passed when rerun.
- **Not reviewed by a second model.** `AGENTS.md` allows one review round per run, so this addition has not been through
  `plan-reviewer`; Ari decides whether it should.
- **Where to look hardest:** the route walk in `pageRoutes` (route groups and `_private` folders are handled but no such
  folder exists today, so those two lines are untested); a catch-all segment (`[...x]`) would not match digits and would
  need `matcher` widened.

## Code review

### Round 1

**Scope.** Implementation log Round 1: the uncommitted working tree on `issue-gh-130-robots-and-sitemap` against diff base
`e1469f3b56742a79ddb2b79c38a3d238266541fb`. That is the edited `docs/dev/environments.md` plus the untracked
`apps/calendar/lib/crawl-policy.ts`, `lib/crawl-policy.test.ts`, `app/robots.ts`, `app/sitemap.ts`,
`e2e/crawl-policy.spec.ts` and this record.

**What was checked and how.**
- Read `AGENTS.md`, `docs/dev/issues/README.md`, `docs/references/nextjs-style-guide.md` (the metadata-route notes and the
  Anti-patterns table), and the code the change leans on: `lib/site-url.ts`, `lib/site-context.ts`, `lib/site-config.ts`,
  `lib/app-env.ts`, `lib/request-plan.ts`, `proxy.ts`, `lib/api.ts` and `app/page.tsx`. Checked against
  `docs/dev/api-contract.md` §2 (the default window and `upcoming`) and the C4 "Hosts" section of `docs/dev/environments.md`.
  No Anti-patterns row applies: `headers()` is awaited (inside `getSiteContext`), there is no `"use cache"`, and there is no
  new proxy matcher.
- **Tier.** T1 holds. The change makes no contract, schema or migration change, and a public crawl policy is not a
  security design choice. The go-live gating question is left to Ari (D1), so the record does not decide anything that is
  his.
- `make check` (run from the main tree): lint, typecheck, 1813 pytest, 644 Vitest, contract-check and designation-check
  all passed. The e2e stage stopped at `next build` on the Next.js `SecurityFatalError` advisory. No upgrade was run.
  Running `make e2e` again passed: **113 passed**, including both `crawl-policy.spec.ts` tests. CONFIRMED.
- `make designation-check BASE=e1469f3b56742a79ddb2b79c38a3d238266541fb`: exit 0. The script includes untracked files
  (`scripts/check_designations.py:65`), so the new files were scanned. CONFIRMED.
- **Experiment in a throwaway `git worktree`** (since removed) at the diff base, with the five new files copied in.
  `next build` lists `/robots.txt` and `/sitemap.xml` as `ƒ (Dynamic)`, so the claim in `robots.ts` that reading the
  headers keeps the routes dynamic is true. I then ran `next start` four ways, with a small Python server serving
  `lib/fixtures/{venues,artists,shows,metro}.json` as the API:
  - `APP_ENV=prod SITE_ZONE=pebblebeats.com`: `robots.txt` is `User-Agent: *` / `Allow: /` / `Disallow: /gate` /
    `Sitemap: https://msp.pebblebeats.com/sitemap.xml`. `sitemap.xml` returns 200 `application/xml` with 42 `<loc>`
    entries (3 index pages, 4 venues, 10 artists, 25 shows), all on `https://msp.pebblebeats.com`. The fake API logged one
    plain `GET /shows` (no query). The canonicals of `/venues`, `/artists`, `/venue/2` and `/artist/9` match their
    sitemap URLs.
  - `APP_ENV=prod`, no zone, the API pointed at a dead port: `robots.txt` has the same rules and no `Sitemap:` line.
    `sitemap.xml` returns 200 with an empty `<urlset>`, so it made no API call (D2 and the skip branch).
  - `APP_ENV=prod SITE_ZONE=…`, the API at a dead port: `sitemap.xml` returns **500** and the log shows
    `ApiError: Could not reach the API` (D6). `robots.txt` still returns 200.
  - `APP_ENV=staging` with a zone and a password: both routes return `307` to `/gate?next=…` with
    `X-Robots-Tag: noindex, nofollow`, as D3 and the environments.md paragraph say.

  All CONFIRMED. This is not C11 Step 9(e): it ran against fixtures on `localhost`, not the real site. The record is right
  to keep that item **local check pending**.
- **On the log's "where to look hardest":** (1) The property names in the glue are right (CONFIRMED above), but nothing
  automated pins them: CR1-2. (2) The D5 window: CR1-3. (3) Leaving `request-plan.ts` alone is right. Exempting
  `/robots.txt` from the gate would reorder C4-K2 for a file no crawler can reach on a gated host anyway. No finding.
  (4) `Disallow: /gate` belongs here and also covers `/gate/enter` by prefix. No finding.

**Counts:** 0 blocker, 3 should-fix, 3 nit. **Verdict: proceed after fixes.**

| # | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|
| CR1-1 | should-fix | The e2e robots test can't tell D3's non-production policy from production's no-zone policy (D2). `toContain("Disallow: /")` also matches `Disallow: /gate`. Fix: assert the whole line (`toMatch(/^Disallow: \/$/m)`) and add `not.toContain("Allow:")` and `not.toContain("/gate")`. (`"Disallow:"` does not contain the capitalised `"Allow:"`.) | `e2e/crawl-policy.spec.ts:19-21`. The prod no-zone server above served exactly `User-Agent: *` / `Allow: /` / `Disallow: /gate`, with no `Sitemap:`. That body passes all three of the test's body assertions. CONFIRMED | The e2e test is the only check of the wiring. If `app/robots.ts` passed the wrong `env` (a hard-coded `"prod"`, or `slug` in place of `env`), the local stack would serve an allow-all policy and this test would stay green. || **Fixed.** `e2e/crawl-policy.spec.ts` now matches the whole line (`/^Disallow: \/$/m`) and refuses `Allow:`, `/gate` and `Sitemap:`. Shown on the two bodies: the old assertions pass production's no-zone policy, the new ones reject it and accept the local one. |
| CR1-2 | should-fix | Nothing automated tests `app/sitemap.ts`: not its non-empty path, not the skip-the-API branch, not D6. The README requires a test that would have failed before the fix for each behavior change, and D6 and D5's wiring have none. The behavior is correct today (see the experiment). Suggested fix: an `app/sitemap.test.ts` that uses `vi.mock` on `@/lib/site-context` and `@/lib/api` (the repo already uses this pattern, `lib/gate-enter.test.ts:14`). It would prove three things: (a) with prod and an origin, the URLs come from `venues.venues`, `artists.artists` and `shows.shows`; (b) on an empty answer, none of the getters is called; (c) when a getter rejects, `sitemap()` rejects (D6). | `app/sitemap.ts:22-26`. Implementation log "Where to look hardest" (1) names this gap. `pnpm check-types` cannot catch a swap between `venues.venues` and `artists.artists` once both are mapped to `{ id }`. PLAUSIBLE for the swap. CONFIRMED that no test imports `app/sitemap`. | A later edit could wrap the `Promise.all` in a `try` and return `[]` "to be safe", which silently reverses D6. It could also swap two envelopes, or drop the `sitemapIsEmpty` early return so every gated or zone-less request calls the API. Each change would pass `make check`. || **Fixed.** New `app/sitemap.test.ts` (6 cases, `vi.mock` of the site context and the three getters): each answer lands under its own path with `getShows()` called with no argument; empty and no API call outside production or with no zone; a failing getter fails the route. Against a deliberately broken `sitemap.ts` (two answers swapped, the shows error swallowed, the early return removed) 4 of the 6 fail; all 6 pass restored. |
| CR1-3 | should-fix | D5's stated reason is not accurate. `sitemap.ts` (and the record's D5) says that the default window is "the same window the home page shows, so the sitemap lists what a visitor can reach". But visitors reach shows past four weeks from the home page's month dropdown and from each artist page's `upcoming` list. Those show pages exist and get linked, but the sitemap leaves them out. Do one of two things. Switch to `getShows({ upcoming: true })` ("every show from the server's today on, with no upper limit", which still drops past shows). Or keep four weeks and rewrite the rationale in `app/sitemap.ts:6-8`, D5 and `environments.md` to give the real reason (size, freshness). | `app/sitemap.ts:6-8, 25`. `app/page.tsx:57,76` (months from `getCalendarMonths`). `app/artist/[id]/page.tsx:43` (`upcoming: true`). `api-contract.md` lines 44-46. CONFIRMED by reading. | A code comment that gives a false reason, in a codebase that exists to teach its reasons. A reader who trusts it would believe the sitemap already covers every show a visitor can reach. For a show calendar, the pages most worth indexing early are the ones more than four weeks out. || **Fixed** by keeping the four-week window and giving the true reason in `app/sitemap.ts`, D5 and `environments.md`. The suggested `getShows({ upcoming: true })` was not taken: the API refuses `upcoming` with neither `venue_id` nor `artist_id` (422, `api-contract.md` §2), so that call would have made the sitemap answer 500. |
| CR1-4 | nit | The new `environments.md` paragraph sits between the proxy-order paragraph and the three bullets about the gate and the production zone ("The gate is a courtesy…", "Attaching a domain…", "`msp.pebblebeats.com` and a production zone wait for C11"). Those bullets now read as notes on `robots.txt`. Move the paragraph to after the bullets. It also depends on the last bullet's "Production keeps no `SITE_ZONE` until C11". | `docs/dev/environments.md:286-294` and the bullets at 296-302. CONFIRMED | A reader skimming the C4 section loses the link between the gate bullets and the gate paragraph they qualify. || **Fixed.** The paragraph moved below the gate and production-zone bullets, just before "As built". |
| CR1-5 | nit | C4's review item is written twice over in one place and bare in another. `crawl-policy.ts:34` says "C4's `C4-CR1-2`", a leftover from the scoping sweep. The record's D4 (line 58, twice) and "Noticed, not in scope" (line 89) write C4's item as bare `CR1-2`. Inside this record a bare `CR1-2` means *this* record's item, which this round has now created (CR1-2 above). Write `C4-CR1-2` in the record and drop "C4's" in the code comment. | The lines named. The README's "Designations inside a record" section. CONFIRMED | Someone searching this record for `CR1-2` lands on an unrelated sitemap-test finding. || **Fixed.** The record's D4 and "Noticed, not in scope" and the comment in `crawl-policy.ts` now write `C4-CR1-2`, without "C4's". |
| CR1-6 | nit | Scoping the IDs pushed several comment lines past the ~120-column wrap their neighbours keep: `crawl-policy.ts:19` (149 characters), `:45` (140), `crawl-policy.test.ts:6` (148), plus a handful at 121-123. Rewrap. This is comment-only, so check it the way a comment-only pass is checked. | `awk 'length > 120'` over the five files. CONFIRMED. (Prettier isn't enforced here: 50 files already fail `prettier --check`, so this is about style only.) | Cosmetic. || **Fixed.** The long comment lines in the new files are rewrapped to 120; `awk 'length > 120'` over them prints nothing. |

**Rejected:** none. (CR1-3's first suggested fix was not usable, for the reason in its row; the finding itself was accepted.)

**After the fixes:** `make check` passes (exit 0): 1813 pytest, 650 Vitest (39 files), 113 Playwright, contract and
designation checks included. `make designation-check BASE=e1469f3`: exit 0. One earlier attempt stopped at the e2e build
on the Next.js `SecurityFatalError` advisory and passed when rerun. No second review round: the fixes are tests, comments
and docs, with no change to what either route serves. **Local check still pending:** C11 Step 9(e) on the real site.
