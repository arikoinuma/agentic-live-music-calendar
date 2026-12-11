# Beta2 — Add venues

**Status:** Survey run on December 8, 2026, and Ari has decided which readers Beta2 builds ("Decisions for Ari" below). The held-out pages are chosen (decision 5). Plan not yet written. This file holds the venue list, the survey procedure and the survey's results. The milestone plan proper (context, test approach, steps, critical files, verification) is written after the survey, with `/plan-milestone Beta2`, because what gets built depends on what the survey finds.
**Date:** December 8, 2026
**Author model:** Claude Sonnet 5.5 (venue list, survey procedure and survey)
**Reviewer model:** none yet
**Spec:** `docs/dev/beta-build-plan.md`, "Beta2 — Venue coverage"; `docs/arch/requirements-master.md` ([Req-VEN-8: venues chosen by the operator], [Req-VEN-9: a venue needs a website with a calendar page], [Req-VEN-10: the calendar covers the metro's selected venues], [Req-VEN-11: a venue with no readable calendar is still listed])

The survey runs in a **local session**, because it needs a route to the venue websites and, for step 6, Ollama. A cloud session has neither (`AGENTS.md`, "Cloud sessions").

## The venue list

The venues to add. The category column now says what the survey found on each site (it was first a guess from Ari's notes); the Notes column is still Ari's. The categories named in the rest of this paragraph are the original guesses. The accuracy-gate column is Ari's choice (December 8, 2026): one or two sites from each category are checked for accuracy in Beta3, and the rest are assumed accurate enough. First Avenue's three venues are covered by 7th St Entry, which the alpha already reads. Two categories have no gate venue, old plain HTML and mixed content: Ari treats the old plain-HTML sites as lower-tier, and left Padraigs off the accuracy check for now (December 8, 2026), so the only mixed-content site is not gated.


| Venue                             | Category (from the survey)             | Accuracy gate           | Website                                   | Calendar URL                                        | Notes                                                                                                                           |
| --------------------------------- | -------------------------------------- | ----------------------- | ----------------------------------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Fine Line Cafe                    | First Avenue family                    | Covered by 7th St Entry | https://first-avenue.com/venue/fine-line/ | https://first-avenue.com/shows/?venues=26148        | One of First Avenue's venues                                                                                                    |
| Turf Club                         | First Avenue family                    | Covered by 7th St Entry | https://first-avenue.com/venue/turf-club/ | https://first-avenue.com/shows/?venues=26147        |                                                                                                                                 |
| First Avenue                      | First Avenue family                    | Covered by 7th St Entry | https://first-avenue.com/                 | https://first-avenue.com/shows/                     |                                                                                                                                 |
| Cloudland                         | Images; sells through DICE             | Yes                     | https://www.cloudlandtheater.com/         | https://www.cloudlandtheater.com/                   | there is no separate calendar page. It mostly relies on images                                                                  |
| Schooner Tavern                   | Image only                             | No                      | https://www.schoonertavern.com/           | https://www.schoonertavern.com/live-music           | the calendar is a bunch of images                                                                                               |
| Bunker's Music Bar & Grill        | Google Calendar, public feed           | No                      | https://bunkersmusic.com/                 | https://bunkersmusic.com/calendar                   | Google calendar embed                                                                                                           |
| Driftwood Char Bar                | Google Calendar, public feed           | Yes                     | https://driftwoodcharbar.com/             | https://driftwoodcharbar.com/                       | Calendar is Google embed on the home page                                                                                       |
| Uptown Arthouse Theater & Gallery | Google Calendar, public feed           | No                      | https://uptownarthousetheater.org/        | https://uptownarthousetheater.org/shows-events.html | Google Calendar embed                                                                                                           |
| 331 Club                          | Plain HTML                             | Yes                     | https://331club.com/                      | https://331club.com/#calendar                       | No dedicated calendar page, just a section on the home. Looks like all future dates get loaded via JavaScript                   |
| Green Room                        | Script widget (VenuePilot)             | Yes                     | https://www.greenroommn.com/              | https://www.greenroommn.com/events#/events          | Has "events" and "calendar" pages, which look like two different ways to visualize same information                             |
| The Dubliner Pub                  | Plain HTML                             | No                      | https://thedublinerpub.com/               | https://thedublinerpub.com/                         | home page is the event page                                                                                                     |
| Amsterdam Bar and Grill           | Plain HTML, has rooms                  | Yes                     | https://www.amsterdambarandhall.com/      | https://events.amsterdambarandhall.com/             | has room, door & show times, details page                                                                                       |
| Underground Music Venue           | Script widget (DICE), has rooms        | No                      | https://www.undergroundmusicvenue.com/    | https://www.undergroundmusicvenue.com/events        | has rooms                                                                                                                       |
| The Hook & Ladder                 | Embedded events, has rooms             | Yes                     | https://thehookmpls.com/                  | https://thehookmpls.com/events/                     | has rooms                                                                                                                       |
| Zhora Darling                     | Script widget (DICE)                   | Yes                     | https://www.zhoradarling.com/             | https://www.zhoradarling.com/events                 |                                                                                                                                 |
| The Midway Saloon                 | Script widget (Popmenu)                | No                      | https://www.themidwaysaloon.com/          | https://www.themidwaysaloon.com/events              |                                                                                                                                 |
| MetroNOME Brewery                 | JSON-LD                                | Yes                     | https://metronomebrewery.com/             | https://metronomebrewery.com/live-music/            | home page has an age verification first                                                                                         |
| Minnesota Music Cafe              | Plain HTML                             | No                      | http://minnesotamusiccafe.com/            | http://minnesotamusiccafe.com/Home/calendar         | Very archaic looking site                                                                                                       |
| Blues Saloon                      | Image banners                          | No                      | https://www.bluessaloon.org/              | https://www.bluessaloon.org/Schedule.html           | really archaic looking, plain HTML site?                                                                                        |
| Padraigs Brewery                  | Mixed content, Google Calendar         | No                      | https://www.padraigs.com/                 | https://www.padraigs.com/events/                    | Calendar is mostly not live music but listings that are are prefixed with "live music"; home page has an age verification first |
| Dakota                            | JSON-LD                                | Yes                     | https://www.dakotacooks.com/              | https://www.dakotacooks.com/events/                 |                                                                                                                                 |
| Icehouse                          | Plain HTML                             | Yes                     | https://www.icehousempls.com/             | https://www.icehousempls.com/shows/                 |                                                                                                                                 |
| The Cedar Cultural Center         | Plain HTML                             | Yes                     | https://www.thecedar.org/                 | https://www.thecedar.org/events                     |                                                                                                                                 |
| The Cabooze                       | Plain HTML                             | No                      | https://cabooze.com/                      | https://cabooze.com/events/                         |                                                                                                                                 |
| Berlin                            | Plain HTML                             | No                      | https://www.berlinmpls.com/               | https://www.berlinmpls.com/calendar                 |                                                                                                                                 |
| Crooners Supper Club              | Script, site's own JSON, has rooms     | No                      | https://www.croonersmn.com/               | https://www.croonersmn.com/calendar/                |                                                                                                                                 |
| The Aster Cafe                    | Script widget (EventsCalendar)         | No                      | https://astercafe.com/                    | https://astercafe.com/live-music-calendar/          |                                                                                                                                 |
| Shamrocks                         | Plain HTML                             | No                      | https://www.crshamrocks.com/              | https://www.crshamrocks.com/live-music              | simple text listing                                                                                                             |
| The Mudd Room                     | Plain HTML                             | No                      | https://www.themuddroom.com/              | https://www.themuddroom.com/music                   | calendar is below other featured listings                                                                                       |
| The Dog House                     | JSON-LD                                | No                      | https://thedoghousebarandgrill.com/       | https://thedoghousebarandgrill.com/events-calendar/ |                                                                                                                                 |
| Ginkgo Coffee                     | JSON-LD                                | No                      | https://ginkgocoffee.com/                 | https://ginkgocoffee.com/events/                    |                                                                                                                                 |

## What the survey decides

For each venue, one verdict:

| Verdict | Meaning | What happens next |
|---|---|---|
| **Readable now** | The pipeline as it stands (plain GET, then the model route or a structured source) extracts the shows. | Add the venue to `app/db/seed.py` and move on. |
| **Readable after `<item>`** | A named reader is missing. `<item>` is a deferred item ([DEF-29: Image-based show listings, a third route], [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader], [DEF-31: Browser fetching, and a sanctioned route for Midway]) or a new one. | The reader is built in Beta2, once, and every venue that needs it benefits. |
| **Not readable** | A reasonable effort found no route. | Ari decides: the venue stays on the venues list with a note, and none of its shows reach the calendar ([Req-VEN-11: a venue with no readable calendar is still listed]). |

The survey does **not** judge accuracy. Accuracy work waits for Beta3, and only the gate venues in the build plan's list are checked there.

## Before you start

1. A local session on the branch for this work, with the local suite passing (`make check`).
2. Postgres and Ollama up, for step 6 (`docs/dev/env-setup.md`).
3. A plain-language rule about politeness: fetch each calendar page a handful of times in total, not in a loop. One capture per venue, plus one retry. The pipeline's own fetch (`nodes.fetch_html`) already sends the project User-Agent and retries transient failures; use it, and do not work around a bot check or a login ([A2.1-D3: unreachable venues stay out of A2.1]).

## Per venue

Work through the list in the build plan, one venue at a time. Start with one venue from each category, so a new kind of reader shows up early, then do the rest.

| # | Step | What it tells you |
|---|---|---|
| 1 | **Register** the venue in `VENUE_FACTS` (`agent_worker/model_eval/labels.py`): a short key, the name as it will appear in the database, the calendar URL from the list. | Nothing yet; it is what `capture` reads. See `docs/dev/adding-eval-venues.md`, step 2. |
| 2 | **Capture** with `uv run python -m agent_worker.model_eval.capture <key>` (from `apps/api`). | Whether a plain GET works at all. `WARNING: almost no visible text` means the listings are drawn by JavaScript. A `403` or a challenge page means a bot check. The file is exactly what production would see. |
| 3 | **Read** the page: `uv run python -m agent_worker.model_eval.label_draft <file> --all`. | Whether the shows are in the visible text, and whether each has a date, the acts and a time. |
| 4 | **Look for structure**: JSON-LD (`agent_worker/sources/jsonld.py`), an embedded event list (`sources/embedded_events.py`, as Hook & Ladder's `<astro-island>`), a calendar feed link (`.ics`, a Google Calendar embed's calendar id), a "next" link or a month parameter. | Whether a structured source exists. Structured data is read without the model, so it is the cheapest and most exact route. |
| 5 | **Look past the list page**: does each listing link to a detail page that holds what the list lacks (time, price, room, description)? Open two or three. | Whether [DEF-39: The detail-page fetch] or [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader] is needed. Note which fields are only on the detail page. |
| 6 | **Try the model route** on the capture (**skip this step for the 11 accuracy-gate venues**, see "Held-out pages" below): `uv run python -m agent_worker.local_test --fixture <file> --fetched-on <capture date>`. Read what it produced against the page. (The December 8 survey did not use this command: "How the survey was run".) | A rough "yes, these are the shows" or "it missed or invented some", not a score. If the page needs no new reader, this is the evidence for "Readable now". |
| 7 | **Record** the row in the results table below, and keep the capture (they are gitignored; the file name is the record). | |

### Held-out pages

Ari decides which gate pages are held out **after the survey** (December 8, 2026). **He chose four on December 11, 2026 (decision 5 below); the model may now run on the other gate venues' captures, though the new readers make that of little use.** The eval harness asks that the choice be made before any model has run on the page (`docs/dev/adding-eval-venues.md`, step 5: choosing afterwards defeats the purpose). So the survey must not run the model on a gate venue's capture. For those 11 venues, decide the verdict from steps 1 to 5 alone (the page text, the structure and the detail pages), and mark it "model route not tried (gate venue)". Beta3 confirms them under the harness. The other venues, and 7th St Entry's family, may use step 6 freely.

### What to look for, by the categories in the list

These are Ari's notes turned into questions. The category column in the build plan is a guess; replace it with what you find.

| Category | Question |
|---|---|
| First Avenue family | Does the `?venues=<id>` filter give each venue its shows, as 7th St Entry's does? Are the detail pages ([A2.1-E9: First Avenue detail pages for times]) needed for times? |
| Image-based | Is the date and act text on the page anywhere, or only in the images? (Terminal Bar's page text still listed dates and acts; Cloudland's may not.) |
| Google Calendar embed | Is the calendar id visible in the embed's URL? Does that id give a public `.ics` feed? If it does, an iCal reader reads it without the model. If the calendar is private, record that. |
| JavaScript-loaded, or no calendar page | Does the page's HTML hold a JSON blob or a feed URL the script reads (look in the page source and the browser's network tab)? Is there a second page, such as Green Room's "events" and "calendar" views, that is plain? If the data only exists after scripts run, record "needs a browser" and cite [DEF-31: Browser fetching, and a sanctioned route for Midway]. |
| Has rooms | Does the listing name the room? Where (title, a field, the detail page)? This feeds [Req-EXT-18: room chosen from the venue's own list]. |
| Known problem site | Is the problem still there? (Zhora's listings are drawn by script, Midway answers a bot challenge.) Re-check; sites change. |
| Age verification | Does the gate block a plain GET, or only the page in a browser? Is the calendar URL itself behind it? Do not click through or set cookies to get around it; record what a plain GET returns. |
| Old plain HTML | Does the model route read it as it is? These are the cheap wins if so. |
| Mixed content | What marks a music listing ("live music" prefix)? Can the existing non-music handling ([Req-EXT-13: when in doubt, include the listing] leans the other way, so check what leaks) drop the rest? |
| Probably plain | Confirm: plain GET, shows in the text, dates with years or the year rule's reach, pagination. |

Check also, for every venue: **pagination** (how many weeks the page covers, and how a "next" page is reached), **the year** (does the page state it, or does the year rule have to infer it), **recurring entries** ("every Monday" headers), and **the time zone** (all Minneapolis, so the default).

## The results table

Fill one row per venue as the survey goes. The columns:

- **Fetch:** plain GET works / thin page / blocked (status).
- **Structure:** JSON-LD / embedded events / `.ics` or Google Calendar / HTML only / images only.
- **Detail pages:** needed for `<fields>` / not needed.
- **Verdict:** one of the three above, naming the item if it is "Readable after".
- **Capture:** the file name.

| Venue | Fetch | Structure | Detail pages | Verdict | Capture |
|---|---|---|---|---|---|
| Fine Line Cafe | Plain GET works | HTML only | Needed for door and show time | **Readable now**, without times. Trial (model): all 10 dates; one headliner replaced by its tour name; a themed dance night came back as two acts | `fine_line-2026-12-08.html` |
| Turf Club | Plain GET works | HTML only | Needed for door and show time | **Readable now**, without times. Trial (model): every listed night found; one headliner (Temples) missed; a cancelled event came back twice with the venue as its act; a private event is listed with no act | `turf_club-2026-12-08.html` |
| First Avenue | Plain GET works | HTML only | Needed for door and show time | **Readable now** from `?venues=26150`, without times. Trial (model, on the all-rooms page): 77 entries where the page states 71, not checked one by one; 3 two-word act names split in two; merch pop-ups came back as shows; cancelled entries came back a second time | `first_avenue-2026-12-08.html` |
| Cloudland | Plain GET works; dates only, no act names | Poster images; each date links to a DICE page with JSON-LD | Needed for acts, time and price (on DICE) | **Readable after** [DEF-71: A reader for DICE venue pages]. Model route not tried (gate venue). | `cloudland-2026-12-08.html` |
| Schooner Tavern | Thin page | Images only (one image of the month) | None exist | **Readable after** the browser reader ([DEF-31: Browser fetching, and a sanctioned route for Midway]) with image reading ([DEF-29: Image-based show listings, a third route]). | `schooner-2026-12-08.html` |
| Bunker's Music Bar & Grill | Thin page (the site is drawn by script) | Google Calendar; public `.ics`, id found in the site's script | Not needed | **Readable after** an iCal reader ([DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader]). | `bunkers-2026-12-08.html` |
| Driftwood Char Bar | Plain GET works; no listings in the page | Google Calendar; public `.ics` | Not needed | **Readable after** an iCal reader ([DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader]). Model route not tried (gate venue). | `driftwood-2026-12-08.html` |
| Uptown Arthouse Theater & Gallery | Plain GET works; no listings in the page | Google Calendar; public `.ics` | Not needed | **Readable after** an iCal reader ([DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader]). | `uptown_arthouse-2026-12-08.html` |
| 331 Club | Plain GET works | HTML only | None exist | **Readable now.** Model route not tried (gate venue). | `331-2026-12-08.html` |
| Green Room | Plain GET works; no listings in the page | VenuePilot widget, which calls `venuepilot.co/graphql` | Not checked | **Readable after** the browser reader ([DEF-31: Browser fetching, and a sanctioned route for Midway]). Model route not tried (gate venue). | `green_room-2026-12-08.html` |
| The Dubliner Pub | Plain GET works | HTML only | Not needed | **Readable after a long-answer fix** ([DEF-72: Calendar pages that overrun the model's output limit]). Trial (model): failed twice, the answer ran past the output limit; the cut-off answer also gave descriptions as titles | `dubliner-2026-12-08.html` |
| Amsterdam Bar and Grill | Plain GET works | HTML only (JSON-LD on detail pages) | Not needed | **Readable now.** Model route not tried (gate venue). | `amsterdam-2026-12-08.html` |
| Underground Music Venue | Plain GET works; no listings in the page | DICE widget; DICE's two venue pages carry JSON-LD | Not needed | **Readable after** [DEF-71: A reader for DICE venue pages]. | `underground-2026-12-08.html` |
| The Hook & Ladder | Plain GET works | Embedded events (`<astro-island>`) | Not needed | **Readable now.** Model route not tried (gate venue). | `hook_ladder-2026-12-08.html` |
| Zhora Darling | Thin page | DICE widget; DICE's venue page carries JSON-LD | Not needed | **Readable after** [DEF-71: A reader for DICE venue pages]. Model route not tried (gate venue). | `zhora-2026-12-08.html` |
| The Midway Saloon | Thin page (no bot check today) | Popmenu widget, which calls the site's `/graphql` | Not checked | **Readable after** the browser reader ([DEF-31: Browser fetching, and a sanctioned route for Midway]). | `midway-2026-12-08.html` |
| MetroNOME Brewery | Plain GET works; the age check does not block it | JSON-LD and `.ics` | Not needed | **Readable now**, one week only; an iCal reader reads further. Model route not tried (gate venue). | `metronome-2026-12-08.html` |
| Minnesota Music Cafe | Plain GET works | HTML only (a table) | None exist | **Readable now.** Trial (model): every listed night found; 2 holiday greetings came back as shows; the New Year's Eve band was missed; one name respelled | `mn_music_cafe-2026-12-08.html` |
| Blues Saloon | Plain GET works; no acts or dates in the text | Banner images; each links to `Act_YYYY-M-D.html` | Detail pages hold the date and times | **Readable after** the browser reader ([DEF-31: Browser fetching, and a sanctioned route for Midway]) with image reading ([DEF-29: Image-based show listings, a third route]). | `blues_saloon-2026-12-08.html` |
| Padraigs Brewery | Plain GET works; the age check does not block it | HTML month grid, from a Google Calendar with a public `.ics` | None exist | **Readable now**, current month only. Trial (model): all 5 "Live Music" nights right with times; the other 15 entries (trivia, games, sessions, a watch party) came back as shows with no act | `padraigs-2026-12-08.html` |
| Dakota | Plain GET works | JSON-LD and `.ics` | Needed for price | **Readable now.** Model route not tried (gate venue). | `dakota-2026-12-08.html` |
| Icehouse | Plain GET works | HTML only (JSON-LD on detail pages) | Not needed (they add the age limit) | **Readable now.** Model route not tried (gate venue). | `icehouse-2026-12-08.html` |
| The Cedar Cultural Center | Plain GET works | HTML only (an `.ics` link per event) | Needed for door time and seating | **Readable now.** Model route not tried (gate venue). | `cedar-2026-12-08.html` |
| The Cabooze | Plain GET works | HTML only | Not needed | **Readable now.** Trial (model): all 9 dates and times right; 7 are named nights and came back with no act | `cabooze-2026-12-08.html` |
| Berlin | Plain GET works | HTML only (JSON-LD on detail pages) | Not needed | **Readable after a long-answer fix** ([DEF-72: Calendar pages that overrun the model's output limit]). Trial (model): failed twice, the answer ran past the output limit | `berlin-2026-12-08.html` |
| Crooners Supper Club | Plain GET works; the page says "No events found" | The site's own JSON endpoint, named in the page | Needed for door time only | **Readable after** the browser reader ([DEF-31: Browser fetching, and a sanctioned route for Midway]). | `crooners-2026-12-08.html` |
| The Aster Cafe | Plain GET works; no listings in the page | EventsCalendar.com widget (JSON) | Not needed | **Readable after** the browser reader ([DEF-31: Browser fetching, and a sanctioned route for Midway]). | `aster-2026-12-08.html` |
| Shamrocks | Plain GET works | HTML only | None exist | **Readable now.** Trial (model): all 10 shows right | `shamrocks-2026-12-08.html` |
| The Mudd Room | Plain GET works | HTML only | Not needed | **Readable now.** Trial (model): all 6 music nights right (one duo split in two); 3 non-music entries came back as shows with no act | `mudd_room-2026-12-08.html` |
| The Dog House | Plain GET works | JSON-LD and `.ics` | Not needed | **Readable now.** Trial (structured route): 50 events with exact dates, past days included; 6 bands named; 2 music nights got no act; bingo, poker and karaoke are included | `dog_house-2026-12-08.html` |
| Ginkgo Coffee | Plain GET works | JSON-LD and `.ics` | Needed for price | **Readable now.** Trial (structured route): all 12 events with exact times; one band got no act; trivia nights and an art fair are included | `ginkgo_coffee-2026-12-08.html` |

### What else each page showed

"Covers" is how far ahead the one fetched page reaches. Everything is in the metro's time zone.

| Venue | Covers | Worth knowing before building |
|---|---|---|
| Fine Line, Turf Club, First Avenue | The current month, past days included; "Next Month" is `?start_date=YYYYMMDD` | Year only in the month heading. **The unfiltered `/shows/` page lists every First Avenue room**, so First Avenue itself needs `?venues=26150`, or the other venues' shows appear twice. Cancelled and postponed shows are labeled. Merch pop-ups and private events are listed |
| Cloudland | 8 dates to June 2027; its DICE venue page has 9 | Dates are written `FRI 12.11`, with no year |
| Schooner Tavern | The current month | The image is `december_2026_calender_web.jpg` |
| Bunker's | Feed reaches May 2027 | Weekly nights are recurrence rules, so an iCal reader must expand them. Times are in UTC. "Closed" days are events |
| Driftwood | Feed reaches June 2027 | Recurrence rules. **Many events are all-day with the time in the title** (`7/SHELLY LYNNE`), so the reader must read it from there. Trivia and open mic are mixed in |
| Uptown Arthouse | Feed holds 27 single events to February 2027 | Non-music events are mixed in. The page also embeds a Noctern calendar, which was not examined |
| 331 Club | To February 28, 2027, all on one page | No year. "Today" and recurring-night blocks repeat above the calendar. Trivia and a spelling bee are mixed in. Ari's guess that later dates load by script did not hold |
| Green Room | 19 shows to April 2027, seen in a browser | The "Events" and "Calendar" views are two displays of the same widget; `/calendar` is a 404 |
| Dubliner | About six weeks (to January 22) | No year. Weekly sessions, trivia and dancing are mixed in |
| Amsterdam | To June 2027, all on one page | Month headings carry the year. Each listing states doors, show, age and `Full Room` or `Half Room` |
| Underground | 17 shows to May 2027 (Cafe 14, Event Space 3) | The two DICE venue pages are the two rooms. The venue's page also embeds three Etix events, which the DICE pages may not list |
| Hook & Ladder | 29 events to April 2027 | The data also holds room, doors, price range and age, which the reader does not pass on yet. "Private Event" is listed |
| Zhora Darling | 21 shows to May 2027 on DICE | The widget's key is in the venue's page. It was not used, and is not recorded here |
| Midway | Five entries in a browser, mostly weekly nights | The October survey got a 403 bot challenge; today a plain GET returned 200 |
| MetroNOME | Page held December 3 to 9 when fetched on December 8; feed holds 30 events to December 24 | The page is served from a cache (NitroPack), so it can be days old. Happy hour, trivia and comedy are mixed in |
| Minnesota Music Cafe | The current month only | Full dates. No link to a later month |
| Blues Saloon | Linked show pages to May 2027 | Tuesday jam and Wednesday line dancing are weekly, stated in text |
| Padraigs | The current month; the feed reaches May 2027 | Most music is prefixed "Live Music:", but the Irish and old-time sessions are not. Trivia, games and sports watch parties are mixed in |
| Dakota | The current month (46 events ahead) | Two sets a night are two events. Past days of the month are included |
| Icehouse | To April 2027 | Full dates, doors, music time and price in the text |
| Cedar | 47 upcoming events | **The same page lists 30 past events**, and it is large (47,000 characters). A volunteer orientation is listed |
| Cabooze | 9 events to April 2027 | No year |
| Berlin | 53 upcoming events | **Also lists 30 past events.** Two sets are written in the description ("7:00pm and 9:00pm Shows") |
| Crooners | 101 events to April 2027 | The JSON gives room, start, price and link per event |
| Aster | 21 upcoming events to February 2027, before expanding recurrences | A bare GET of the widget's endpoint returned 400; it needs two parameters the widget sends. Titles end with the price |
| Shamrocks | To January 30 | No year; the show time is stated once, above the list |
| Mudd Room | The rest of December | "Closed - private event" is listed |
| Dog House | About a month | Poker, karaoke, trivia and game watch parties outnumber music |
| Ginkgo | 12 events to January 14; page 2 holds more | Trivia is mixed in |

### How the survey was run

- One capture per venue with the pipeline's own fetch. All 31 succeeded the first time, so no retry was used. No bot check, login or age check was worked around.
- Steps 4 and 5 took further single requests: calendar feeds, a few detail pages per venue, two script files, and DICE's venue pages. The feeds are saved beside the captures, and the DICE venue pages and Crooners' JSON in `captured_pages/beta2_survey_extras/` (all gitignored).
- Chrome was used to see what the Green Room, Midway, Aster and Crooners scripts request.
- **Step 6 departed from the command above.** `agent_worker.local_test` always runs as venue 1 (The White Squirrel Bar) and commits to the local database, so another venue's capture would have been written into that venue's calendar. The trial instead called the pipeline's `extract_page` with the pipeline's own settings and the right venue name: one attempt, no validation or retries, nothing written to a database. Model: `gemma4-e4b-32k` on Ollama.
- No model ran on any of the 11 gate venues, and no saved model results were opened.
- **Dubliner and Berlin failed the trial** with `IncompleteOutputException`, and failed the same way on a second run made to keep the cut-off answer. Each used all 16,000 output tokens (`RequestOptions.max_tokens`) after writing 49 and 44 listings. Those answers are only about 21,000 and 15,000 characters, fewer than 16,000 tokens should give, so something else used part of the limit. The survey did not find out what.
- Step 6 was also not run for the 8 non-gate venues whose capture holds no listings (Schooner, Bunker's, Uptown Arthouse, Underground, Midway, Blues Saloon, Crooners, Aster): there was nothing for the model to read.
- Ginkgo's November 4 page is held out. The trial ran on the new December 8 capture, which is a different page that may repeat some of its shows.
- The new captures are listed in `UNLABELLED_ON_PURPOSE` (`agent_worker/tests/model_eval/test_labels.py`) until Beta3 labels the gate pages. `VENUE_FACTS` also records the feeds found and which pages a plain fetch cannot read.

## After the survey

1. **Summarize by reader.** Group the venues by the reader they need. Each reader becomes an item in Beta2's plan, with the number of venues it unlocks, so the cost can be weighed against the coverage. A reader that unlocks one low-tier venue is a candidate for "Not readable, for now".
2. **Raise the decisions that are Ari's:** which readers are worth building, and which venues stay listed without a calendar.
3. **Update the build plan** (the list's category column, and the Beta2 section's items) and `docs/dev/deferred.md` if a reader is new. Write the milestone plan for Beta2 (`docs/dev/implementations/`) from the summary, as `AGENTS.md` requires before any code.
4. **Note anything non-obvious** in `docs/dev/notes.md`.

### Survey summary (December 8, 2026)

**Venues by the reader they need.** All 31 have a route; none is "Not readable" outright.

| Reader | Item | Venues it unlocks | Count (gate) |
|---|---|---|---|
| None: the pipeline as it stands | — | First Avenue, Fine Line, Turf Club, 331 Club, Amsterdam, Hook & Ladder, Minnesota Music Cafe, Padraigs, MetroNOME, Dakota, Icehouse, Cedar, Cabooze, Shamrocks, Mudd Room, Dog House, Ginkgo | 17 (7) |
| Long-answer fix (no new reader) | [DEF-72: Calendar pages that overrun the model's output limit] | Dubliner, Berlin | 2 (0) |
| iCal reader, with recurrence rules | [DEF-30: Deeper venue sources: detail pages, Mortimer's data, an iCal reader] | Bunker's, Driftwood, Uptown Arthouse; also lengthens Padraigs and MetroNOME | 3 (1) |
| DICE venue-page reader | [DEF-71: A reader for DICE venue pages] | Cloudland, Zhora Darling, Underground | 3 (2) |
| Browser reader, with image reading | [DEF-31: Browser fetching, and a sanctioned route for Midway], [DEF-29: Image-based show listings, a third route] | Green Room, Crooners, Aster Cafe, Midway, Schooner, Blues Saloon | 6 (1) |

**What each choice costs and gives**

- **Long-answer fix.** Needed before Dubliner and Berlin can be read at all; find where the output limit goes first. **Cedar and Dakota may hit it too:** their page text (57,000 and 29,000 characters) is longer than Berlin's (24,000). As gate venues they were not tried. Length alone does not decide it: First Avenue's page (23,000) went through.
- **iCal reader.** The clearest case: three venues cannot be read without it, the feeds are public, and it needs no model for dates and times. The work is recurrence rules, UTC times, all-day events with the time in the title (Driftwood), and telling music from trivia. Each venue's feed address has to be stored with the venue.
- **DICE venue-page reader.** Small: DICE's venue page lists its events as schema.org data inside a `Place` object, which today's JSON-LD reader does not look into. It gives name, start, price and image on a plain GET, and no list was cut off. It reads **dice.fm rather than the venue's site**, which Ari has approved (decision 2 below).
- **Browser reader** (decisions 3 and 4). For Green Room, Crooners, Aster and Midway the model reads the rendered text. **A browser alone reads nothing new at Schooner and Blues Saloon:** their listings are pictures, so the model has to read a screenshot. The image call exists (`extract_image`); the route around it does not. Blues Saloon's banners print the date, time, act and price (seen in Chrome, December 8). The worker image needs Chromium.
- **Not yet checked for the browser reader:** no model has read any of these six rendered pages. Crooners holds 101 events, so it may overrun the output limit ([DEF-72: Calendar pages that overrun the model's output limit]). Whether the hosted model reads images was not checked. If Midway's bot check comes back, it is not worked around.
- **Plain feeds found, not used:** Crooners' JSON endpoint, Green Room's VenuePilot API (untried) and Aster's widget endpoint are the fallback if the browser reads one of these badly.
- **Detail pages** ([DEF-39: The detail-page fetch], [DEF-9: Richer listing fields: ticket link, doors time, description, room, pricing]) matter most for the First Avenue family: no times without them, at four venues counting 7th St Entry ([A2.1-E9: First Avenue detail pages for times]). Cedar (doors), Dakota and Ginkgo (price) are smaller cases.

**Coverage that is thinner than "Readable now" suggests**

- One month or less per fetch: the First Avenue family, Minnesota Music Cafe, Padraigs, Dakota. Late in a month little lies ahead, so these need a next-month fetch or a feed.
- MetroNOME's page is a cached week. Its iCal feed is the real source.
- Cedar and Berlin list 30 past events on the same page, which the reader or the reconcile step has to leave out.
- Dog House, Padraigs, MetroNOME, Dubliner and the feed venues mix in trivia, poker, karaoke and the like.

**Venues listed without a calendar:** none planned. [Req-VEN-11: a venue with no readable calendar is still listed] applies to any venue whose reader does not work out.

### Decisions for Ari

1. **Build the iCal reader?** **Decided: yes (Ari, December 8, 2026).** Beta2 builds it for Bunker's, Driftwood and Uptown Arthouse; Padraigs and MetroNOME can use their feeds through it too.
2. **May the worker read a venue's DICE page** instead of the venue's own site? **Decided: yes (Ari, December 8, 2026).** So Beta2 builds the DICE venue-page reader, for Cloudland, Zhora Darling and Underground (two pages, one per room). Checked the same day:
   - `https://dice.fm/robots.txt` allows every path to a general user agent, which the worker's is. It signals `search=yes, ai-train=no, use=reference` and says nothing about `ai-input`; it blocks named AI crawlers. The structured route still sends event titles to the model to split out the acts.
   - **DICE's terms of use were not read.** The page the venue pages link to is behind a bot check, which was not worked around: <https://dicefm.zendesk.com/hc/sections/4412940081425-Terms-of-Use>.
3. **Green Room, Crooners, Aster, Midway: single-venue readers, a browser, or no calendar?** **Decided: one browser fetch for all four (Ari, December 8, 2026).**
4. **Do Schooner and Blues Saloon stay listed without a calendar for now?** **Decided: no (Ari, December 8, 2026): "the browser reader should read both".** That takes image reading as well as a browser (see "Browser reader" above).
5. **Which gate pages are held out?** **Decided (Ari, December 11, 2026): four, the December 8 captures of 331 Club, Amsterdam Bar and Grill, The Cedar Cultural Center and Dakota.** The first three go through the generic model route and had no model run on them; Dakota's December capture is a later-month capture of a venue held out in C6, which tests drift (C6's plan for the held-out set asked for one, in `alpha/c6-hosted-inference.md`). Cloudland, Zhora, Driftwood and Green Room are not held out, because each has a new reader written for it, so a held-out page would test little. Ari accepts the practice for now without being convinced it earns its cost, and notes two things:
   - **The pool is finite.** Each venue tuned on after being scored is burned, and there are no unlimited venues to replace it. All four are added to the production list at the end of Beta, so they are burned by then. Their held-out score is a single reading, taken once before that.
   - **The catch-all idea.** Ari expects a browser-screenshot reader to be a general fallback ("that's sort of what I had in mind when we started"), so a new venue would mean tweaking the engine, not holding pages back. If that reader is built, a held-out page is also how to test whether it generalizes.

The build plan's Beta2 section and `docs/dev/deferred.md` carry these decisions. Next: `/plan-milestone Beta2`.

## Not in the survey

- Adding the venues to `app/db/seed.py`: that follows the verdict, and `Dep-D16` governs the one venue list.
- Labeling pages: Beta3 does that, for the gate venues only ([DEF-61: The labeled accuracy sample, and the snapshot sampler]). The captures taken here are the starting material.
- Building any reader.
