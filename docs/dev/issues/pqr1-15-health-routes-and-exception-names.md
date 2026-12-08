# PQR1-15: tidy the health routes, and give exceptions an `Error` suffix

**Gloss:** The health routes are the least polished code in the app
**Status:** PR open
**Date:** November 6, 2026
**Scope:** [PQR1-15: The health routes are the least polished code in the app], [PQR1-17: Exception names without an Error suffix]
**Sources:** PQR1-15 → `docs/dev/review/2026-11-06-python-code-quality-review.md` §3 Details row PQR1-15;
PQR1-17 → the same table, row PQR1-17 (and the per-file `N818` ignores in `apps/api/pyproject.toml` that [PQR1-1: Code is not auto-formatted, and CI does not check it] left for it)
**Tier:** T1 — two contained changes with a clear fix each: no `app/schemas.py` change, no migration, no security design
choice, no repo-wide convention (the `Error` suffix is PEP 8, and ruff's `N818` already enforces it once the ignores go).
**Author model:** Claude Sonnet 5.5 (record, fix and resolution, November 6, 2026; cloud session)
**Reviewer model:** Claude Opus 5.5 (code review round 1, November 6, 2026)
**Branch / PR:** `claude/vigilant-ritchie-hsdqq0` (designated by the cloud session; its last PR, #96, had merged, so the
branch was restarted from `origin/main`) / [PR 97](https://github.com/arikoinuma/agentic-live-music-calendar/pull/97)

**Designations.** Review items here are bare ([CR1-2: The database health test uses a fake engine]). Outside this record they are `PQR1-15-CR1-2`
(`docs/dev/issues/README.md`, `docs/dev/conventions.md`).

**Diff base:** `05d0cd2cf4ffdb8d139b696117803e6f46f202be` (`origin/main` at the start of this run).

## Issues

### PQR1-15: the health routes are the least polished code in the app

**Gloss:** The health routes are the least polished code in the app
**What's wrong (quoted from the source).** "No return-type annotation (`async def health():`); `health_db` returns from
inside `async with`; neither declares a response model." Evidence in the review: `app/main.py:27-50`. Suggested fix:
"`-> dict[str, str]` or a tiny `HealthResponse` model; return after the block; add a module docstring."

**State on `main` today.** [PQR1-2: Tutorial scaffolding and stale "not yet" comments in the most-read files] (PR 94) already cleaned the tutorial comments out of `main.py`. What remains of the
finding: `health` and `health_db` have no return annotation, `health_db` returns inside the `async with`, and `main.py`
has no module docstring (the repo's own rule: "every module opens with a docstring", [PQR1-6: Four modules break the every-module-has-a-docstring rule] covers four other modules).

**Fixed means:** both routes are annotated `-> dict[str, str]`, `/health/db` returns after its connection block, and
`app/main.py` opens with a docstring saying what the module is.

### PQR1-17: exception names without an `Error` suffix

**Gloss:** Exception names without an Error suffix
**What's wrong (quoted from the source).** "`EmptyResponse` (`nodes.py:66`), `ShowGone` (`calendar_writer.py:73`),
`ScenarioNotRunnable` (N818)." PEP 8: "you should use the suffix 'Error' on your exception names (if the exception actually
is an error)." Suggested fix: "`EmptyPageError`, `ShowGoneError`, and so on."

**What "and so on" covers.** `apps/api/pyproject.toml` carries four per-file `N818` ignores, marked "Remove these lines
when those land": `calendar_writer.py`, `nodes.py`, `sources/embedded_events.py` and
`model_eval/labeled_page_runs/two_run_scenarios.py`. The fourth file holds `_UnknownEncoding`, which the finding does not
name but the lint ignore does. The scope is every class the ignores hide, so all four are renamed and all four ignores
are removed. (The other exception classes in the repo already end in `Error`.)

**Fixed means:** the four classes end in `Error`, every use (code, tests, comments, docstrings) follows, the four `N818`
ignores are gone, and `ruff check` is clean without them.

## Approach

**PQR1-17.**
**Gloss:** Exception names without an Error suffix

Rename `EmptyResponse` → `EmptyPageError`, `ShowGone` → `ShowGoneError`, `ScenarioNotRunnable` →
`ScenarioNotRunnableError`, `_UnknownEncoding` → `_UnknownEncodingError`, and delete the four per-file `N818` ignores
from `pyproject.toml`. Fails first: delete the ignores before renaming and `ruff check` reports four N818 violations.
The audit string `ShowFailure.error` is `f"{type(err).__name__}: …"` (`calendar_writer.py:113`), so new failure rows read
`ShowGoneError: …`. A test pins that. `EmptyResponse` changes the same way: `fetch_node` stores `f"{type(err).__name__}: {err}"` in `state.fetch_error`, which
reaches the fetch audit row and `escalation_reason`, now reading `EmptyPageError: …`. Nothing in the code or the frontend parses the old prefix (grepped), and rows
already written keep the old class name in their text, which is accurate for when they were written. Historical plan
and implementation docs under `docs/dev/implementations/` and `docs/dev/review/` keep the old names: they record what
was true when they were written, and the review doc is the source of this finding.

**PQR1-15.**
**Gloss:** The health routes are the least polished code in the app

Annotate both routes `-> dict[str, str]`, move the `/health/db` return out of the `async with`, add the
module docstring. A small `HealthResponse` model was the review's alternative; it would live in `app/schemas.py` and so
make this T2 (schema change). `dict[str, str]` gets the same typed response in the OpenAPI document with no new model,
and the two routes' bodies are one or two string fields. FastAPI derives the response schema from the annotation, so
`apps/calendar/lib/api-types.ts` changes for the two health operations (generated by `make types`, never hand-edited).
The frontend does call `/health`, from `apps/calendar/lib/health.ts` for its diagnostics page, but reads the body as
`unknown` and narrows it by hand, never importing the generated type, and the body itself is unchanged. Fails first: a test that reads `app.openapi()` and expects a typed string-map
200 schema for both routes (the `/health` operation currently has none), and two tests that call `/health/db` against
a fake engine, which also pin the behavior the "return after the block" move must keep (the body is returned; a
connection error is not swallowed).

**Files:** `apps/api/app/main.py`, `apps/api/app/tests/test_health.py`, `apps/api/pyproject.toml`,
`agent_worker/{nodes,calendar_writer}.py`, `agent_worker/sources/embedded_events.py`,
`agent_worker/model_eval/labeled_page_runs/two_run_scenarios.py`, their tests, `apps/calendar/lib/api-types.ts`
(generated), and the review doc's tracker.

## Implementation log

### Round 1

- **Scope:** diff base `05d0cd2cf4ffdb8d139b696117803e6f46f202be`. The work is committed and pushed once before the code
  review (a commit range `05d0cd2..HEAD`), then the review's fixes follow. Files: `apps/api/app/main.py`,
  `apps/api/app/tests/test_health.py`, `apps/api/pyproject.toml`, `apps/api/agent_worker/{nodes,calendar_writer}.py`,
  `agent_worker/sources/embedded_events.py`, `agent_worker/model_eval/labeled_page_runs/two_run_scenarios.py`,
  `agent_worker/tests/test_calendar_writer.py`, `apps/calendar/lib/api-types.ts` (generated by `make types`), and this record.
- **PQR1-17:**
  **Gloss:** Exception names without an Error suffix

  `EmptyResponse` → `EmptyPageError`, `ShowGone` → `ShowGoneError`, `ScenarioNotRunnable` →
  `ScenarioNotRunnableError`, `_UnknownEncoding` → `_UnknownEncodingError`; the four per-file `N818` ignores are gone from
  `pyproject.toml`. **Failed first:** with the ignores deleted and nothing renamed, `uv run ruff check .` reported
  `Found 4 errors` (one N818 per class). After the test-only rename, the suite failed at collection
  (`ImportError: cannot import name 'ShowGoneError'`), and the existing audit-string test (`failure.error.startswith("ShowGoneError:")`)
  now pins the new class name in `ShowFailure.error`. Now: `ruff check` clean, suite green.
- **PQR1-15:**
  **Gloss:** The health routes are the least polished code in the app

  `/health` and `/health/db` return `dict[str, str]`; `/health/db` returns after its `async with`; `main.py`
  has a module docstring. **Failed first:** `test_the_health_routes_declare_a_string_map_response[/health]` and
  `[/health/db]` failed (the 200 schema had no `type`). Two more tests (`test_health_db_returns_its_body_after_one_round_trip`,
  `test_health_db_lets_a_database_error_through`) passed before the change on purpose: they pin the behavior the
  return-after-the-block move must keep, and `/health/db` had no test at all.
- **Departures from the approach:** none. `api-types.ts` changes for the two health operations (`unknown` →
  `{ [key: string]: string }`), generated; the frontend's `/health` page (`lib/health.ts`) reads the body as `unknown`
  and does not use the generated type, and the body is unchanged.
- **Verification:** `make check` passed (lint, typecheck, test, contract-check, designation-check, e2e: 107 passed).
  `cd apps/api && uv run pytest -q`: 1316 passed, 20 skipped (the 20 are the gitignored-fixture layers). `make designation-check
  BASE=05d0cd2cf4ffdb8d139b696117803e6f46f202be` passed. Not a comment-only change, so no AST comparison. Nothing is
  **local check pending**: no model, network or fixture is involved.
- **Where to look hardest:** (1) whether any consumer parses the `error` text of a failure row (`ShowGone:` →
  `ShowGoneError:`); I grepped code, tests and the frontend and found none, and old rows keep the old name. (2) That
  leaving the historical plan docs under `docs/dev/implementations/` with the old class names is right. (3) That
  `dict[str, str]` rather than a `HealthResponse` model is acceptable (it keeps this at T1).

## Code review

### Round 1

**Scope:** `git diff 05d0cd2cf4ffdb8d139b696117803e6f46f202be` (commit `705415a` plus this record): the four exception
renames, the four `N818` ignores removed from `apps/api/pyproject.toml`, `app/main.py` (docstring, annotations, return
moved), `app/tests/test_health.py`, `agent_worker/tests/test_calendar_writer.py`, and the regenerated `api-types.ts`.

**What was checked and how.** Read `AGENTS.md`, `docs/dev/issues/README.md`, the source rows [PQR1-15: The health routes are the least polished code in the app] and [PQR1-17: Exception names without an Error suffix] and
the tracker in `docs/dev/review/2026-11-06-python-code-quality-review.md`, and the FastAPI style guide's Anti-patterns
table. `make check` passed (ruff "All checks passed!", pytest 1316 passed / 20 skipped, calendar vitest 525 passed,
contract-check, e2e 107 passed) and `make designation-check BASE=05d0cd2…` exited 0: CONFIRMED. Grepped the repo for
the four old names: only historical docs under `docs/dev/implementations/` and `docs/dev/review/` and this record keep
them, as the Approach says. In a throwaway `git worktree` (removed afterwards): (a) with the base versions of the four
renamed modules and the ignores gone, `ruff check --select N818` reported exactly the four classes (`Found 4 errors`);
(b) with the base `app/main.py`, both `test_the_health_routes_declare_a_string_map_response` cases failed and the other
five health tests passed, matching the log's fail-first account; (c) a `/health/db` test that monkeypatches
`main.engine` with the suite's real `migrated_engine` fixture (on `calendar_test`) passed. All CONFIRMED. Tier T1 is
right: the response bodies don't change, `app/schemas.py` and `api-contract.md` are untouched (the contract does not
mention the health routes), and the OpenAPI change is the generated typing of an unchanged body. The review-doc
tracker rows are still `Open`, but in this repo they are updated once the PR exists (the `docs: link PR …` commits for
[PQR1-1: Code is not auto-formatted, and CI does not check it], [PQR1-2: Tutorial scaffolding and stale "not yet" comments in the most-read files], [PQR1-5: An out-of-range id is a 500, not a 404 or 422] and GH-90), so that is not a finding yet.

**Counts:** 0 blocker, 2 should-fix, 1 nit. **Verdict:** proceed after fixes.

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
| --- | --- | --- | --- | --- | --- | --- |
| CR1-1 | The record says twice that the frontend does not call either health route | should-fix | The record says twice that the frontend doesn't call either health route (Approach, PQR1-15 paragraph; Implementation log, "Departures"). It does call `/health`: the calendar's `/health` diagnostics page fetches it. The conclusion still holds, because `lib/health.ts` reads the body as `unknown` and narrows it by hand rather than importing `api-types.ts`, and the body itself is unchanged. But the stated reason is wrong. Fix the two sentences to say that the frontend calls `/health` from `lib/health.ts`, doesn't use the generated type, and gets the same body as before. | `apps/calendar/lib/health.ts` (`fetchImpl(apiUrl(baseUrl, "/health"), …)`, `let body: unknown`), `apps/calendar/app/health/page.tsx`; the e2e run includes `/health does not scroll the page sideways`. CONFIRMED | This record is the audit trail for a change to the OpenAPI document. A false "no consumer" claim is what the next reader (or the PR body copied from it) relies on when deciding whether a later health-route change is safe. | **Fixed.** The Approach and the Implementation log now say the frontend calls `/health` from `lib/health.ts`, reads the body as `unknown`, does not use the generated type, and gets the same body. Record text only. |
| CR1-2 | The database health test uses a fake engine | should-fix | `test_health_db_returns_its_body_after_one_round_trip` stands a `FakeEngine` in for the database. The style guide lists "Mocking the database in integration tests" as an anti-pattern (use a real DB). The test's justification, that the app's `engine` points at the development database, is true, but the suite already has a real engine on `calendar_test`: `migrated_engine` (`app/testing/db.py`). Monkeypatching `main.engine` with it works. Use it for the success test, so the route's one real job (a round trip to Postgres) runs against Postgres. The fake can stay for the error test, where it has to force a failure (or use a real engine on an unreachable URL). | `docs/references/fastapi-style-guide.md` Anti-patterns, row "Mocking the database in integration tests"; `app/testing/db.py:227` `migrated_engine`; worktree experiment (c) above passed with `monkeypatch.setattr(main, "engine", migrated_engine)`. CONFIRMED | The fake's `execute` accepts anything and `__aexit__` does nothing, so the test can't catch a statement Postgres rejects, a connection that is never released, or an engine/driver mismatch. These are the failures a DB health route exists to surface. The `statements == ["SELECT 1"]` assertion checks the fake's bookkeeping, not that the database answered. | **Fixed.** `test_health_db_returns_its_body_after_one_round_trip` now takes `migrated_engine` and patches it into `main.engine`, so the round trip runs against Postgres (`calendar_test`). The fake `FakeEngine`/`FakeConnection` pair is replaced by a small `FailingEngine`, used only by the error test, which has to force a failure. Test-only change; passes with the real engine (6 health tests green). |
| CR1-3 | The persisted ShowGone to ShowGoneError text change, and its test | nit | The Approach covers the persisted text change for `ShowGone` → `ShowGoneError` (audit `error` strings) and a test pins it. The same change happens, unmentioned and unpinned, for `EmptyResponse` → `EmptyPageError`: `fetch_node` writes `f"{type(err).__name__}: {err}"` into `state.fetch_error`, which goes into the fetch audit row's `detail["error"]` and into `escalation_reason` ("the page could not be fetched: EmptyPageError: …"). No consumer parses it (grepped `app/`, `agent_worker/`, `apps/calendar`; the escalation reason isn't in `app/schemas.py`), so the impact is nil. Add one sentence to the Approach. Optionally, tighten one existing empty-page assertion (e.g. `test_graph_audit.py::test_an_empty_page_is_a_fetch_row_with_the_reason`, which checks only `"nothing to read"`) to `startswith("EmptyPageError:")`, as was done for `ShowGoneError`. | `apps/api/agent_worker/nodes.py:181`, `:383`; `apps/api/agent_worker/audit.py:197`; `apps/api/agent_worker/tests/test_graph_audit.py:226`, `test_graph.py:462`, `test_retry_plumbing.py:371,395` (all match on `"nothing to read"` only). CONFIRMED | The record's "where to look hardest" (1) asks exactly this question for `ShowGone` only. A reader auditing old escalations would find two class names for the same failure and no note explaining why. | **Fixed.** One sentence added to the Approach naming `fetch_error`, the fetch audit row and `escalation_reason`. `test_an_empty_page_is_a_fetch_row_with_the_reason` now asserts `startswith("EmptyPageError:")`, as the `ShowGoneError` test does; it fails against the old class name and passes now. |

Rejected: none.

**Verification after the fixes.** `make check` exit 0 (pytest 1316 passed, 20 skipped; calendar vitest 525 passed; e2e 107 passed); `make designation-check BASE=05d0cd2cf4ffdb8d139b696117803e6f46f202be` passed. No second round needed: the fixes are test and record edits.
