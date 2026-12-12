# apps/api — FastAPI service and agent worker

**Read `docs/references/fastapi-style-guide.md` before non-trivial work here.** It's the
authority on FastAPI/Pydantic v2/SQLAlchemy 2.0 idiom, and its Anti-patterns table is the
review checklist. This file covers only what that guide can't know: how this repo differs,
and why.

## Two things in one directory

- `app/` — the FastAPI service. Always-on, serves the read API.
- `agent_worker/` — the LangGraph extraction pipeline. A scheduled batch job, not a
  request handler. Imports from `app/` (config, and the ORM models once A1 lands);
  `app/` never imports from it.

Both connect to Postgres directly and share one model package and one Alembic history, per
`arch-initial.md` §5. Shared logic lives in functions both call, not in an HTTP hop.

## Commands

Run from `apps/api`. Scripts need `-m` (`uv run python -m scripts.dump_openapi`) because
`package = false` keeps `app` out of the venv, so a bare script path can't import it.

```
uv run uvicorn app.main:app --reload    # or `make api` from the repo root
uv run pytest                           # DB tests skip if Postgres is down
uv run ruff check . && uv run mypy      # mypy checks app/ and agent_worker/ ([tool.mypy] files)
uv run ruff format .                    # or `make format`; CI runs `ruff format --check` (PQR1-1)
make coverage                           # from the repo root: branch coverage report, no threshold
make seed                               # metro + the starting venue list (inserts only: `make db-reset` to drop old venues)
```

## Deliberate divergences from the style guide

Don't "fix" these. Each is a decision with a reason.

| Guide says | This repo | Why |
|---|---|---|
| `src/{domain}/{router,schemas,models,service}.py` | Flat `app/` — `schemas.py`, `enums.py`, `routers/` | One bounded context. Domain packaging would be ceremony around a single domain. Revisit if a second appears. |
| One `BaseSettings` per domain | One global `Settings` in `app/config.py` | Same reason. |
| Don't return a Pydantic model when `response_model` is set (double construction) | Routes return constructed models via a return-type annotation | The annotation is what puts the schema into `/openapi.json` *and* what mypy checks. Re-validation is cheap; losing either of those isn't. |

## Rules that bite most often here

- **Return-type annotations on routes are load-bearing.** `def list_venues() -> VenueListResponse`
  is what puts the model into `components.schemas`, which is what generates the frontend's
  TypeScript. FastAPI derives the schema from *routes*, not from models existing. A test
  guards this (`test_openapi_exposes_the_response_schemas`).
- **`is None`, never `== None`.** A real 500 in this repo came from `== "None"` against a
  string. mypy catches this class of bug; ruff doesn't. Run both.
- **List query parameters need explicit `Query()`.** Without it FastAPI treats a non-scalar
  annotation as a body parameter, and on a GET the value silently never arrives.
- **`Annotated[T, Depends(...)]`**, not default-arg `Depends(...)`. Matters from A1b onward
  for the DB session dependency (`get_db`, `app/db/session.py`, added in C2).
- **Async discipline.** No `time.sleep`, `requests`, or a sync DB session inside `async def`
  — it blocks the whole event loop. `httpx.AsyncClient`, or a plain `def` route that
  FastAPI runs in a threadpool.
- **Never catch bare `Exception` around a route body.** The one scoped exception is the
  eval script, with a per-file ruff ignore and a comment saying why.

## The read API (C2)

The routes read Postgres. `app/routers/` is thin: it checks the request (a 422 for a bad range), calls one function in
`app/queries.py`, and turns a miss into a 404. `queries.py` is where an ORM row becomes a `schemas.py` response. Four things
to know before touching it (decisions in `docs/dev/implementations/alpha/c2-api-reads-database.md`):

- **Relationships are read-only and never lazy** (`viewonly=True, lazy="raise"`, C2-D4). A query must name what it loads
  (`joinedload` for a to-one side, `selectinload` for the lineup); touching an unloaded relationship raises in the first
  test instead of a `MissingGreenlet` in production. The worker still writes by explicit foreign keys.
- **The clock is injected.** Routes get "today" from `Today` (`app/dependencies.py`), the metro's local date from `get_now`
  (`app/clock.py`). Tests and the e2e job override `get_now`; no environment variable freezes a real server's clock.
- **Ordering is done in Python** (`queries._ordering`, case-folded names), not by the database, so no collation decides it.
- **Production code never imports `app.testing`** (`test_no_testing_imports.py`). The sample world there
  (`app/testing/sample_data.py`) is what the route tests, the frontend fixtures and the e2e job share; to add a case, insert
  rows in the test that needs it rather than editing the shared world.

## The shared secret (C10)

Every route but `GET /health` needs the header `X-Api-Secret` (`app/security.py`; plan `docs/dev/implementations/alpha/c10-wiring-and-guard-rails.md`;
how to set and rotate it: `docs/dev/environments.md` "The shared secret (C10)"). Things to know before touching it:

- **Guard by default.** `app/main.py` includes the five routers into ONE `protected` router that carries `require_shared_secret`; a router
  included straight onto `app` would be open. `/health` is the one open route, and `/health/db` (a database round trip) sits on `app` with its own
  dependency. `test_api_guard.py` sweeps every operation in `app.openapi()["paths"]` with a real request and fails on any that is not a 401, so a new route
  cannot ship open (it goes through behavior, not `app.routes`, because FastAPI 0.162 keeps an included router lazy there).
- **The dependency reads `Request`**, not `Header()` or `APIKeyHeader`, so it adds nothing to `/openapi.json` and `lib/api-types.ts` does not change
  (`make contract-check` is the check). It runs before the route's parameters are validated and before `get_db`, so a refused request is a 401, never a 422, and never opens a database session.
- **Unset means open only on `local`.** The lifespan refuses to start a hosted API (`dev`, `staging`, `prod`) with no secret or one shorter than 32 characters;
  the dependency also answers 401 if a hosted process has none. `Settings` carries no hosted rule, so the worker and Alembic, which build it, are unaffected.
- **Tests never see a laptop's `.env` value:** an autouse fixture in `apps/api/conftest.py` pins `settings.api_shared_secret` to `None`; a test about the guard sets it itself (the C9 `pin_r2_settings` pattern).
  `ASGITransport` does not run the lifespan, so the one test that exercises it uses `app.router.lifespan_context(app)`.
- **The comparison and the start-up rule are two small, tested pure functions** (`check_shared_secret`, `shared_secret_problem`); `/docs` and friends are switched
  off outside `local` and `dev` by `openapi_url_for`, because they are plain routes no dependency covers.

## Feature flags (C3.1)

`app/flags.py` is the one registry and `is_enabled("area.name")` the one way to read a flag. The name **must be a string
literal** (a hygiene test scans for reads and fails on a non-literal, an unregistered name, or a registered flag nothing
reads). Values come from the **process environment only**, never `apps/api/.env`: `Settings` refuses a `FLAG_*` line
there, and refuses an unregistered or malformed `FLAG_*` process variable at startup. On a laptop set a flag on the one
command that reads it (`FLAG_WORKER_SCHEDULED_RUNS=true make worker`), never for `make dev`. The worker's
`--trigger scheduled` run is gated by `worker.scheduled_runs` (`agent_worker/main.py`, after the endpoint and
`MONGODB_URI` checks, before the Atlas ping), and `--trigger` accepts only `scheduled` and `manual`. `make flags` lists
them; adding one is in `docs/dev/environments.md` "Feature flags". Do not hand-edit `apps/calendar/lib/flag-registry.ts`
(`make types` generates it). Plan: `docs/dev/implementations/alpha/c3.1-feature-flags.md`.

## Venue hints (planned for Beta9)

Nothing here is built yet. When Beta9 builds hints (`docs/dev/beta-build-plan.md`, [DEF-11: Visitor corrections to shows, with Turnstile]):

- **A hint is data, never code or configuration.** It lives in `extraction_hint` and reaches the model only through the extraction prompt's labeled hints block. Don't read hints from a file or an environment variable.
- **Only `approved` hints are used.** A `proposed` or `disabled` hint never enters a prompt.
- **A hint is written by the validation agent from what it verified.** Visitor text never goes into a hint or a prompt directly ([PQR1-22: Prompt injection is accepted by design, with one edge remaining]).
- **Every extraction run records the ids of the hints it used** in its audit row.
- **The evaluation harness runs with hints off by default**, so gate runs measure the model (`docs/dev/evaluating-model-performance.md`).

## Database and migrations

- Alembic already uses the async template. Naming follows the style guide and
  `data-model-initial.md`: singular snake_case tables, `_at` for timestamps, `_date` for
  dates, the same FK column name everywhere.
- **Read every autogenerated migration before applying it.** Autogenerate is reliable for
  tables and columns and unreliable for enum types and constraint changes.
- Enum types live in `app/enums.py` — one definition shared by the ORM models, the API
  schemas, and the worker's audit writes.
- The index/constraint naming convention is on `Base.metadata` in `app/db/base.py`
  (`ix`/`uq`/`ck`/`fk`/`pk` templates). Because the `ck` template uses the constraint's own
  name, every `CheckConstraint` needs an explicit `name=`.
- **Enum types in migrations are hand-managed.** Alembic's `add_column` never creates a
  Postgres enum type, so a migration creates every type explicitly up front
  (`postgresql.ENUM(...).create(...)`), references them with `create_type=False`, and drops
  them after the tables in `downgrade()`. See `notes.md`.
- **DB tests run against a real `calendar_test` database** that the fixtures drop and recreate
  every session (`app/testing/db.py`). They refuse to run unless the database is named
  `calendar_test` and — when the URL is derived from `DATABASE_URL` — the host is local.
  `TEST_DATABASE_URL` / `REQUIRE_DB` are shell/CI variables, **never `.env`** (`Settings`
  forbids unknown keys). They skip when Postgres is down, except under `REQUIRE_DB=1` / `CI`;
  `make test` / `make check` set it. Run one pytest at a time: the fixtures `DROP DATABASE
  ... WITH (FORCE)`, which kills a concurrent run's connections (e.g. an editor test explorer).
- `DATABASE_URL` needs `+asyncpg` and must **not** carry `sslmode`/`channel_binding`.
  See `docs/dev/notes.md`; this has cost real debugging time twice.

## Agent worker

**Run it:** `make worker` (or `VENUE=1 make worker`) = `python -m agent_worker.main`: needs `make db-up`
(Postgres *and* MongoDB), `MONGODB_URI` in `.env` (the worker refuses to start without it), and Ollama.

**The graph is `ainvoke`-only** (A4, `docs/dev/implementations/alpha/a4-auditability.md` A4-D1). Each node is registered
through `trace.audited(step, node)`, which is `async`: it runs the sync node body in a thread, then writes the
node's audit row (and, for extract, the MongoDB staging document) on the process's one event loop. Calling
`compiled_graph.invoke(...)` raises `TypeError: No synchronous function provided`. The stores reach the wrapper
through the runtime context (`WorkerContext`, `ainvoke(state, context=...)`), not the state. Two traps:
build the wrapper **without `functools.wraps`** (it hides the `runtime` parameter and the call fails with
`missing 1 required positional argument: 'runtime'`), and never call `asyncio.run` inside a node or a test
(there is already a loop). What a row records is `audit.entry_for`, a pure function with its own tests; the keys
of its `detail` are read by `docs/dev/audit-queries.sql`, so change them in both places.

`agent_worker/` is held to the same type bar as `app/` (A7): a bare `uv run mypy` checks both, the worker's tests
and eval harness included, and CI runs the same command. mypy does not check the bodies of unannotated functions, so
annotate a test (`-> None`) to put its body under the gate. A `# type: ignore[code]` needs the reason beside it.

**Where tests live and what pytest collects** (A7). `pyproject.toml` walks `app/` and `agent_worker/` in full and treats
only `test_*.py` as a test module. Name a test module `test_*.py`; name a manual script anything else, because pytest
*imports* every file its globs match, tests or not (`agent_worker/local_test.py` opens real databases and expects a real
model, and pytest's default `*_test.py` glob would match it). `app/tests/test_pytest_config.py` fails if either setting
regresses. Every test opens with a `Proves:` comment (root `AGENTS.md`).

The pipeline's shape, the retry and escalation rules, and what each node must write to the
audit trail are specified in `arch-initial.md` §7. The known gaps between that spec and the
current code are catalogued in `docs/dev/alpha-build-plan.md` §1.3 as v0.1-G1–v0.1-G10 — check there
before treating something in `nodes.py` as intentional.

The **structured route** (named `structured`, formerly `jsonld`; C6.1) has two sources of events, `sources/jsonld.py` (schema.org JSON-LD) and `sources/embedded_events.py` (an Astro `<astro-island>`'s props), chosen by `extraction.usable_events` (JSON-LD wins); `notes["structured_source"]` says which. Stored data (audit rows, saved eval results, baselines) still says `"jsonld"`: readers pass a stored route through `policy.stored_route`.

Validation and retry (A3) live in two modules that nodes and graph only wire together:
`validation.py` (pure checks; gathers evidence and decides nothing) and `policy.py` (the verdict,
the router's decision, what each retry changes). Import order is `validation` ← `policy` ←
`state` ← `nodes`/`graph`; keep it a DAG. The tests for them need no model: `tests/fakes.py`'s
`scripted_client()` (a `ScriptedCompletions`) stands in for the model. `tests/test_validation_on_real_pages.py` replays stored
real extractions and **skips where `model_eval/captured_pages/` and `model_eval/results/` are absent** — they are
gitignored, so CI never runs it.

**`agent_worker/model_eval/` is the measurement of a model, not part of the pipeline.** Nothing that runs on a scheduled fetch
imports it (`tests/model_eval/test_layering.py` enforces that); a person runs it, with the model available, to see whether the
extraction process works with a given model (C5, `docs/dev/implementations/alpha/c5-pipeline-eval-harness.md`; the layout is C5.1,
`docs/dev/implementations/alpha/c5.1-model-eval-layout.md`). **`agent_worker/model_eval/README.md` maps every file to its group** and says where the
checks that do run every time live. It runs labelled pages through the real graph and scores the model's raw
answer, the validated extraction and the rows left in the database with the same scorer and labels (`model_eval/scoring.py`).
`make eval-graph LABEL=<name>` (see `make help` for its options) is **local only and not in `make check` or CI**: it calls the
model, needs the gitignored captured pages, and creates a scratch Postgres database `calendar_eval`
(`labeled_page_runs/scratch_database.py`, which refuses any other name or a non-local host) that it drops at the end (it derives
the server from `DATABASE_URL`; `EVAL_DATABASE_URL` overrides it, and the guard still demands the name `calendar_eval` on a local host).
The folder says what each file is for:
- `model_eval/` (shared): `labels.py` (the hand-written answer key; a page flagged `held_out` is in no default set, its first
  scoring is C6's), `scoring.py` (how one page is counted), `validation_recall.py` (which errors validation caught), `capture.py`
  and `label_draft.py` (saving a venue page and writing its label), `captured_pages/` and `results/` (gitignored data), and the
  older extraction-level tool `run_eval.py` with `legacy.py` and `reference.py`.
- `model_eval/labeled_page_runs/` (does things; needs the model and Postgres): `run_one_page.py` (one page through
  `main.run_venue`, and the one place a run's columns are scored), `two_run_scenarios.py` (repeat, sequence, overlap, perturbed, and
  what the database should hold after them), `scratch_database.py` and `scratch_calendar_rows.py` (the throwaway database and its
  rows), `run_labeled_pages.py` (the runners, `--rescore` and the command line; `python -m agent_worker.model_eval.labeled_page_runs`).
- `model_eval/saved_run_reports/` (only reads; needs a saved file): `aggregate_scores.py` (the numbers from the run records),
  `results_file.py` (the file's shape, loading, the committable snapshot), `markdown_report.py` (`make eval-report LABEL=<name>`,
  `make eval-compare`), `policy_questions.py` (C7's retry-policy tables, `make eval-policy LABELS="…"`; the forced-retry threshold
  `FORCED_THRESHOLD` lives here so the report can name a forced run).

The sequence of checks is `docs/dev/evaluating-model-performance.md`. Import order inside is `labels` ← `scoring` ←
`validation_recall` ← `run_one_page` ← `two_run_scenarios` ← `run_labeled_pages`, with `aggregate_scores` (needs `scoring` and
`validation_recall`) and `scratch_calendar_rows` beside it. **`saved_run_reports/` never imports `labeled_page_runs/`** (a test
enforces it), so a report reads on a machine with no model or database. A test that redirects the results folders patches
`results_file.RESULTS_DIR` / `SNAPSHOT_DIR`, which every reader must look up as an attribute at call time, never copy with
`from ... import RESULTS_DIR`. `model_eval/` must not import `app.testing` (`test_no_testing_imports.py` scans it).

Reconcile (A5) is two pure modules plus a reader: `reconcile.py` (pairing, changes, the soft delete and its guard,
`build_plan`), `artist_match.py` (names, and the one model question about an ambiguous artist) and `calendar_reader.py`
(`CalendarReader`, the stored calendar). Import order is `normalize`, `schemas`, `validation`, `llm` ← `artist_match`,
`reconcile` ← `state` ← `nodes`/`graph`/`trace`: `reconcile.py` must not import `state.py` (a test enforces it), so its
functions take plain arguments. The stored calendar is read in `trace.audited` before `reconcile_node` runs, and **a read
that fails stops the run**; never turn an unreadable calendar into an empty list, or every listing becomes an insert.
`validation.excluded` and `Finding.show_index` are positions in `state.extraction.shows` (the raw list), not in
`validated_extraction.shows`. Reconcile only decides: it writes no show, artist or lineup row.

Commit (A6) is one pure module plus a writer: `commit.py` (which writes a plan asks for, the snapshot shape) and
`calendar_writer.py` (`CalendarWriter`, `PostgresCalendarWriter`, the `write_plan` loop). Import order is `reconcile`,
`artist_match` ← `commit` ← `state` ← `audit` ← `calendar_writer` ← `context` ← `trace`: `commit.py` must not import `state.py`
or `audit.py` (a test enforces it). `commit_node` only prepares the operations; `trace.audited` awaits the writes. **The
audit rows for a show or artist commit writes are added to the write's own session**, never through `AuditWriter.record`
(which commits on its own): a rolled-back write must leave no audit row. A show the database refuses is classified by its
**SQLSTATE class** (22 or 23, `is_decision_error`), not by Python exception class: with asyncpg only integrity violations are
an `IntegrityError`, an overflow is a plain `DBAPIError`, and a real lost connection is an `InterfaceError` whose
`orig.sqlstate` is `None` (use `getattr(err.orig, "sqlstate", None) or ""`, never a `getattr` default). `tests/fakes.py` builds
each of those shapes (`overflow()`, `check_violation()`, `lost_connection()`); use them instead of inventing an error.

Page snapshots (C9) are one module, `snapshots.py`, and the only code that talks to R2 (boto3 is synchronous, so each call runs in
`asyncio.to_thread`). Import order is `snapshots` ← `audit` ← `context` ← `trace`: `snapshots.py` takes plain arguments and must not
import `state`, `audit`, `trace`, `context` or `main` (a test enforces it). `fetch_node` stays pure; **`trace.audited` writes the page
after the node and BEFORE the fetch row**, because the row records the key, and only when the fetch succeeded
(`fetch_error is None` and `page_html is not None`: `fetch_node` assigns `page_html` before it raises on an empty page, so
`page_html` alone is not the test). **A page that cannot be stored raises `SnapshotError`, never returns `None`** (`None` means "no
store configured"): `trace.audited` writes the fetch row with a NULL key and `detail.snapshot_error` `{kind, code, message}`
first, and then re-raises, so that venue's run stops and `main.RUN_ERRORS` files it as that venue's failure (botocore's own errors
are not in that tuple, which is why the store translates them). `WorkerContext.snapshots` defaults to `NoSnapshotStore`, which writes
nothing, so a laptop with no `R2_*` settings, the eval harness and almost every test need no store; a hosted worker refuses to start
without all four settings (`snapshot_config_problem`, before the scheduled-run gate, so even a skipped run exits 2), and a startup
preflight (`store.check()`, after the Atlas ping) stops a wrong token or bucket before venue 1. The `S3SnapshotStore` is tested with
botocore's `Stubber`, which rejects a request that does not match the S3 service model. Tests that drive `main` pin the four `R2_*`
settings (`main_stubs.configure_worker`), and the ones about snapshots replace `snapshot_store_from_settings` and `check()` with
stand-ins, so no unit test reaches a bucket whatever a laptop's `.env` holds. mypy ignores boto3's missing types through one override in `pyproject.toml`. Plan:
`docs/dev/implementations/alpha/c9-r2-snapshots.md`; what is deliberately not built (retry, circuit breaker, outbox, retention) is its
"Deferred" section.
