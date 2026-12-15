# Agentic Live Music Calendar — Architecture

**Status:** Living document. The design baseline of August 4, 2026, kept current through the C11 go-live (December 3, 2026)
**Date:** August 4, 2026
**Purpose:** Seed document for implementation. This captures the architecture decisions made before writing code, so the reasoning survives the move into an actual repo.

This document assumes familiarity with `project-overview.md` (problem statement and functional requirements). This file covers *how* it gets built, not *what* it does.

This project began as a focused personal project. Its early infrastructure choices favored low cost; the architecture is otherwise documented on its own merits.

---

## 1. Scope and constraints

- **Cost-conscious infrastructure.** Hosting and data-store choices favor free tiers and low-cost managed services where they don't compromise the design. See [Section 10](#10-cost-summary) for what this actually costs to run.
- **Single region, single metro for now.** Metro is a first-class entity (name, timezone). Venue and Show are scoped to a metro; Artist and the shared vocabulary tables (genre, venue type, instrumentation) are global across metros, since artists tour between markets. The initial build runs one region and one metro. Revisit once there's a second market to serve.
- **Micro-frontend federation is out of scope for v1.** A monorepo structure ([Section 4](#4-frontend-architecture)) gets most of the architectural benefit of a shared design system without the complexity of runtime federation. Revisit only if a second deployable frontend surface makes federation genuinely useful.

---

## 2. System overview

```mermaid
flowchart TD
    Browser["Browser"] --> NextJS["Next.js — Vercel<br/>BFF layer"]
    NextJS -->|"server-to-server only,<br/>shared secret"| FastAPI["FastAPI — Railway<br/>API service"]
    FastAPI --> Postgres[("Postgres — Neon<br/>canonical data + audit trail")]
    AgentWorker["Agent worker — Railway<br/>daily scheduled job"] --> Postgres
    AgentWorker --> Mongo[("MongoDB Atlas<br/>raw staging documents")]
    AgentWorker --> R2[("Cloudflare R2<br/>venue page snapshots")]
    AgentWorker -.-> LLM["Hosted or local LLM"]
```

Four services, each doing one job:

| Service | Role | Hosted on |
|---|---|---|
| Next.js | BFF, rendering, the only thing the browser talks to | Vercel |
| FastAPI | API layer, the only thing the browser reaches via the BFF | Railway |
| Agent worker | Scheduled discovery/extraction/validation pipeline | Railway (separate service, same codebase as FastAPI) |
| Postgres | Canonical calendar data, audit trail | Neon |

---

## 3. Hosting and infrastructure

**Decision:** Vercel Hobby (frontend) + Railway Hobby (backend and agents, the agent worker as a cron-scheduled job rather than an always-on process) + Neon (Postgres; on a $5 add-on since November 24, 2026, [C11-D4: Neon plan before promotion], after the free tier ran out of compute hours). No AWS in the primary hosting path.

**Vercel Hobby is for non-commercial use** (its terms, read December 3, 2026). The frontend stays there while PebbleBeats earns nothing; before anything commercial ships, compare Vercel Pro (about $20 a month) with other hosts ([C11-DF5: moving frontend off Hobby deferred], `docs/dev/implementations/alpha/c11-go-live.md`).

Vercel doesn't host the FastAPI backend or the agent worker despite technically supporting Python, because its serverless-function model is the wrong shape for both: FastAPI is meant to run as a normal always-on process (a connection pool created once and reused across requests, not spun up fresh per request), and the agent worker is a scheduled batch job — potentially minutes of runtime per invocation, with Playwright's Chromium binary bundled in — not a request handler with a timeout. Railway's long-running containers fit both; Vercel's serverless functions fit neither.

Full picture of what's hosted where and why:

| Service | What it does | Why it exists here |
|---|---|---|
| **Vercel** | Hosts `apps/web` (Next.js) | Its native fit — request/response, preview deploys per PR |
| **Railway** | Hosts two separate services: the always-on FastAPI backend, and the agent worker as a cron-scheduled job | Long-running containers, not serverless functions — see above |
| **Neon** | Postgres — the canonical, validated calendar data and the audit trail | Structured, relational, needs reliable querying ([Section 6](#6-data-architecture)) |
| **MongoDB Atlas** | Raw agent-extraction output, pre-validation | Schema-flexible staging for variable-shaped extraction data ([Section 6](#6-data-architecture)) |
| **DeepInfra** | Hosted LLM inference in production | The production stand-in for local Ollama — same `openai`-compatible client, just a different `base_url` ([Section 7](#7-agent-workflow-and-auditability)) |
| **Cloudflare R2** | Object storage for raw page snapshots | Every Fetch saves what it retrieved, part of the audit trail ([Section 7](#7-agent-workflow-and-auditability)) |
| **Cloudflare Turnstile** | Bot-check gating the public edit/flag endpoints | Anyone can edit or flag a listing with no account required ([Section 7](#7-agent-workflow-and-auditability)) |
| **Resend** | Transactional email — contributor verification links, magic-link login | Part of the optional-identity contributor flow ([Section 7](#7-agent-workflow-and-auditability)) |

Per the Cost Summary ([Section 10](#10-cost-summary)), this entire stack is roughly $10/month: Railway Hobby and Neon's add-on, plus a few cents of inference. The original estimate was $5, with Railway the only paid line.

**Multi-region / multi-metro:** designed for (see [Section 1](#1-scope-and-constraints) for the metro-scoped vs. global entity split) but not built. Single region, single metro for now. Revisit once there's a second market to actually serve.

---

## 4. Frontend architecture

- **Framework:** Next.js, App Router.
- **Rendering strategy:** React Server Components by default, `'use client'` only where interactivity is required, Partial Prerendering for pages that mix static and dynamic content (calendar listings are mostly static; filters and chat search are the interactive portions within them).
- **Note on terminology:** "islands architecture" is an Astro-specific pattern and doesn't apply directly to a Next.js app. The functionally equivalent approach inside Next.js is RSC + Partial Prerendering — same outcome (minimal JS shipped for content-heavy pages), achieved through a different mechanism.
- **Monorepo:** Turborepo, `apps/web` (Next.js) plus `packages/ui` (shared component library) plus `packages/config`. Turborepo governs the JS/TS task graph only — it doesn't manage the Python backend, which lives in the same repo but outside Turborepo's pipeline, with its own lint/test tooling.
- **Accessibility:** WCAG 2.2 Level AA, a requirement in `requirements-initial.md` (Global Requirements). *Added October 17, 2026, after this section was first written.* Enforced in two layers: an automated axe scan inside the Playwright end-to-end suite (B6), which catches what a machine can (names, labels, contrast, reflow); and a manual keyboard and screen-reader pass for each UI milestone, which catches what it can't (whether a name makes sense out of context, focus order). Automated checks are a floor, not a certificate.
- **Design system:** built as `packages/ui` from the start. Directly required by the component-library requirement in the project spec, and the natural home for shared tokens if per-metro-area branding becomes real.
- **Component library:** shadcn — Tailwind CSS for styling, Radix UI primitives underneath, component source copied into `packages/ui` rather than installed as an opaque dependency.
- **Calendar UI:** fully custom, not a calendar-grid library — the actual layout (a vertically scrolling list of dates, each with a horizontally scrolling row of venue columns) isn't a variant of a month/week/day grid, it's a different UI pattern entirely, closer to a feed than to what react-big-calendar or similar libraries are built for.
- **Dates:** the Temporal API (native, with the official polyfill as a fallback for browsers without it yet) rather than a legacy date library — current browser support (Chrome 144+, Firefox 139+ native) makes it the more defensible choice for a project starting now.
- **Content model:** every event, venue, and artist has its own server-rendered detail page, not just a calendar-grid entry — indexable, shareable, deep-linkable, and it resolves the tension between the calendar's client-side interactivity and the SEO requirement in the project spec. Detail pages carry `schema.org` Event JSON-LD. Venues and artists also get directory/listing pages, same reasoning extended to browsing by name rather than only by date.
- **Filter and view state:** URL search params, not component state — filters, the current view, and the displayed date range are all shareable and bookmarkable, and let the server render the right result directly from the URL.
- **Location:** venue addresses link out to Google Maps via a constructed search URL (`https://www.google.com/maps/search/?api=1&query=` plus the encoded address) — no geocoding API, no embed dependency, no billing.

**Libraries.**

| Concern | Library |
|---|---|
| Forms | `react-hook-form` with `zod` schemas, mirroring the backend's Pydantic shapes |
| Data fetching (mutations) | TanStack Query, scoped to edit/flag/retrigger actions; the main calendar browse stays server-rendered |
| Server-to-server calls | Native `fetch` |
| Component testing | `vitest`, `@testing-library/react` |
| End-to-end testing | Playwright, `@playwright/test` in `apps/calendar` (B6): a separate JS dependency from the Python `playwright` package the agent pipeline uses for headless fetch |
| Icons | `lucide-react`, matching shadcn's own examples |

**Deferred:** true micro-frontend federation. See [Section 1](#1-scope-and-constraints). Client-side state management (e.g. Zustand) is also not yet decided — no concrete use case has earned it so far; revisit once the detailed requirements surface one.

---

## 5. Backend architecture

- **Framework:** FastAPI (Python), one service on Railway.
- **BFF pattern:** Next.js server components and route handlers are the only callers of the FastAPI service. The browser never sees FastAPI's URL or credentials, and there's no client-side CORS surface to secure.
- **Service-to-service auth (C10):** a shared secret, `API_SHARED_SECRET`, stored as a server-only environment variable on both Vercel and Railway (never exposed to the client bundle), one value per environment, sent by the Next.js server in the `X-Api-Secret` header and checked by a FastAPI dependency (`app/security.py`) attached to every route by default. The one open route is `GET /health` (the deploy check needs it). A laptop's API with no secret set is open; a hosted API refuses to start without a secret of at least 32 characters, and the interactive docs are served on a laptop and in dev only. Decisions and rotation: `docs/dev/implementations/alpha/c10-wiring-and-guard-rails.md`, `docs/dev/environments.md` "The shared secret (C10)".
- **Data access:** FastAPI and the agent worker ([Section 7](#7-agent-workflow-and-auditability)) both connect directly to Postgres, sharing one Python package of SQLAlchemy models and one Alembic migration history rather than routing writes through FastAPI's HTTP API. Shared business logic (reconcile decisions, audit-trail writes, validation) lives in functions both call. Schema changes follow an expand-contract pattern, since the two services don't redeploy at the same instant.

**Libraries.**

| Concern | Library |
|---|---|
| ASGI server | Uvicorn (dev and prod), optionally under Gunicorn as a process manager |
| Postgres driver | `asyncpg` |
| Typed settings | `pydantic-settings` |
| Testing | `pytest`, `pytest-asyncio`, FastAPI's `TestClient` |
| Test data | `polyfactory` |
| Linting, formatting, type checking | `ruff`, `mypy` or `pyright` |
| Structured logging | `structlog` |
| MCP admin server | FastMCP, generated from the existing FastAPI routes |
| Rate limiting | `slowapi` |
| On-demand pipeline triggering | FastAPI's built-in `BackgroundTasks` |
| Anonymous session identity | Starlette's `SessionMiddleware` |
| Sending verification/login emails | Resend |
| Bot mitigation on public edit/flag endpoints | Cloudflare Turnstile |

---

## 6. Data architecture

Different shapes of data get different stores, rather than forcing everything into one database.

| Store | What lives there | Why this store |
|---|---|---|
| **Postgres (Neon)** | Canonical, validated calendar data (venues, acts, listings); the audit trail | Structured, relational, needs to be queried and filtered reliably by the app |
| **MongoDB Atlas (M0, free)** | Raw agent-extraction output, pre-validation | Venue calendar formats aren't standardized — some list ticket price, some don't, some have ambiguous multi-act ordering. Schema-flexible storage fits variable-shaped data better than a fixed relational schema |
| **Cloudflare R2 (free tier)** | Raw HTML/text snapshot of each venue page at fetch time | A blob, not a document or a row — belongs in object storage, referenced by key from the audit trail |
| **Upstash Vector (free tier, added later)** | Embeddings for chat-based semantic search | Deferred until the chat-search feature is built — no need to provision this before there's a consumer for it |

**On the MongoDB decision specifically:** raw extraction output varies in shape by venue and hasn't been validated yet, which is the standard case for a document store over a fixed relational schema. Once validated, the reconcile step normalizes the record into Postgres. Raw/staging in MongoDB, canonical/validated in Postgres — the same shape as a bronze/silver data-layering pattern, implemented as two services instead of one data lake.

**Rejected:** a NoSQL store for the venue-page snapshots themselves. Large raw blobs are a worse fit for a document database than for object storage.

**Client libraries:** `pymongo`'s native async API (`AsyncMongoClient`) for MongoDB, not `motor` — MongoDB deprecated Motor in May 2025 and moved async support natively into PyMongo (4.9+). `boto3` for R2, which is S3-compatible.

**Metadata schema.** Venue and artist attributes split three ways. Single-valued, stable dimensions (all-ages, venue type, indoor/outdoor) are typed columns, for reliable indexed filtering. Multi-valued dimensions (genre, instrumentation) are many-to-many join tables against a shared vocabulary that contributors can extend, not a free-text field on the record — an uncontrolled text field fragments ("folk" / "Folk" / "folk music") in a way a shared list doesn't, even one open to new entries. Newer or more speculative metadata lives in a JSONB `extra_metadata` column, filterable via Postgres's JSONB operators and a GIN index, with no migration required to add a field; a field graduates to a real column once it proves out and needs to be a reliably filtered dimension.

---

## 7. Agent workflow and auditability

The agent workflow is designed to be auditable by construction, not as an afterthought.

```mermaid
flowchart TD
    Fetch["Fetch<br/>reads venue page"] --> Snapshot[("R2 — page snapshot")]
    Fetch --> Extract["Extract<br/>LLM parses listing"]
    Extract --> Staging[("MongoDB — raw staging doc")]
    Staging --> Validate["Validate<br/>checks quality"]
    Validate -->|passed| Reconcile["Reconcile<br/>insert / update / delete / no-op"]
    Validate -->|failed, retries remain| Extract
    Validate -->|failed, retries exhausted| Escalate["Escalate<br/>flag for review"]
    Reconcile -->|clear match or no match| Commit["Commit<br/>writes decision to Postgres"]
    Reconcile -->|ambiguous match| LLMMatch["LLM decides match"]
    LLMMatch --> Commit
    Commit --> PG[("Postgres — canonical calendar")]
    Fetch -.writes.-> Audit[("Audit trail<br/>Postgres, append-only")]
    Extract -.writes.-> Audit
    Validate -.writes.-> Audit
    Reconcile -.writes.-> Audit
    Commit -.writes.-> Audit
    Escalate -.writes.-> Audit
```

**Fetch and extract.** The venue list is read from Postgres on every run; every venue is refetched each time, with no per-venue scheduling logic. Fetch traverses as far into the future as a venue's page allows, following "load more" or "next" pagination rather than capturing a single page — which broadens when Playwright is needed beyond the JS-rendering case: a plain HTTP fetch can follow URL-based pagination, but a click-driven "load more" needs a headless browser regardless of whether the page itself is otherwise static. Fetch strategy remains configurable per venue, tracked as a field on the venue record. Each page traversed gets its own R2 snapshot, and the run records how far it actually reached — that captured boundary, not a fixed number of days, is what scopes the delete-diff in Reconcile below, since pagination depth varies run to run. Extraction produces a structured record against a fixed schema (venue, date, time, act name(s), a flag for ambiguous ordering/timing, ticket info if present, confidence), using the model provider's structured-output mode rather than free-text parsing. *(That field list is a summary and is superseded by `requirements-initial.md`, "Agent Extraction: Fields": the schema also carries an optional end time, advance/day/free admission, a poster image link, and structured per-act records with their own start time and order, and only the date is required. Implemented in A2 — `docs/dev/implementations/alpha/a2-extraction-schema.md`.)* Extracted dates and times are the venue's local wall clock in its metro's `timezone`: a zone suffix a model attaches is noise and is dropped, a source that states an offset or UTC (schema.org JSON-LD) is converted into the metro's zone, and a time with no AM/PM is read as PM (`requirements-initial.md`, Metro and "Agent Extraction: Fields"). **Structured data first, the model as fallback (decided by Ari, October 10, 2026; [A2.1-D4: structured data first, model as fallback]).** When a fetched page carries usable schema.org `Event` JSON-LD (a calendar plugin's own markup — White Squirrel's does), dates, times, end times, prices and images are read from it in code, and the model is asked only what it doesn't say: which performing acts each event title names, and whether it is a music show at all. Otherwise the full-page model extraction runs. *(Extended by C6.1, November 5, 2026, `docs/dev/implementations/alpha/c6.1-embedded-events-reader.md`: the structured route has a second source, the events a page embeds in an Astro `<astro-island>`, read only when the page has no JSON-LD events; the route is named `structured`, and `structured_source` says which reader supplied the events. Hook & Ladder is the first such page: its visible dates are a day late, its embedded events are right.)* The route taken is recorded with each extraction, for the audit trail. This moves some of the agentic judgement from reading pages to *routing* — deciding which source to trust — and keeps the model where judgement is actually needed (`docs/dev/implementations/alpha/a2.1-extraction-reliability.md`).

**Validation and retry.** Validation checks completeness, plausibility, and internal consistency of the extracted record. Two distinct failure modes are handled differently:
- A **fetch failure** (network error, empty response) retries Fetch directly, with backoff.
- A **low-confidence or inconsistent extraction**, with the fetch itself having succeeded, retries Extract only, against the already-saved snapshot rather than a fresh network fetch, and escalates in approach on each attempt (adjusted prompt, then a larger model; under the shipped defaults of C7 only the adjusted prompt runs, see the note below) rather than repeating the identical call.

Retries are capped (3 attempts at A3; **2 since C7**, see the note below). Exhausting the cap escalates to human review rather than looping indefinitely.

*(Measured in C7, November 6, 2026 — `docs/dev/implementations/alpha/c7-pipeline-eval.md`, Implementation log Round 4; Ari decided the defaults the same day.)* On the shipped model (`google/gemma-4-26B-A4B-it`, 5 runs a page) the retry loop has never fired: no page retried in 100 default page-runs, and confidence 0.8 sends no correct page to a retry. **Threshold: kept at 0.8**, inert on this model, since no threshold the sweeps tried did better. Forced retries (every model-judged attempt failed for low confidence, so every tier ran) did not recover errors on net: attempt 2 fixed 9 and introduced 8, attempt 3 without a larger model fixed 14 and introduced 22, and `google/gemma-4-31B-it` at attempt 3 fixed 94 and introduced 20 but regressed 7th St Entry in 4 of 5 runs (it failed the pre-registered rule) at 3.6 times the seconds. **Cap: 2**, because in the forced runs attempt 3 without an escalation model added only a sentence and a resample (in production it also carries the findings attempt 2 failed on), and hurt Turf Club; **no escalation model is adopted**, and tier 3 is reached only under a cap of 3 or more. What C7 tested is narrow: a generic low-confidence hint plus a resample at tier 2, and at tier 3 the final-attempt sentence plus a larger model; the retry on a specific check finding did not run, because it never fires on this model. The model's confidence did not separate right from wrong rows (no table read "yes"), and the act splitter, which makes the dominant errors, reports none, so the uncertain-split signal belongs in the review flag (§11) rather than the retry loop.

*(Built in A3, October 12, 2026 — `docs/dev/implementations/alpha/a3-validation-and-retry.md`.)* **Validation produces a verdict, not a float.** `agent_worker/validation.py` gathers evidence (findings, repairs, excluded shows, the model's confidence) and decides nothing; `agent_worker/policy.py` turns it into one of three verdicts — passed, confirmed-empty (a legitimate pass: the page was readable and lists nothing), or failed — and a router reads only that verdict and the attempt count. A deterministic check error fails a record whatever the model's confidence (a model 0.99 sure of a past date is still wrong); low confidence fails it only when nothing else has; and "no confidence" (the JSON-LD route, whose `1.0` is a placeholder) is no evidence, not zero. **Each attempt changes the request.** At temperature 0 an unchanged retry returns the same answer, so attempt 2 narrows with a hint built from what attempt 1 failed on (each finding aimed at the call that produces the field), and attempt 3 adds a last-attempt instruction and, when one is configured, the larger model (not usable on a laptop until H1 (now C6): the attempt record says whether a larger model actually ran). A JSON-LD attempt that fails for a reason a retry on that route cannot change falls back to the model route and stays there. An out-of-window JSON-LD event is excluded with a warning, never retried (the model route's year rule would re-date it into a plausible, wrong date). Escalation is **per page, all or nothing**: a partial commit would corrupt the soft delete in Reconcile, since shows that failed validation would be missing from the committed set and so be marked removed. An empty response is a fetch failure (retried with backoff, then escalated), not an extraction that can come back "confirmed empty".

*(Built in A4, October 14, 2026 — `docs/dev/implementations/alpha/a4-auditability.md`.)* **The audit trail is written around the nodes, not inside them.** `agent_worker/main.py` opens an `agent_run` per venue and carries its id in the graph state (the `parent_run_id`); `agent_worker/trace.py` wraps each of the six nodes so that the node runs (the sync body, in a thread) and then one append-only `audit_log` row is written from what it left in the state, by a pure function (`audit.entry_for`). The graph runs on one event loop per process and is `ainvoke`-only, which is what lets the shared async engine and the MongoDB client serve every node. A new `audit_log.detail` JSONB column holds the *why* the typed columns have no place for (validate's verdict and reasons, fetch's error, extract's route and staging id, escalate's reason). **Raw staging:** every extract attempt, failures included, is written to MongoDB (`extraction_staging`) before validation judges it, as the [A2.1-E17: persisting each extraction's audit record] record (route, text sent, notes, raw model output, request configuration); its id is on the extract row, so the two stores join. This departs from the diagram's `Staging --> Validate` arrow: validate reads the same object from the state, and reading it back from Mongo would add a round trip for no new information. Locally MongoDB is the `mongo` service in `docker-compose.yml`; Atlas is H3 (now C3, C8)'s. `reconcile` and `commit` write placeholder rows (`detail.stub`) until A5 and A6. Saved queries over the trail are in `docs/dev/audit-queries.sql`.

*(Built in A5, October 17, 2026 — `docs/dev/implementations/alpha/a5-reconcile.md`.)* **Reconcile decides and writes nothing.** `agent_worker/reconcile.py` (pure: no database, no clock, no import of the state) turns the validated page and the stored shows into a `ReconcilePlan`: per show, insert, update, no-op, remove or skip, with the fields that changed and the resulting lineup. **The soft delete is judged inside the range the page reached:** from the fetch date to the latest date the page lists (a listing validation left out still counts, since it is on the page), so a stored show beyond the page's last date is out of sight, not gone; a confirmed-empty page has no range and removes nothing; and a run that would remove three or more shows and more than half of the window's removes none of them and says so (a truncated page passes validation). **Matching is on (date, time)** with a missing time handled explicitly: two different times never pair (that is a cancelled show plus a new one), a missing time on either side pairs only when it is unambiguous or shared acts settle it, ties break in a fixed order, and active shows are matched before removed ones so a returning show comes back as the same row. **A field the new listing leaves blank never erases a stored value; the three admission fields update as one unit** (so a row can't be free and priced, which the table forbids). **Cancelled and postponed listings** are evidence about a stored show: they remove it (stored as `removed`, the reason in the audit trail), and are never inserted. **Artists** are matched on a tidied name (case, accents, "&", a leading "The"); a similar-but-not-equal name goes to the model once per run, which links it only on a confident answer naming an artist it was shown, and otherwise a new artist is planned (a duplicate is revertable, a wrong merge is not). The stored calendar is read by `trace.audited` before the node runs (`CalendarReader` on the worker context), and a read that fails stops the run: an unreadable calendar must not look empty. The `reconcile` audit row is a venue-level summary (counts, window, what to look at, what the guard withheld); each model decision about an artist gets a row of its own with `model_used` and `confidence`. Per-show rows with before/after snapshots are A6's.

*(Built in C9, November 19, 2026 — `docs/dev/implementations/alpha/c9-r2-snapshots.md`.)* **Fetch stores the page.** After a fetch that read a page, `trace.audited` writes it to the worker's `SnapshotStore` (an R2 bucket per environment) before the fetch row, and the row carries the object's key in `snapshot_key` and its size and SHA-256 in `detail.snapshot`; a page that cannot be stored stops that venue's run after the row records why in `detail.snapshot_error` (kind: transient, auth, config or other), because a fetch with no page behind it is not auditable. One page per fetch: the per-page snapshots of a paginated fetch wait for pagination.

*(Built in A6, October 20, 2026 — `docs/dev/implementations/alpha/a6-commit.md`.)* **Commit writes each show as one unit.** `agent_worker/commit.py` (pure) turns the reconcile plan into writes: only insert, update and remove are writes (a show that did not change leaves no audit row), inserts and updates come first and removals last, and prices are converted at the write. `agent_worker/calendar_writer.py` does them, **one transaction per show**: the artists that show is first to need (name only, created once per run however many shows name them), the `show` row, its lineup, and the `audit_log` rows that record it, all in the same session, so a rolled-back write leaves no audit row and a committed one cannot lose its record. The row's `previous_value` and `new_value` are **snapshots read from the database inside the transaction** (the whole `show` row except its timestamps, plus the lineup): the `previous` is taken before the change and locked, the `new` after the flush, so they are what a future revert restores. **A show the database refuses is not a reason to stop the run:** it is recorded (a failure row that says which show, its SQLSTATE and the error) and the others are still written; what separates one show's problem from the run's is the SQLSTATE class the database reports (22, a data exception, or 23, an integrity violation), not the Python class the driver raised, and a lost connection or a bug still stops the run. The run's `commit` row is a venue-level summary written last (`counts`, `artists_created`, `failed`, `all_failed`, `withheld`), which is what the `unfinished_runs` query reads as "commit reached its end". The writes are awaited in the `trace.audited` wrapper through a `CalendarWriter` on the worker context; `commit_node` only prepares the operations.

**Reconcile (insert / update / delete / no-op).** Mostly deterministic; the LLM is reserved for the one genuinely ambiguous case. Two different entities go through this pattern with different concrete rules. **Shows** match on venue, date, and time, an exact key with no fuzzy matching involved, so a time change (an 8 p.m. show disappearing while a 9 p.m. one appears) reads as the old show cancelled and a new one created, while a lineup change at the same date and time updates the existing record. **Artists** match on name, which isn't exact by nature, so the ambiguous-match row below applies to artist matching specifically, not to shows. Reconcile decides the outcome; a separate `commit_node` writes that decision to Postgres — kept apart because "decide what should happen" and "make it happen" are different failure modes worth attributing separately in the audit trail (a bad reconcile decision is a logic bug; a failed commit is a database/connectivity problem). The ambiguous-artist-match case (`LLMMatch` in the diagram above) is a conditional branch inside `reconcile_node`, not its own node — it's still reconcile deciding, just with an LLM call involved in reaching that decision.

| Outcome | How it's decided | Agentic or programmatic |
|---|---|---|
| No-op (unchanged) | Field/hash comparison against the existing record | Programmatic |
| Delete (soft) | Set-diff: anything in the stored calendar but missing from the latest fetch, within the date range that fetch actually covered, is marked inactive, never hard-deleted | Programmatic |
| Insert (new show) | Composite key (venue, date, time) finds no match | Programmatic |
| Update (changed details) | Composite key (venue, date, time) finds a clear match; a differing lineup at the same key updates the existing show | Programmatic |
| Ambiguous match (artist names only) | Fuzzy name-similarity score lands in the middle, neither a clean match nor a clean miss | Agentic — an LLM decides, and that decision is itself audited |

Deterministic logic is also more explainable by construction: a match based on venue, date, and time is a stronger answer to "why did this update happen" than a model's judgment call, which is why the ambiguous case stays scoped narrowly to artist-name matching rather than the general rule.

**Audit trail extensions.** A `reconcile` step_type sits between `validate` and `commit`, logging whether the CRUD decision was made deterministically or by the LLM fallback (and, if agentic, the same `model_used`/`confidence` fields as extract and validate). A `parent_run_id` groups every attempt, including retries, for one venue-processing cycle; each attempt gets its own row via `attempt_number`, so retry history is preserved rather than overwritten, consistent with the append-only design. A `source` column (`agent` or `user`) lets the same table record human edits and flags alongside agent runs, with person-specific fields (self-reported identifier and its verification status, hashed session/IP, previous/new value for revert) alongside the agent-specific ones.

**Feature flags.** Behavior that must differ by environment, or be switched off without a code change, is a registered *feature flag* (not to be confused with a user flagging a wrong listing): a typed registry in `apps/api/app/flags.py`, one variable per environment, read through one function. The worker records the effective values on every `agent_run` (`feature_flags`), and a `--trigger scheduled` run exits quietly when `worker.scheduled_runs` is off. Reference: `docs/dev/environments.md` "Feature flags"; design: `docs/dev/implementations/alpha/c3.1-feature-flags.md`.

**Amended December 12, 2026 (Beta9, `docs/dev/beta-build-plan.md`): show corrections replace direct edits.** The four paragraphs that follow (venue submissions, public edit, revert, contributor identity) are the original design and stay as the record of its reasoning. Beta9 changes them: visitors correct **shows** only, in an edit mode on the show page, and a correction **never changes the show directly**. It is stored as a suggestion, a validation agent reads the venue's page again and compares, and only a confirmed suggestion is applied, with an audit row. Venue submissions ([DEF-75: Venue suggestions, checked by an agent]), email identity ([DEF-76: Email identity, verification and contribution history]), direct edits of venues and artists ([DEF-77: Direct edits of venues and artists]) and flags ([DEF-78: Visitor flags on shows]) are deferred, so there is no Resend in Beta and the re-run limit is a limit on validation runs per show. Turnstile still gates the submit. The requirements are `CMT-3` to `CMT-7`, `ART-9` to `ART-11` and `EXT-26`, `EXT-27` in `requirements-master.md`.

**The validation agent.** A separate small graph from the daily pipeline, run when a suggestion arrives: fetch the venue's source page (through the shared fetch gate, so a private address or a local file is refused), ask the model whether the page supports, contradicts or does not settle each changed field, and **require a quoted passage** that the code then checks is in the page text. The model is of the kind that made the extraction error, so the quote check is the part that does not depend on it. Outcomes are confirmed (applied), rejected, or unsettled. **Amended December 14, 2026 (`Beta-D7`):** an unsettled suggestion that changes only a start, end or door time, the room or the pricing is applied at once and reviewed afterward; any other unsettled suggestion is left for a person. A correction survives the nightly fetch because reconcile compares each listing with `show.extracted_values`, the value the extractor last returned, instead of with the stored show.

**Venue hints (Beta9, planned).** When a confirmed suggestion shows the extractor got a venue's field wrong or missed it, the validation agent writes a **hint** for that venue in `extraction_hint`: a short note on how to read the field. The extract node adds the venue's **approved** hints to the extraction prompt, in a labeled block that says they are reading notes about this venue, not instructions. A hint is written by the agent from what it verified and never copied from visitor text, because visitor text is untrusted and a hint goes into a prompt ([PQR1-22: Prompt injection is accepted by design, with one edge remaining]). An operator approves a hint before it is used. Each extraction run's audit row records the ids of the hints it used, so a flip-flop or a regression can be traced to a hint. Gate runs of the evaluation harness run with hints off by default.

**New venue submissions.** Any user can submit a venue and its calendar URL. The submission runs through the same fetch → extract → validate stages as a scheduled run, scoped to just that one URL; a credible result (shows that pass validation) is accepted automatically, and a submission that produces nothing credible is marked invalid, both outcomes recorded in the audit trail. No human review gate by default — the existing validation and confidence-scoring pipeline is the gate.

**Public edit and re-trigger model.** Direct edits to venue, act, and show records are open to anyone, no account required — Event exists as a data entity in v1 but isn't necessarily a v1 UI surface, so it's left out of this list for now. Edits are cheap and instantly revertable, so audit-trail visibility does the work access control would otherwise do. Re-running the pipeline is a different risk tier (real inference cost, a real request to the venue's own site) and is rate-limited per record rather than per user, since per-user limits don't stop distributed anonymous abuse. Flagging a listing as wrong is free and open; the actual re-run fires once a listing crosses a small flag threshold or its cooldown allows it, with a global daily cap on total runs underneath both paths. Cloudflare Turnstile gates edits and flags against bots. Any self-reported identifier a contributor provides is attribution only, not part of the abuse-prevention logic.

**Revert.** A first-class action, not something reconstructed by hand from the audit log — restoring a prior version needs to be as easy as making the edit.

**Amended December 14, 2026 (Beta9, `beta-build-plan.md` `Beta-D6`): no cookie and no session in Beta.** The paragraph below and the `SessionMiddleware` row in §5 are the original design. Beta9 builds crude protection instead (a Turnstile check per submission, a limit per visitor address that the calendar's server forwards, the framework's origin check and a site-wide ceiling), because the browser only reaches the calendar's server, and a cookie brings privacy duties. Identity waits for the deferred email identity.

**Identity for contributors.** An email is optional at edit time. The first time an address is used, a verification link is sent; the edit itself applies immediately regardless of whether or when that link is clicked. Verification is what unlocks a contribution-history page and a later magic-link login — until then, the address is a pending, unconfirmed attribution visible only in the audit trail, not a public identity anyone could claim under an email they don't own. Login re-establishes the same anonymous session already in use, upgraded to a confirmed state tied to the verified email, rather than a separate account system. Resend sends the verification and login links; that send action is rate-limited separately from the edit and flag limits above.

**Manual triggering.** An MCP server, layered thin over the existing FastAPI endpoints and the same service-to-service auth, exposes: triggering the full job on demand, listing runs below a confidence threshold, re-triggering a specific prior run, and retrieving the full audit trail for a run. This provides an operational interface without requiring a dedicated admin frontend first.

**Amended December 14, 2026 (Beta4, `beta-build-plan.md`).** The first operational interface is a **read-only dashboard** in `apps/admin`: the daily run result, each venue's latest run, a colour-coded list of every change to a show, the flags that need attention, a display-only review list and the drop stop checks. It reads through new `GET /admin/` endpoints that need an admin secret of their own, and it is behind HTTP basic auth, with no sessions. It edits nothing: edits to records stay in the database for now. The MCP server above is a later, optional step and read-only (triggering a run stays a command), and serving the app at `admin.pebblebeats.com` is conditional on a hosting check (the frontend does not leave Vercel in Beta).

**Orchestration framework.** The pipeline (fetch → extract → validate → reconcile → commit, with a bounded retry loop) has a known shape rather than being an open-ended agent deciding at runtime what to do next, which makes it a reasonable fit for a graph-based orchestration framework rather than requiring one. Decision: LangGraph. Pipeline stages map to nodes (plain functions operating on a shared state object); the passed / failed-with-retries-remaining / failed-with-retries-exhausted branch in the validation step maps to conditional edges reading that state. LangGraph's checkpointing and persistence layer is deliberately not used, since that layer exists for long-running agents that need to survive a process restart mid-task, and this job completes within a single process invocation once a day. The graph runs in-memory per venue, with no checkpointer configured. Given LangGraph's history of breaking changes between versions, the version in use is pinned deliberately and upgraded on purpose rather than tracked at latest.

**Libraries.**

| Concern | Library |
|---|---|
| Fetching pages | `httpx` |
| Parsing plain HTML | `BeautifulSoup` or `selectolax` |
| Fetching JS-rendered pages | `Playwright` |
| Calling the model | `openai` SDK — OpenAI-compatible across Ollama, DeepInfra, Groq, and similar providers, so one client library covers local and hosted inference |
| Defining the extraction schema | `pydantic` |
| Enforcing schema-valid model output | `instructor` — retries a malformed model response until it matches the Pydantic schema; a distinct concern from the pipeline-level retry above, which responds to well-formed but low-confidence output |
| Transient network retries | `tenacity` |
| Scheduling the daily run | Railway's native cron scheduler — no separate scheduling library needed |

**Model selection.** Extraction and validation are jobs for a small-to-mid open-weight model rather than a frontier one; schema-constrained structured output and clear prompting affect reliability more than raw model size for this kind of task. Local development runs against Ollama (`gemma4-e4b-32k`), sized to available hardware. **Chosen for production (C6, November 5, 2026): `google/gemma-4-26B-A4B-it` on DeepInfra for every call: the page model, the act splitter, the status question and the artist matcher** (one endpoint, one model name; no per-role override and no larger escalation model are set), at temperature 0 with the JSON-mode client `llm.build_clients` builds. It was chosen over `gemma-4-31B-it` and `qwen3-235b` for the splitter (they made 10 and 15 act errors on the JSON-LD labeled pages against 0 for the 26B model with the later prompt; the prompts were not identical, C6 plan Round 8) and over `gemma-3-4b-it`, the one small hosted model tried, which failed schema validation on a real page in the C6 probe (`docs/dev/implementations/alpha/c6-hosted-inference.md`, Rounds 2 to 7). Measured on the labeled pages: about 6 seconds a page on the structured routes and about 41 seconds on the model route (two minutes for a 47-show page), at about $0.001 a page. **Accuracy against the [A2.1-D1: accuracy standard and how it is scored] standard is not met:** the gated set passes in 4 of 5 runs and the held-out set fails in every run (Round 10); the known misses are listed there. Extraction and validation share one model; reserving a larger model for validation only is still a reasonable adjustment if validation proves too lenient.

**A structured-output reliability risk, confirmed during local model evaluation (see `docs/dev/env-setup.md` Phase 5) and worth designing around regardless of which specific model is in use:** "thinking"-capable models — increasingly the default even at small open-weight sizes — can fail to complete `instructor`'s structured-output flow well within a generous token budget, spending it all on internal reasoning instead. This doesn't correlate with how much content is on the page; it correlates with how much interpretive judgment the content demands in one pass. A long but uniform, unambiguous listing (the same recurring show format repeated many times) extracts reliably; a short listing with one judgment call embedded in it (a non-music event mixed into an otherwise musical calendar, an ambiguous date format) can exhaust the budget and fail outright. This is concrete grounding for the "adjusted prompt" escalation step above, not a reason to introduce new machinery: on a retry, narrowing the model's task — fewer entries per call, or an explicit instruction addressing the specific ambiguity — is a better first move than simply allowing a larger completion or escalating straight to a bigger model.

---

## 8. Local development

The primary dev loop, not an afterthought. Full stack runs offline, at zero cost.

- **Next.js:** `next dev`.
- **FastAPI:** `uvicorn app.main:app --reload`.
- **Postgres:** `docker-compose.yml` at the repo root spins up a local container. Same schema as Neon, kept in sync through Alembic migrations.
- **Agents:** run as local Python scripts. Model target is an environment-variable toggle — Ollama locally for fast iteration, a hosted endpoint when production fidelity matters.

Cloud environments (preview and production) exist for integration testing and demos, not day-to-day iteration.

---

## 9. Deployment and environments

**Repo structure:** one monorepo. Turborepo governs `apps/web` and shared JS/TS packages. The FastAPI app sits alongside it with its own tooling (ruff, pytest); Railway is pointed at that subdirectory as its own deployable service.

**CI:** GitHub Actions runs lint, type-check, and tests on every PR, required to pass before merge to `main`. Vercel and Railway both deploy on push, no custom pipeline needed for the deploy mechanics themselves.

**Non-prod vs. production, by layer:**

| Layer | Non-prod | Production |
|---|---|---|
| Vercel | Preview deployments; branch-scoped Preview variables make `main` and PR branches "staging" and branch `dev` "dev" | Deploys from the `production` branch |
| Railway | `staging` (source `main`) and `dev` environments | `production` environment (source `production`) |
| Neon | Branches `staging` and `dev` off the default branch, each with its own login role | The project's default branch |

**Updated October 28, 2026 (C3, [Dep-D1: Three environments: hosted dev, staging and production], `docs/dev/implementations/alpha/c3-environments-and-deploy.md`):** the plan below
(Phase 1, ephemeral PR environments, the native Neon–Vercel integration) was the original intent; the hosted alpha
runs three persistent environments instead, `dev`, `staging` and `prod`, with `main` deploying to staging and a
`production` branch deploying to production. The Neon–Vercel integration is skipped on purpose: the Next.js app never
connects to Postgres, so a per-preview database branch would have no reader (`docs/dev/environments.md`; revisit for
ephemeral per-PR environments).

**Metro hosts and the gate (C4, `docs/dev/implementations/alpha/c4-metro-hosts.md`):** each metro is its own subdomain of an
environment's zone (`msp.<domain>` in production, `msp.staging.<domain>` in staging; `alpha-deployment-plan.md` [Dep-D2: One domain, with a host per environment]).
`apps/calendar/proxy.ts` resolves the metro from the request host (a short code, `metro.slug`), redirects the zone apex
and malformed hosts to the default metro, puts a shared-password gate in front of staging and dev (production and
local are open), and marks every non-production response `noindex`. Hosts outside every zone (`*.vercel.app` previews,
`localhost`) use the default metro, so nothing changes until a domain is attached. Canonical URLs and JSON-LD `url`
come from configuration (`SITE_ZONE` and the resolved slug), never from the `Host` header. The gate is a courtesy, not
security: the Railway API has had its own shared-secret guard since C10 (Section 5). Queries are still not scoped by the host's metro (Section 11).

**The worker on Railway (C8, `docs/dev/implementations/alpha/c8-worker-on-railway.md`, verified on staging November 18, 2026).** The agent worker is a separate Railway service per environment, built from `apps/api/Dockerfile.worker` (`python:3.13-slim` and `uv`; no browser, since the fetch is one `httpx.get`) and started as a **cron job** (`0 10 * * *` UTC, restart policy Never) whose command is `python -m agent_worker.main --trigger scheduled`, gated by the `worker.scheduled_runs` feature flag: with the flag off a run logs one line, writes nothing and exits 0. It reads the same `calendar_<env>` Postgres role as that environment's API, its own Atlas database and its own DeepInfra key. A cron service has no container between runs, so a manual run in the real image is typed in the console of an idle second service, `worker-shell` (`sleep infinity`), or started from a laptop with `make worker-hosted`; the dashboard's Run now starts the gated command. Staging has both services; production has its worker, `worker-prod`, since go-live (C11, November 24, 2026), scheduled daily with the flag on, and no shell ([C11-D9: no production worker shell]). Dev has no Railway environment ([C3-D1: cost finding and its effect]).

**Production is live (C11, `docs/dev/implementations/alpha/c11-go-live.md`).** `msp.pebblebeats.com` went public on December 3, 2026. Production moves only by a fast-forward push of a commit staging has served to the `production` branch, which redeploys the frontend, the API (migrations run before it starts) and the worker together; the procedure is that plan's "Later promotions".

**Cost note (original):** a PR-triggered Railway environment that tears itself down costs almost nothing. A permanent, always-on staging environment roughly doubles the Railway bill. **Measured October 28, 2026** (`docs/dev/implementations/alpha/c1-env-revalidation.md`, "Cost finding"): an idle always-on API costs about $1 a month, so three fit inside the $5 the Hobby plan includes; that rests on one week of one idle API and is re-read a week after staging exists.

**Sequencing:**
- **Phase 1:** local dev plus a single production deploy. Ship something real end-to-end first.
- **Phase 2:** once the app has enough surface area that a broken preview would actually catch something, layer in the full preview-per-PR pattern across all three services.

---

## 10. Cost summary

| Item | Monthly cost |
|---|---|
| Vercel Hobby | $0 |
| Railway Hobby | $5 |
| Neon (Postgres, with the add-on: 250 CU-hours, 5 GB) | $5 |
| MongoDB Atlas M0 | $0 |
| Cloudflare R2 (free tier, up to 10GB) | $0 |
| Upstash Vector (free tier, when added) | $0 (up to 10K vectors) |
| DeepInfra (hosted inference, `google/gemma-4-26B-A4B-it`) | usage-based, not a flat fee; $0.07/1M input + $0.34/1M output tokens (C6, November 5, 2026). Measured at about $0.001 a page, so roughly 10 venues a day for a month is on the order of $0.30 — genuinely not $0, but small. The earlier line quoted `gemma-4-e4b-it`, a model C6 did not ship |
| **Total** | **~$10/month + trivial usage-based inference cost** (originally estimated at ~$5, before Neon's add-on) |

**Measured at go-live (C11 Step 11; production's four venues, one run a day, November 24 to December 3, 2026).**

| Measure | Figure |
|---|---|
| Run duration | 74 to 284 seconds; mean about 139 s over November 26 to December 2 |
| Page snapshots | 37 stored, 11,831,088 bytes; about 0.32 MB a page, 1.3 MB a day (the 10 GB free tier lasts about 21 years at that rate) |
| DeepInfra | $0.02 over a week, about $0.12 a month projected (an early-November spike on the same account was model experiments) |
| Railway | $1.48 used, $2.95 estimated for the month, inside the $5 Hobby plan; the whole workspace, staging included (no per-service split was available, so `worker-shell`'s idle cost is not known) |
| Neon | 10.19 CU-hours of 250 on the panel labeled "since November 23"; **not understood** (an earlier reading was higher), re-read in mid-December |

Spend limits: DeepInfra $5 alert and $10 hard; Railway $10 hard.

**Explicitly out of scope for now (cost-driven):** AWS EKS as ongoing infrastructure, a dedicated log aggregation service (Vercel/Railway's built-in dashboards cover v1), ~~a persistent Railway staging environment~~ (no longer out of scope: three environments are built, with their measured cost noted in section 9).

**On DeepInfra vs. Vercel AI Gateway:** considered using AI Gateway instead, specifically to avoid provisioning a new account — but confirmed directly against its live model list (`https://ai-gateway.vercel.sh/v1/models`) that it doesn't offer `gemma-4-e4b-it`, the exact model Phase 5's evaluation (`docs/dev/env-setup.md`) was built around; only larger, pricier Gemma 4 variants are available there. DeepInfra stayed the choice, and C6 then shipped a different model, `gemma-4-26B-A4B-it`, which was not compared against the AI Gateway's list.

---

## 11. Deferred decisions

Tracked here so they don't get silently forgotten. **`docs/dev/deferred.md` is the register of every deferred item** (this section, the plans' `Deferred` tables, and the items that had no home), with an ID, an owner and what reopens each; this section holds the longest reasoning.

- **Richer listings: a detail-page fetch, and the fields it feeds** (added November 4, 2026, Ari; extended after Hook & Ladder; the columns are in `data-model-initial.md` Section 5). Several things Ari wants shown to visitors (a ticket link, door time, a description, the room, the full pricing) are mostly **not on the calendar page**: they are on each show's detail page. Hook & Ladder is the second venue where that is so, after First Avenue's 7th St Entry ([A2.1-E9: First Avenue detail pages for times], deferred in `alpha-build-plan.md` Section 8), and both are platform sites, so one reader may serve several venues. Deliberately not built yet. **Why wait:** adding any of it changes the extraction schema and prompt, and A2.1's 56 of 60 and C5's baseline were measured on the current ones, so C6's accuracy gate would no longer compare like with like; it should settle first. **Plan it as one milestone, after C6, not field by field**, because the fields and the fetch are one design. **Shape of the fetch:** a second level of fetch that follows each listing's link, **lazily**: reconcile already knows which shows are new or changed, so only those are followed (a first run of a 41-event page is about 41 requests; afterwards a handful a day); each page followed gets its own R2 snapshot, as every page traversed does (Section 7); and **structured data first**: Hook & Ladder's detail pages carry JSON-LD (Ari, November 4), so price, ticket link and description may be readable in code with no model, as the calendar JSON-LD route is ([A2.1-D4: structured data first, model as fallback]). **What a field costs:** a migration and the `show` model; the extraction schema (`agent_worker/schemas.py`) and its prompt; the API contract and regenerated frontend types; reconcile (is a changed ticket link an update?); new labeled values in `model_eval/labels.py` and a new entry in the scorer's field list (`model_eval/scoring.py`), since a field the scorer does not count is not measured; and the UI. **Order, cheapest first:** the ticket link, then door time, the room (needs a per-venue list of spaces), then pricing detail (verbatim text before structure), then description (free text, the hardest to keep to "wrong never"). Until then, labels describe what the captured calendar page states, which is also what the pipeline reads. **Door time, found on Hook & Ladder (November 5, 2026; Ari):** the page prints the *doors* time (6:30 pm) and its embedded events carry both an explicit `doorTime` (equal to the printed `date` on all 41 events) and a `startTime` (30 or 60 minutes later on most shows). C6.1 stores the `startTime` as the show's time ([C6.1-D3: which time is the start time]) and the 27 Hook & Ladder labels were relabeled to match, so door time is currently dropped. When this milestone adds `show.doors_time`, read it only from an explicit field such as `doorTime`; do not infer doors from a `date` that is earlier than `startTime`, since on another feed that value may be a publish or on-sale time (Ari agreed, November 5). The reader (`sources/embedded_events.py`) then needs the field carried through; the labels need a door-time column and the scorer a field entry. Revisit after C6's gate passes or Ari accepts the miss under [Dep-D13: Production's cron turns on only after the C6 gate passes, or Ari accepts 56 of 60]. **Amended December 14, 2026:** the fetch is no longer lazy. Every upcoming listing's detail page is followed on every fetch, so a change that shows only there is found, and the model reads a page only when its text has changed since the last fetch (`beta-build-plan.md`, [DEF-39: The detail-page fetch]; [Req-LOG-13: detail pages followed on every fetch]).
- **A URL with no metro slug** (added October 30, 2026, C4; `docs/dev/implementations/alpha/c4-metro-hosts.md` [C4-D5: apex chooser is a redirect]) — what a visitor sees at the bare zone (`pebblebeats.com`, `staging.pebblebeats.com`) is undecided beyond "while one metro is live, redirect to the default metro's host" (`msp.`). The mental model is Craigslist: the bare address shows a **list of metros** to choose from. That page, the list endpoint (`GET /metros`) it needs, and the rule for a visitor with no saved metro are built when a second metro goes live; C4 deliberately builds neither, because with one metro the only possible answer is a redirect.
- **Multi-region deployment** — designed for, not built. Revisit when there's a second metro area to serve.
- **Multi-metro scoping enforcement** — the metro-scoped vs. global entity split exists in the design ([Section 1](#1-scope-and-constraints)) but isn't enforced in code yet. Hosts do resolve to a metro (C4), and production serves `msp.pebblebeats.com` with a wildcard attached (C11), so a second metro needs the scoping, the metro list page above and its own data, not new DNS.
- **Metro-aware fetch scheduling** — the daily fetch runs at a fixed local time (4 a.m.) per Metro's timezone; a single Railway cron trigger covers this correctly with one metro live, but needs to become metro-aware (multiple triggers, or one that checks which metro's local 4 a.m. it currently is) once a second metro in a different timezone exists.
- **True micro-frontend federation** — only if a second deployable frontend surface makes it worth the complexity.
- **Vector search / chat search** — feature isn't built yet, so Upstash Vector isn't provisioned yet either.
- **Calendar data loading, caching, and where filter/search runs** — undecided. [Section 4](#4-frontend-architecture) says filters live in URL search params and the server renders from the URL, but doesn't say how much data the UI loads or whether search and filter execute on the server or in the browser. For now (`alpha-build-plan.md` B2) the server fetches per request with no persistent caching, so there is no build-time dependency on the API. The idea on the table, raised October 9, 2026: one metro's future-facing calendar is a finite, slow-changing data set (refreshed nightly by the agents), so the UI could load **the whole future calendar once, keep it as JSON in browser local storage for up to 24 hours, refetch on the first session of a new local day, and do filter and search client-side.** A later extension: an admin- or user-triggered refresh under constraints, with a notification mechanism that tells clients to fetch fresh data rather than waiting out the 24 hours. A server-side layer (Next.js's fetch cache with `revalidate` and tags, invalidated by the nightly run or a triggered refresh) is the other end of the same decision. Worth building deliberately — partly as architectural discipline and a learning exercise, not only on measured need — but not in B2. Questions to settle when it's picked up: it competes with Section 4's "the server renders the right result directly from the URL" (shareable and indexable), so the URL would need to stay the source of truth and the first render can't depend on local storage, which the server can't read; the API contract has no bulk endpoint, only a date window, and says no pagination (`api-contract.md` §2); and "the server owns now" (`api-contract.md` §3) raises whether "a new day" means the visitor's local day or the metro's. Decision recorded in `docs/dev/implementations/alpha/b2-routes-and-data-loading.md` ([B2-D1: no persistent caching in B2]).
- **Cloudflare Turnstile / Resend** — both gate features that don't exist yet (public edit/flag endpoints, contributor verification/login), so neither is provisioned yet. Not needed until the app actually accommodates an anonymous public user.
- **Cloudflare R2** — *built in C9 (code November 19, 2026; `docs/dev/implementations/alpha/c9-r2-snapshots.md`; staging's bucket is provisioned and checked at that plan's Steps 6 and 9, recorded in `environments.md`).* The original note, kept for the record: the Fetch step was designed to write a snapshot per page (see [Section 7](#7-agent-workflow-and-auditability)), but the write was stubbed out for now (as was the MongoDB raw-staging write, since built in A4) until the graph's core shape was proven end to end. **What was built:** the write is in `trace.audited`, not in `fetch_node` (a node cannot await; [A4-D1: async graph, sync node bodies]), through a `SnapshotStore` on the worker's context; one object per fetch row at `venues/<venue_id>/<date>-run-<run_id>.html`, the page text as the pipeline read it, with its size and SHA-256 on the fetch row's `detail`; **a fetch whose page cannot be stored stops that venue's run after writing its fetch row with the reason** ([C9-D1: unstorable page fails its venue]). One page per fetch: a paginated fetch's per-page snapshots wait for pagination itself.
- **Railway agent worker service, and DeepInfra by extension** — *no longer deferred on staging (C8, November 18, 2026): see Section 9; production has had its worker since C11 (November 24, 2026).* The original reasoning, kept for the record: it was descoped from initial scaffolding while `reconcile_node` and `commit_node` were stubs and the model client's `base_url` was hardcoded to local Ollama. That changed: reconcile and commit are real (A5, A6), the endpoint is configurable (C6, October 28, 2026: `MODEL_BASE_URL`, `MODEL_API_KEY`, `MODEL_PROVIDER`; see `environments.md`), DeepInfra is the provider (C6), and the hosted accuracy and cost are measured (C6, C7; the three staging model runs together (one venue, then all four venues twice) cost $0.00752, and a run of all four venues took about two minutes). The raw page snapshot (R2) was still stubbed then; C9 built it (below).
- **Image-based show listings — a third extraction route** (deferred October 12, 2026; not planned for the alpha). Some venues put a show's details, or only some of them, in poster images rather than page text. Terminal Bar posts flyer screenshots whose times appear nowhere in its text. Today's two routes can't see them: the schema.org JSON-LD route reads structured data, and the page-text route works on the page's visible text, where images are dropped. **Reading a poster is already solved.** The image route (`agent_worker/extraction.py`, `extract_image`) gets date, acts and price right on saved poster files, with the same output schema as the other routes (A2.1's `a21-confirm`). What's missing is everything around that call, which makes this a third route, *page text plus posters*, rather than a separate pipeline:
  1. **Find and fetch the posters.** Pick out the show flyers among a page's images (logos, decoration and gallery images are mixed in; Terminal Bar's are WordPress gallery images named `screen-shot-…`, with nothing linking an image to a listing) and download them, following lazy-load attributes. A vision call can also answer "is this a show poster?".
  2. **One vision call per poster.** That's about 15 for Terminal Bar's October page: slow on the development laptop, cheap on hosted inference (DeepInfra, above).
  3. **Merge with the text listings.** Where the text already gives dates and acts, a poster supplies the fields the text lacks, mainly start times. Match it to its listing by date and identifying words of its acts, like the cancelled-listing merge (`agent_worker/status_check.py`): no match means no new show unless the page supports it. A venue that lists shows *only* as images skips the merge, and its posters become the listings.
  4. **Validate the image route on its own.** A poster's "9PM" has landed in `end_time` ([A2-F6: invented values in new fields], seen again in A2.1), a wrong value under the accuracy standard (`requirements-initial.md`, "Agent Extraction: Accuracy Standards"). Add a check for it before the route's output is trusted.
  
  Revisit when more venues turn out to need it (Ari, October 11, 2026). Evidence: `docs/dev/implementations/alpha/a2.1-extraction-reliability.md`, [A2.1-E6: group a date's lines before the model] (Terminal Bar's separate text-layout problem) and [A2.1-E7: shows listed only in images].
- **Production run-health monitoring, surfaced in the admin app** (added November 5, 2026, Ari; deferred out of C5, which is the on-demand evaluation harness and does not watch production). Today a scheduled run leaves evidence and flags nothing: the audit trail (`agent_run`, `audit_log`, the MongoDB staging documents) and six saved queries in `docs/dev/audit-queries.sql` (run history, escalated runs, unfinished runs, failed commits, artist-match decisions, show history), plus a log line per venue run. Nothing is pushed, there is no dashboard, and several useful signals have no query at all: the removal guard holding back a mass removal (`withheld`), reconcile's `needs_review` flags, and **run-to-run instability of the model**, which should appear as churn (shows removed and re-inserted, reason `reappeared`, high update counts on an unchanged page) but is read by no query. The intended surface is `apps/admin`, which has no v1 role yet ([Section 7](#7-agent-workflow-and-auditability)): a dashboard of possible issues per venue and per run. Candidate signals, all computable without labels: escalations and their reasons, retry rate, confidence trend per venue, churn per venue, withheld removals, `needs_review` counts, runs that never finished, `all_failed` commits. The smallest first step is a few more saved queries over the audit data; a weekly digest and push alerts come after. What C5 contributes: the aggregate's definitions of retry rate and escalation (`model_eval/saved_run_reports/aggregate_scores.py`) can be reused, but its accuracy numbers need hand-written labels and cannot run in production; production monitoring has to rely on label-free signals like the ones above. Revisit when the hosted alpha runs on a schedule and there is a week of real runs to look at. **Planned in Beta4 (December 14, 2026):** a read-only dashboard in `apps/admin`, as §7 now says.
- **Review flag for uncertain act splits** (added November 5, 2026, Ari; deferred out of C6). Some listings cannot be split reliably from the page text: "Flange August Back to Back" names two different EDM artists, Flange and August, that no model can tell apart from the title alone. The right outcome is a low-confidence flag that sends the show to a human, not a guess. Today nothing carries that signal: the act splitter returns no confidence, the JSON-LD route stamps a placeholder `1.0`, `is_ambiguous` is about listing order and timing and never routes ([A3-D3: is_ambiguous is a warning, never a route]), and nothing shows a human a flagged show. Ari's correction (same day): the label first called this one act; the right reading is two acts, Flange and August, performing "back to back" (one after another). That cannot be written as a rule, since "back to back" is rare phrasing and many shows have several acts playing in turn, so it is an outlier for a low-confidence flag and human review. A heavier alternative, a web search that works out which artist identities are most plausible, is a project in itself and is not planned. Needs a per-title uncertainty field on the splitter (or a deterministic check), and a review surface, which belongs with the run-health work above. Evidence: `docs/dev/implementations/alpha/c6-hosted-inference.md`, log round 7.
- **Venue pages that need a browser: a metro-timezone fetch, a rendered-page comparison, and a screenshot audit** (added November 5, 2026, Ari; deferred out of C6.1). Found on Hook & Ladder: the page the worker fetches states evening dates one day late (a UTC rendering that the live browser corrects in script), so no model can read the right date from its visible text. C6.1 reads the events embedded in the page instead; three heavier ideas were set aside. **(1) Fetch through a headless browser set to the metro timezone** (Playwright `timezoneId`): fixes the cause for any venue, and also covers sites that only work with JavaScript (Zhora, `alpha-build-plan.md` §8). Costs: Chromium in the worker image, slower fetches, a rule for when the page has finished loading, sites that block headless browsers. The saved capture would also change, so affected fixtures need recapturing. **(2) Compare the extraction with the rendered page:** look each extracted show's title up in the hydrated DOM and compare date, time and names; no vision model, cheap, repeatable; only as right as the rendered text. **(3) A screenshot audit:** a vision model compares an image of the page with the extraction; independent of the page's code and the closest to how Ari checked the labels, but slow, costly and adds the vision model's own errors, so a sampled audit or an evaluation tool rather than a check on every fetch. Needs (1) first to be useful, and the cloud sandbox cannot reach venue sites to run any of them. Revisit when a second venue shows a rendering-dependent error that C6.1's reader and cross-check do not cover. Evidence: `docs/dev/implementations/alpha/c6-hosted-inference.md`, log round 9.
- **American spelling `labeled` across the codebase** (added November 5, 2026, Ari; deferred out of C5.1, which spells only the names it introduced `labeled`: `labeled_page_runs/`, `run_labeled_pages.py`). The rest of the repository still writes `labelled` (558 times in 57 files outside the frontend). Two further steps are possible and neither is scheduled. **B, prose and comments:** docstrings, comments, documents and test names, leaving every stored name alone; low risk, no stored data touched, and the codebase would still mix both spellings in a few identifiers. **C, everything:** B plus `PageScore.labelled`, the key `"labelled"` in the four committed baselines (`docs/dev/eval-baselines/c5-*.json`, 165 occurrences) and in every raw results file on Ari's laptop, and `labels.py`. C costs a re-baseline: `labels_sha` is the SHA-256 of the whole of `labels.py` and is recorded in those baselines, so any edit to that file, a comment included, makes the next run look incomparable with them (`docs/dev/notes.md`), and C6's central comparison is against exactly those baselines. If C is ever done, do it together with a deliberate re-baseline (new baselines on the same model, recorded as such), or make the readers accept both keys; do not do it quietly. Revisit when a re-baseline is happening anyway, or when the remaining `labelled` is bothering a reader more than the cost of B.
- **Dedicated log aggregation** (e.g., Axiom) — platform-native dashboards are enough until they aren't.
- **Per-record protection tiers** — a record repeatedly vandalized could require identification or admin-only editing; not built, but worth reserving a field for now.
- **Contributor trust tier** — verified contributors with an established track record could unlock small capabilities, such as their flags counting more toward the re-trigger threshold; not built, but a natural extension once verification exists.
- **Showing cancelled and postponed shows, with their status** — deferred (Ari, October 27, 2026; [C2-D11: cancelled shows display deferred]). Today a listing the page marks cancelled or postponed is stored as `removed` and the read API hides it, with the reason only in the audit trail ([A5-D6: cancelled or postponed shows stored as removed]). Showing it needs a stored reason (`removed` also covers a show that simply vanished from the page), an API field, a badge, a reconcile change and labels for the accuracy gate. `requirements-initial.md`'s October 10 paragraph ("not shows to display") is the current rule only until this is built; the requirement itself is Ari's to reword.
- **Custom domain** — *done:* `pebblebeats.com`, with a subdomain per metro, live in production since December 3, 2026 (C4, C11). The API keeps its Railway domain (a custom one is still deferred, `alpha-deployment-plan.md` §8).
