# Dev Notes

Evergreen, standalone findings that don't belong in `env-setup.md` (a sequential
"do this once" runbook) or `docs/arch/arch-initial.md` (design decisions). This
is for reusable gotchas and techniques discovered along the way — things worth
knowing the *next* time something similar comes up, in no particular order.
Add an entry whenever a real debugging session turns up something non-obvious
enough that future-you (or anyone else on this repo) shouldn't have to
rediscover it from scratch.

---

## Railway's dashboard variable editor can silently be out of sync with the live service

**Symptom:** the "raw format" multi-variable editor in Railway's web dashboard
showed correct values (`MODEL_NAME` present, `DATABASE_URL` with the right
`+asyncpg` driver suffix) — but the actual deployed service kept crashing with
`pydantic.ValidationError: model_name Field required`, as if the variable
didn't exist at all.

**Root cause:** the dashboard editor was showing pasted/draft text that had
never actually been committed to the service. There was no error, no failed
save indicator — it just silently didn't match what was live. Confirmed via
the Railway CLI: `railway variables` (linked project) showed `MODEL_NAME`
completely absent and `DATABASE_URL` still missing `+asyncpg`, despite both
looking correct in the dashboard.

**Fix / takeaway:** don't trust the dashboard's raw editor as a source of truth.
Verify (and set) variables through the CLI instead, which writes and reads
directly against the real service:

```
railway link -p <project-name>          # one-time, per machine
railway variable list --kv               # see what's actually live (raw values)
railway variable set KEY=value           # set one — triggers a redeploy by default
railway variable set KEY=value --skip-deploys   # set without redeploying yet
railway redeploy -y                      # redeploy the current deployment
```

`railway status` shows the linked service's live state (`Online` / `Crashed` /
`Deploying`) without needing to check the dashboard at all.

---

## Neon's default connection string breaks `asyncpg` specifically

**Symptom:** `/health/db` returned a 500, and the actual exception (visible via
`railway logs`) was:

```
TypeError: connect() got an unexpected keyword argument 'sslmode'
```

This only surfaced *after* fixing the missing-`MODEL_NAME` crash above — it
was hidden underneath a different failure the whole time.

**Root cause:** Neon's dashboard generates connection strings with
`?sslmode=require&channel_binding=require` in the query string — parameter
names from the `libpq`/`psycopg2` world. SQLAlchemy's `asyncpg` dialect passes
URL query parameters straight through as keyword arguments to asyncpg's own
`connect()`, and `asyncpg` doesn't recognize either of those parameter names
(it has its own, differently-shaped SSL configuration) — so it raises a
`TypeError` rather than silently ignoring them. This would never show up with
`psycopg2` (the sync driver, and coincidentally the wrong one — see
`env-setup.md` Phase 3 for why this project uses `asyncpg`), which is exactly
why Neon's own generated string looks correct at a glance.

**Fix:** strip both `sslmode=require` and `channel_binding=require` from the
query string entirely. `asyncpg` negotiates SSL with Neon correctly on its own
without them being spelled out. Confirmed directly — a real `SELECT 1` against
the production Neon database succeeded immediately once those two params were
removed from the URL, both locally and once applied to Railway's
`DATABASE_URL`.

---

## `@repo/ui` only resolved `.tsx` files — the shadcn button couldn't import its own `cn()`

**Symptom:** `tsc` in an *app* failed with `Cannot find module '@repo/ui/lib/utils'`
as soon as that app imported `@repo/ui/components/button` — while `packages/ui`'s
own `check-types` passed. It was invisible until B1 because nothing outside
`packages/ui` imported a shadcn component yet.

**Root cause:** `packages/ui/package.json` had `"exports": {"./*": "./src/*.tsx"}`.
That maps every subpath to a `.tsx` file, but `src/lib/utils.ts` is a `.ts` file, so
the pattern points at a file that doesn't exist. Inside the package the same import
resolved fine through `tsconfig.json`'s `paths` (`@repo/ui/*` → `./src/*`), which
tries extensions — a second resolution mechanism that masks the broken one. Apps
don't use the package's `paths`; they go through `exports`.

**Fix:** add a more specific entry above the catch-all —
`"./lib/*": "./src/lib/*.ts"`. Longest matching pattern wins, so order is cosmetic
but the specificity matters. If shadcn ever generates `.ts` files elsewhere
(e.g. `hooks/`), each folder needs its own entry.

---

## Tailwind v4 doesn't scan `packages/ui` — shared components render unstyled

**Symptom (predicted in B1, hit and confirmed in B3):** the first calendar page that
imports a `@repo/ui` component compiles, type-checks and renders, but without the
component's classes. B3's filter header (the combobox and select) is the first such page;
the built CSS contained none of the combobox classes until `@source` was added.

**Root cause:** Tailwind v4 generates only the utilities it finds by scanning source
files, and its automatic detection starts from the app's own directory. Class names that
live in `../../packages/ui/src` are outside it, so those utilities are never emitted.

**Fix:** add `@source "../../../packages/ui/src";` to `apps/calendar/app/globals.css`. The
path is relative to the CSS file, which is `apps/calendar/app/`, so it takes **three** `..`
to reach the repo root. **This entry used to say `"../../packages/ui/src"` — that is wrong**
(it resolves to `apps/packages/ui/src`, which doesn't exist, and Tailwind silently scans
nothing). Measured in B3 by building three ways and grepping the CSS for `combobox-chip`:
old two-`..` path → absent; no `@source` → absent; three-`..` path → present. `apps/admin`
has no Tailwind at all, which is why its shared button renders unstyled.

---

## Alembic's `add_column` never creates a Postgres enum type

**Symptom:** an autogenerated migration that adds an enum-typed column to an *existing*
table fails on upgrade with `type "venue_type" does not exist`. Enum-typed columns inside
`create_table` appear to work, which makes this easy to miss.

**Root cause:** Alembic creates enum types only as part of `op.create_table`. `op.add_column`
emits a bare `ALTER TABLE ... ADD COLUMN`, so a type used *only* on columns added to an
existing table (here `venue.venue_type` and `venue.fetch_strategy`) is never created. Types
shared with a new table (`age_restriction`, `setting`, `seating`) work only by luck of
operation order. Autogenerate also never emits `DROP TYPE` in `downgrade()`, which leaves
orphaned types behind. Autogenerate's own `create_table` path creates types with
`checkfirst=False`, so an orphan makes the next `upgrade` fail with `type already exists`;
a hand-written `.create()` defaults to `checkfirst=True` and would silently adopt it, even
with different labels — so the hand-written calls pass `checkfirst=False` too.

**Fix:** create every enum type explicitly at the top of `upgrade()`
(`postgresql.ENUM(*labels, name=name).create(op.get_bind())`), reference them in columns with
`postgresql.ENUM(..., create_type=False)`, and drop them after the tables in `downgrade()`.
Keep the label lists in the migration as frozen copies, not imports from `app/enums.py` — a
migration must keep meaning what it meant when it was written.
`app/tests/test_db_schema.py` runs `upgrade → downgrade → upgrade` and asserts no enum types
survive the downgrade, so a missed drop is a red test, not a surprise.

---

## SQLAlchemy persists enum member names, not values, unless told otherwise

`Enum(AgeRestriction)` stores `"ALL_AGES"`, not `"all_ages"`, even for a `StrEnum`. Set
`values_callable=lambda e: [m.value for m in e]` (done once, in `app/db/types.py`) so the
Postgres labels match `app/enums.py` and `data-model-initial.md` section 4. The silent
failure is that everything works until something compares the database's labels to the API's.
`test_enum_labels_are_the_python_values_not_the_member_names` guards it.

---

## Alembic's `env.py` overwrites the URL — tests must inject a connection

The stock `migrations/env.py` calls `config.set_main_option("sqlalchemy.url",
settings.database_url)` unconditionally, so any test that sets its own URL on an Alembic
`Config` is silently ignored and the migration — including `downgrade base` — runs against the
**dev** database. It also calls `asyncio.run`, which can't run inside pytest-asyncio's loop,
and `fileConfig()`, which disables existing loggers for the rest of the session.
`env.py` now honours `config.attributes["connection"]` (a synchronous connection, obtained via
`AsyncConnection.run_sync`) and skips all three when it is set. If that connection is already
inside a transaction, Alembic's `begin_transaction()` becomes a no-op and never commits, so
commit explicitly afterwards (`app/testing/db.py`, `run_alembic`).

---

## `TEST_DATABASE_URL` in `.env` breaks the whole app

`Settings` forbids unknown keys, so an extra line in `.env` raises a `ValidationError` at
import — for the app, Alembic and every test. pydantic-settings also doesn't export `.env`
values to `os.environ`, so a test fixture reading `os.environ` wouldn't see it anyway. Test
variables (`TEST_DATABASE_URL`, `REQUIRE_DB`) are shell / CI environment only.

---

## A `catch` around a `fetch` breaks `next build` unless it calls `unstable_rethrow` first

In Next 16 (default caching model), a `cache: "no-store"` fetch reached during prerender
**throws** a `DynamicServerError` (`digest: "DYNAMIC_SERVER_USAGE"`) before any network call.
That throw is how Next learns "this route is dynamic". A `catch` that wraps it (into an
`ApiError`) or swallows it (`return null`) fails the build with `Error occurred prerendering
page`, whether or not the API is up. Unit tests can't see it: Vitest has no patched `fetch`.
Call `unstable_rethrow(err)` (from `next/navigation`) first in every such `catch`;
`lib/api.test.ts` and `lib/metro.test.ts` pin it with a hand-built error carrying that digest.
The related `server-only` trap: the package throws on import under Vitest, so
`vitest.config.ts` aliases it to `test/server-only-stub.ts`.

---

## With the API down, a data page is a bare 500 document, and `error.tsx` needs `retry`

Without a `<Suspense>`/`loading.tsx` above the page, a Server Component that throws before the
first flush makes Next answer HTTP 500 with a bare `<html id="__next_error__">` document: no
header, footer or `error.tsx` markup in the server HTML (React's server renderer doesn't run
error boundaries). `error.tsx` renders only after hydration. Adding `loading.tsx` streams the shell
first, but then `notFound()` returns 200 (a soft 404) — a trade-off recorded as [B2-D4: no loading.tsx for navigation] in the B2 plan.
Separately, in Next 16.3 `error.tsx`'s `reset()` re-renders the *same* failed payload; `retry()`
re-fetches, so it is the one a "Try again" button needs.


---

## In Pydantic v2, `X | None` without `= None` is still required — and that decides what the model is told

`time: datetime.time | None` with no default raises a `missing` error when the key is absent, and
it lands in the JSON schema's `required` list — which is what `instructor` sends the model. So
"make `time` optional" needs the default as well as the type, or the schema still tells the model
the field is mandatory (and it invents a value). `agent_worker/tests/test_extraction_schema.py`
pins the exact required set. Related: a field's `description` is part of that request, so how the
model is told to say "not stated" (the fixed phrase "otherwise null") is an instruction, not a
comment.

Two more things found building A2's time handling: Pydantic's `datetime.time` parsing is strict
(`"7pm"`, `"7:30 PM"`, `"8:00pm"`, `"24:00"` are all rejected), while an *integer* like `68400` is
accepted as a timezone-**aware** `19:00+00:00` that will never compare equal to the database's
naive `time`. `agent_worker/normalize.py` is a `BeforeValidator` that converts the unambiguous
spellings and refuses the rest — and it only sees `"n/a"` if the `| None` sits *inside* the
`Annotated[...]`, not outside it.
(Since October 10, 2026 a time with no AM/PM is read as PM — a product decision, see
`requirements-initial.md` — but a two-digit `"10:30"` is still trusted as 24-hour, because that is
the format the model was asked for; only the field description can make the model assume PM there.)

---

## Ollama's `/v1` endpoint ignores `options` — `num_ctx` and `seed` placed there do nothing

Found measuring A2's baseline (Oct 9 2026, Ollama 0.35.0, `gemma4:e4b`). `extract_node` and
`model_eval/run_eval.py` both send `extra_body={"options": {"num_ctx": 32768}}`, which Phase 5 recorded
as a load-bearing fix for Ollama's 4096-token default. Through the OpenAI-compatible `/v1`
endpoint it is **silently ignored**:

- After a `/v1` call carrying `options.num_ctx = 32768`, `GET /api/ps` reports
  `context_length: 4096`. The same option on the native `/api/chat` loads the model at 32768.
- A model warmed at 32768 through `/api/chat` is reloaded back to 4096 by the next `/v1` call.
- `options.seed` is ignored the same way (three identical prompts: varied output). The OpenAI-style
  **top-level** `seed` argument works (three identical outputs), so the eval passes that.
- Effect on the baseline: 10 of 18 runs ended in `IncompleteOutputException`, including all nine
  runs on the three largest text pages (White Squirrel, Midway, Zhora; 66–84 s each), where a
  4096-token window truncates the answer. **Confirmed for White Squirrel (Oct 9 2026)** by replaying
  the exact messages `instructor` sends (schema in a system prompt, JSON mode — 1747 prompt tokens)
  through native `/api/chat` with the same model, seed and `num_predict` 16000: at `num_ctx` 4096 it
  stopped with `done_reason: "length"` after 2349 output tokens (1747 + 2349 = 4096) and the JSON was cut
  off mid-string; at `num_ctx` 32768 it finished (`stop`, 2754 tokens) and parsed to 12 shows, matching
  the page. `instructor` turns that `length` finish into `IncompleteOutputException` — so the failure is
  the context window, **not** the 16000-token `max_tokens` budget (the model never got near it). Phase 5
  attributed the same exception to "interpretive judgment calls"; at least for this page, that was the
  window. Midway and Zhora are not yet re-checked this way.
- **Fixed (Oct 9 2026) with a derived model**, not a code change: `apps/api/ollama/gemma4-e4b-32k.Modelfile`
  (`FROM gemma4:e4b`, `PARAMETER num_ctx 32768`), created with
  `ollama create gemma4-e4b-32k -f apps/api/ollama/gemma4-e4b-32k.Modelfile`. It reuses the same weights
  (`ollama list` shows 9.6 GB for each, but nothing is copied) and a model's *own* default context is the one
  setting `/v1` honours. Set `MODEL_NAME=gemma4-e4b-32k` in `apps/api/.env`. Verified: a `/v1` call to it
  loads with `context_length: 32768` (about 3.4 GB resident here), and White Squirrel through the eval harness
  completed first attempt with 12 shows. Undo: `ollama rm gemma4-e4b-32k` and set `MODEL_NAME` back.
  `run_eval.py` now follows `MODEL_NAME` instead of a hard-coded tag, and still records
  `loaded_context_length` in every results file, so a label run at the wrong window says so. The now-dead
  `options.num_ctx` in `nodes.py` / `run_eval.py` is left in place (it matches Phase 5's code and is harmless);
  remove it when someone next touches those call sites. Other models would need the same treatment.

---

## The Ollama app updates itself, so an eval's environment can change under it

Found closing A2 (October 10, 2026). The A2 labels were measured on Ollama **0.35.0**; the next
morning `curl localhost:11434/api/version` said **0.40.2** — the macOS app had updated itself
(`/Applications/Ollama.app` modified 06:04), and `gemma4-e4b-32k` had been re-created with a new
digest (`654af1bf75f4` vs `08aefbf02b7c` in the results files; the base `gemma4:e4b` weights were
unchanged). Nothing in the code changed, yet a new run is no longer like-for-like with the stored
ones, and behaviours this file records for 0.35.0 (the `/v1` endpoint ignoring `num_ctx`) may no
longer hold. The eval harness stores `ollama_version` and `model_digest` per label for exactly this
reason: **compare them before comparing numbers**, and re-run a baseline when they differ.

---

## A nested `acts` object made the model stop splitting acts

Found closing A2 (October 10, 2026), from the stored eval results. With `acts: list[str]` and the
description "The name(s) of the act(s) performing", `gemma4:e4b` split "Lent w. Gills, Boomdagger"
into three acts on most multi-act listings. With `acts: list[ActExtraction]` (an object with a
`name`, plus optional per-act time and order) and the description "The act(s) performing", it
almost always returned **one** act named with the whole title: Zhora went from ~17 of 23 shows
split to 0 in every run. The richer schema was measured for completions and leaks, and this
slipped past because nobody compared act counts across labels. Takeaway for schema changes: when a
field's *shape* changes, re-check the field's own content, not just whether the output parses.
Cause not yet isolated (the shape or the lost "name(s)"); A2.1 tests it
(`docs/dev/implementations/alpha/a2-extraction-schema.md`, Eval results › Addendum).

---

## A browser-saved fixture is not what the pipeline fetches

Found planning A2.1 (October 10, 2026). A2's eval fixtures were Chrome "Save Page As" captures —
the page *after* JavaScript ran. The pipeline fetches with one plain `httpx.get`, which runs no
JavaScript. One plain GET per venue showed the difference decides everything:

- **Zhora Darling**: the saved page had 24 listings (and 24 schema.org `MusicEvent` blocks); the
  plain fetch has 314 characters of visible text and no events. The DICE widget draws both
  client-side.
- **Midway**: the saved page had a full month grid; the plain fetch gets **HTTP 403** and a
  Cloudflare "Enable JavaScript and cookies to continue" page — a bot challenge. Not something to
  work around ([A2.1-D3: unreachable venues stay out of A2.1]).
- **White Squirrel** and **Terminal Bar**: the same listings either way (and White Squirrel's
  schema.org JSON-LD is server-rendered, so it survives the plain fetch).

So an eval built on browser captures measured two pages production never sees. A2.1's fixtures
are captured with the pipeline's own fetch (`agent_worker/model_eval/capture.py`, which calls
`nodes.fetch_html`). Rule of thumb: **capture fixtures with the same code that fetches in
production**, and when a page is thin (`capture.py` warns under 500 visible characters), the
listings are being drawn by a script.

---

## A gate with nothing in scope must not pass

Found smoke-testing A2.1's scorer (October 10, 2026). `scoring.gate(runs, route="jsonld")` over
a label where no page took the JSON-LD route returned PASS with zero failures — "every run met
every tier" is vacuously true of no runs. It printed as "gate [jsonld]: PASS", which reads as
evidence the route works. The gate now counts the pages in scope and never passes on zero
(`test_a_gate_with_no_pages_does_not_pass`); `--compare` shows such a scope as "n/a (no pages)".

*Rechecked October 10, 2026 on Ollama 0.40.2:* `/v1` still ignores `options.num_ctx` (a request for 8192 left
`gemma4-e4b-32k` loaded at 32768 per `/api/ps`), so the derived model is still how the working window is set.

---

## `PlainYearMonth.toLocaleString("en-US", …)` throws

Found writing B3's month dropdown labels (`lib/dates.ts`). `Temporal.PlainYearMonth.from("2026-10")
.toLocaleString("en-US", { month: "long", year: "numeric" })` throws `cannot format PlainYearMonth with
calendar iso8601 in locale with calendar gregory`: a year-month has no day, so the polyfill refuses to
guess which calendar to apply. Go through a full date instead — `ym.toPlainDate({ day: 1 })
.toLocaleString(...)` gives "October 2026". (`PlainDate` and `PlainTime` format fine; and a `PlainDate`
prints the same text under any `TZ`, because it has no zone to shift.)

Related: Temporal objects throw on `<`, `>` and `<=` (their `valueOf()` raises on purpose, so a bare
comparison can't silently compare strings). Use `Temporal.PlainDate.compare` / `PlainTime.compare`.

---

## The shadcn CLI in this monorepo: run it from `packages/ui`, then fix what it writes

B3 added the combobox and select (`pnpm dlx shadcn@latest add combobox select`). Four surprises, none
visible until the files were on disk:

1. **Run it from `packages/ui`, not `apps/calendar`.** From the app it stops with `Could not resolve the
   following aliases … ui` — the app's `components.json` points `ui` at `@repo/ui/components`, which the
   CLI can only resolve from inside the package that owns that tsconfig path. (`--dry-run` is safe and
   shows the file list first.)
2. **It writes `import { cn } from "cn"`** into every generated file and adds an unrelated npm package
   called `cn` to `packages/ui/package.json`. The repo's helper is `@repo/ui/lib/utils`. Rewrite the
   imports and remove the dependency.
3. **It offers to overwrite `components/button.tsx`** (the combobox depends on `button`). The registry
   version differs from ours only in that same `cn` import, so restore ours with `git checkout`.
4. **Its dependencies come along**: `combobox` also writes `input-group`, `input` and `textarea`, and
   imports `lucide-react`, which `apps/calendar` had but `packages/ui` didn't (pnpm doesn't hoist across
   workspaces, so `@repo/ui` failed to resolve it until it was added to `packages/ui/package.json`).

---

## A scroll container must be the grid item itself, or it widens the page

Found checking B3's calendar rows (`app/_components/calendar-grid.tsx`). A grid item's automatic minimum
width is its content's min-content width — *unless the item is itself a scroll container*, whose automatic
minimum is 0. So a row `<div class="overflow-x-auto">` that is the direct child of a `1fr` grid track
scrolls sideways on its own. Wrap it in a bare `<div>` and that wrapper's minimum becomes the combined width
of every venue column: the track grows to fit it and the **page** scrolls sideways. Measured in headless
Chrome on the real calendar, page `scrollWidth` with the scroller direct / wrapped / wrapped with `min-w-0`:
768px **768 / 1232 / 768**, 1024px **1024 / 1232 / 1024**, 1280px **1280 / 1296 / 1280** (only 16px there, easy to
miss — test at tablet width), and at 375px **375 / 375 / 375**: below `md` the row is block flow, where a wrapper is
harmless. The fix for a wrapper is `min-w-0` (or `minmax(0, 1fr)` on the track).

Also: `position: sticky` sticks only within its own grid *area*. In a one-column grid that is the heading's
own row, so it never sticks; below `md` the row is plain block flow (the `<li>` is the containing block),
and only from `md` up is it a two-column grid.

---

## An unchanged retry at temperature 0 is the same call — including attempt 3 when attempt 2 failed the same way

Found by A3's graph test, not by reading. The pipeline runs at temperature 0, so a retry that sends the same
request returns the same answer (A2.1's `a21-confirm`: five runs, byte-identical). A3 makes each retry
different by adding a hint built from the findings that failed. But the hint for attempt 3 is the union of every
earlier attempt's findings, and if attempt 2 failed the *same* check as attempt 1, that union is the same text as
attempt 2's: on a machine with no larger model to swap in, attempt 3 was byte-identical to attempt 2. The last
attempt therefore adds a sentence of its own (`policy._FINAL_PAGE_ADVICE`). Anything that builds retry requests
from history needs a test that asserts *consecutive attempts differ*, not just that "a hint is present".

## `labels_sha` is a hash of the whole file, comments included

`results_file.labels_sha` is the SHA-256 of `labels.py`, and the committed baselines record it (`68539c30…` for all four `c5-*` ones).
`evaluating-model-performance.md` says two runs with different values were scored against different labels and are not comparable. So
**any edit to `labels.py`, even a comment, changes the hash** and makes the next run look incomparable with the baselines although no
label changed. The C5.1 move renamed a folder named in one comment there (`# eval/capture.py`) and changed the hash; code review caught
it, because the report prints the stored hash and never recomputes it, so the golden-output check could not. The comment was
restored, and it still says `eval/capture.py`. When a label really changes, the hash should change: say so in the log.

Beta2's spelling rename edited `labels.py`, so its hash changed with no label changing. `make eval-policy` refuses to pool
runs with different hashes: rescore the older run first (`--rescore <label>`), which records the current hash.

## A fixture-based test can't run in CI: `model_eval/captured_pages/` and `model_eval/results/` are gitignored

The venue pages and the stored eval results are not in the repo, so CI and a fresh clone have neither, and the
existing tests never read them (`test_extraction.py` says so). Tests that need real pages are therefore a separate,
local-only layer that skips when the data is absent (`tests/test_validation_on_real_pages.py`, visible with `-rs`);
everything CI must prove is tested on small synthetic pages in the fixtures' shapes, with any real artefact pinned as
a literal (the SHA-256 of today's four request texts, checked locally against `a21-review2.json`).

## An image `src` with `&amp;` isn't a substring of the HTML that contains it

`<img src="a?b=1&amp;c=2">` is read by the HTML parser as `a?b=1&c=2`. A model that copies the URL from the
cleaned text writes `&`, so `url in page_html` is false for a URL it copied correctly. The pipeline's image check
(`validation.verify_image_url`) and the eval's `invented_image_urls` compare against the *unescaped* HTML. The eval's
old check (against cleaned text) also counted every JSON-LD URL as invented (225 in `a21-confirm`), since a
structured source's URL never appears in visible text; it now skips `jsonld` and `image` runs.

---

## Two ways a calendar page scrolls sideways that no unit test can see, and the measuring trap that hid one

Found in B4 by measuring `document.documentElement.scrollWidth` against `clientWidth` in headless Chromium at 375px.
Both are the same family as [B3-K5: date row scroller in calendar-grid] (what the scroll container actually contains):

1. **`.sr-only` inside a scroll container widens the page.** `sr-only` is `position: absolute`, and an `overflow-x: auto`
   container does not clip an absolutely positioned descendant whose containing block lies *outside* it. B4 put a
   visually hidden ", show details" in the show block's link; the block lives in the calendar's per-date scroller, so on
   the four-venue row the hidden text sat far to the right and `/` measured **889px wide on a 375px phone** with no
   visible element out of place. The fix is `relative` on the link, so the link is the containing block and the text
   scrolls and clips with its row. Any `sr-only` inside the grid needs the same.
2. **A long unbreakable value in a `grid-cols-[auto_1fr]` list widens it.** A grid item's automatic minimum width is its
   longest unbreakable word, and the detail pages print URLs and emails scraped from the web: a calendar URL pushed
   `/venue/3` 9px past a 375px screen. `min-w-0 [overflow-wrap:anywhere]` on the `<dd>` (`DetailRow`).

**The measuring trap:** `/` streams ([B3-D4: streaming with Suspense skeleton]), so `waitUntil: "load"` can fire before the Suspense body arrives, and the
page measures as the skeleton: `/` read "fine" at 375px until the check waited for `networkidle`. Measure a streamed
page after its body is in.

## `pkill -f next start` kills the shell that runs it

The pattern matches the shell's own command line (it contains "next start"), so the shell dies with exit 144 and the
rest of the command never runs. Find the server's pid with `ps -eo pid,args | grep "[n]ext-server"` (the bracket keeps
grep from matching itself) and kill that.

---

## A graph node wrapper must not use `functools.wraps`, and BSON cannot store a `date`

Two things found while building A4's audit wrapper (`agent_worker/trace.py`), both verified, not assumed.

**`functools.wraps` hides LangGraph's `runtime` parameter.** LangGraph decides whether to inject the runtime
context by inspecting the node function's signature. `functools.wraps(node)` makes the wrapper report the
*inner* node's signature, which has no `runtime`, so nothing is injected and the call fails with
`TypeError: inner() missing 1 required positional argument: 'runtime'`. The message names the inner function,
not the cause. Declare `runtime: Runtime[WorkerContext]` on the wrapper itself and don't copy metadata onto it.

**`pymongo` cannot encode `datetime.date`.** `bson.encode({"d": datetime.date.today()})` raises
`InvalidDocument`. Anything untyped that reaches a Mongo document (an extraction's `notes` dict) has to go
through `pydantic_core.to_jsonable_python` first (`agent_worker/staging.document_for`). A `datetime.datetime`
is fine; BSON stores it natively.

## MongoDB 8.x will not start on Docker Desktop's current kernel

`make db-wait` reported "timed out after 30s", but the real cause was the mongo container exiting at
startup: `MongoDB cannot start: Linux kernel versions 6.19 and newer has a known incompatibility`
(SERVER-121912). Docker Desktop's VM runs `7.0.12-linuxkit`, so every `mongo:8.0.x` tested exited with this
guard. `docker compose ps -a` and `docker compose logs mongo` show it; the timeout message does not.

`mongo:7.0` (v7.0.45 when tested) starts and answers ping. Pinned in `docker-compose.yml` instead of
`mongo:8`, which departs from [A4-D3: Mongo runs locally in docker compose] in `a4-auditability.md`. Setting `GLIBC_TUNABLES=glibc.pthread.rseq=1`
gets `mongo:8.0` past the guard and it then answers ping, but it bypasses a check MongoDB added for a real
incompatibility, so it was not used. Revisit the pin when Docker Desktop's kernel or a MongoDB 8.x patch
changes.

## Reconcile (A5): where "absent from the page" can go wrong

- **"Not in the validated list" is not "not on the page".** `validation.excluded` and `Finding.show_index` index the RAW
  `state.extraction.shows`, not `validated_extraction.shows` (which has the excluded shows taken out). A listing left out
  for naming no act is still on the page and may be a real show the act splitter missed, so it protects a stored show on its
  date from the soft delete; one left out for an implausible date is not evidence the page reached that far. Validation excludes a show for
  naming no act BEFORE it checks the date, so an implausible-dated placeholder ("Private event", 2028) arrives as a no-act
  exclusion too; `excluded_listing_dates` re-checks plausibility itself. Reading the wrong list protects the wrong dates,
  silently. `reconcile.excluded_listing_dates` is the one place that does it.
- **A reader that returns an empty list is not the same as a reader that failed.** Reconcile treats "nothing stored" as
  "insert everything". The read therefore raises, and the run stops, rather than falling back to an empty calendar
  (`trace.read_calendar`; test_an_unreadable_calendar_stops_the_run_with_no_reconcile_row).
- **`None == None` is `True` in Python and not in SQL.** The null-time pairing is where this bites (a naive
  `listing.time == stored.start_time` pairs two different untimed shows but not an untimed one with a timed one).
- **Venue ids in DB tests are not 1, 2, 3.** Sequences don't reset when a test's transaction rolls back, so a test that
  needs a venue reads the seeded ids (`load_venues`) rather than hard-coding them.

---

## Component tests: five things that cost time, found while setting up B5

All verified, not assumed (`docs/dev/implementations/alpha/b5-frontend-testing.md`, "Checked").

**A `.test.tsx` file fails to parse: `Unexpected JSX expression`.** The app's tsconfig sets `"jsx": "preserve"`
(Next compiles JSX itself), Vite 8 transforms with Oxc and honours that, so JSX reaches Node untouched.
`vitest.config.ts` needs `oxc: { jsx: { runtime: "automatic" } }`. The next error, `document is not defined`,
just means the file is still in the node environment (the extension picks it: `.tsx` is jsdom).

**jsdom 30 needs a newer Node than the cloud sandbox has.** Its range is `^22.22.2 || ^24.15.0 || >=26.0.0`;
the sandbox runs 22.22.0. `jsdom@^29` (`^20.19.0 || ^22.13.0 || >=24.0.0`) runs everywhere we do. A
Dependabot bump to 30 will probably pass CI (`node-version: 24` takes the newest 24.x) and fail a cloud
session or a laptop on an older 24.x. `@testing-library/dom` is a *peer* of `@testing-library/react` 16 and
must be installed explicitly.

**`fireEvent.click` never opens Base UI's combobox.** No option appears, even after waiting. `userEvent` does,
and after an awaited `user.click` the option is already in the DOM. Mock `useRouter` with `vi.hoisted`: a
`vi.mock` factory that reads a top-level `const` eagerly fails with `Cannot access 'push' before
initialization`; with no mock at all the component dies with `invariant expected app router to be mounted`.

**jest-dom's matchers refuse elements from a `DOMParser` document.** `toHaveAttribute` on a script parsed with
`new DOMParser().parseFromString(...)` fails with `received value must be an HTMLElement`, because that
document has no `defaultView`. Use `getAttribute` there. (That parse is needed to test JSON-LD: a Testing
Library `render` sets the script text through `innerHTML`, which never treats `</script>` as an end tag, so
a client-render test stays green even for an unescaped `JSON.stringify`.)

**jsdom is not a browser, and Base UI knows it.** Base UI sets `env.jsdom` from the user agent and takes
different paths under it (it returns early around `getBoundingClientRect`, and skips part of its virtual-click
detection). Tests of the filter header therefore prove URLs, names and presence, not positioning or pointer
behaviour; a test that depends on those belongs in a real browser (Playwright).

**To compare a streamed page before/after a refactor, use a real browser.** Raw server HTML differs between
runs even when the page is identical (Suspense chunks arrive in whatever order the parallel API calls
return), and jsdom with scripts enabled never runs Next's `$RC` swap, so it "agrees" on two skeletons. Dump
`<main>` from headless Chromium instead (`--headless=new --no-sandbox --virtual-time-budget=8000 --dump-dom`),
strip `<script>`, and print the article and skeleton counts beside the verdict so a pair of skeletons can't
pass. Also: a bundle grep for `jsdom` always hits Base UI's own user-agent sniffing; grep for
`testing-library` and `user-event` instead.

## Two clocks in the end-to-end job, deliberately nine days apart (C2)

**Since C2 the API's window follows a real clock, and the browser suite pins both.** The routes start the default
window at the metro's local "today" (`app/clock.py`, `metro_today`, from the injected `get_now`). Until C2 the sample API
ignored the clock (its window was the constant `START`, September 28), and the Next server's `metroToday` (`lib/dates.ts`)
was the only real clock in the app. Now the end-to-end job pins both (`apps/calendar/e2e/support/clock.ts`): Next to
October 7 (`E2E_NOW`, so the "Today" row is in the middle of the window) and the API to noon on September 28
(`E2E_API_NOW`, so the served window is September 28 - October 25, which `lib/fixtures` and the specs expect). They differ
on purpose; production has one clock. `clock.test.ts` fails if either pin stops agreeing with the fixture's window, and the
Python tests (`test_routers.py`, `test_clock.py`) cover the real single clock, including the UTC-vs-Minneapolis date and the
year and daylight-saving turns.

**The API's pin is a dependency override in a module production never imports** (`app/testing/e2e_app.py`), not an
environment variable the real app obeys. `test_no_testing_imports.py` enforces that nothing in production imports
`app.testing`.

The old version of this section said the home page could empty on October 26 because the window rolls with the clock. That
was wrong for the sample API (found while planning B6) and became true in C2, once the routes read the metro's real date; a
hosted database with no recent worker run shows an empty calendar (`alpha-deployment-plan.md`, [Dep-D12: Production shows an empty calendar until a worker run fills it]).

**Freeze the clock by patching `Date.now` and nothing else.** `globalThis.Date = class extends Date { … }` crashes the
Next server at import (`TypeError: Date.UTC is not a function`, thrown while the Temporal polyfill loads), and the whole
app 500s. The Temporal polyfill reads `Date.now()` for `Temporal.Now`, so `Date.now = () => FROZEN` in a
`NODE_OPTIONS=--import` preload is enough (`e2e/support/fake-now.mjs`). Playwright's `page.clock` fakes only the browser's
clock; a Server Component never sees it.

## Playwright and the end-to-end suite (B6)

**`next build` type-checks `e2e/`.** The calendar's tsconfig includes `**/*.ts`, so a type error in a Playwright spec fails
the production build (and so a Vercel build), not just `pnpm check-types`. A throwaway probe file left in `e2e/` does it
too: delete probes before you build.

**Playwright's default `testMatch` also collects `*.test.ts`.** Those are Vitest files here, which import `vitest` and
cannot load under Playwright (it lists 0 tests). `playwright.config.ts` sets `testMatch: "**/*.spec.ts"`; keep specs
`*.spec.ts` and unit tests of the support code `*.test.ts`.

**Playwright's `getByRole` has no `current` option** (Testing Library's does). Find "today's row" by the "Today" badge and
assert `aria-current="date"` on it.

**A real browser's accessible name differs from jsdom's.** The "…, show details" suffix is a visually hidden block, so
Chromium reports `9:00 PM – 11:30 PM , show details` (a space before the comma); jsdom, with no layout, gave B5
`…PM, show details`. Match such names with `\s*`.

**While a combobox popup is open, the whole page behind it is `aria-hidden`** (Base UI marks everything outside the popup;
finding [B6-F2: hidden focus under open combobox popup]), so `getByRole` finds nothing there and a screen reader cannot read it. A multi-select's popup stays open
after a pick: press Escape before asserting on the page.
Cause (B6 Step 8): Base UI 1.7.0 forces the popup modal when the combobox's input is outside it (`focusManagerModal =
!inputInsidePopup || modal`), so the `modal` prop does nothing for our layout, and its focus manager `aria-hidden`s everything
else while the popup is open. Tab is not trapped: focus moves on into the page and the popup stays open. The only way to
remove the flag is the "input inside the popup" pattern, a different control.

**A test that ends mid-prefetch makes Next log `⨯ Error: The destination stream closed early.`** A production page
prefetches the pages its links point to as streamed responses; closing the browser on one makes React abort that render
and log it. Harmless, but alarming. `e2e/support/test.ts` waits for the page's in-flight requests before the browser closes.

**eslint-plugin-react-hooks mistakes Playwright's fixture callback `use` for React's `use()` hook.** The rule is switched
off for `e2e/**/*.ts` in `eslint.config.js`. Also, `eslint-plugin-turbo` (with `--max-warnings 0`) rejects any
`process.env.X` it has not been told about: `turbo.json` declares the e2e ones under `globalPassThroughEnv`.

**The sandbox cannot download Playwright's browser** and ships an older Chromium (`/opt/pw-browsers/chromium`) than
Playwright 1.64 expects; it works. `scripts/cloud-setup.sh` exports `E2E_CHROMIUM_PATH` for it.

**A `focus` handler that scrolls runs for a mouse press or a tap too, and swallows the click.** Chromium focuses a link on
mouse-down; if the handler moves the page (or a scroller) before the mouse-up, the release lands on something else and
nothing navigates. Guard such handlers with `target.matches(":focus-visible")` (keyboard focus only). `ScrollRow` does; its
pointer journey is `e2e/venue-row-pointer.spec.ts`. Test it with raw `page.mouse` / `page.touchscreen` coordinates on the
VISIBLE part of a partly visible control, and with a viewport tall enough that the control is on screen (a press below the
fold reaches nothing and the test fails for the wrong reason).

Browser tests (B6, C2) pin both clocks to dates that agree with the sample window. **Whenever `testing/sample_data.py` changes, move
the pinned dates in the same change** (`clock.test.ts` fails if you don't). See `alpha-build-plan.md`, B6, "Standing rule: the test clock".

---

## With asyncpg, only integrity violations are an `IntegrityError`; an overflow is a plain `DBAPIError`, and a dropped connection has `sqlstate = None`

**Symptom (found in A6 plan review, before any code):** a handler that caught `(IntegrityError, DataError)` to mean "the
database refused this row" did not catch a `Numeric(10, 2)` overflow, and a `getattr(err.orig, "sqlstate", "")[:2]` raised
`TypeError` on a real lost connection.

**Cause:** SQLAlchemy's asyncpg dialect maps `asyncpg.exceptions.IntegrityConstraintViolationError` to `IntegrityError` and every
other server error to the generic `Error` (`dialects/postgresql/asyncpg.py`, `_asyncpg_error_translate`), so `DataError`
never occurs, and a SQLSTATE class 22 error (a data exception: overflow, a NUL byte, a bad enum text) is a plain
`DBAPIError`. The dialect always SETS `orig.sqlstate`, to `None` for a client-side error, so a dropped connection (an
`InterfaceError`, `connection_invalidated = True`) has an attribute that exists and is `None`: a `getattr` default is never used.

**Fix / lesson:** classify by the SQLSTATE class the database reports (`calendar_writer.is_decision_error`: 22 or 23 is about the
row, anything else is about the connection or us), and read it as `getattr(err.orig, "sqlstate", None) or ""`. Measured on
SQLAlchemy 2.0.52 / asyncpg 0.32.0. `tests/fakes.py` builds the real shapes.

---

## In the DB tests a second session's "separate" commit is not separate: it nests inside the first session's savepoint

The test factories bind every session to one connection in `create_savepoint` mode, so a session opened while another is mid-
transaction creates a savepoint INSIDE the first's, and rolling the outer one back undoes the inner one's "committed" work. A test
that asserts "a rolled-back write left no audit row" cannot tell a writer that used one transaction from one that wrote the audit
row through a second session (the [A6-M2: audit rows roll back with the write] mutation). Only counting the sessions catches that (`test_a_write_uses_exactly_one_session`),
or a test on a real engine instead of savepoint mode. A failure raised AFTER the rows were produced
(`test_audit_rows_roll_back_with_the_write`) catches a different mistake, a `commit()` before the rows are added, and passes a
writer that used a second session.

---

## Inside a test transaction `now()` never moves, so `updated_at` assertions need a literal past value

`TimestampMixin.updated_at` is `server_default=now()` / `onupdate=func.now()`, and `now()` is the start of the OUTER test transaction.
Two readings of it are equal, so "did this row get rewritten" cannot compare before with after (the same trap as `finished_at`, [A4-CR1-5: finished_at uses worker clock]).
Seed the rows with a literal past `updated_at` and assert the value against that literal.

---

## pytest imports every file its `python_files` globs match, tests or not, and `--collect-only` won't show it

pytest's default `python_files` is `test_*.py` and `*_test.py`. `agent_worker/local_test.py` (a manual script: real Postgres, MongoDB and
Ollama) matches the second glob, so any `testpaths` that includes `agent_worker/` makes pytest **import it on every run**. It was invisible
while `testpaths` listed only `agent_worker/tests`, and it stays invisible in `pytest --collect-only`, whose tree lists only modules that yield
test items: a module that is imported but defines no tests doesn't appear (A7 measured this with a top-level `print("PROBE")` and `-s`).
Today the import has no side effect because the work sits under `if __name__ == "__main__"`; a module-level call added later would run on every
pytest.

**Fix / lesson:** `python_files = ["test_*.py"]` in `pyproject.toml`, so only `test_*.py` is ever a test module, and
`app/tests/test_pytest_config.py` fails if the glob or `testpaths` regress (it walks the whole tree, not just `testpaths`, so it is red on a
config that only widens `testpaths`). To check whether pytest imports a file: add a top-level `print` and run `pytest --collect-only -s -q`.

---

## Dependabot alerts: a cloud session can't read them, and the count overstates the work

**Symptom:** the Security tab showed 117 open alerts; `gh api repos/.../dependabot/alerts` in a cloud session returned `403 Resource not
accessible by integration`.

**Root cause:** the session's token lacks the `vulnerability_alerts: read` permission (the 403's `X-Accepted-Github-Permissions` header names
it), and GraphQL and the global `/advisories` API are blocked for sessions. An export run on Ari's own machine, where `gh` is logged in as the
owner, works. A third-party "export alerts" Action is not worth it: it would be handed a token that reads the unpatched-vulnerability list,
and on this public repo an uploaded CSV artifact is downloadable by other signed-in users.

**Fix / lesson:** the count is misleading in two ways. Dependabot raises one alert per advisory per manifest, so `next` pinned in three
places turned 9 advisories into 27 alerts. And its `runtime` / `development` label follows `dependencies` vs `devDependencies`, so the
`shadcn` CLI (a build-time scaffolding tool) made ~48 alerts read "runtime"; 116 of 118 did. Triage by root cause (which direct dependency
drags the vulnerable one in), not by the flat list or the label. `.claude/skills/dependabot-triage/` (`/dependabot-triage`) does this:
`triage.py fetch` tries `gh` and exits 3 on a 403/401, at which point the skill stops and tells Ari to re-run it in a local session (no paste
step), then `triage.py summarize`, then `pnpm audit` / `pip-audit` and `triage.py chains` to find the levers. The 403 is a GitHub App token
(GitHub's "integration") without `vulnerability_alerts: read`, not a limit on `gh` itself: PRs, check runs and the dependency-graph SBOM all
work from a cloud session. Measured on the
2026-10-21 export: 118 alerts reduced to about six fixes, and the lockfile audits reconstructed 114 of them.

---

## A `viewonly`, `lazy="raise"` relationship fails in the first test, not in production (C2)

SQLAlchemy's default relationship loading is lazy: touching `show.venue` runs a query. Under asyncio that is a
`MissingGreenlet` error, and only on the code path that touched it. The models' relationships are `viewonly=True,
lazy="raise"` ([C2-D4: relationships read-only, lazy raise]), so touching one that the query did not load raises immediately with the attribute's name, and every
query names what it loads (`app/queries.py`, `_show_loads`). Load a to-one side with `joinedload`, the to-many lineup with
`selectinload`: a `joinedload` on the lineup fails with "The unique() method must be invoked on this Result", because the
join repeats each show once per act. `test_the_statement_count_does_not_grow_with_the_number_of_shows` pins the count.

---

## A route test that loads rows and reads them back in one session never sees the column types (C2)

The route tests write the sample world with a session and the route reads through the same one, so without
`session.expunge_all()` between them the route is handed the loader's in-memory objects: `Decimal('10')` where Postgres
stores `Decimal('10.00')`. The `sample_client` fixture expunges after loading ([C2-PR1-2: shared session between route tests and C2-T4]). Any test that edits a row and then
calls a route needs the same `await session.flush(); session.expunge_all()` (`_settle` in `test_routers.py`).

---

## Postgres collation is not a rule a test can state, so lists are sorted in Python (C2)

`ORDER BY name` follows the database's collation, which differs between a laptop's Docker image, the cloud sandbox
(Postgres 16), CI (18) and Neon, and none is verified to sort like Python. `app/queries.py` sorts venues and artists by
`(name.casefold(), id)` and shows by `_ordering`, in Python, on bounded row counts. This departs from the style guide's
"SQL-first, Pydantic-second" on purpose.

---

## A seed that only inserts never removes a venue (C2)

`make seed` adds venues missing from `app/db/seed.py`'s list and leaves the rest. A database seeded before C2 keeps the
Midway Saloon and Zhora Darling after the list dropped them, and the worker keeps fetching them. `make db-reset` is how a
local database gets the current list; a hosted one needs the rows deleted by hand.

---

## A plain `uv lock --upgrade` moves SQLAlchemy to 2.1 and openai to 3.x, and two typing assumptions break (C2)

Runtime is unaffected (the whole suite passes on the upgraded set); mypy fails. **SQLAlchemy 2.1** types `select(Show)` as
`Select[Show]` where 2.0 says `Select[tuple[Show]]`, so a function annotated with the row type is wrong on one of them:
`app/queries.py` annotates its statements `Select[Any]`, which both accept. **openai 3.x** builds its errors from
`httpx2.Request`, where 2.x takes `httpx.Request` (starlette's test client now nags about `httpx2` too); the tests make an
`APIConnectionError` through `fakes.connection_error()`, which passes the request as `Any`. CI is unaffected by an upgrade
until the lockfile changes, because it runs `uv sync --locked`; so a dependabot bump of either package is where this would
have surfaced. Verified on both the locked set and a full upgrade (ruff, mypy, 941 tests).

---

## Renaming a CI job leaves the branch ruleset waiting on a check that never reports (C2)

The `main` ruleset requires checks by their job `name:` string. C2 renamed the e2e job from "...on sample data" to "...on
Postgres"; the new job ran and passed, but the PR showed "8 successful, 1 expected" because the required name no longer existed
on the branch. GitHub does not time this out. The job name is restored; rename a required job only together with the ruleset
(Settings > Rules), and expect every open PR to wait until both match.


---

## Vercel previews failed because the Preview environment had no `API_BASE_URL` (C3)

The five preview builds attempted around October 15, 2026 (branches such as `a4-auditability`) all ended in `ERROR`: `next build`
prerenders `/artists`, which calls the API, and `lib/api.ts` throws `API_BASE_URL is not set` when the variable is missing
(Vercel's deployment log, `calendar#build`). Only the Production environment had the variable. Every deployment since is a
production build from `main`; no preview build has been attempted for any branch since because the project's
`previewDeploymentsDisabled` is `true` (read with `vercel api /v9/projects/<id>`; the Git link, production branch `main` and
Ignored Build Step were normal). Fix: turn Preview deployments back on and set
`API_BASE_URL` for Preview (C3 Step 5). Also: the project's deployment protection is on (`ssoProtection`,
`all_except_custom_domains`), so a preview URL asks for a Vercel login; open it signed in to check `/health`.

---

## A route handler's `request.url` is not the visitor's host (C4)

Against `next start`, `request.url` inside a route handler (not the proxy: there, `NextResponse.redirect(request.nextUrl...)` came out relative and correct) reflected the server's own bind address (`http://localhost:3210/...`),
not the `Host` the client sent, so an absolute redirect built from it (`NextResponse.redirect(new URL(path, request.url))`) pointed at
the wrong host. The gate's login therefore sends a relative `Location` (`/venue/3`), which always stays on the host the visitor used
(`lib/gate-enter.ts`). Redirects to a metro's host are built from the configured zone, not from the request. Also learned while
building C4: the matcher test helper in Next 16.4.1 is `unstable_doesMiddlewareMatch` (the bundled docs name
`unstable_doesProxyMatch`, which is not exported); a `proxy.ts` may import `server-only` modules and builds fine; `alternates.canonical:
"./"` resolves per route against `metadataBase`; and a route file may export only its HTTP handlers, which is why the gate's and the
proxy's logic live under `lib/`.

## Railway config-as-code is closed to services that never used it (C3)

C3 added `apps/api/railway.toml` and pointed the service's "Config file path" at it. Railway ignored it: the pre-deploy
migration did not run and production stayed at the old Alembic revision (`alembic current` against production showed
`67609c405218`). The service settings page carries the cause: Config as Code is deprecated, existing files keep working until
2026-12-01, and since 2026-08-28 services that have never used it cannot opt in. Its replacement, Infrastructure as Code
(`.railway/railway.ts`, `railway config plan/apply`), documents start, build, healthcheck and env keys and no pre-deploy key.
We set the three values in the dashboard instead (`environments.md`, "Railway service settings") and deleted the file and its
test. Read a deployment's details page for a "Pre-deploy command" row, and check `alembic current`, before trusting a config
file; a green `/health` proves nothing about it.

## A wildcard domain covers one label, and a changed gate password reaches only new deployments (C4)

On Hobby, Vercel accepted `*.staging.pebblebeats.com` bound to branch `main`, with the zone apex and `msp.staging.` beside
it. The wildcard certificate covers one label, so `a.b.staging.pebblebeats.com` fails with `ERR_CONNECTION_CLOSED` before the
proxy runs; the bad-host redirect is only reachable for one-label hosts (`www.`). Separately, editing `SITE_GATE_PASSWORD`
changes nothing on an existing deployment: an older preview URL kept the old password and let in a browser that already held
its `__Host-gate` cookie, which looked like "the gate stopped working". Test on the newest deployment in a private window
(`environments.md`, "As built"). Turborepo's strict env mode also warned that the variable was missing from `turbo.json`
though the proxy reads it per request; it belongs in `globalPassThroughEnv` beside `APP_ENV`.

## A page's visible dates can be a day late while its embedded events are right (C6.1)

Found on Hook & Ladder (November 5, 2026). The fetched page prints each evening show's month and day one day late (34 of 41
events), because the server renders them in UTC and a script corrects them in the browser; Ari's screenshot of the live site
and the text the worker reads disagree for that reason. The page never says UTC: that is an inference from the arithmetic.
The right dates are in the event URL slugs (`...-november-06-2026-730408`) and in an `<astro-island>` whose `props`
attribute holds all 41 events as JSON with the metro's offset (`2026-11-06T18:30:00.000-06:00`). A model cannot fix a date the
visible text states wrongly, so `sources/embedded_events.py` reads the island (the structured route, `structured_source`
`"astro-island"`), and `validation.check_slug_dates` warns when a show's date disagrees with its slug. Three traps found
while planning it: a timestamp is not a start time merely because it is one (a feed that writes `T00:00:00Z` for a date would
move to the previous evening if converted, so a midnight in its own offset is read as a date, [C6.1-D3: which time is the start time]); the `under reported`
check compares the extraction with the visible dates and so fires on exactly this page ([C6.1-D10: under-report check not run for embedded]); and the island's `title`
omits the "with …" line the page prints, which carries the support acts ([C6.1-D8: listing text as the page displays it]). A browser fetch in the metro timezone is
the general fix and is deferred (`arch-initial.md` Section 11).

## The act splitter's empty list is both the exclusion rule and the miss (C6.1)

Found on Icehouse (November 5, 2026). `act_split` returns `[]` for a title it judges not to be a music show, and validation
leaves that listing out with an `excluded_no_acts` warning. The same `[]` correctly drops a karaoke night and wrongly drops
"The 90's Rewind" (a themed night with a DJ and a showtime), a showcase presented by a promoter, and a `NAME PRESENTS: THE X
SHOW` listing. Page size is not the cause (chunking changed nothing). A prompt rule that taught the splitter to keep themed
nights fixed all three and took the gated set from 0 to 9 wrong acts, because it also made the splitter add the night's name
as an extra act on listings that already name performers. It was reverted; the exact wording and the numbers are kept in
`c6.1-embedded-events-reader.md` (Implementation log, Round 7) so it can be tried again in a narrower form. Meanwhile the
validate step's audit row lists every excluded listing, and `excluded_listings` in `audit-queries.sql` reads them back, so a
missed show can be found. The planned fix is detail-page extraction, which gives the model one show at a time.

## `Settings` refuses a `FLAG_*` line in `.env` and ignores one in the process environment (C3.1)

Found while planning feature flags (November 9, 2026). With the repo's `env_file=".env"` setting, `FLAG_X=true` in
`apps/api/.env` makes `Settings()` fail with `flag_x: Extra inputs are not permitted`, but the same variable exported in
the shell builds fine and is never seen: pydantic-settings reads `.env` into the model (and rejects unknown keys) but only
matches process variables to declared fields. Even `extra="allow"` would show the dotenv value in `model_extra` and still not
the exported one. So a feature flag cannot ride on `Settings`: it is read from `os.environ` by `app/flags.py`, and
`Settings` runs a second validator over the same environment so a mistyped `FLAG_*` variable still stops the process
([C3.1-D11: values from process environment only], [C3.1-D12: startup refusal of bad flags]). Corollary: set a flag on the command, never in `.env`.

## SQLAlchemy's `JSONB` stores `None` as the JSON value `null`, not SQL NULL (C3.1)

`mapped_column(JSONB)` writes Python `None` as the JSON scalar `null`, so `WHERE col IS NULL` does not find the row and
the ORM reads it back as `None` either way, which hides the difference. `agent_run.feature_flags` needs "not recorded" to
be a real NULL, so it is declared `JSONB(none_as_null=True)`; `test_a_writer_built_without_flags_writes_null` checks the
column with `IS NULL`, not through the ORM. Use `none_as_null=True` on any nullable JSONB column a query will test.

## A Railway cron service has no console between runs, and "Run now" takes no arguments (C8)

Found on staging, November 18, 2026. A cron service is a container that starts, runs its command and exits, so its **Console tab
has nothing to attach to** between runs ([C8-U8: cron service console gives a shell]), and `railway ssh` needs a running instance too. Starting a run by hand in the
real image therefore needs a second, idle service from the same image (`worker-shell`, start command `sleep infinity`; [C8-U9: sleep infinity service runs]),
where the run is typed. The dashboard's **Run now** (and `railway cron run`, CLI 5.71.0) starts the service's own command,
`--trigger scheduled`, immediately and cannot add `--trigger manual` or `--venue`; with the feature flag off that is a logged
skip, with it on a real run. Two related traps: a variable change is **staged** and only takes effect at the next deploy (a
restored `MODEL_BASE_URL` still read `http://localhost:1/v1` from the CLI until Ari pressed Deploy), and deleting a flag
variable is the way to turn it off (unset means off; `false` also works but leaves a variable to forget).

## Railway's log viewer shows the worker's lines blank (C8)

The worker's JSON logs (`app/log_config.py`) put their text under `event`; Railway's viewer displays the `message` field, so
every worker line appears as an empty `[inf]` row in the dashboard (the CSV export shows the text only inside `attributes`).
The CLI prints the fields, so read hosted logs with `railway logs -p <project> -s worker -e staging --since <UTC> --until <UTC>`
(`railway cron list` prints the exact window for each run). In production the service is `worker-prod`, not `worker` (see "Production's worker is `worker-prod`" below). A likely fix is one structlog `EventRenamer("message")` processor in
JSON mode; it is not made, because it changes every log line's shape (a search of the tests for `"event"` comes first).

## An R2 bucket answers `NoSuchBucket` at the wrong endpoint, and the C9 preflight is what says so (C9)

Found on staging, November 19, 2026. The Cloudflare dashboard offers more than one endpoint URL for a bucket, including one specific to the
US. The bucket here (`r2-pebble-staging`) was created with the default location, and at the US-specific URL the same credentials got
`NoSuchBucket` from `list_objects_v2`: R2 answered, the token was accepted, and the bucket simply did not exist at that hostname. The
worker's preflight ([C9-D8: two checks in fixed order]) reported it as `kind=config`, `code=NoSuchBucket`, exit 2, before the start line and any venue, which is the
failure it exists for. `R2_ENDPOINT_URL` is `https://<account id>.r2.cloudflarestorage.com`, with no bucket name, path or trailing slash; use
the endpoint the bucket's own Settings page shows, and apply a corrected value to `worker` and `worker-shell` both, then Deploy.

## Do not hash an object downloaded through Cloudflare's dashboard (C9)

Found on staging, November 19, 2026. An object downloaded from the dashboard was 99829 bytes with a different SHA-256, while the same object read
with `get_object` from `worker-shell` was 98423 bytes and matched `detail.snapshot.sha256` and `detail.snapshot.bytes` exactly. The extra
1406 bytes were not carriage returns (stripping them did not restore the hash) and the cause was not found, so the dashboard download is not a
byte-faithful copy as far as is known. To check that a fetch row resolves to its page, read the object with boto3 (a `get_object` and a
`hashlib.sha256`) from `worker-shell`, where the credentials already are; paste neither the keys nor an endpoint into a chat.

## `next build` can stop once on a security notice, and `make check` then fails at the e2e stage (C9)

Seen several times on November 19, 2026, with Next.js 16.4.1. The first `next build` of a session prints an upgrade recommendation for a
known vulnerability and exits 1 with `SecurityFatalError`; the same command run again succeeds. `make check` therefore ends with `make e2e` red
once, and everything before it (ruff, mypy, pytest, vitest, `make contract-check`, `make designation-check`) has already run. Rerun
`make e2e` by itself. The notice recommends a Next.js upgrade, which is a separate decision and not part of any milestone.

## The migration rehearsal needs a real terminal, and a few small traps around it (C10)

Found on November 23, 2026, rehearsing dev. `make rehearse-migration ENV=<env>` asks for the environment role's password with `getpass`, a hidden
prompt, so it must run in a real terminal: from a tool with no terminal it stops at `EOFError` right after printing the prompt. The password is the
RAW one (not the percent-encoded text inside `DATABASE_URL`). Two earlier failures looked the same and were not: "Give the Neon project with
`--project-id` or `NEON_PROJECT_ID` in the shell" means the variable was not in that shell (an `export` in one terminal tab is invisible to another
shell, so prefix it on the command: `NEON_PROJECT_ID=... make rehearse-migration ENV=dev`), and pasting a documentation placeholder such as
`<the id from the list>` into a shell is a parse error. The first `neonctl projects list` also asks for a default organization and, on yes, writes a
`.neon` file into the working directory (now git-ignored).

## Production is two migrations behind `main`, and its `metro` has no `slug` column (C10)

Found on November 23, 2026, reading `git ls-tree origin/production` against `main`. The `production` branch holds migrations up to `829af2c3f26f`; `main`
adds `c4a1e5b7d903` (`metro slug`) and `d7b3c2a91e45` (`agent_run.feature_flags`). C10's first notes said the promotion brings only the second. A query that
reads `metro.slug` against the production database fails until the promotion; use `select * from metro` there. The promotion runs both migrations in
the API's pre-deploy, so rehearse them first on a copy (`make rehearse-migration ENV=prod`): the `metro slug` migration changes a populated table.

## Production's worker is `worker-prod`, because Railway refused a second service named `worker` (GH-123)

Creating the production worker on November 24, 2026 (C11 Step 5) was refused with "already exists": the project's staging worker
already holds the name `worker`, and the new production worker was created as its own service. It is `worker-prod`. (Not tried:
giving the one `worker` service an instance in each environment, which is how the API service seems to work.) Anything that
selects a worker by name needs the per-environment name: `make worker-hosted` takes it from `SERVICE_FOR_ENV` in
`apps/api/scripts/hosted_worker.py` (it hardcoded `worker` for both until GH-123, so `ENV=prod` ran
`railway run -s worker -e production` and found no service), and by hand it is `railway cron list -s worker-prod -e production`.
A production `worker-shell`, if one is ever created, will probably meet the same refusal, since staging holds that name.

## A venue's date typo becomes a past-dated show, and the real night goes missing (C11 burn-in)

On November 30, 2026 the first run after The Terminal Bar's page rolled over to December inserted a show dated November 12. The
page itself prints "Saturday November 12th" between December 11 and 18 (December 12 is that Saturday; November 12 is a
Thursday). The extraction was faithful, so look at the venue's page before blaming the model for an odd date. The effect is
two-sided: a row dated in the past, and nothing listed on December 12.

## Production lineups flip between runs, so an `update` is not always a real change (C11 burn-in)

Between November 26 and 30, 2026, three shows had their lineup rewritten back and forth by successive daily runs: a first act
dropped and restored ("PV$$¥ CNTRL"), two artists joined into one and split again ("EMMA AND AUGGIE"), and a name shortened
and restored ("Bobby J’s West Bank"). To tell this from a venue edit, read `previous_value` and `new_value` of the same show's
`audit_log` rows in order: a value that returns to what it was is the model varying, not the page.

## A host can resolve and still answer `DEPLOYMENT_NOT_FOUND` (C11)

With the domain's nameservers at Vercel, every subdomain resolves. Until a project claims the name, Vercel answers 404 with
`x-vercel-error: DEPLOYMENT_NOT_FOUND`, as `msp.pebblebeats.com` did before it was added to Production. Check the project's
domain list before looking for a bug in the proxy.

## Vercel Hobby is for non-commercial use (C11)

Read December 3, 2026. It is a constraint on what the site may do, not only on its size: ads, sponsorship, payments or
affiliate links need a different plan or host first ([C11-DF5: moving frontend off Hobby deferred]). Re-read the terms for what counts; whether donations do was not
established.

## The Vercel rollback target is the newest deployment from before the push, not the one noted earlier (C11)

At C11's first promotion the deployment id written down during preparation was already stale: Vercel had built a newer one,
of the same commit, after the `API_SHARED_SECRET` variable was added. Only the newer one held the secret, so rolling back to
the older id would have broken the site. List the deployments again just before the push.

## A show can be removed while it is still upcoming, because the model stopped reading its listing (C11 burn-in)

Mortimer's December 1 "PENNY" listing was soft-removed on November 28 as absent from the page, and was still on the page on
November 30. The removal guard protects against mass removals, not against one listing the model skips. A single page can be
settled by downloading the object named by that fetch row's `snapshot_key` from R2 (do not hash a dashboard download, above).

## `local_test` writes whatever capture you give it into The White Squirrel's calendar (Beta7 survey)

`agent_worker.local_test --fixture <file>` loads venue id 1 and runs the whole worker cycle, including commit. A capture
from another venue is therefore extracted under the White Squirrel's name and reconciled into its local calendar. To try
one page on the model without writing anything, call `extraction.extract_page` with the pipeline's settings
(`PIPELINE_CONFIG`, `PIPELINE_ROLES`) and the venue's own name, as `model_eval` does.

## A venue page with no listings in it often has a plain source behind it (Beta7 survey)

Before deciding a page needs a browser, look for what its script reads. Found on December 8, 2026:

- A Google Calendar embed has a public `.ics` feed more often than not. The calendar id is in the frame's `src`
  (sometimes base64), in the site's script bundle, or inside the `eid=` of an event link (base64; `@g` is short for
  `@group.calendar.google.com`).
- DICE's venue pages (`dice.fm/venue/...`) list every event as schema.org data nested under a `Place`'s `event` key.
- A site can name its own JSON endpoint in its markup (Crooners: `wp-json/...`).

The other way round also bites: a page that does hold listings can be days old, because a cache serves it
(MetroNOME's page on December 8 still started at December 3).

## A long calendar page can exhaust the model's output limit (Beta7 survey)

The Dubliner and Berlin raised `IncompleteOutputException` on `gemma4-e4b-32k` with `completion_tokens` exactly 16000 (`max_tokens`) and prompts of
about 5,000 and 9,000 tokens, so this is not the context-window case above. Only 49 and 44 listings had been written
(about 21,000 and 15,000 characters of JSON), fewer characters than that many tokens should give; why is not yet
known. `instructor`'s `last_completion` on the exception holds the cut-off answer and the token counts.

## `pnpm dedupe` moves unrelated transitive versions; `pnpm update <name> -r` retargets one (GH-185)

`pnpm dedupe` removes a duplicate by moving every consumer to one version, including consumers in the production tree.
Clearing `semver` 6.3.1 also moved `source-map-js` under `next`'s `postcss`, and `@babel/parser` under `@babel/core`.
To retarget one transitive package and leave the rest alone, use `pnpm update <name> -r --lockfile-only`: it changes that
package's references and nothing else (GH-185 checked this byte for byte against the committed lock). The `-r` matters:
without it, the same command changed nothing in our test. Before calling an alert dev-only, check the path with
`pnpm why <name> -r`, which labels each path under `dependencies` (production) or `devDependencies`.

## An exact "no edit to applied migrations" rule would refuse today's first promotion (Beta1-F1)

Five migrations applied on production differ from `main` only in comments and docstrings (plan links and bracketed glosses added
since). A rule that refuses any change to an applied file would refuse the very first `make promote`. `scripts/migration_graph.py`
therefore compares the syntax trees with docstrings removed (`ast.dump`), so a comment or docstring edit passes and a changed line of code
does not. Two of the five before-and-after pairs are checked in as plain text under `apps/api/scripts/tests/data/`, so the test needs no git ref.
`migrations/env.py` is compared the same way; `script.py.mako` is a template, not Python, so any text change to it counts.

## A required check can show as `skipped` on a commit that passed everything (Beta1-F4)

`Designations (scoped IDs)` runs on pull requests only, so on a push to `main` its check run is `skipped`, not `success`. `make promote` accepts
`skipped` for that one job in normal mode, and refuses it in the hotfix lane, where the commit is judged on its pull request. Any other required
job that is `skipped`, missing or from another app is a refusal; a commit that predates a newly added required job is refused until it is rebuilt.

## A deploy that cannot start looks like nothing from outside (Beta1-U4)

Railway kept the previous deployment serving while the new one crash-looped on a missing `API_SHARED_SECRET`; it declared the deploy failed after about
5 minutes 20 seconds. `/health` answered throughout, from the old deployment, so a health check alone does not show a failed deploy. `make promote`
watches GitHub's deployment status for each production service and stops at the first `failure` or `error`, and says the previous deployment is still serving.

## `uv run` installs the dev group even after a `--no-dev` build (Railway API start)

A Railway API deploy builds with `uv sync --locked --no-dev`, but its start and pre-deploy commands are `uv run …`, and
`uv run` syncs the project's default groups before it runs, which includes `dev` (`ruff`, `mypy`, `pytest`, `polyfactory`,
and `faker` with it). The deploy log of a failed staging deploy (December 21, 2026, Beta1 [DEF-1: Lifespan startup failure on a Railway deploy (unverified)] check) showed it on every
container start: `Downloading ruff`, `mypy`, `faker`, "Installed 13 packages", "Bytecode compiled 7148 files". Reproduced in a
scratch copy: after `uv sync --locked --no-dev --no-editable`, a plain `uv run` installed 13 packages; `uv run --no-dev`,
`UV_NO_DEV=1 uv run` and `uv run --no-sync` installed none, and `import app.main` worked without any dev package (nothing in
`app/` imports one). Two things to know: `uv run` must stay (without it the service runs against the wrong environment, see
`env-setup.md`), and `UV_NO_DEV=1` stops new installs but does not remove dev packages already in an environment (`uv run`
does not uninstall), so it helps a fresh deploy, not a laptop that has already run `uv sync`. The worker image is not
affected: it installs with `--no-dev` and runs the interpreter directly. The proposed fix, one `UV_NO_DEV=1` variable per API
service, is in `environments.md` ("Railway service settings"). **Applied and confirmed on staging, December 21, 2026**: the
pre-deploy and app containers both started without the downloads. **Applied on production, December 22, 2026** (Ari set `UV_NO_DEV=1` on the production API service): it takes effect at production's next deploy, and the log check there (no "Downloading ruff") has not been made yet.

## A custom domain tied to a branch is still behind Vercel's login (first staging-proof run)

**Symptom.** The first `staging-proof` run on `main` (December 22, 2026) passed the five API checks and failed the three site ones with
"expected 303, got 302" (the gate) and "expected 200, got 302" (the two pages). Changing `STAGING_SITE_URL` from the zone's address
to the metro's did not change it.

**Cause.** `curl -sI https://msp.staging.pebblebeats.com/health` answered `302` with `location: https://vercel.com/sso-api?url=...&nonce=...`
and a body "Protected by Vercel Authentication". The Vercel project has `ssoProtection` on with the scope `all_except_custom_domains`, and
the staging domains (`staging.pebblebeats.com`, `msp.staging.pebblebeats.com`, `*.staging.pebblebeats.com`) are tied to the `main` branch,
so they belong to the Preview environment. The scope's name reads as "custom domains are exempt", but the observed answer is that only
**production** custom domains are (`msp.pebblebeats.com` and the zone have no branch and no login). Inferred from that behavior and the
project's domain list; not taken from Vercel's documentation. The app never emits a 302 (its gate answers 303 and its own redirects 307),
which is how this was told apart from an app bug. A browser signed in to Vercel (Ari's) is let through, so staging looked fine by eye.

**Consequence.** An anonymous visitor to staging meets Vercel's login before the app's password gate, so the app's gate has never been
seen from outside by a signed-out client there. Any script (`make verify-env` from GitHub, a link checker) is redirected too.

**Fix.** The proof sends the project's "Protection Bypass for Automation" secret as the header `x-vercel-protection-bypass` on requests
to the site (not the API), kept as the GitHub secret `VERCEL_AUTOMATION_BYPASS_SECRET` (`environments.md`, "The Vercel bypass secret").
`verify_env.py` also now names the host an unexpected redirect went to (`redirected to vercel.com`), which would have shown the cause
on the first run; it prints only the host, never the address, since the address carries a one-time nonce.

## The first migration's filename has no date prefix, and stays that way

[PQR1-16: The first migration's filename has no date prefix]. Every later file in `apps/api/migrations/versions/` starts with
a date; the first does not. Left as it is in Beta2: Alembic finds a migration by the revision id inside the file, never by its
name, so renaming buys only tidiness and risks a stale reference.
