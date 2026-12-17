# GH-130: production has no `robots.txt` and no `sitemap.xml`

**Status:** PR open
**Date:** December 2, 2026
**Scope:** GH-130
**Sources:** GH-130 → https://github.com/arikoinuma/agentic-live-music-calendar/issues/130 (no comments); found by C11 [D1: Whether this record gates go-live, which the issue leaves to Ari] and
Step 9, `docs/dev/implementations/alpha/c11-go-live.md` (D1, Step 9(a) and 9(e), [C11-PR1-8: resolve-issue hand-offs under-scoped] (b) and (c))
**Tier:** T1 — a contained behavior change in one area (two new metadata routes and the pure function behind them); no
change to `app/schemas.py` or the API contract, no migration, no security design choice (a public crawl policy), and no
repo-wide convention
**Author model:** Claude Sonnet 5.5 (record, tests, code and docs, December 2, 2026; the page guard and the review fixes, December 3, 2026; local session, branch cut from
`origin/main` so `c11-go-live` is untouched)
**Reviewer model:** Claude Opus 5.5 (code review round 1, December 2, 2026; code review round 2, December 3, 2026)
**Branch / PR:** `issue-gh-130-robots-and-sitemap` / [PR 131](https://github.com/arikoinuma/agentic-live-music-calendar/pull/131)

**Designations.** Review items here are bare ([CR1-2: Nothing automated tests the sitemap's non-empty path, skip branch or GH-130-D6]). Outside this record they are `GH-130-CR1-2`
(`docs/dev/issues/README.md`, `docs/dev/conventions.md`). This record's own decisions are bare `D1`–[D8: Production also disallows /health] inside it and
`GH-130-D1`–`GH-130-D8` everywhere else.

## Issues

### GH-130: no crawl policy and no sitemap for the public calendar

**What's wrong.** `apps/calendar/app/` has no `robots` or `sitemap` route, so the calendar publishes neither. A missing
`robots.txt` means "allow all", and `www.pebblebeats.com` has been public and crawlable since November 2, so nothing is
broken today. But C11 Step 9 attaches the real domain, which is the moment to publish a policy and a sitemap of the
`msp.` URLs (`arch-initial.md` §4: every event, venue and artist has a server-rendered detail page *so that it can be
indexed*; without a sitemap a crawler finds them only by following links).

**Evidence** (from the issue and the code): `apps/calendar/app/` holds no `robots.ts` or `sitemap.ts` (CONFIRMED by
`ls`); the only crawl signal today is the `X-Robots-Tag: noindex, nofollow` header and the layout's `robots` metadata,
both set only for non-production (`lib/site-url.ts`, `lib/proxy-handler.ts`, [C4-D7: noindex header on responses]).

**What "fixed" means** (the issue): a Next.js `robots` route and a `sitemap` route in `apps/calendar`, tests first, that
define three behaviors:
1. **Production with `SITE_ZONE` set:** `robots.txt` allows crawling and names the sitemap; `sitemap.xml` lists real
   `https://msp.pebblebeats.com/…` URLs (absolute URLs come from the zone, [C4-D8: canonical URLs from configuration]), not merely an answer of 200.
2. **`SITE_ZONE` unset** (production's state until Step 9(d), so this ships to production in this state): C4-D8 says no
   absolute URL is emitted. The record chooses what is served instead ([D2: SITE_ZONE unset serves a policy with no Sitemap line]).
3. **Non-production:** a `Disallow: /` beside the existing `X-Robots-Tag` ([D3: Non-production serves Disallow: / and no sitemap, in every state]).

**Not in scope.** Attaching the domain, setting `SITE_ZONE` and promoting `production` (C11 Steps 9 and "Later
promotions": Ari's, in the C11 session); the C11 plan's own text. Whether this item gates go-live is Ari's call ([D1: Whether this record gates go-live, which the issue leaves to Ari]).

## Approach

**Tier T1, with the reason above.** The policy is two pure functions in a new `lib/crawl-policy.ts`, so it can be tested
as a table without a server (the repo's pattern: `request-plan.ts`, `site-url.ts`); `app/robots.ts` and `app/sitemap.ts`
are thin glue that read the site's context and the API and call them.

**Decisions.** Bare inside this record; scoped outside it.

| # | Gloss | Decision | Reason |
| --- | --- | --- | --- |
| **D1** | Whether this record gates go-live, which the issue leaves to Ari | **This record does not decide whether it gates go-live.** The issue and [C11-D1: what C11 builds] leave that to Ari; the plan recommends it gates (Step 9(a)), and running this record is read as him choosing to do it before Step 9. The record stays the same either way: it ships to `main`, and reaches production by C11's "Later promotions". | The code is identical under both answers; only the order of C11's steps differs. |
| **D2** | SITE_ZONE unset serves a policy with no Sitemap line | **`SITE_ZONE` unset serves a policy with no `Sitemap:` line and an empty sitemap.** `robots.txt` is still served (a production site with no zone has the same crawl policy), but it names no sitemap, and `sitemap.xml` is a valid, empty `<urlset>`. | [C4-D8: canonical URLs from configuration]: with no zone there is no origin, so nothing is emitted "rather than something wrong". An empty `<urlset>` is valid XML a crawler reads as "no URLs"; a 404 would also work, but it would make this route behave differently from every other state. Production runs in this state between the promotion and Step 9(d). |
| **D3** | Non-production serves Disallow: / and no sitemap, in every state | **Non-production serves `Disallow: /` and no sitemap, in every state.** A staging sitemap would advertise URLs that sit behind the password gate. | The issue's third behavior. The route is **not** exempted from the gate (`request-plan.ts` is untouched): on `staging` and `dev` the proxy redirects `/robots.txt` to `/gate` like every other path (as C4's own check recorded), so a crawler never reads the `Disallow`; the header and the layout's `noindex` do that work there. The `Disallow` is served on `local`, and with the gate cookie elsewhere. See "Noticed, not in scope". |
| **D4** | Production allows everything except /gate | **Production allows everything except `/gate`.** The gate page is a "Password required" form that posts to a 404 in production ([C4-CR1-2: gate page indexable in production]), so there is nothing a crawler should list. | One line of crawl policy that belongs in the file that is the crawl policy. The page itself is `C4-CR1-2`, left as it is. |
| **D5** | What the sitemap lists, and what it leaves out | **The sitemap lists the three index pages (`/`, `/venues`, `/artists`), each venue (`/venue/<id>`), each artist (`/artist/<id>`) and each show in the API's default window (`/show/<id>`).** Day pages (`/day/<date>`) and past shows are left out. | Venue, artist and show pages are the ones with their own content and the `schema.org` Event JSON-LD (`arch-initial.md` §4); a day page repeats what the home page already lists. The default window is the weeks the home page opens on. It is **not** every reachable show: later months and each artist's upcoming list link further, and a crawler finds those by following links. Asking for every upcoming show is refused by the API (`upcoming` needs a venue or artist, 422; api-contract.md §2), and one call per venue is more work than the gain justifies today. (Reason rewritten after code review [CR1-3: GH-130-D5's stated reason for the default window is not accurate].) |
| **D6** | An API failure makes the sitemap answer 500, not a shrunken list | **An API failure makes the sitemap answer 500; it does not return a shrunken list.** | A crawler retries a 5xx. A sitemap that silently dropped every venue and show during an outage would look like a deliberate change. (`robots.txt` needs no API call, so it is always up.) |
| **D7** | Every page under app/ carries a sitemap decision, enforced by a test | **A test makes every page under `app/` carry a sitemap decision** (`lib/sitemap-routes.test.ts`: listed, or the reason it is left out), with a pointer in `apps/calendar/AGENTS.md`. Added on December 3, 2026, after the first review, when Ari asked how a later page (an About page) would be remembered and chose "both". | The sitemap's path list is written by hand, so a new page would be silently missing with every check green. A written instruction alone depends on being read; the test does not. It goes slightly past the issue's text, with Ari's yes. |
| **D8** | Production also disallows /health | **Production also disallows `/health`.** Added on December 3, 2026 at Ari's request, after code review [CR2-3: The /health reason reads as if the page is kept out of search] showed the status page was crawlable. It extends [D4: Production allows everything except /gate], which names `/gate` alone. | `/health` is diagnostics, linked from every footer. `Disallow` stops it being fetched. It does not guarantee the bare address never appears in results; that would take `noindex` on the page, which a crawler only sees if it is allowed to fetch it, so the two do not combine. |


**The code.**
- `lib/crawl-policy.ts`: `robotsPolicy({ env, origin })` returns Next's `MetadataRoute.Robots` shape;
  `sitemapEntries({ env, origin, venues, artists, shows })` returns `MetadataRoute.Sitemap` (a list of `{ url }`), `[]`
  when `env` is not `prod` ([D3: Non-production serves Disallow: / and no sitemap, in every state]) or `origin` is null ([D2: SITE_ZONE unset serves a policy with no Sitemap line]). Both treat an unreadable environment (`env` null) as
  non-production, the rule everywhere else ([C4-PR1-16: metadata details for step 2.4]).
- `app/robots.ts`: reads `getSiteContext()` and returns `robotsPolicy`. No API call.
- `app/sitemap.ts`: reads `getSiteContext()`; when the policy would list nothing it does not call the API at all;
  otherwise `Promise.all` of `getVenues()`, `getArtists()` and `getShows()`, then `sitemapEntries`.

**Tests first.**
- `lib/crawl-policy.test.ts` (unit, a table with literal expected values from the decisions above): robots per
  environment and zone (D2, D3, D4); the sitemap's exact URL list for a fixture ([D5: What the sitemap lists, and what it leaves out]); empty for every non-production
  environment and for an unreadable one; empty with no origin; URLs built from the origin, never from anything else.
- `e2e/crawl-policy.spec.ts`: against the real server (`APP_ENV=local`, no zone): `/robots.txt` answers 200 as plain
  text with `Disallow: /` and no `Sitemap:` line; `/sitemap.xml` answers 200 as XML with no `<loc>`. This proves the
  route files exist, the proxy lets them through, and the metadata-route wiring works, which the unit tests cannot.
- What neither can prove (a production build with `SITE_ZONE` set, serving `msp.` URLs) is C11 Step 9(e), read with
  `curl` on the real site. It is marked **local check pending** below.

**Files.** New: `lib/crawl-policy.ts`, `lib/crawl-policy.test.ts`, `app/robots.ts`, `app/sitemap.ts`,
`e2e/crawl-policy.spec.ts`, and, from the review and [D7: Every page under app/ carries a sitemap decision, enforced by a test], `app/sitemap.test.ts` and `lib/sitemap-routes.test.ts`. Edited:
`docs/dev/environments.md` (the C4 "Hosts" section gains what the two routes serve), `apps/calendar/AGENTS.md` (the D7
bullet) and this record.

**Noticed, not in scope.**
- On `staging` and `dev`, `/robots.txt` is behind the gate (see D3). Letting it through unauthenticated would change
  `request-plan.ts`'s order of checks ([C4-K2: proxy decision order]), which is C4's design. It is not needed for the issue; suggested as its own
  task only if a crawler ever reaches a gated host.
- `/gate` is still an indexable page in production ([C4-CR1-2: gate page indexable in production]); D4 only keeps crawlers from being sent to it.

## Plan review

(T1: skipped, no plan review.)

## Implementation log

### Round 1

- **Scope:** diff base `e1469f3b56742a79ddb2b79c38a3d238266541fb` (`origin/main`), uncommitted working tree on
  `issue-gh-130-robots-and-sitemap` until the commit in step 7. Files: new `apps/calendar/lib/crawl-policy.ts`,
  `apps/calendar/lib/crawl-policy.test.ts`, `apps/calendar/app/robots.ts`, `apps/calendar/app/sitemap.ts`,
  `apps/calendar/e2e/crawl-policy.spec.ts`, this record; edited `docs/dev/environments.md` (one paragraph under C4's
  "Hosts" section).
- **Per issue (GH-130):** the two routes and the pure policy behind them, as the Approach says ([D1: Whether this record gates go-live, which the issue leaves to Ari] to [D6: An API failure makes the sitemap answer 500, not a shrunken list]). **Failed first:**
  `lib/crawl-policy.test.ts` failed with the module missing (vitest: no tests, import of `./crawl-policy` unresolved), and
  `e2e/crawl-policy.spec.ts` failed both tests with the routes moved aside (`/robots.txt` and `/sitemap.xml` answered 404).
  **Passes now:** 13 unit tests; the 2 e2e tests (`make e2e E2E_ARGS="e2e/crawl-policy.spec.ts"`, 2 passed).
- **Departures from the approach**, each with its reason:
  1. **A third exported function, `sitemapIsEmpty`.** The Approach says `app/sitemap.ts` skips the API when the answer is
     known to be empty; sharing that condition between the glue and `sitemapEntries` keeps one definition of "empty"
     (non-production, or no origin) instead of two copies that could drift.
  2. **`robotsPolicy` uses `isNoindex(env)` from `lib/site-url.ts`** rather than its own `env !== "prod"`, so the rule
     "who is kept out of search" has one definition ([C4-D7: noindex header on responses]).
- **Verification:**
  - `pnpm check-types` and `pnpm lint` in `apps/calendar`: clean.
  - `make check`: see the line added at the end of this round.
  - `make designation-check BASE=e1469f3`: see the same line.
  - The first `next build` of each `make e2e` run stopped with a `SecurityFatalError` from the installed Next 16.4.1
    ("affected by a known security vulnerability"; it recommends `next upgrade --agent=security`) and passed on an
    immediate retry of the same command. Not caused by this change; recorded because it reappears on every build.
  - **Local check skipped; proven on the live site instead (C11 Step 9(e), December 3, 2026; `docs/dev/implementations/alpha/c11-go-live.md`, Implementation log, row 9(e)).**
    At the time of this record, the production-with-a-zone behavior was proven by the unit tests only: nothing here had
    run `APP_ENV=prod` with `SITE_ZONE` set against a real API, and a local run was planned. It was skipped because the
    real site gave a stronger proof: after the promotion and Step 9(d),
    `curl -s https://msp.pebblebeats.com/robots.txt` names `https://msp.pebblebeats.com/sitemap.xml`, and
    `curl -s https://msp.pebblebeats.com/sitemap.xml` lists 285 `msp.` URLs (row 9(e)).
- **Where to look hardest:** (1) `app/sitemap.ts`, the one piece of glue with no test of its non-empty path: the `.venues`,
  `.artists`, `.shows` property names are checked only by the type checker. (2) [D5: What the sitemap lists, and what it leaves out]'s choice to list shows from the API's
  default window: is that the right set, or does a crawler want more? (3) [D3: Non-production serves Disallow: / and no sitemap, in every state]'s decision to leave `request-plan.ts`
  alone, so `/robots.txt` stays behind the gate on `staging` and `dev`. (4) Whether `Disallow: /gate` ([D4: Production allows everything except /gate]) belongs in
  this change.

**Verification results (added after the log above).** `make check`: **passes** (exit 0; 1813 pytest, 644 Vitest, 113
Playwright, designation check included). `make designation-check BASE=e1469f3`: exit 0. It took three runs: the first
failed only at the designation check (26 bare `D<n>` and one [CR1-2: Nothing automated tests the sitemap's non-empty path, skip branch or GH-130-D6] in the new code comments, since scoped; comments
only), the second stopped at the e2e build on the Next.js `SecurityFatalError` above, the third passed.

### Round 2

- **Scope:** the commit that adds this round, on top of `6ad2f7a` and the record's PR-link commit. Files: new
  `apps/calendar/lib/sitemap-routes.test.ts`; edited `apps/calendar/AGENTS.md` (one bullet), one comment line in
  `apps/calendar/lib/crawl-policy.ts`, this record. No change to what either route serves.
- **Per issue (GH-130):** [D7: Every page under app/ carries a sitemap decision, enforced by a test], the guard. **Failed first:** with a throwaway `app/about/page.tsx` the one-row-per-page test
  failed; with `/venues` removed from `sitemapEntries` the `/venues` row failed. Both changes were then undone; 11 pass.
- **Departures from the approach:** D7 itself is an addition to it, made on Ari's request.
- **Verification:** `pnpm check-types` and `pnpm lint` clean; `make check` exit 0 (1813 pytest, 661 Vitest in 40 files, 113
  Playwright, contract and designation checks); `make designation-check BASE=e1469f3` exit 0. One earlier attempt
  stopped at the e2e build on the Next.js `SecurityFatalError` and passed when rerun.
- **Review:** one round per run is the default, so this addition was left unreviewed until Ari asked for the second round
  (code review Round 2).
- **Where to look hardest:** the route walk in `pageRoutes` (route groups and `_private` folders are handled but no such
  folder exists today, so those two lines are untested); a catch-all segment (`[...x]`) would not match digits and would
  need `matcher` widened.

### Round 3

- **Scope:** the commit that adds this round, on top of `3247391`. Files: `lib/crawl-policy.ts` (one more path),
  `lib/crawl-policy.test.ts`, the `/health` row's reason in `lib/sitemap-routes.test.ts`, `docs/dev/environments.md`,
  this record.
- **Per issue (GH-130):** [D8: Production also disallows /health]. **Failed first:** the two production-policy tests, with `/health` added to the expected
  list and the code unchanged (2 failed, 11 passed).
- **Departures from the approach:** D8 is an addition, on Ari's request.
- **Verification:** `make check` exit 0 (1813 pytest, 662 Vitest in 40 files, 113 Playwright, contract and designation
  checks); `make designation-check BASE=e1469f3` exit 0. One attempt stopped at the e2e build on the Next.js
  `SecurityFatalError` and passed when rerun. C11 Step 9(e) should also show `Disallow: /health`.
- **Not reviewed by a second model:** a one-path change to the list both reviews read. Ari decides whether it should be.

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
  security design choice. The go-live gating question is left to Ari ([D1: Whether this record gates go-live, which the issue leaves to Ari]), so the record does not decide anything that is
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
    `sitemap.xml` returns 200 with an empty `<urlset>`, so it made no API call ([D2: SITE_ZONE unset serves a policy with no Sitemap line] and the skip branch).
  - `APP_ENV=prod SITE_ZONE=…`, the API at a dead port: `sitemap.xml` returns **500** and the log shows
    `ApiError: Could not reach the API` ([D6: An API failure makes the sitemap answer 500, not a shrunken list]). `robots.txt` still returns 200.
  - `APP_ENV=staging` with a zone and a password: both routes return `307` to `/gate?next=…` with
    `X-Robots-Tag: noindex, nofollow`, as [D3: Non-production serves Disallow: / and no sitemap, in every state] and the environments.md paragraph say.

  All CONFIRMED. This is not C11 Step 9(e): it ran against fixtures on `localhost`, not the real site. The record is right
  to keep that item **local check pending**.
- **On the log's "where to look hardest":** (1) The property names in the glue are right (CONFIRMED above), but nothing
  automated pins them: [CR1-2: Nothing automated tests the sitemap's non-empty path, skip branch or GH-130-D6]. (2) The [D5: What the sitemap lists, and what it leaves out] window: [CR1-3: GH-130-D5's stated reason for the default window is not accurate]. (3) Leaving `request-plan.ts` alone is right. Exempting
  `/robots.txt` from the gate would reorder [C4-K2: proxy decision order] for a file no crawler can reach on a gated host anyway. No finding.
  (4) `Disallow: /gate` belongs here and also covers `/gate/enter` by prefix. No finding.

**Counts:** 0 blocker, 3 should-fix, 3 nit. **Verdict: proceed after fixes.**

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
| --- | --- | --- | --- | --- | --- | --- |
| CR1-1 | The e2e robots test cannot tell non-production from the no-zone policy | should-fix | The e2e robots test can't tell D3's non-production policy from production's no-zone policy (D2). `toContain("Disallow: /")` also matches `Disallow: /gate`. Fix: assert the whole line (`toMatch(/^Disallow: \/$/m)`) and add `not.toContain("Allow:")` and `not.toContain("/gate")`. (`"Disallow:"` does not contain the capitalised `"Allow:"`.) | `e2e/crawl-policy.spec.ts:19-21`. The prod no-zone server above served exactly `User-Agent: *` / `Allow: /` / `Disallow: /gate`, with no `Sitemap:`. That body passes all three of the test's body assertions. CONFIRMED | The e2e test is the only check of the wiring. If `app/robots.ts` passed the wrong `env` (a hard-coded `"prod"`, or `slug` in place of `env`), the local stack would serve an allow-all policy and this test would stay green. |  | **Fixed.** `e2e/crawl-policy.spec.ts` now matches the whole line (`/^Disallow: \/$/m`) and refuses `Allow:`, `/gate` and `Sitemap:`. Shown on the two bodies: the old assertions pass production's no-zone policy, the new ones reject it and accept the local one. |
| CR1-2 | Nothing automated tests the sitemap's non-empty path, skip branch or GH-130-D6 | should-fix | Nothing automated tests `app/sitemap.ts`: not its non-empty path, not the skip-the-API branch, not D6. The README requires a test that would have failed before the fix for each behavior change, and D6 and D5's wiring have none. The behavior is correct today (see the experiment). Suggested fix: an `app/sitemap.test.ts` that uses `vi.mock` on `@/lib/site-context` and `@/lib/api` (the repo already uses this pattern, `lib/gate-enter.test.ts:14`). It would prove three things: (a) with prod and an origin, the URLs come from `venues.venues`, `artists.artists` and `shows.shows`; (b) on an empty answer, none of the getters is called; (c) when a getter rejects, `sitemap()` rejects (D6). | `app/sitemap.ts:22-26`. Implementation log "Where to look hardest" (1) names this gap. `pnpm check-types` cannot catch a swap between `venues.venues` and `artists.artists` once both are mapped to `{ id }`. PLAUSIBLE for the swap. CONFIRMED that no test imports `app/sitemap`. | A later edit could wrap the `Promise.all` in a `try` and return `[]` "to be safe", which silently reverses D6. It could also swap two envelopes, or drop the `sitemapIsEmpty` early return so every gated or zone-less request calls the API. Each change would pass `make check`. |  | **Fixed.** New `app/sitemap.test.ts` (6 cases, `vi.mock` of the site context and the three getters): each answer lands under its own path with `getShows()` called with no argument; empty and no API call outside production or with no zone; a failing getter fails the route. Against a deliberately broken `sitemap.ts` (two answers swapped, the shows error swallowed, the early return removed) 4 of the 6 fail; all 6 pass restored. |
| CR1-3 | GH-130-D5's stated reason for the default window is not accurate | should-fix | D5's stated reason is not accurate. `sitemap.ts` (and the record's D5) says that the default window is "the same window the home page shows, so the sitemap lists what a visitor can reach". But visitors reach shows past four weeks from the home page's month dropdown and from each artist page's `upcoming` list. Those show pages exist and get linked, but the sitemap leaves them out. Do one of two things. Switch to `getShows({ upcoming: true })` ("every show from the server's today on, with no upper limit", which still drops past shows). Or keep four weeks and rewrite the rationale in `app/sitemap.ts:6-8`, D5 and `environments.md` to give the real reason (size, freshness). | `app/sitemap.ts:6-8, 25`. `app/page.tsx:57,76` (months from `getCalendarMonths`). `app/artist/[id]/page.tsx:43` (`upcoming: true`). `api-contract.md` lines 44-46. CONFIRMED by reading. | A code comment that gives a false reason, in a codebase that exists to teach its reasons. A reader who trusts it would believe the sitemap already covers every show a visitor can reach. For a show calendar, the pages most worth indexing early are the ones more than four weeks out. |  | **Fixed** by keeping the four-week window and giving the true reason in `app/sitemap.ts`, D5 and `environments.md`. The suggested `getShows({ upcoming: true })` was not taken: the API refuses `upcoming` with neither `venue_id` nor `artist_id` (422, `api-contract.md` §2), so that call would have made the sitemap answer 500. |
| CR1-4 | The new environments.md paragraph sits between two unrelated paragraphs | nit | The new `environments.md` paragraph sits between the proxy-order paragraph and the three bullets about the gate and the production zone ("The gate is a courtesy…", "Attaching a domain…", "`msp.pebblebeats.com` and a production zone wait for C11"). Those bullets now read as notes on `robots.txt`. Move the paragraph to after the bullets. It also depends on the last bullet's "Production keeps no `SITE_ZONE` until C11". | `docs/dev/environments.md:286-294` and the bullets at 296-302. CONFIRMED | A reader skimming the C4 section loses the link between the gate bullets and the gate paragraph they qualify. |  | **Fixed.** The paragraph moved below the gate and production-zone bullets, just before "As built". |
| CR1-5 | C4's review item is written two ways in the same record | nit | C4's review item is written twice over in one place and bare in another. `crawl-policy.ts:34` says "C4's [C4-CR1-2: gate page indexable in production]", a leftover from the scoping sweep. The record's [D4: Production allows everything except /gate] (line 58, twice) and "Noticed, not in scope" (line 89) write C4's item as bare `CR1-2`. Inside this record a bare `CR1-2` means *this* record's item, which this round has now created (CR1-2 above). Write `C4-CR1-2` in the record and drop "C4's" in the code comment. | The lines named. The README's "Designations inside a record" section. CONFIRMED | Someone searching this record for `CR1-2` lands on an unrelated sitemap-test finding. |  | **Fixed.** The record's D4 and "Noticed, not in scope" and the comment in `crawl-policy.ts` now write `C4-CR1-2`, without "C4's". |
| CR1-6 | Scoping the IDs pushed comment lines past the wrap | nit | Scoping the IDs pushed several comment lines past the ~120-column wrap their neighbours keep: `crawl-policy.ts:19` (149 characters), `:45` (140), `crawl-policy.test.ts:6` (148), plus a handful at 121-123. Rewrap. This is comment-only, so check it the way a comment-only pass is checked. | `awk 'length > 120'` over the five files. CONFIRMED. (Prettier isn't enforced here: 50 files already fail `prettier --check`, so this is about style only.) | Cosmetic. |  | **Fixed.** The long comment lines in the new files are rewrapped to 120; `awk 'length > 120'` over them prints nothing. |

**Rejected:** none. (CR1-3's first suggested fix was not usable, for the reason in its row; the finding itself was accepted.)

**After the fixes:** `make check` passes (exit 0): 1813 pytest, 650 Vitest (39 files), 113 Playwright, contract and
designation checks included. `make designation-check BASE=e1469f3`: exit 0. One earlier attempt stopped at the e2e build
on the Next.js `SecurityFatalError` advisory and passed when rerun. No second review round: the fixes are tests, comments
and docs, with no change to what either route serves. **Local check still pending:** C11 Step 9(e) on the real site.

### Round 2

**Scope.** Implementation log Round 2: commit `1d240c7` only (`git show 1d240c7`, parent `ce67458`). Files: new
`apps/calendar/lib/sitemap-routes.test.ts`, one bullet in `apps/calendar/AGENTS.md`, one comment line in
`apps/calendar/lib/crawl-policy.ts`, and this record ([D7: Every page under app/ carries a sitemap decision, enforced by a test], log Round 2). The only uncommitted change when the round began
was this record's Status line.

**What was checked and how.**
- Read `AGENTS.md` (Conventions: tests state what they prove; cross-references carry a scope), `docs/dev/issues/README.md`,
  `apps/calendar/AGENTS.md` (the "Rules that bite most often here" list the bullet joins), `vitest.config.ts` (a
  `*.test.ts` under `lib/` runs in the node project, so `node:fs` is available), `next.config.js` (no `pageExtensions`, so
  the test's `page.(tsx|ts|jsx|js)` pattern is Next's default set) and the `app/` tree.
- **Tier.** T1 still holds. D7 adds an app-scoped rule to `apps/calendar/AGENTS.md`, not a repo-wide convention, and D7
  records Ari's yes. No contract, schema or migration change.
- **Test conventions.** Each of the three tests opens with a `Proves (GH-130-D7):` line; the helpers and `listedPaths` say
  what they are for; the expected values (`PAGES`) are written by hand, not read from `sitemapEntries`. All designations
  are scoped.
- `make check` (run from the main tree): lint, typecheck, 1813 pytest, **661 Vitest in 40 files**, contract check all
  passed. The e2e stage then stopped at `next build` on the Next.js `SecurityFatalError` advisory (no upgrade was run);
  `make e2e` run again: **113 passed**, exit 0. `make designation-check BASE=e1469f3b56742a79ddb2b79c38a3d238266541fb`:
  exit 0. CONFIRMED.
- **Experiments in a throwaway `git worktree`** at `1d240c7` (node_modules symlinked in; the worktree was removed
  afterwards, and the main tree's `node_modules` checked intact). `vitest run lib/sitemap-routes.test.ts`: 11 passed.
  Each mutation below was reverted before the next:
  - A: a new `app/about/page.tsx` fails "has exactly one row per page file" (the log's "failed first", reproduced).
  - B: `"/venues"` removed from `sitemapEntries` fails the `/venues` row (the log's second "failed first", reproduced).
  - C: `app/health/page.tsx` deleted fails the one-row-per-page test (a row left behind is caught).
  - D: a stray `"/about"` added to the sitemap's paths fails "lists nothing that is not a page marked listed".
  - E: `app/(marketing)/about/page.tsx`, `app/_x/page.tsx`, `app/@modal/page.tsx` and `app/docs/[...slug]/page.tsx`
    together: the computed routes gain `/about` (the group dropped, correct), nothing for `_x` (correct), **`/@modal`**
    and `/docs/[...slug]`. So the two lines the log calls untested behave correctly; the parallel-route slot does not
    ([CR2-2: Parallel-route slots come out as URLs such as /@modal]).
  - F: `/day/[date]` marked `"listed"` and `"/day/2026-12-03"` added to the sitemap's paths, which is the correct change
    if [D5: What the sitemap lists, and what it leaves out] were ever reversed: **2 failed** (the `/day/[date]` row and the "lists nothing" test) ([CR2-1: The sitemap matcher turns dynamic segments into digits, so the day route is missed]).

  All CONFIRMED.
- **On the log's "where to look hardest":** route groups and `_private` folders work (E). A catch-all would show up as a
  route and need `matcher` widened, as the log says, but the same narrow matcher already affects an existing page,
  `/day/[date]` (CR2-1).

**Counts:** 0 blocker, 1 should-fix, 4 nit. **Verdict: proceed after fixes.**

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
| --- | --- | --- | --- | --- | --- | --- |
| CR2-1 | The sitemap matcher turns dynamic segments into digits, so the day route is missed | should-fix | `matcher` turns every dynamic segment into `[0-9]+`, but `/day/[date]` takes a date. So the `/day/[date]` row test cannot see a day path in the sitemap: its "a left-out page really is not listed" claim holds for that row only because the third test happens to catch it. And if day pages were ever listed correctly (D5 reversed), the guard fails a correct change. Fix: match one segment with `[^/]+` (and `.+` for `[...x]` / `[[...x]]`, if the log's catch-all note is to be covered), and update the `matcher` docstring's example. | `lib/sitemap-routes.test.ts:48-51` (`matcher`), `:28` (the `/day/[date]` row), `:70-71` (the row test's `Proves` line). Experiment F above: a correctly listed day page gives 2 failures. CONFIRMED | The row test's `Proves` line is untrue for one of today's nine rows, and the guard's first false failure would land on exactly the page D5 most plausibly revisits. Someone fixing it in a hurry is likely to mark the row "left out" again to get green. |  | **Fixed.** `matcher` matches any one segment (`[^/]+`); new test for a date, an id and two non-matches, which failed before the change. No catch-all handling: the app has no catch-all route, and one would show up as a missing row. |
| CR2-2 | Parallel-route slots come out as URLs such as /@modal | nit | `pageRoutes` drops `(group)` folders but not parallel-route slots: `app/@modal/page.tsx` comes out as the route `/@modal`, a URL that does not exist. It fails loudly (a missing row), not silently, so it is a nit. Fix: drop `@`-prefixed folders the same way as `(group)` ones, and say so in the docstring. | `lib/sitemap-routes.test.ts:41-44`. Experiment E above: the received list contains `"/@modal"`. CONFIRMED | The first parallel route added to the app forces a `PAGES` row for a path no visitor can reach, and the row's reason would have to explain a route that isn't one. |  | **Fixed.** `@slot` folders are dropped like `(group)` ones, duplicates removed (a slot's page has its parent's URL), docstring says so. |
| CR2-3 | The /health reason reads as if the page is kept out of search | nit | The `/health` row's reason, "the status page, for whoever runs the site, not for search results", reads as if the page is kept out of search. It isn't: every page links to it from the footer, the production policy allows it (`Allow: /`, only `/gate` disallowed, [D4: Production allows everything except /gate]), and the page sets no `robots` metadata. Leaving it out of the sitemap only means it isn't advertised. Fix: reword the reason ("not advertised: a diagnostics page, still reachable from the footer"), and add it to "Noticed, not in scope" so that whether to `Disallow: /health` is a decision someone makes, not one the row's wording implies was made. | `lib/sitemap-routes.test.ts:30`; `app/layout.tsx:107` (`<Link href="/health">` in the footer); `app/health/page.tsx:8` (metadata is only a title); production `robots.txt` body in Round 1's experiment. CONFIRMED for the link and the policy. PLAUSIBLE that a crawler indexes it (it follows the link). | In a codebase that teaches its reasons, a reader would believe the status page is kept out of search results when it is one footer link away from being indexed. |  | **Fixed.** The row now reads "diagnostics, so not advertised; still crawlable through the footer link", and "Noticed, not in scope" records that disallowing it is undecided. |
| CR2-4 | The AGENTS.md bullet says every show is listed; only the default window is | nit | The new `AGENTS.md` bullet says "Venue, artist and show *records* are listed automatically". Shows are listed only from the API's default window (D5, as rewritten after [CR1-3: GH-130-D5's stated reason for the default window is not accurate]), not every show. Fix: "every venue and artist, and the shows in the API's default window, are listed automatically". | `apps/calendar/AGENTS.md:170`; D5 above. CONFIRMED by reading | Repeats the over-claim CR1-3 removed from `sitemap.ts`, in the file agents read first. |  | **Fixed.** The `AGENTS.md` bullet says every venue and artist, and the shows in the API's default window. |
| CR2-5 | Header and author-model bookkeeping left stale by round 2 | nit | Record bookkeeping that Round 2 left behind: the header's **Designations** line still says this record's decisions are [D1: Whether this record gates go-live, which the issue leaves to Ari]–[D6: An API failure makes the sitemap answer 500, not a shrunken list] / `GH-130-D1`–`GH-130-D6` though D7 exists; the **Author model** line still describes only the December 2 work; the Approach's "Tests first" and "Files" lists don't name `lib/sitemap-routes.test.ts` or `apps/calendar/AGENTS.md` (only D7's row does); and log Round 2's "Not reviewed by a second model" bullet is now out of date. | Record lines 11-12, 16-18, 73-85 and the log Round 2 bullet. CONFIRMED | Someone looking up `GH-130-D7` from the `AGENTS.md` bullet finds a header that says the record stops at D6, and the record's file list misses one of the files the PR changes. |  | **Fixed.** Header (D1 to D7, author line), the Approach's file list and the Round 2 log bullet updated. |

**Rejected:** none.

**After the fixes:** `make check` exit 0 (1813 pytest, 662 Vitest in 40 files, 113 Playwright, contract and designation
checks); `make designation-check BASE=e1469f3` exit 0. One attempt stopped at the e2e build on the Next.js
`SecurityFatalError` and passed when rerun. CR2-2 was checked with a temporary `app/@modal/page.tsx` (12 passed, then
removed). No third round. **Local check still pending:** C11 Step 9(e) on the real site.
