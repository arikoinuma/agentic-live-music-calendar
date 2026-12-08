# Beta2 venue survey: what each site needs

**Status:** procedure written December 8, 2026; **survey not yet run.** It runs in a **local session**, because it needs a route to the venue websites and, for step 6, Ollama. A cloud session has neither (`AGENTS.md`, "Cloud sessions").

This is the first task of Beta2 (`docs/dev/beta-build-plan.md`, "Beta2 — Venue coverage"). Its job is to turn the 31 venues Ari listed there into a **per-venue answer to "what does reading this site take?"**, so Beta2 builds only the readers the sites need and nothing speculative. It builds no reader itself.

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
| 6 | **Try the model route** on the capture: `uv run python -m agent_worker.local_test --fixture <file> --fetched-on <capture date>`. Read what it produced against the page. | A rough "yes, these are the shows" or "it missed or invented some", not a score. If the page needs no new reader, this is the evidence for "Readable now". |
| 7 | **Record** the row in the results table below, and keep the capture (they are gitignored; the file name is the record). | |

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
| (the 31 venues from the build plan, in its order; rows are added as each is surveyed) | | | | | |

## After the survey

1. **Summarize by reader.** Group the venues by the reader they need. Each reader becomes an item in Beta2's plan, with the number of venues it unlocks, so the cost can be weighed against the coverage. A reader that unlocks one low-tier venue is a candidate for "Not readable, for now".
2. **Raise the decisions that are Ari's:** which readers are worth building, and which venues stay listed without a calendar.
3. **Update the build plan** (the list's category column, and the Beta2 section's items) and `docs/dev/deferred.md` if a reader is new. Write the milestone plan for Beta2 (`docs/dev/implementations/`) from the summary, as `AGENTS.md` requires before any code.
4. **Note anything non-obvious** in `docs/dev/notes.md`.

## Not in the survey

- Adding the venues to `app/db/seed.py`: that follows the verdict, and `Dep-D16` governs the one venue list.
- Labeling pages: Beta3 does that, for the gate venues only ([DEF-61: The labeled accuracy sample, and the snapshot sampler]). The captures taken here are the starting material.
- Building any reader.
