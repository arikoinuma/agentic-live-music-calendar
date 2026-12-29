# Beta3 — Usage analytics and Core Web Vitals

**Status:** Awaiting sign-off
**Approved:** Ari, December 23, 2026, taking the recommendation on D3, D5 and D13 and the proposed Req-ANL-4 wording under D2
**Date:** December 22, 2026
**Author model:** Claude Sonnet 5.6
**Reviewer model:** Claude Opus 5.6 (plan review round 1, December 22, 2026; code review round 1, December 23, 2026)
**Changed after review:** December 23, 2026, Ari chose D2(b). The edits that follow from it have not been reviewed. Also December 23, after approval, at Ari's request: the hostname safeguard (D9, T4, M8); not reviewed.
**Spec:** `docs/dev/beta-build-plan.md` §3 "Beta3 — Usage analytics and Core Web Vitals" (its decisions of December 14, "What the milestone has to check first", "Done means"), §4 dependencies 3 and 5, §5 (Drop A, the Drop B Lighthouse check), §6 "Decided by Ari, December 14, 2026 (Beta3, usage analytics)", "Exit criteria" and the test-approach row for `data-track`; `docs/arch/requirements-master.md` ([Req-ANL-1: visitor usage measured], [Req-ANL-2: every clickable element tracked], [Req-ANL-3: venue and artist attention counted], [Req-ANL-4: analytics privacy stance], [Req-ANL-5: Core Web Vitals measured]); `docs/references/nextjs-style-guide.md`; `apps/calendar/AGENTS.md`

**Designations.** Inside this plan the decisions are D1–D13, the fill-in key point is K1, the unverified outside facts U1–U11, the test rows T1–T12 and the mutation checks M1–M8, all written bare. Everywhere else (code, tests, comments, other documents) the scoped form is the only one allowed, because the build step copies from this file: `Beta3-D2`, `Beta3-K1`, `Beta3-U1`, `Beta3-T8`, `Beta3-M3`. Review items are `Beta3-PR<round>-<n>` and `Beta3-CR<round>-<n>` (`docs/dev/conventions.md`).

## Context

The alpha is public and nobody can say how many people use it, what they click, or which venues and artists they look at. Beta3 adds counts-only usage analytics and a Core Web Vitals baseline **before** Beta6 changes the pages, so the richer pages can be judged against today's.

### In plain words

| Term | What it means here |
|---|---|
| **Page view** | One page shown, including a client-side navigation. Any change of address counts, so each filter, month, sort or window change is another view (picking three venues makes four views of `/`). |
| **Event** | One click (or form submit) reported to the analytics service: a name, and a few values. |
| **Event delegation** | One listener on the whole document that reads the clicked element's `data-track` attribute, instead of a handler on every link. Server Components stay Server Components. |
| **Core Web Vitals** | Google's loading (LCP), interaction (INP) and layout-stability (CLS) measures. **Field** data comes from real visitors; **lab** data from a test run by Lighthouse on one machine. |
| **Counts only** | No cookies and nothing stored in the browser. The service can recognise a returning visitor on this site until its salt rotates (monthly by default), only to count visitors (D2). |

### What exists today (read from the repo, December 22, 2026)

| Piece | State |
|---|---|
| Analytics | None. No script, no event, no vitals. |
| Clickable elements | Links in `app/layout.tsx` and the pages and components, one `<button>` in `error.tsx`, the gate `<form>`, and the Base UI filter controls in `filter-header.tsx` (combobox inputs, options, chip remove buttons, the month select and its options). |
| Where scripts and env values live | `app/layout.tsx` is a Server Component, dynamic on every route. `getAppEnv()` (`lib/app-env.ts`) says which environment this is. No `NEXT_PUBLIC_` variable is used anywhere. |
| Proxy | `proxy.ts` serves every path on our own host. A third-party script is fetched from the vendor's host and never passes through it. No security headers yet (Beta5 adds them). |
| Tests | Vitest (`*.test.ts` node, `*.test.tsx` jsdom), Playwright over `e2e/support/screens.ts`, which refuses every outside request. |
| Production | Moves only at Drop A, after Beta5. **Nothing Beta3 builds reaches production at Beta3's sign-off.** |

### What the first checks found (December 22, 2026)

The plan's "check first" list. Vendor sites are blocked by this cloud session's network, so these come from web search restricted to the official domains and from the public source on GitHub. None was seen in a live account.

| Question | Finding | Source |
|---|---|---|
| Cloudflare Web Analytics: custom events | **No** ("Not yet, but we may add support for this in the future"). It cannot meet [Req-ANL-2: every clickable element tracked]. | [FAQ source](https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/web-analytics/faq.mdx) |
| Umami Cloud free plan | 100K events a month, 1 website, 6 months kept. **Each event property counts as one more event.** Past the limit, collection pauses. | [pricing](https://umami.is/pricing), [cloud FAQ](https://docs.umami.is/docs/cloud/faq) |
| Umami and cookies | The tracker sets no cookie and writes no storage. | [tracker source](https://raw.githubusercontent.com/umami-software/umami/master/src/tracker/index.ts) |
| Umami and recognising a visitor | The visitor ID is a hash of site, IP, browser string and a salt that rotates **monthly** by default, plus any `id` the page sends. Self-hosted installs can rotate daily; what Cloud uses is not stated. | [sessions](https://docs.umami.is/docs/sessions), [server source](https://raw.githubusercontent.com/umami-software/umami/master/src/lib/collection-session.ts) |
| Umami extras | Drops known bots by browser string on the server; counts page views across client-side navigation; an opt-in attribute sends Core Web Vitals from real visits. | tracker source, [route source](https://raw.githubusercontent.com/umami-software/umami/master/src/app/api/send/route.ts) |
| Plausible | Daily salt, so visits are linked within a day only. Custom event properties are reported to be on its top paid plan (from comparison pages, not Plausible's own). | [data policy](https://plausible.io/data-policy) |
| PostHog | 1M events a month free. Its cookieless mode hashes with a **daily** salt, so weekly and monthly unique visitors are overstated, and country and city are not added. Custom events get the same hash in the server code. The browser library (1.467.9) is about 60 to 118 KB gzipped, and captures clicks automatically unless turned off. | [cookieless tutorial](https://posthog.com/tutorials/cookieless-tracking), [server source](https://github.com/PostHog/posthog/blob/master/rust/common/cookieless/src/manager.rs), npm package |
| Search Console | A **Domain** property covers every subdomain and is verified by a DNS record only. The Core Web Vitals report needs a minimum amount of real-visitor data, with no number published. | [add a property](https://support.google.com/webmasters/answer/34592), [report](https://support.google.com/webmasters/answer/9205520) |

### What Beta3 delivers

| # | Deliverable | Requirement |
|---|---|---|
| 1 | The analytics script, production only, configured by two server variables | [Req-ANL-1: visitor usage measured], [Req-ANL-4: analytics privacy stance] |
| 2 | `data-track` on every link, button and form, one listener, one `track()` | [Req-ANL-2: every clickable element tracked] |
| 3 | A venue and artist id on every element that is about one | [Req-ANL-3: venue and artist attention counted] |
| 4 | Two tests that fail on an untracked element (source scan and rendered pages) | [Req-ANL-2: every clickable element tracked] |
| 5 | Real-visit vitals turned on, a Search Console runbook, and a Lighthouse baseline script and record | [Req-ANL-5: Core Web Vitals measured] |

### What can be verified when

| "Done means" (build plan) | At Beta3 sign-off | Only at Drop A |
|---|---|---|
| 1. Views, referrers, devices counted in production, bots filtered, no cookie | Seen on a PR preview with the non-production switch (D6); no cookie checked in the browser | Counts appear for `msp.pebblebeats.com` |
| 2. Every element tracked, with a failing test | Done | — |
| 3. Readable per venue and artist | Read back from the preview test | Real numbers |
| 4. Lab baseline recorded; field report on | Baseline recorded; Search Console property verified (step 0) | Real-visit vitals from the service arriving |
| 5. `track()` is the only code that names the service; the guide has the rule | Done | — |

### What Beta3 is not

- No cookies, funnels or following a visitor beyond the service's salt period ([Req-ANL-6: richer analytics with cookies], deferred).
- No security headers. Beta5 must allow the vendor's script and collect hosts in its rules (noted for its plan, U3).
- No proxying of the script through our host to get past ad blockers. Blocked visitors are not counted.
- No change to what the pages look like.

## Decisions

### Decisions for Ari (each carries my recommendation; the plan proceeds on it)

| # | Gloss | Question | Options | Recommendation |
|---|---|---|---|---|
| D1 | analytics service is Umami Cloud | Which service? | (a) **Umami Cloud**, free plan. (b) Self-hosted Umami: full control of the salt, but a new service and database to run. (c) PostHog: far larger free allowance and SDK, one behavior unconfirmed. (d) Plausible: paid. (e) Cloudflare: **ruled out**, no custom events. | **Decided by Ari, December 23, 2026: (a)**, after comparing it with PostHog. PostHog's cookieless mode changes its visitor hash daily, so monthly visitor counts run high, which defeats D2(b). This rests on Umami Cloud rotating monthly (U11). |
| D2 | count visitors with Umami's default | Umami's default can recognise a returning visitor for up to a month, which reads against "no following of one visitor across visits". What do we do? | (a) A random ID held in memory, new per page load and after 30 idle minutes. (b) Keep Umami's default and reword [Req-ANL-4: analytics privacy stance]. (c) Self-host with a daily salt. (d) The tracker's daily client salt, only if Cloud enables it. | **Decided by Ari, December 23, 2026: (b)**, because Ari needs to say how many people use the site. The page sends no `id` of its own. See "What D2(b) means" below. |
| D3 | real-visit vitals via the service | On December 14 you decided vitals are measured **apart from** the analytics service, with its report as the fallback. Change that to run both? | (a) Yes: Umami's vitals collection as well as Search Console. (b) Keep December 14: turn it on only if step 0 or U8 shows Search Console cannot deliver. | **(a)**. It is one attribute and real-visit data from the first day. It uses some of the event allowance (U6). This **changes your decision**; step 8 then edits the build plan's text to match. |
| D4 | implement after Beta2 merges | Beta3 was planned alongside Beta2. When is it built? | (a) After Beta2 has merged. (b) In parallel. | **Settled: Beta2 has merged** (December 23, 2026), so the build can start once this plan is approved. |
| D5 | baseline on production and staging | Where is the lab baseline taken? Drop B compares **staging** against it, but the alpha "app" people use is production. | (a) Both. (b) Production only. (c) Staging only. | **(a)**: one extra command, and Drop B then compares like with like. |
| D13 | Do Not Track | Should visitors whose browser sends Do Not Track be left out of the counts? Not in the December 14 decisions. | (a) Count everyone. (b) Honor it (`data-do-not-track`). | **(a)**, so the counts stay complete. Weigh it against D2(b): a returning visitor can now be recognised on this site, and (a) counts people who asked not to be tracked. |

**What D2(b) means.**

- **The number is an estimate.** A visitor is a hash of IP address and browser string, so a phone and a laptop count twice, as does one phone on two networks. Quote it per month; adding months counts regulars again.
- **It holds only if Cloud rotates monthly** (U11). If it rotates daily, only daily counts exist and D2 reopens.
- **No consent banner** is planned. This rests on a practical reading for a small Minneapolis site, not legal advice: EU regulators read their device-access rule broadly, and "no cookies" is not by itself an exemption. Revisit if the site courts European visitors, sells data or adds ad trackers.
- **Proposed wording for [Req-ANL-4: analytics privacy stance]** (yours to confirm; step 8 writes it, with its change-log row and the build plan's matching text): "The analytics set no cookies and store nothing on the visitor's device, and keep no name, contact details or IP address. The service may recognise a returning visitor on this site for up to a month, only to count visitors. No following across sites, and no consent banner. A service that cannot meet this is not used."
- Beta10's privacy policy says the same.

**What the service records (read before approving D1 and D2).** Besides our event: the page's address (trimmed, D9) and title, the referrer, and the screen size. From the request, the server derives and stores browser, operating system, device type, and **country, region and city**. The IP address goes into the visitor hash and is not stored as a field. The browser's language is sent by default; the hook removes it, since no requirement needs it. These are what Beta10's privacy policy must list.

### Decisions made in the plan (reviewer, please challenge)

**D6. Production only, by the server.**
**Gloss:** analytics renders in production only

The layout renders the script and listener only when `ANALYTICS_SITE_ID` is set **and** (`getAppEnv()` is `prod`, or `ANALYTICS_ALLOW_NONPRODUCTION` is `1`). A copied variable therefore cannot make staging count, and the second variable exists so the test event can be sent from a preview, then removed. An unreadable `APP_ENV` means off. Both are server variables, read per request (the layout is already dynamic), so no `NEXT_PUBLIC_`.

**D7. One file knows the service.**
**Gloss:** one module names the analytics service

`lib/analytics/service.ts` holds the script URL, its attributes, the before-send hook and `track()`. Nothing else in `apps/calendar` mentions the vendor, the variable names are vendor-neutral, and a test enforces it. The build plan says "`track()` is the only code that knows"; the script tag and hook have to be named somewhere too, so the unit is the file that exports `track()`.

**D8. What an event carries.**
**Gloss:** event is kind, page type, id

**Changed by Ari, December 29, 2026, after the preview test:** `venue` and `artist` are now one label each, the public name with the id, as `Zhora Darling (ID:3)`, because the dashboard cannot turn an id into a name. The name comes from its own attribute (`data-track-venue-name`, `data-track-artist-name`), never from the element's text. Still 3 events a click. A renamed venue or artist splits into two labels that share an id.

The event **name** is the kind of element (the `data-track` value). The data is `page` (the page type) and, where the element is about one, `venue` or `artist` (the id, as a string). Never text content, an address (`href`), an input's value, or anything about the visitor **in our data** (what the service records beside it is listed above). Page views already carry the path, so a venue's or artist's **views** are read from `/venue/<id>` and `/artist/<id>`, and **clicks** from the id on the event.

Cost: a click with an id is 1 event plus 2 properties, so 3 of the 100K (U2). Far above the alpha's traffic.

**D9. The address is trimmed before it is sent.**
**Gloss:** unknown query parameters never sent

The before-send hook keeps only the query parameters the app defines (`venue`, `artist`, `month`, `from`, `sort`) and `utm_source`, `utm_medium`, `utm_campaign`, drops the query from the referrer, and removes `language`. Without this a link carrying `?fbclid=` or an email address would be stored.

The tracker sends the referrer as `""` on a direct visit and as a path (`/?venue=1`) after a client-side navigation, so the hook parses against the page's origin and keeps each shape. It **never throws** (the tracker calls it outside its `try`): if scrubbing fails it returns `null`, which drops the event instead of sending it untrimmed.

**The hostname is kept, always.** It is the only thing that says which metro a visit was for (page paths do not), and Ari will want numbers per metro later, which cannot be rebuilt for past visits. So the hook leaves the payload's `hostname` as the tracker sent it, and the script tag carries **no `data-domains`**: it matches exact hostnames, so `pebblebeats.com` there would silently drop everything from `msp.`. One Umami website (`pebblebeats.com`, created by Ari) covers every metro, filtered by hostname.

**D10. Clicks and submits are different listeners.**
**Gloss:** forms counted on submit, not click

The listener takes `click` and middle-button `auxclick`, in the capture phase so a component that stops propagation cannot hide a click, and resolves the nearest ancestor with `data-track`. A match that is a `<form>` is ignored on click (otherwise every click into a text field would count as the form) and counted on `submit`.

One submit is one event: when the button that submitted (`event.submitter`, which Enter in a field also sets) has its own `data-track`, the click already counted it and `submit` is ignored. Removing a filter chip with Backspace makes no click and is **not counted**; accepted. So is typing a month's name on the closed month select, which changes the filter with no click (Beta3-CR1-4; the page view still counts).

**D11. Two coverage tests, not one.**
**Gloss:** source scan plus rendered-page scan

A source scan (TypeScript's parser over `app/**/*.tsx`, test files excluded) covers states no test renders (error, not-found, gate) and any new page without being told. A Playwright scan of the rendered pages and open popups covers controls a library renders (chip remove, options), which the source scan cannot see.

**D12. The lab baseline is a script.**
**Gloss:** lab baseline is a repeatable script

`apps/calendar/scripts/lighthouse-baseline.mjs` runs Lighthouse (pinned to 13.9.1 through `pnpm dlx`, mobile settings) **5 times** per page type and records the median LCP, CLS and **Total Blocking Time**: a lab run has no INP, since nobody interacts. Drop B reruns the same script.

Pages: home (`/`), one day (the next date with the most shows), one venue (the one with the most upcoming shows), one artist and one show (both from that venue). The record keeps each full URL and its show count, so Drop B compares by page type and can see when the content differs. For gated staging the script signs in through `/gate` in a fresh browser (password from an environment variable) and points Lighthouse at that browser, so the cookie stays on the staging host. Lighthouse's extra-headers option is **not** used: it would send the cookie to every poster host. The record goes to `docs/dev/performance-baseline.md`, with the commit served, the date, the machine and the version.

## After Beta2

Beta2 merged into `main` and was merged into this branch on December 23, 2026, so there is nothing left to run side by side. New text is spelled "labeled", which Beta2's `scripts/tests/test_spelling.py` now enforces.

## Unverified outside facts

| # | Gloss | Fact assumed | Checked by |
|---|---|---|---|
| U1 | dropped with D2(b) | (Was: Cloud honors a per-load ID.) | Not needed. |
| U2 | free plan limits and counting | 100K events, 1 website, a property counts as an event. | Step 0, on the pricing page. |
| U3 | script and collect hosts | The script is `https://cloud.umami.is/script.js`; the collect host may differ. | Step 0 (the snippet and network tab). Recorded for Beta5's rules. |
| U4 | page views follow client navigation | Next's router calls the history methods the tracker wraps, and the title is current enough. | Step 6. |
| U5 | keyboard selection emits a click | Choosing a combobox or select option with Enter (or Space) dispatches a `click`. | **Resolved in jsdom** by plan review round 1; T10 confirms in a real browser. |
| U6 | vitals in Umami Cloud | The free plan shows vitals, at a tolerable event cost. | Step 6 and the usage page. If not, D3(b). |
| U7 | properties readable per id | The dashboard breaks an event down by the `venue` and `artist` values. | Step 0's bare-page test, then step 6 (done-means 3). |
| U8 | field data for the metro host | `msp.pebblebeats.com` may have too little traffic for Search Console to show anything. | Step 0. The fallback is the service's vitals (D3). |
| U9 | where the data is stored | Region of Umami Cloud's storage, for Beta10's privacy policy. | Step 0. |
| U10 | dropped with D2(b) | (Was: client salt on Cloud.) | Not needed. |
| U11 | Cloud's salt rotation | Umami Cloud's **server** salt rotates monthly, as the public code does by default. Not stated for Cloud. The tracker's `data-salt-rotation` option (v3.5.0, works on Cloud) is mixed into the server salt, so it can only shorten the period, never lengthen it; the app does not set it. | Ari, step 0: click the test page again 24 hours or more later, before the month ends; one visitor over both days means it is not daily. Support can confirm monthly. If daily, reopen D2. **December 29: the dashboard showed two visitors for the month** (the local test page and the preview). The public code does not put the hostname in the visitor hash, so two hostnames alone do not explain it. Ari then found the two sessions differ only in location, so the visits came from different networks, which explains two. **That says nothing about the salt: still open.** To settle it, click the test page twice, at least 24 hours apart, within one month, from the same network and browser. **Later that day Ari saw one session spanning several days, so the salt is not daily.** Its visits were December 23, 26 and 27: the 27th is a Sunday, when a weekly salt in the public code would have changed, so it is not weekly either. **Treated as resolved: monthly, the public default.** |

## Test approach (written first, watched fail, then made green)

Every test opens with `Proves:`. Expected values are written from this plan and the sample data, never from the code under test.

| # | Gloss | File | What it proves |
|---|---|---|---|
| T1 | when analytics is on | `lib/analytics/config.test.ts` | prod + id is on; staging, dev and local with an id are off; prod without an id is off; the override turns staging on; a bad `APP_ENV` is off, with no throw. |
| T2 | path to page type | `lib/analytics/events.test.ts` | `/`, `/day/…`, `/venue/3`, `/venues`, `/artist/1`, `/artists`, `/show/2`, `/health`, `/gate`, unknown (`other`). |
| T3 | event built from element | same (jsdom not needed: a tiny fake element) | name from `data-track`; ids as strings; non-numeric or missing ids are left out; other attributes, `href` and text never appear; no `data-track` gives `null`. **Red until K1.** |
| T4 | before-send scrubs | `lib/analytics/service.test.ts` | unknown params, referrer query and `language` gone, known params kept; an empty referrer stays empty and a path-only one stays a path; a payload that cannot be parsed returns `null` and nothing throws; no `id` is added to the payload. The `hostname` comes out unchanged, and the script's attributes include no `data-domains`. |
| T5 | track never breaks a page | same | calls `window.umami.track(name, data)`; does nothing when the script is absent; swallows a tracker that throws **and one that returns a rejected promise**. |
| T6 | the listener | `app/_components/analytics.test.tsx` | a click on a child resolves to the tracked ancestor; untracked: nothing; a stopped-propagation click still counted; middle click counted; a click inside a form is not the form, a submit is; a submit by a tracked button is **one** event, by click or Enter; unmount removes listeners; the before-send hook exists before the script is rendered. |
| T7 | venue and artist ids carried | component tests beside `show-block`, `calendar-grid`, `filter-header` | each element those render carries the name and id the vocabulary table gives it. Pages that are async Server Components are covered by T9. |
| T8 | source scan | `lib/analytics/coverage.test.ts` | every `a`, `Link`, `button`, `form`, `summary`, `select`, `textarea`, `input` (not hidden or password) and every element with `onClick` in `app/**/*.tsx` has `data-track` (a chip: its remove prop). **Every component imported from `@repo/ui` is classified** in the test as tracked or not interactive, and an unclassified one fails. Every literal `data-track` value is in `TRACK_NAMES`. **The scanner is also run on inline bad samples**, so it cannot pass by matching nothing. |
| T9 | rendered pages covered | `e2e/analytics-coverage.spec.ts` | on every screen in `SCREENS` and with each popup open and a chip selected, every visible `a[href]`, `button`, `form`, `input`, `[role=button]`, `[role=option]` has `data-track` on itself. `aria-hidden` and `type=hidden` helpers are skipped, and the spec asserts it found more than zero elements per screen. Every link to `/venue/<n>` carries `data-track-venue="<n>"`, and every link to `/artist/<n>` carries that artist id. |
| T10 | click reaches the service | `e2e/analytics-events.spec.ts` | with the stack's analytics on and `window.umami` stubbed to report through `page.exposeBinding` (records on `window` would be lost when a link leaves the page): a venue link, a keyboard-chosen artist option, a month option and an external link each record the expected name and data; a click on plain text records nothing. **Red until K1.** |
| T11 | only one file names the vendor | in T8's file | no other file under `apps/calendar/{app,lib}` contains `umami` (tests excepted). |
| T12 | baseline median | `scripts/lighthouse-baseline.test.ts` | the median of five known reports, and that a failed run is an error, not a zero. |

The existing e2e, accessibility and reflow suites must stay green with analytics on in the stack: the vendor's script request is aborted by `e2e/support/test.ts`, as every outside request is.

| # | Gloss | Deliberate break | Must fail |
|---|---|---|---|
| M1 | drop one attribute | remove `data-track` from the layout's Venues link | T8, T9 |
| M2 | send the link's address | add `href` to the event data | T3 |
| M3 | remove the env check | render whenever an id is set | T1 |
| M4 | listen in the bubble phase | drop `capture` | T6 |
| M5 | send our own ID | add an `id` to the payload in the before-send hook | T4 |
| M6 | chip remove untracked | drop the chip's remove prop | T9 |
| M7 | unlisted library control | import a `@repo/ui` control the list does not name, untracked | T8 |
| M8 | lose the metro | delete `hostname` in the hook, or add `data-domains` to the script | T4 |

## Implementation steps

### Working protocol

Branch: the session's designated branch (`AGENTS.md`, "Branches and PRs"). Draft PR. `make check` is **red on T3 and T10 until K1 is filled**, which is expected and stated in the PR.

### TODO(Ari) gaps

One gap, as decided on December 14 (the event vocabulary).

#### K1 — what an event says (`apps/calendar/lib/analytics/events.ts`, `toEvent`)

**Gloss:** event built only from track attributes

```ts
// TODO(Ari) — Key point of interest: an event is built ONLY from the data-track* attributes and the page's TYPE. Reading
//   anything else (textContent, href, an input's value, dataset in bulk) is how personal data leaks into a counts-only
//   log (Req-ANL-4, Beta3-D8). Each property is also billed as one more event, so nothing speculative goes in.
// To align: copy the Code lines by hand, then run the Check.
// Code:
//   const name = element.getAttribute("data-track");
//   if (!name) return null;
//   const data: EventData = { page: pageType(pathname) };
//   const venue = idOrNull(element.getAttribute("data-track-venue"));
//   if (venue !== null) data.venue = venue;
//   const artist = idOrNull(element.getAttribute("data-track-artist"));
//   if (artist !== null) data.artist = artist;
//   return { name, data };
// Check: events.test.ts (T3), then `make e2e` for T10. The likeliest mistakes: `{ ...element.dataset }` (sends whatever
//   is on the element), and `data.venue = Number(...)` for a missing attribute (sends 0).
throw new Error("TODO(Ari)");
```

The throw is inside a click handler, so an unfilled gap logs an error and the page keeps working.

### Steps

| # | Marking | What |
|---|---|---|
| 0 | Ari (before the build) | (i) Create the Umami Cloud account and website (`pebblebeats.com`; done December 23); note the website ID, the snippet, the region and the plan limits (U2, U3, U9), and ask Umami support how often Cloud rotates the visitor salt (U11). (ii) **The test event the build plan asks for first:** on a throwaway local HTML page with the snippet, send one event with a `venue` property, reload, and read back the event, the property and a visitor count of one (U7). A failure reopens D1 before any code. *(December 23: the event arrived and a reload left the visitor count at one. The property is read back at step 6.)* (iii) **Search Console:** add the Domain property for `pebblebeats.com` (one DNS TXT record), submit the sitemap, and see whether the Core Web Vitals report has data (U8). It needs no Beta3 code. |
| 1 | [fill-in] | `lib/analytics/`: `config.ts`, `events.ts` (types, `pageType`, `idOrNull`, `toEvent` with K1), `service.ts` (D7, D9). Tests T1–T5 first. |
| 2 | [written] | `app/_components/analytics.tsx` (client: installs the hook, renders `next/script`, adds the listeners), mounted by `app/layout.tsx` when the config is on. `ANALYTICS_SITE_ID` and `ANALYTICS_ALLOW_NONPRODUCTION` added to `turbo.json`'s `globalPassThroughEnv` and `environments.md`'s Vercel rows. T6. |
| 3 | [written] | `data-track` and ids on every element (names below). A `removeProps` passthrough on `ComboboxChip` in `packages/ui` so the remove button can be marked. T7. |
| 4 | [written] | Coverage and end-to-end tests T8–T11; the e2e stack gets the two variables. |
| 5 | [written] | The Lighthouse script and T12; a `make lighthouse-baseline` target; the empty record file with its method. |
| 6 | Ari | On the PR preview, with both variables set for that branch: browse, click, filter; read back page views, events by venue and artist, vitals; reload twice and check the visitor count stays one (U4, U6, U7); confirm a direct visit and an in-app navigation both arrive; check no cookie or storage entry appears. Then remove the override and reset the website's data. Find the hostname filter in the dashboard (read in the public code, not yet seen in Cloud). |
| 7 | Ari | Run the baseline on production and on staging (D5) from his machine; commit the record. |
| 8 | [written] | The rule in `apps/calendar/AGENTS.md` and a section plus anti-pattern row in the Next.js guide; `environments.md` (service, variables, the Search Console runbook below); the build plan's "Plan and record" pointer; requirement rows at sign-off, with the new Req-ANL-4 wording (D2); if D3(a), the build plan's Core Web Vitals text; a `Beta3` row in `conventions.md`'s scopes table. |

**At Drop A (recorded in `environments.md`, not done in Beta3):** set `ANALYTICS_SITE_ID` on Vercel Production before the promotion's build; after a day, confirm counts, and no cookie.

#### Event vocabulary (step 1 exports it as `TRACK_NAMES`; yours to review, with K1)

| Name | Element | `venue` | `artist` |
|---|---|---|---|
| `nav-home`, `nav-venues`, `nav-artists`, `nav-status` | header and footer links | — | — |
| `venue-link` | any link to `/venue/<id>` | yes | — |
| `artist-link` | any link to `/artist/<id>` | — | yes |
| `show-link` | a block's time or "Details" link, the day view's time link | yes | — (a bill has several) |
| `day-link` | a date heading | — | — |
| `day-sort` | the day view's order links | — | — |
| `source-link` | show page, the listing's source | yes | — |
| `map-link` | the address, on venue and show pages | yes | — |
| `website-link` | venue or artist website | venue page | artist page |
| `venue-calendar-link`, `phone-link`, `email-link` | venue page (never the number or address) | yes | — |
| `window-earlier`, `window-later`, `window-reset`, `open-in-calendar` | venue page | yes | — |
| `venue-filter-input`, `venue-filter-option`, `venue-filter-remove` | venue filter | option and remove | — |
| `artist-filter-input`, `artist-filter-option`, `artist-filter-remove` | artist filter | — | option and remove |
| `month-filter-open`, `month-filter-option`, `clear-filters` | filter header | — | — |
| `back-home`, `error-retry` | not-found and error pages | — | — |
| `gate-submit` | the gate form and its button (one event, D10) | — | — |

All names are under Umami's 50-character limit.

## Critical files

| File | Change |
|---|---|
| `apps/calendar/lib/analytics/{config,events,service}.ts` and tests | new |
| `apps/calendar/app/_components/analytics.tsx` and test | new |
| `apps/calendar/app/layout.tsx` | mounts it; nav attributes |
| `apps/calendar/app/**` pages and components with links or controls | attributes only |
| `packages/ui/src/components/combobox.tsx` | chip remove passthrough |
| `apps/calendar/e2e/`, `playwright.config.ts` | two specs, two variables |
| `apps/calendar/scripts/lighthouse-baseline.mjs` and test, `Makefile` | new |
| `turbo.json`, `apps/calendar/AGENTS.md`, `docs/references/nextjs-style-guide.md`, `docs/dev/environments.md`, `docs/dev/performance-baseline.md`, `docs/dev/conventions.md`, `docs/dev/beta-build-plan.md` | config and docs |

No Python or schema change, so no regenerated contract and no migration.

## Verification

1. `make check` (green once K1 is filled) and `make designation-check`.
2. M1–M8, each run and reverted.
3. `pnpm --filter calendar build`, then the bundle holds no Temporal in client chunks (B3's check) and no vendor string outside the analytics chunk.
4. `make lighthouse-baseline` run once against a local build, to prove the script (the numbers that count are Ari's, step 7).
5. Steps 6 and 7.

Cloud sessions can do steps 1–5 and 8. Steps 0, 6 and 7 are Ari's (accounts, dashboards, and hosts this sandbox cannot reach).

## Deferred by this plan

Cookies and returning visitors stay [DEF-80: Richer analytics with cookies].

**New, after the preview test (Ari, December 29, 2026):** [DEF-88: Readable venue and artist URLs]. Addresses such as `/venue/white-squirrel-bar` in addition to `/venue/1`, because the service's reports list pages by address and an ID says nothing to a reader. Not designed yet: which address is canonical, what happens when a name changes, and how two artists with one name are told apart.

## Plan review

### Round 1 — Claude Opus 5.6, December 22, 2026

**Scope.** The whole plan (Context to Deferred), before approval. Base: `d92d862`; the plan file is untracked.

**What was checked, and how.**
- Read: `AGENTS.md`, `docs/dev/conventions.md`, the Next.js guide with its Anti-patterns table, `apps/calendar/AGENTS.md`, the build plan's Beta3 section, dependencies, drops, December 14 decisions and exit criteria, and the `ANL` requirement rows.
- Read the code the plan builds on: the layout, `app-env.ts`, `proxy-handler.ts`, `filter-header.tsx`, `show-block.tsx`, the gate and error pages, `combobox.tsx`, `playwright.config.ts`, `e2e/support/`, `turbo.json`, and a search for every link, button, form and input in `app/`.
- Read the vendor sources the plan cites, fetched today from GitHub (they are reachable from this sandbox): Umami's tracker, send route and session code, and Cloudflare's FAQ. Also Lighthouse 13.9.1's package source from npm. Umami's documentation pages were not reachable, and nothing was checked in a live account.
- Ran a throwaway component test on `FilterHeader` in a scratch `git worktree` (removed): which selections produce a DOM click on an option.
- `make check` was not run, since there is no code yet.

**What held up.** Cloudflare has no custom events; Umami's tracker sets no cookie and writes no storage; the salt is monthly by default and the session hash includes the page's `id`, so D2(a) works in the public code; bots are dropped server-side; vitals are one attribute. The event-name list covers every link and control found in `app/`. U5 is resolved in jsdom: Enter on a combobox option, and Enter and Space on a month option, each dispatch a click. The Beta2 overlap list matches the search. K1 is a fair gap for the data shape, and tests come first.

**Counts.** 0 blocker, 10 should-fix, 5 nit.

**Verdict: proceed after fixes.** The design is sound. The fixes that matter most before approval are 1 (it silently loses data), 2 and 3 (what Ari is being asked to approve), and 4 (when the service is proven).

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|---|
| 1 | before-send hook on relative referrers | should-fix | **The hook must handle an empty and a path-only referrer, and must never throw.** After a client-side navigation the tracker sends the referrer as a path (`/?venue=1`), and on a direct visit as `""`. `new URL(value)` throws on both. The tracker calls the hook outside its `try`, so a throw drops that event. T4 names neither case. T5's "swallows a throwing tracker" has the same hole: `umami.track()` returns a promise, so a `try` around the call misses a rejection. Add both referrer shapes and a rejecting tracker to the tests, and state what the hook returns if scrubbing fails (drop the event, rather than send it raw). | Umami `src/tracker/index.ts`: `stripOrigin`, `getPayload`, `send` (`callback(type, payload)` precedes the `try`). `new URL("")` and `new URL("/?venue=1")` both give `ERR_INVALID_URL` in Node. CONFIRMED. | The natural implementation loses every direct visit and every in-app page view, with only a console error. | **Fixed.** D9 states both referrer shapes, never throws, drops on failure; T4 and T5 cover them, rejected promise included. |
| 2 | what D2 really promises | should-fix | **D2 is the decision Ari is told to read most carefully, and three facts are missing.** (a) An ID per page load makes "visitors" mean **page loads**, not visits: a reload, or coming back from a venue's site, is a new one. (b) The ID lives as long as the tab, so a phone tab reopened the next day **is** linked to yesterday, against "no two visits can be linked". Renewing the ID after 30 idle minutes would fix it. (c) The tracker now has a client salt with daily rotation, which would keep a daily unique count. It works only if the server enables it (`ENABLE_CLIENT_SALT`), so whether Cloud does is an unverified fact to add beside U1. | Umami `src/tracker/index.ts` (`saltRotation`, `getSalt`), `src/lib/collection-session.ts` (`sessionSalt`; `sessionId` hashes `distinctId`). (a), (b) and the option's existence CONFIRMED from source; Cloud's setting unknown. | Ari approves a privacy claim that is not quite true, and gives up unique visitors without seeing the option that might keep them. | **Fixed.** D2 says "page loads", renews the ID after 30 idle minutes, adds option (d) and U10; U1 covers renewal within a tab. |
| 3 | other visitor data the service stores | should-fix | **The plan never says what else the service records.** Every payload carries screen size and browser language, and the server derives and stores country, region, city, browser and operating system. D8 says an event never carries "anything about the visitor", which is true of our `data` but not of what is sent. List these fields for Ari under D1 or D2, and decide whether the hook drops `screen` and `language` (device type is needed, [Req-ANL-1: visitor usage measured]). | Umami `src/tracker/index.ts` `getPayload`; `src/app/api/send/route.ts` `createSession({ … screen, language, country, region, city … })`. CONFIRMED. | [Req-ANL-4: analytics privacy stance] is signed off without the facts, and Beta10's privacy policy, which must list everything sent, starts from an incomplete record. | **Fixed.** "What the service records" added under the Ari decisions; D9 drops `language`, keeps `screen` for device type; D8 narrowed. |
| 4 | test event before the build | should-fix | **The service is proven last, but the build plan wants it proven first.** It asks for "a test event sent from the staging app and read back, **before the service is chosen**". Here U1, U3, U6 and U7 wait for step 6, after all the code, and U1's failure means "stop and return to D2". Step 0 already creates the account. Extend it with a small test: a bare page with the snippet, two loads with different IDs, and one event with a `venue` value read back. If the order stays, record it as a departure for Ari. | Build plan §3 Beta3, "What the milestone has to check first"; this plan's U table and steps 0 and 6. CONFIRMED. | A free-plan or Cloud difference surfaces after the milestone is built, and the privacy decision reopens at sign-off. | **Fixed.** Step 0 (ii) is a bare-page test event before any code; step 6 still tests from the preview app. |
| 5 | Search Console need not wait | should-fix | **The Search Console setup is put off to Drop A for no stated reason.** The production host is already public and the property needs only a DNS record, not Beta3's code. The build plan makes confirming it the **first** task, because the answer decides whether the service's own vitals are needed at all (D3), and "the field report is switched on" is part of done-means 4. Move it to step 0. | Build plan §3 Beta3 (the Core Web Vitals row, "Done means" 4); `docs/dev/environments.md:16` (production public at `msp.pebblebeats.com`); this plan's "At Drop A" paragraph. CONFIRMED. | Done-means 4 cannot be met at sign-off, D3 is decided without the fact it depends on, and U8 stays open for three milestones. | **Fixed.** Search Console moved to step 0 (iii); the verification table and U8 updated. |
| 6 | D3 changes a recorded decision | should-fix | **D3(a) departs from a December 14 decision without saying so.** Ari decided that vitals are measured **apart from** the analytics service, with the service's own report as the fallback if Google's tools cannot deliver. D3(a) runs both from the start. That may well be right, but the row should name the decision it changes, and the build plan's text needs the matching edit. | Build plan §3 Beta3 (Core Web Vitals row) and §6 "Decided by Ari, December 14, 2026 (Beta3, usage analytics)". CONFIRMED. | Ari approves a reversal he was not told about, and the two documents disagree. | **Fixed.** D3 names the December 14 decision it changes; step 8 edits the build plan if (a). |
| 7 | event vocabulary is not pinned | should-fix | **The vocabulary is a prose list, and nothing checks it.** T8 tests that `data-track` is present, so a typo (`venue-lnik`) passes and splits a count. The plan does not say which names carry which ID: does `show-link` carry its venue, and what of its several artists? Do `source-link` and `map-link` carry a venue? T7 covers three components only, and the show, day, venue and artist pages are async Server Components it cannot unit-test. Turn the list into a table (name, where, IDs), export it from `events.ts` as a typed constant, have T8 check values against it, and have T9 assert that a link to `/venue/<n>` or `/artist/<n>` carries that same ID. Since Ari's gap is "the event names and the data each carries", mark the table for his review. | This plan's "Event names (step 3)", T7, T8 and K1; build plan §3 Beta3 "Marking". CONFIRMED. | A wrong or missing ID gives wrong per-venue numbers ([Req-ANL-3: venue and artist attention counted]) with every test green. | **Fixed.** Vocabulary is now a table with IDs, exported as `TRACK_NAMES`; T8 checks values, T9 checks link IDs. |
| 8 | source scan is a closed list | should-fix | **T8 misses any control it was not told about.** It names five filter components, so a `Button`, a `ComboboxTrigger` or `ComboboxClear`, a dialog control from `@repo/ui`, a raw `select` or `textarea`, or a `div` with `onClick` passes untracked. D11 claims it covers "any new page without being told", and Beta6 and Beta9 rely on that. Invert it: every component imported from `@repo/ui` must be classified as tracked or not interactive, and an unclassified one fails. Flag `onClick` on any untracked element, exclude `*.test.tsx`, and add a mutation check with an unlisted component. | T8 and D11; `packages/ui/src/components/` already holds controls the list omits (`combobox.tsx`: `ComboboxTrigger`, `ComboboxClear`). CONFIRMED by reading. | New UI ships untracked behind a green test, which is the case the test exists for ([Req-ANL-2: every clickable element tracked]). T9 catches it only on a screen and state someone remembered to add. | **Fixed.** T8 classifies every `@repo/ui` import, flags `onClick`, adds `select`/`textarea`, excludes test files; M7 added. |
| 9 | one form submit, two events | should-fix | **A form submit is counted twice.** T8 requires `data-track` on the `form` and on its `button`. By D10 the click resolves to the button and sends one event, then `submit` sends another. Pressing Enter does the same, because browsers fire a click on the submit button. The names list has one entry, `gate-submit`, for two elements. Choose one rule (for example, a submit button inside a tracked form is exempt in T8 and T9 and ignored by the listener) and add the case to T6. | D10, T6, T8, T9; `apps/calendar/app/gate/page.tsx:34` and `:47`. Reasoned from the plan's rules: PLAUSIBLE. | Small for the gate, but Beta9's correction forms inherit the pattern and their counts double. | **Fixed.** D10: `submit` is ignored when the submitter is itself tracked, so both keep the attribute; T6 covers it. |
| 10 | baseline pages and the gate cookie | should-fix | **The Lighthouse step is missing two things.** (a) It never says **which** pages are measured. Venue, artist and show IDs differ between staging and production, and shows expire. List the five page types, say how each URL is picked, and record the full URL and its show count, since Drop B compares by page type. (b) Lighthouse's extra headers are set for the whole browser session, not per host, so the staging gate cookie would also go to the venue sites that host posters. Set it as a cookie scoped to the staging host, or block outside hosts. | D12, D5, step 7; build plan §5 "Checklist". Lighthouse 13.9.1 `core/gather/driver/prepare.js:130-131` (`Network.setExtraHTTPHeaders`); `remote-image.tsx` loads images from other hosts. (a) CONFIRMED; (b) call CONFIRMED, the leak itself PLAUSIBLE. | Drop B's rerun measures different pages and the comparison means little; a working staging cookie reaches third parties. | **Fixed.** D12 lists the pages and how each is picked, records URL and show count, and signs in through `/gate` instead of extra headers. |
| 11 | chip removed by keyboard | nit | Backspace in a filter input removes the last chip and navigates, with no click at all, so `venue-filter-remove` is not counted. Either accept it in D10 as a known gap, or call `track()` from `onValueChange` for removals. U5 can be marked resolved for option selection. | Scratch test on `FilterHeader` with one venue selected: Backspace gave `clicks=[]` and `push("/")`. CONFIRMED (jsdom). | Keyboard removals are missing from the counts. | **Fixed.** Accepted as a known gap in D10; U5 marked resolved in jsdom. |
| 12 | filter changes count as page views | nit | Every filter, month, sort or venue-window change pushes a new URL, and the tracker counts each new URL as a page view. Picking three venues makes four views of `/`. Say so in the "Page view" definition, or have the hook drop views where only the query changed. With D3(a), each change also flushes a vitals event. | `filter-header.tsx` `navigate`; Umami `src/tracker/index.ts` `trackUrlChange`, `flushPerformance`. CONFIRMED from source. | Home page views read high, and D8's cost estimate leaves these events out. | **Fixed.** Stated in the "Page view" definition; views are kept. |
| 13 | Do Not Track is undeclared | nit | D9 turns on Do Not Track in its last sentence. That removes visitors from the counts and is not in the December 14 decisions. Move it to the table for Ari. | D9; Umami `src/tracker/index.ts` `trackingDisabled`. CONFIRMED. | An unknown share of visits is missing with no recorded decision. | **Fixed.** Now Ari's D13, with the recommendation changed to counting everyone. |
| 14 | T10 loses its records on navigation | nit | T10 stubs `window.umami` and clicks an external link. That click leaves the page, so records kept on `window` go with it. Record through `page.exposeBinding`, or cancel the navigation in the test. | T10; `e2e/support/test.ts` aborts outside requests. PLAUSIBLE. | The external-link case fails or flakes for a reason unrelated to the code. | **Fixed.** T10 records through `page.exposeBinding`. |
| 15 | Beta3 scope not registered | nit | `docs/dev/conventions.md` lists every plan's scope, including `Beta1` and `Beta7`, and has no `Beta3` row. Add it to step 8 and Critical files. | `docs/dev/conventions.md`, "Scopes". CONFIRMED. | `Beta3-D2` in code points to a scope the conventions do not define. | **Fixed.** Added to step 8 and Critical files. |

Rejected: none. Round 2 not run: the fixes tighten the design and do not rework it.

## Implementation log

### Round 1 — Claude Sonnet 5.6, December 23, 2026

**Scope.** Steps 1–5 and 8. Diff base `50c8ec685330d4d1b28c465e1603bb0bce89b1a2`; the work is the **uncommitted working tree** (`git diff` plus untracked files).
- New: `apps/calendar/lib/analytics/` (`config`, `events`, `service`, their tests, `coverage.test.ts`), `app/_components/analytics{,.test}.tsx`, `e2e/analytics-{coverage,events}.spec.ts`, `scripts/lighthouse-baseline{.mjs,.test.ts}`, `docs/dev/performance-baseline.md`.
- Changed: attributes across `app/**`, component tests (T7), `packages/ui` `combobox.tsx` (`removeProps`), `playwright.config.ts`, `eslint.config.js`, `turbo.json`, `Makefile`, `apps/calendar/AGENTS.md`, the Next.js guide, `environments.md`, `conventions.md`, `beta-build-plan.md`.

**Departures from the plan.**
- T9 exempts one thing the plan did not name: the visually hidden `span[aria-label=Dismiss]` buttons the popup library adds. They take no attributes and are not on screen.
- K1's two parameters carry `eslint-disable` comments, since they are unused while the body is a throw. They go out with the gap.
- `eslint.config.js` gives `scripts/**/*.mjs` the Node and browser globals the script uses.
- `turbo.json` also passes `LIGHTHOUSE_*` through (the lint rule asks for every variable read).
- The calendar's "Reset filters" link (empty result) is named `clear-filters`.
- T10's external-link case uses venue 3's map link; venue 1 has no address in the sample data.
- Requirement rows (and the new Req-ANL-4 wording) are **not** written yet: step 8 says at sign-off.

**TODO(Ari) gaps.** K1 (`lib/analytics/events.ts`, `toEvent`): **open**.

**Verification.**

| Command | Result |
|---|---|
| `make check` | Stops at `test` on the 4 T3 failures (the open gap): API 2132 passed, 20 skipped; calendar 717 passed, 4 failed. Lint and types pass. |
| `make contract-check` | current |
| `make designation-check BASE=50c8ec6` | exit 0 |
| `make e2e` | 131 passed, 5 failed: all of T10 (the open gap) |
| T3 and the analytics e2e specs with K1's code pasted in, then removed | 50 unit and 23 e2e passed |
| M1–M8, each reverted | M1 fails T8 and T9; M2 fails T3 (run with K1 filled); M3 T1; M4 T6; M5 T4; M6 T9; M7 T8; M8 T4, both forms |
| `pnpm --filter calendar build` | no `Temporal.` in client chunks; the vendor's name is in one chunk |
| `make lighthouse-baseline` on a local build behind the gate (`APP_ENV=staging`, a local password) | five pages, five runs each, recorded; the local record was then discarded. Its numbers mean nothing. |

**Where to look hardest.**
- The before-send hook's scrubbing (D9), against what the tracker really sends.
- The listener's submit and click rules (D10).
- `choosePages` in the Lighthouse script: it reads the home page's DOM, and only the arithmetic is tested.
- Lighthouse runs load the analytics script, so once analytics is on a baseline run is counted as visits (noted in the record file, not blocked).

### Round 2 — Claude Sonnet 5.6, December 23, 2026 (the K1 gap closed)

**Scope.** Ari filled K1 (commit `a043cba`). Then a comment-only pass took the scaffold out of `events.ts` and the "red until K1" notes out of three test files. The code is the same before and after (files printed with comments removed, then compared).

**TODO(Ari) gaps.** None open.

**Verification.** `make check` passes: API 2132 passed, 20 skipped; calendar 730 passed; browser 138 passed.

### Round 3 — Claude Sonnet 5.6, December 29, 2026 (names on events)

**Scope.** Ari's change after the preview test (D8): `venue` and `artist` are sent as `Name (ID:n)`. Name attributes beside every id in `app/**`, `toEvent` (which changes the K1 code Ari filled), the coverage, component and end-to-end tests, `apps/calendar/AGENTS.md` and the Next.js guide. Tests changed first and failed. **Not reviewed by a second model.**

**Verification.** `make check` passes: API 2132 passed, 20 skipped; calendar 733 passed; browser 138 passed. `make designation-check BASE=50c8ec6` exit 0.

### Round 4 — Claude Sonnet 5.6, December 29, 2026 (baseline on staging)

**Scope.** The Lighthouse script could not have measured staging, which is behind Vercel's own login: `passVercelLogin`, a check that a run ends on the site's own host, and the runbook lines. Tests first. **Not reviewed by a second model, and not run against staging** (unreachable from the sandbox).

### Ari's checks — recorded December 29, 2026

- **Step 6 (preview):** events and the Performance section seen in Umami. Visitor salt not daily or weekly (U11). Ari confirmed no Umami cookie and that the hostname filter exists. Not yet reported: the collect host (U3) and the named `venue` and `artist` values.
- **Step 7 (baseline):** done for production and staging, `docs/dev/performance-baseline.md`.
- **Not yet reported:** Search Console (step 0 (iii)), and removing the preview variables.
- **Second review:** Ari chose to skip it for the changes made after code review (rounds 3 and 4 above).

## Code review

### Round 1 — Claude Opus 5.6, December 23, 2026

**Scope.** Implementation log round 1: the uncommitted working tree (`git diff` plus untracked files) against `50c8ec6`. K1 is open, so it is not a finding.

**What was checked, and how.**
- Read the whole diff and every new file against this plan, the Next.js guide with its Anti-patterns table, `apps/calendar/AGENTS.md`, the build plan's Beta3 section and the `ANL` rows. Read Umami's public tracker and send route again (GitHub, today).
- `make check`: stops at the 4 T3 failures, calendar 717 passed, as the log says. `make designation-check BASE=50c8ec6`: exit 0.
- In a scratch `git worktree` (removed) with K1's code pasted in: 721 unit tests passed; `make e2e` passed, 146 including 10 scratch probes; T9 repeated four times, 72 passed.
- **The probes ran Umami's real tracker source** (compiled, served in place of the script, its posts captured) against the built app. This is the public code, not a live Cloud account.
- Extra mutations on the ids and the source scan (findings 2 and 3).
- Not rerun: M1 to M8, the bundle check, and the Lighthouse script, which was only read.

**What held up.**
- With the real tracker, `language` was gone, the hostname was kept, `fbclid` and `email` were trimmed from the address, no `id` was sent and no cookie was set.
- A direct visit sent `""` as its referrer. In-app navigation and Back sent paths, with the right titles (U4, for the public code).
- One action gave one event for a mouse and a keyboard option choice, a month chosen by click, drag or keyboard, and Enter in the gate form (D10).
- An outside link's event left before the page did.

**Counts.** 0 blocker, 2 should-fix, 6 nit.

**Verdict: proceed after fixes.** Finding 1 loses real data; finding 2 leaves per-venue numbers unprotected.

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|---|
| 1 | Android app referrers are lost | should-fix | **`scrubAddress` turns an Android app's referrer into `null/`.** Chrome on Android can report `android-app://com.google.android.gm/` as the referrer. For a scheme that is not http(s), `URL.origin` is the string `"null"`, so `url.origin + path` is `null/`. Rebuild from the protocol and host instead (still without user name or password), and add this shape to T4. | `lib/analytics/service.ts`, `scrubAddress`, last line. Same expression run in Node: `android-app://com.google.android.gm/` gives `null/`. CONFIRMED. Umami's send route resolves a referrer with no scheme against the site's own host, then drops self-referrals (read, not run). | Visits from Android apps such as Gmail look like they have no outside referrer, so [Req-ANL-1: visitor usage measured] under-reports a source, and past visits cannot be repaired. | **Fixed.** `scrubAddress` rebuilds from the scheme and host; T4 has the `android-app://` shape (failed first). |
| 2 | ids on async pages are untested | should-fix | **Most ids in the vocabulary table are checked by nothing on the pages T7 cannot render.** T9 checks an id only where the link goes to `/venue/<n>` or `/artist/<n>`. The ids on `source-link`, `website-link`, the show page's `map-link`, and by the same rule the day view's `show-link` and the venue page's calendar, phone, email and `open-in-calendar` links, can vanish unnoticed. Write the table's required id per name into T9 (or T8) and assert it. | Removed `data-track-venue` from `source-link` and `map-link` on the show page and `website-link` on the venue page: 721 unit tests and the analytics e2e specs raised nothing about them. The one failure was for the `window-*` ids, removed in the same run, which T9 does catch. CONFIRMED for those three; the rest PLAUSIBLE. | Per-venue click counts go quietly wrong ([Req-ANL-3: venue and artist attention counted]), and Beta6 is about to rework these pages. | **Fixed.** T8 requires the vocabulary table's id on each literal name (bad samples failed first); T9 also checks that every venue id on `/venue/3` is 3. |
| 3 | source scan has gaps | nit | T8 checks a `data-track` value only when it is a plain string literal, and knows `Link` only by that local name. These all pass: `data-track={"nav-statsu"}`, a bare `data-track`, `<Form>` from `next/form`, and `import NextLink from "next/link"`. Reject a missing value, look inside expressions, and resolve the imported name. Checking rendered values against `TRACK_NAMES` in T9 would add a second net. | `lib/analytics/coverage.test.ts`, `visit` and `INTERACTIVE`. Each added in the worktree: T8 stayed green. CONFIRMED. | A typo can still split a count, which the comment on `TRACK_NAMES` says cannot happen. T9 catches untracked elements only on screens it visits. | **Fixed.** T8 rejects a `data-track` with no value, checks strings inside braces, and follows `next/link` and `next/form` under any name. The four samples failed first. |
| 4 | month typed on the closed select | nit | Typing a month's name while the closed month select has focus changes the filter with no click, so `month-filter-option` is not counted. Accept it in D10 beside the Backspace case, or count it. | Browser probe: focus Month, type "Oct"; the address became `/?month=2026-10` with 0 clicks. CONFIRMED. | A few keyboard users' month changes are missing. The page view still counts. | **Fixed** by accepting it: D10 now lists it beside the Backspace case. Counting it would need a `track()` call that doubles clicked choices. |
| 5 | Enter on the gate form has no test | nit | T6 promises "one event, by click or Enter", but its test uses a `type="button"` and dispatches `submit` by hand, so no real submit is tested. The gate is not in `SCREENS` either. Add an Enter case to T10. | `app/_components/analytics.test.tsx`, last test; `e2e/support/screens.ts`. The behavior is right today: a browser probe gave one `gate-submit`. CONFIRMED. | Beta9's forms inherit an untested rule, and a double count would go unseen. | **Fixed.** T10 presses Enter in the gate form and expects one event (red until K1, green with it filled); T6 now uses a real submit button. |
| 6 | preview test cleanup is incomplete | nit | The preview runbook says to delete `ANALYTICS_ALLOW_NONPRODUCTION` and reset the data. Vercel applies a changed variable to **new** deployments only, so the tested preview keeps sending. Add: redeploy or delete that deployment before the reset, and remove `ANALYTICS_SITE_ID` from the branch too. | `docs/dev/environments.md`, "Test from a preview", against its own `SITE_GATE_PASSWORD` and `API_SHARED_SECRET` rows and the `ANALYTICS_SITE_ID` row ("unset on every Preview"). CONFIRMED by reading. | Opening the old preview adds test visits after the reset. | **Fixed.** The preview runbook removes both variables, redeploys, deletes the tested deployment, then resets. |
| 7 | build plan still has the old privacy stance | nit | D2 says step 8 also changes the build plan's matching text. The vitals text was changed, but the privacy row still says "no following of one visitor across visits", and the log defers only the requirement rows. Update it now, or list it with the sign-off edits. | `docs/dev/beta-build-plan.md` §3 Beta3, "Privacy stance" row; D2(b). CONFIRMED. | Two documents disagree on what visitors are promised, and Beta10's privacy policy reads both. | **Fixed.** The build plan's privacy row records the December 23 change; the requirement row waits for sign-off, as step 8 says. |
| 8 | baseline omits the browser version | nit | The record names the Lighthouse version and the machine, not the Chromium version, which comes from Playwright and moves with its updates. Record the browser from Lighthouse's own report (its `environment` user-agent field). Also, the new Makefile target sits between the `e2e` comment block and the `e2e` target; move it below. | `scripts/lighthouse-baseline.mjs`, `appendFile` block; `Makefile`, after `E2E_ARGS ?=`. CONFIRMED by reading. | At Drop B, a change caused by a newer browser reads as a change in the pages. | **Fixed.** The record names the browser Lighthouse drove (`browserOf`, test first); the Makefile target moved below `e2e`. |

Rejected: none. Round 2 not run: the fixes are small and contained.

After the fixes: `make check` stops at the 4 T3 failures (API 2132 passed, 20 skipped; calendar 726 passed). `make contract-check` current; `make designation-check BASE=50c8ec6` exit 0. `make e2e`: 132 passed, 6 failed, all T10 (the open gap). With K1's code pasted in and then removed: 730 unit and 138 e2e tests passed.
