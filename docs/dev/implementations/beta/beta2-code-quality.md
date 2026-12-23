# Beta2 — Code quality and conventions

**Status:** Awaiting sign-off

**Date:** December 22, 2026

**Author model:** Claude Sonnet 5.6

**Reviewer model:** Claude Opus 5.6 (plan review round 1, December 22, 2026; code review round 1, December 23, 2026)

**Spec:** `docs/dev/beta-build-plan.md` §3 "Beta2" ([DEF-51: Review findings that belong before anonymous users], [DEF-54: American spelling: labeled], "How Beta2 is built"), §4 dependencies 3 and 4, §6 (decided December 14, 2026); `docs/dev/review/2026-11-06-python-code-quality-review.md` §8 (the tracker); `docs/dev/conventions.md` (designations, glosses); `AGENTS.md` ("Conventions", "Cloud sessions"); `docs/references/fastapi-style-guide.md`; `apps/api/AGENTS.md`.

**Designations.** Inside this plan the decisions are D1 to D9, the questions for Ari are U1 and U2, and the tests are T1 to T8. There are no fill-in key points. Code, tests, code comments and every other document write the scoped form (`Beta2-D1`, `Beta2-T3`, and so on; `docs/dev/conventions.md`). Review items are `Beta2-PR<round>-<n>` and `Beta2-CR<round>-<n>`. Other plans' IDs carry their scope.

## Context

Beta2 runs while the codebase is quiet, before the feature milestones. It does two jobs: finish the small Python findings from the November 6 code quality review, and move the whole repository to one spelling, "labeled". It also writes down how future comments are to be written. Nothing a visitor or the worker does should change.

It is **[written]**: no line carries a design decision that reading finished code would not, so there are **no `TODO(Ari)` gaps** (`beta-build-plan.md`, "How Beta2 is built").

### What Beta2 delivers

| Item | Where it lands |
|---|---|
| `labelled` becomes `labeled` in prose, comments and docstrings | commit 1 |
| `labelled` becomes `labeled` in identifiers and strings; readers of saved results accept both keys | commit 2 |
| [PQR1-6: Four modules break the every-module-has-a-docstring rule], [PQR1-9: Small duplications of one concept], [PQR1-13: No lifespan hook, and import-time side effects], [PQR1-14: Model-call timeout and retries are implicit], [PQR1-18: Single-letter l as a variable name] | commit 3 |
| The rules for future comments ([PQR1-10: Comment density and internal plan IDs make the code hard to read]) | commit 4 |

**Left out** (build plan): no pass over existing comments; [PQR1-16: The first migration's filename has no date prefix] gets a line in `notes.md` only; [PQR1-19: Graph nodes mutate the state in place and return the whole object] waits for Beta6.

### What has changed since the build plan was written

Checked against `main` at `d92d862` on December 22, 2026.

- **[PQR1-6: Four modules break the every-module-has-a-docstring rule] is now three modules.** `app/main.py` got its docstring with PR 97. `agent_worker/constants.py`, `graph.py` and `state.py` remain (`ruff check --select D100` reports exactly these three).
- **Sixteen committed baseline files hold the old key**, not twelve (the icehouse, perturbed and `hosted26` files were added or missed).
- **The spelling count** is 555 occurrences in 70 files outside `docs/dev/eval-baselines/` and `apps/calendar/` (the build plan said about 451).
- **More code reads results files than the two modules the build plan names.** `aggregate_scores.py` and `markdown_report.py` are two readers; `scoring.PageScore.from_dict` (which would raise `TypeError` on an old key), `run_eval.py` (rescore, compare, act check) and `run_labeled_pages.rescore` are the others. See D3.
- **`check_glosses --strict` already fails** with three problems in `beta1-release-tooling.md` (`Beta-D1`, `Beta-D9`, `Beta-D10` have no stored gloss). The check for this milestone is "the same three and no new one". Fixing them is not Beta2 work.
- **The prerequisites hold:** PR 156 is merged and the only open PRs are Dependabot's. That Ari's outstanding local work is pushed is his to confirm (there are old local branches this plan does not judge).

## Decisions

| # | Gloss | Decision | Why |
|---|---|---|---|
| D1 | what commit 1 may touch | Commit 1 changes comments, docstrings, Markdown and `Makefile` comments only. Test names, identifiers and every string literal (help text, report headings, label notes) move in commit 2. | The build plan's commit table says commit 1 is proven by a syntax-tree comparison, and a test name or a string is code. Its DEF-54 bullet lists "test names" under step B; the table is later and governs. |
| D2 | which old spellings are renamed | Every one, in any tracked text file, frozen plans included: prose, quotations, code names, recorded output and commands. Only a sentence that is about the old spelling itself keeps it, since renaming that sentence makes it false. `labelledby` stays (a web attribute), and so does saved result data (`docs/dev/eval-baselines/`, D3). Ari, December 23, 2026 (U1). | One spelling is less confusing than a frozen file that disagrees with the code it names. |
| D3 | one reader for old results keys | `scoring.py` gets one function, `upgrade_legacy_keys(obj)`, that renames the key `labelled` to `labeled` at any depth, driven by a one-entry map that is the single documented place the old key is named. Every `json.loads` of a results file calls it: `results_file.load_results`, `run_labeled_pages.rescore`, and `run_eval`'s rescore, compare and act check. `policy.LEGACY_ROUTE_NAMES` ([C6.1-D1: route renamed structured]) is the precedent. | Upgrading at load means `from_dict`, the reports and the policy tables only ever see the new key. `scoring.py` is the module all the readers can import without a cycle (`results_file` imports `run_eval`). |
| D4 | how the docstring rule is kept | Add `D100` to ruff's `select`, not a new test. `D104` (package `__init__`) is not added. | One line, runs in `make check`, and the finding is about modules. Empty `__init__.py` files are not modules anyone reads. |
| D5 | one home for local hosts | New `app/local_hosts.py`: `LOCAL_HOSTS` (frozenset) and `is_local_host(host)`. The five sites use it. | `app/` may not import `app/testing/`, and `config.py` must be able to import it without building anything, so it needs a module with no imports of its own. |
| D6 | one helper for the fetch date | Delete `nodes.metro_today`. `VenueGraphState.effective_fetch_date()` returns `self.fetched_on or metro_today(get_now(), self.metro_timezone)`, using `app.clock`. `capture.py` calls `app.clock.metro_today` the same way. | One `metro_today`, and one place for the "captured date, else today on the metro's clock" rule that is written six times in `nodes.py` and `trace.py`. |
| D7 | dispose the engine on shutdown | The lifespan becomes: the secret check, then `try: yield` / `finally: await engine.dispose()`. The lifespan tests replace `app.main.engine` with a stub through an autouse fixture in `test_api_guard.py`. | [C10-PR1-11: engine disposal excluded from scope] left this out because disposing the process-wide engine inside a test touches the engine other tests share. The stub removes that side effect and also lets a test prove `dispose` is awaited. |
| D8 | explicit model timeout and retries | Two settings, `model_timeout_seconds: float = 600` and `model_max_retries: int = 2` (not below 0); the timeout must be above 0. `build_clients` passes `timeout=openai.Timeout(config.model_timeout_seconds, connect=5.0)` and `max_retries=config.model_max_retries`. | These are the installed SDK's values (openai 3.71.0: `Timeout(connect=5.0, read=600, write=600, pool=600)`, 2 retries), so behavior is unchanged. A bare `timeout=600` would raise the connect timeout from 5 to 600 seconds, and an `httpx.Timeout` object raises `TypeError` (this SDK is built on `httpx2`). Tuning is Beta8's. |
| D9 | a guard for the spelling | A test, `scripts/tests/test_spelling.py`, fails on `labell`, ignoring case, in any tracked file outside a named allow list, and joins `DOC_TESTS` in the `Makefile` because it reads Markdown. | Done-means 1 is otherwise a one-off `grep`, and the old spelling is what a model trained on older text writes by default. |

### Questions for Ari

- **U1 — which old spellings stay, and one gloss. Decided by Ari, December 23, 2026** (in the session, from examples): rename everything except sentences about the spelling itself, frozen files included (D2); reword [C7-CR1-5: two-L spelling in new prose] to "two-L spelling in new prose", at its definition and its citations.
- **U2 — what "the same page scores" means for the rename check. Decided by Ari, December 23, 2026:** the deterministic checks in "Verification" (rescoring saved runs, and hashing every prompt and response schema) are the proof and must match exactly. The live before-and-after run is still made; a page that differs is rerun on both sides and read, and is not a failure by itself, because the model can answer differently from one run to the next.
- **The comment rules' wording** (step 4) is drafted below for you to read with this plan.

## Test approach (written first, watched fail, then made green)

Each test opens with `Proves:`. Expected values come from outside the code under test: a committed baseline file, the SDK's own constants, or a literal.

| # | Gloss | Test | File | Red before because | Commit |
|---|---|---|---|---|---|
| T1 | old baselines still load | A committed baseline with the old key loads: `load_results("c5-baseline")` gives `labeled` counts equal to the numbers written in the file, and `render` and `compare_table` run on it. Every file in `docs/dev/eval-baselines/*.json` loads and renders. `results_file.RESULTS_DIR` points at an empty temporary folder and `SNAPSHOT_DIR` stays real, so the laptop's raw results cannot stand in for the committed files. | `test_results_file.py` | the key is `labeled` after the rename and the file says `labelled` | 2 |
| T2 | other readers take old files | The other three readers (`run_eval`'s compare and act check, `run_labeled_pages.rescore`) accept a fabricated old-key file in a temporary results folder. Without the upgrade call, `from_dict` raises. | `test_eval_harness.py`, `test_run_labeled_pages.py` | no upgrade function | 2 |
| T3 | old spelling stays out | No tracked file says `labell`, in any letter case, outside the allow list; `labelledby` is allowed. Negative controls show the scan reports a planted lowercase line and a planted capitalized identifier. | `scripts/tests/test_spelling.py` | the word is everywhere | 2 |
| T4 | one local-host list | `is_local_host` is true for `localhost`, `127.0.0.1`, `::1` and false for a hosted name, `""` and `None`; and no other non-test module holds a literal collection containing `"127.0.0.1"`. | `app/tests/test_local_hosts.py` | no module; five literals | 3 |
| T5 | fetch date fallback | `effective_fetch_date()` returns `fetched_on` when set, and the metro's date (not UTC's) when unset, with the clock frozen late on a Chicago evening. | `agent_worker/tests/test_state.py` | no method | 3 |
| T6 | engine disposed on shutdown | Entering and leaving the lifespan awaits `dispose` once, after the body, not before it; a start-up refusal does not call it. | `app/tests/test_api_guard.py` | nothing disposes | 3 |
| T7 | model timeout and retries | With no new variable, the client's `timeout` equals `openai.DEFAULT_TIMEOUT` and `max_retries` equals `openai.DEFAULT_MAX_RETRIES`; with `MODEL_TIMEOUT_SECONDS=12`, `MODEL_MAX_RETRIES=0`, both reach the client and connect stays 5; a timeout of 0 and retries of -1 are refused. The second half is the red one. | `test_llm_config.py` | `Settings` has no such fields | 3 |
| T8 | lint rules pass | `ruff check` passes with `D100` on and without the two `E741` ignores for `reconcile.py` and `test_reconcile_removal.py`. Run first with only `pyproject.toml` changed, and it fails on three modules and the `l` variables. | ruff | that is the finding | 3 |

Existing tests that must keep passing unchanged in meaning: the reconcile suites (the `l` rename), `test_environments_doc.py` (the two new settings), `test_api_guard.py`.

## Steps

One branch, `beta2-code-quality`, four commits, each green on `make check`.

### Before commit 1 (on Ari's laptop, on `main`)

Capture the "before" evidence, since it cannot be made after the rename without checking `main` out again. All outputs go outside the repository.

1. **The live run**, against the hosted model on DeepInfra, not the local one (Ari, December 23, 2026: the local model is no longer used, and the cost is negligible): `MODEL_BASE_URL=https://api.deepinfra.com/v1/openai MODEL_PROVIDER=openai_compatible MODEL_NAME=google/gemma-4-26B-A4B-it make eval-graph LABEL=beta2-before SET=gated`. The three overrides apply to that one command (`apps/api/.env.example`); `MODEL_API_KEY` is read from `apps/api/.env` and never typed.
2. **Rescore, without a model:** copy the raw `results/graph-*.json` files (not the `graph-rescore-*` ones) to a temporary folder. A scratch script points `results_file.RESULTS_DIR` at it and calls the real `run_labeled_pages.rescore(label)` for each, which covers the runs, the scenarios' copies of them, the database scores and the aggregate. Nothing in `results/` is written. A file that fails on the old code is noted and left out of both sides.
3. **Prompts and schemas:** a scratch script writes the SHA-256 of every instruction string and every response model's `model_json_schema()`.

### 1. Spelling in prose (commit 1) [written]

- Comments and docstrings in `apps/api` and `apps/calendar`, the `Makefile`'s comments, and the live documents (`AGENTS.md`, `apps/api/AGENTS.md`, the READMEs, `docs/arch/arch-initial.md`, `data-model-initial.md`, `docs/dev/*.md`, the Beta7 plan and this one). Add the `Beta2` row to the "Scopes" table in `conventions.md`. Words only: identifiers inside comments wait for commit 2 (D1).
- The frozen plans (`docs/dev/implementations/alpha/`, `alpha-build-plan.md`, `alpha-deployment-plan.md`): prose and quotations of prose (D2), with a one-line note at the top of each file touched (`docs/dev/review/` and `docs/dev/issues/` hold none, checked December 23, 2026): "Spelling updated to `labeled` in Beta2; no other words changed." Code names, recorded output and commands move in commit 2, with the code (D1).
- **Glosses in the same commit:** rename [A2.1-D11: hand-labeling the gated pages] and [A2.1-D5: labeling conventions for acts] at their definitions and every citation, and reword [C7-CR1-5: two-L spelling in new prose] to "two-L spelling in new prose" (U1). A bracketed citation changes wherever it is, including in the build plan's [DEF-54: American spelling: labeled] text, its review table and this file; only the words around it are subject to D2. Then `check_glosses --strict` shows the same three problems as before.
- Left alone: `docs/dev/eval-baselines/`, and sentences about the old spelling itself (D2), such as the build plan's [DEF-54: American spelling: labeled] text about the rename.
- `make designation-check` reads every line this commit edits outside `implementations/`. The plan review found no unscoped ID on those lines; if one turns up, scope it (`designation-ok` is only for tokens that are not designations).
- **Proof:** a scratch script compares the syntax trees of every changed `.py` file, docstrings removed, and of every changed `.ts`/`.tsx` file transpiled with comments removed, against `main`. The `Makefile` diff is read by eye. `ruff format --check` may want a shortened line rejoined; that is layout, and the comparison ignores it.

### 2. Identifiers and strings (commit 2) [written]

- Write T1, T2 and T3 first and watch them fail.
- Add `scoring.upgrade_legacy_keys` and call it at the five loads (D3).
- Rename: `LabelledShow`, `PageScore.labelled` and `Rates.labelled`, the `"labelled"` keys in `aggregate_scores.py`, `scoring.py` and `markdown_report.py`, the report headings (`found/labeled`), parameter and variable names (`match_shows(labeled, …)`, `labelled_page`, `UNLABELLED_ON_PURPOSE`), test names, `argparse` help text, the string notes in `labels.py`, and the frontend's test titles.
- In the Markdown files, frozen ones included, rename the same names where they are quoted, and the old spelling inside recorded output and commands (D2).
- Run `make format`.
- **Two texts are rewritten, not word-swapped:** `model_eval/README.md` ("Two stored names are older than this layout": new results files write `labeled`, and old files and baselines are upgraded on load) and `arch-initial.md` §11 (the spelling item is done in Beta2, no longer unscheduled).
- `labels_sha` changes (already from commit 1's comment edits). Accepted by the build plan: old baselines stop being comparable at Beta6 anyway. `make eval-policy` will refuse to pool old and new runs until the old ones are rescored; add that sentence to the existing `labels_sha` note in `notes.md`.
- Update `AGENTS.md`'s spelling convention: drop "Existing code keeps its identifiers (`LabelledShow`) until a rename pass touches them".
- The D9 allow list: `docs/dev/eval-baselines/`, `beta-build-plan.md`, this plan file, the test's own file, the one line in `scoring.py`, T1's and T2's old-key fixtures, `labelledby`, and any single line that is about the old spelling (listed by file and text). No folder of plans or records is exempt. Prefer rewording such a sentence in `deferred.md`, `arch-initial.md` or `AGENTS.md` so that it needs no entry.
- **After:** repeat the three pieces of evidence and compare (Verification).

### 3. The review findings (commit 3) [written]

Tests T4 to T8 first.

- **[PQR1-6: Four modules break the every-module-has-a-docstring rule]:** module docstrings for `graph.py`, `state.py` and `constants.py`; rewrite the two class docstrings in `constants.py` in PEP 257 form; add `D100` (D4).
- **[PQR1-9: Small duplications of one concept]:** D5 (`config.py` twice, `main.py`, `app/testing/db.py`, `scratch_database.py`, and the two importers of `app.testing.db.LOCAL_HOSTS`, `app/testing/e2e_database.py` and `scripts/populated_upgrade.py`, which import from `app.local_hosts`; the MongoDB rule keeps its separate `""` case) and D6 (`nodes.py`, `trace.py`, `capture.py`, and the one test that calls `nodes.metro_today`).
- **[PQR1-13: No lifespan hook, and import-time side effects]:** D7. Import-time `Settings`, engine and clients stay (they fail fast on purpose).
- **[PQR1-14: Model-call timeout and retries are implicit]:** D8. Add both variables to the settings inventory in `docs/dev/environments.md` and to `apps/api/.env.example`; no hosted service needs them set. Write how the retry layers stack in `llm.py`'s module docstring, from the installed libraries:
  1. the OpenAI SDK retries one HTTP request up to `model_max_retries` times (connection errors, timeouts, 408, 409, 429, 5xx), so a hung endpoint costs about three times the timeout;
  2. instructor makes up to `RequestOptions.max_retries + 1` attempts, only when the answer does not parse or validate; an API error passes straight through;
  3. `agent_worker/policy.py` caps the graph's extraction attempts, each of which repeats 1 and 2 for every model call it makes;
  4. tenacity retries the page fetch only and does not touch model calls.
- **[PQR1-18: Single-letter l as a variable name]:** `l` becomes `listing` in `reconcile.py` and `test_reconcile_removal.py`; delete the two ignores and their comment.
- **Records, in the same commit:** the review's tracker rows for 6, 9, 13, 14, 16 and 18 (16: left as it is, noted); the `notes.md` line for [PQR1-16: The first migration's filename has no date prefix] (the filename stays, Alembic keys on the revision id); in `deferred.md`, move [DEF-54: American spelling: labeled] to Closed and narrow [DEF-51: Review findings that belong before anonymous users] to 8, 10 and 19 to 22.

### 4. The comment rules (commit 4) [written]

Docs only; no existing comment is edited. Add this to `AGENTS.md` ("Conventions", after "Comments explain why"), and a short "Comments" section pointing at it to both style guides, neither of which has one:

> **Writing new comments** (new or rewritten ones; don't rewrite old ones to fit):
> - Keep every sentence that says *why*.
> - Cite a decision where the code explains it: one scoped ID, with its gloss, not a run of IDs. A module that implements many names its plan file once in the module docstring.
> - Leave history to git and the plan files: no "this used to…", no "moved from…", no who or when.
> - A measured fact the choice depends on stays (with where it was measured), because it is part of the why.

In the same commit, mark tracker row 10 done and drop 10 from [DEF-51: Review findings that belong before anonymous users].

The first rule in `AGENTS.md` ("comment-dense on purpose") stays. The `[fill-in]` cleanup rule, which keeps K-forms, stays.

## Critical files

| File | Change |
|---|---|
| `apps/api/agent_worker/model_eval/scoring.py` | `upgrade_legacy_keys`, the renamed fields |
| `…/saved_run_reports/{results_file,aggregate_scores,markdown_report}.py`, `…/labeled_page_runs/run_labeled_pages.py`, `run_eval.py`, `labels.py` | rename; upgrade on load |
| `apps/api/app/local_hosts.py` (new), `app/config.py`, `app/main.py`, `app/testing/db.py` | D5, D7, D8 |
| `apps/api/agent_worker/{state,nodes,trace,llm,constants,graph,main,reconcile}.py` | D6, D8, the findings |
| `apps/api/pyproject.toml` | `D100`, drop the `E741` ignores |
| `apps/api/scripts/tests/test_spelling.py` (new), `Makefile` | D9 |
| `docs/…`, `AGENTS.md`, both style guides | spelling, records, comment rules |

No schema, migration, API route or response model changes, so `make types` produces no diff (`contract-check` confirms).

## Verification

**Cloud or local:** commits 1, 3 and 4 and most of 2 can run anywhere with Postgres. The before-and-after evidence needs Ari's laptop (the DeepInfra key, `captured_pages/`, `results/`). Because the "before" capture must come first, building the whole milestone on the laptop is simplest.

1. `make check` and `make designation-check` after each commit.
2. Commit 1: the syntax-tree comparison shows no difference.
3. `python3 scripts/check_glosses.py --strict`: the three known problems only.
4. Rescore comparison: after renaming the key in the "before" output, everything except `labels_sha` is identical, scenario and database scores included.
5. Prompt and schema hashes: identical.
6. Live run: `make eval-graph LABEL=beta2-after SET=gated` with the same three DeepInfra overrides; compare per-page scores (U2). The labels hashes will differ, as expected.
7. `make eval-report LABEL=c5-baseline` and `make eval-compare LABELS="c5-baseline beta2-after"` print (old keys read).
8. `make dev`, then stop it: the API shuts down without a traceback (D7 on a real process).

**Done means** (build plan, with this plan's corrections): no `labelled` outside `labelledby`, saved result data, sentences about the spelling (D2) and the one documented place in the readers; commit 1 shows no code change and the rename check holds; [PQR1-6: Four modules break the every-module-has-a-docstring rule], 9, 13, [PQR1-14: Model-call timeout and retries are implicit] and 18 are closed in the tracker with PQR1-14's defaults unchanged; `AGENTS.md` and both style guides state the comment rules; `make check` and `make designation-check` pass.

**Departures from the build plan**, to note there when implementing: test names move from step B to commit 2 (D1); sixteen baseline files, not twelve; more readers than two (D3); a spelling guard test (D9); quotations, code names and recorded output are renamed too, in frozen files, and one gloss is reworded (D2, U1).

## Plan review

### Round 1

**Scope:** the whole plan, as an uncommitted file on `main` at `d92d862` (December 22, 2026). Reviewer: Claude Opus 5.6.

**What was checked, and how.** Read: the build plan's Beta2 section and its December 14 decisions, the review's §8 tracker, `conventions.md`, `AGENTS.md`, and the code every step touches. Run, read-only and with nothing written to the repository: the installed `openai` 3.71.0 and `instructor` 1.18.0 (timeout types, defaults, retry conditions), `ruff --select D100` and `E741`, `check_glosses --strict`, the report and compare functions over all 16 baselines, `_rescore_run` plus `aggregate` over every non-rescore `graph-*.json`, a syntax-tree scan for the old spelling in string literals, and the designation regex over every line holding the old spelling. `make check` was not run (a plan review, no code).

**Confirmed as the plan states:** three modules fail `D100`; 16 baselines hold the old key and all render today; 555 occurrences in 70 files (counted ignoring case); the five results-file loads in D3; the five literal host sets; the six fetch-date expressions; the three known gloss problems; instructor's `max_retries + 1` attempts on parse and validation errors only; `test_api_guard.py` is the only test file that enters the lifespan, so D7's fixture is in the right place; all 30 saved graph runs rescore on today's code; no gloss citation sits in a Python string, so the glosses can all move in commit 1. The [written] marking and the absence of `TODO(Ari)` gaps match the build plan. Tests come first in commits 2 and 3.

**Counts:** 1 blocker, 5 should-fix, 4 nits.

**Verdict:** *proceed after fixes*. The blocker is a one-line change to D8. U1 and U2 are sound recommendations and are correctly left to Ari.

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|---|
| 1 | SDK rejects an httpx timeout object | blocker | **D8's `httpx.Timeout(...)` is refused by the installed SDK.** `openai` 3.71.0 is built on `httpx2`, a separate package, and checks the type. **Fix:** use `openai.Timeout(config.model_timeout_seconds, connect=5.0)`, which the SDK exports and which equals `openai.DEFAULT_TIMEOUT`. Correct the D8 row and its reason. | CONFIRMED. `OpenAI(..., timeout=httpx.Timeout(600.0, connect=5.0))` raises `TypeError: Invalid timeout: expected a number, None, a tuple or httpx2.Timeout, got <class 'httpx.Timeout'>`. With `openai.Timeout` the client builds and `client.timeout == openai.DEFAULT_TIMEOUT` is true; the `httpx` object compares unequal. | `llm.py` calls `build_clients(settings)` at import, so the worker and every test that imports it fail at import. T7 would catch it, but the plan prescribes the line. || **Fixed.** D8 uses `openai.Timeout`, with the reason; reproduced the `TypeError` and the equality. |
| 2 | spelling guard misses capitalised identifiers | should-fix | **T3 and D9 do not say the scan ignores case.** A case-sensitive `labell` does not match `LabelledShow`, `UNLABELLED_ON_PURPOSE` or a sentence starting "Labelling". **Fix:** state that the scan ignores case, and make the negative control plant a capitalised form as well as a lowercase one. | CONFIRMED. `git grep -o labell` finds 488 occurrences outside the baselines and the frontend; with `-i` it finds 555, the plan's own count. | The guard passes with the main identifier of commit 2 still unrenamed, so done-means 1 is not proven. || **Fixed.** D9 and T3 ignore case, with a capitalized negative control. |
| 3 | baseline test reads the laptop's raw files | should-fix | **T1 does not read the committed baselines on the machine that builds this.** `load_results` prefers `results/graph-<label>.json`, and all 16 baselines have a raw file on this laptop. **Fix:** T1 points `results_file.RESULTS_DIR` at an empty temporary folder, as the existing tests in that file do, and leaves `SNAPSHOT_DIR` real. | CONFIRMED. `results_path(stem).is_file()` is true for all 16; `results_file.load_results`; `test_results_file.py:112` and `:131` show the redirect. | T1 tests gitignored files locally and the committed ones only in CI, so the two runs prove different things and a baseline-only problem shows up late. || **Fixed.** T1 redirects `RESULTS_DIR` to an empty folder. |
| 4 | rescore proof skips scenario scores | should-fix | **The before-and-after rescore bypasses the code it should prove.** Calling `_rescore_run` over `data["runs"]` skips `rescore()` itself (one of D3's five loads), each scenario's own copy of its runs, and `database_score`. It also does its own `json.loads`, so on the renamed code it needs an upgrade call the plan does not mention. **Fix:** copy the raw files to a temporary folder, set `results_file.RESULTS_DIR` to it, and call the real `rescore(label)` on both sides. Nothing in `results/` is overwritten. Compare everything except `labels_sha`. | CONFIRMED. `run_labeled_pages.rescore` handles `scenarios` separately; four saved runs carry a database score (`c5-baseline-seq`, `c5-perturbed`, `c6-hosted-seq`, `c6-hosted-perturbed`). | The deterministic check that U2 offers as the main proof leaves the scenario and database scores uncompared. || **Fixed.** The rescore proof copies the raw files to a temporary folder and calls the real `rescore()`; verification 4 names what is compared. |
| 5 | step 1 both renames and keeps DEF-54 citations | should-fix | **Step 1 contradicts itself on the build plan.** It renames the glosses at "every citation" but leaves "the build plan's DEF-54 text about the rename" alone. That text (line 150) and the build plan's review row 15 (line 1092) cite all three glosses in brackets, and so does this plan (step 1 and U1). **Fix:** say that bracketed citations change everywhere, including those lines and this file, and that only the surrounding text stays. | CONFIRMED. `git grep` for the three glosses; `check_glosses.py` reads all of `docs/**/*.md` except `conventions.md` and needs an exact match. | Followed literally, `check_glosses --strict` reports new mismatches and verification 3 fails. || **Fixed.** Step 1 says bracketed citations change everywhere, including the build plan and this file. |
| 6 | documents that describe the old spelling go stale | should-fix | **Some live text states facts the rename makes false, and a word swap does not fix it.** `model_eval/README.md` ("Two stored names are older than this layout") says the old key stays and the spelling follow-up is deferred. `arch-initial.md` §11 says neither step is scheduled. **Fix:** name both in commit 2 as rewrites. The README should say that new files write `labeled` and that old files are upgraded on load. | CONFIRMED. `apps/api/agent_worker/model_eval/README.md` "Rules and things that bite"; `docs/arch/arch-initial.md:363`. | A word swap in the README would claim the baselines store `labeled`, which is false. §11 would list finished work as open. || **Fixed.** Commit 2 rewrites the `model_eval` README note and `arch-initial.md` §11. |
| 7 | allow list omits this plan and the register | nit | The D9 allow list does not name this plan file, which is full of deliberate mentions (and now this round), or say which lines of `deferred.md`, `arch-initial.md` and `AGENTS.md` keep one. Name this file in the list, and prefer rewording the others so they need no entry. | CONFIRMED by reading the list in step 2 against `git grep -il labell`. | T3 is red on the plan itself, and the per-line list grows by trial and error. || **Fixed.** This file is in the allow list; mentions elsewhere are reworded where possible. |
| 8 | register and tracker disagree after commit 3 | nit | Step 3 narrows DEF-51 to 8 and 19 to 22, which drops 10 and 16, but updates tracker rows for 6, 9, 13, 14 and 18 only. Row 16 would still say `Open`. Update rows 10 and 16 too, and drop 10 from DEF-51 in commit 4, which is what finishes it. | CONFIRMED. Review §8: "Every row still `Open` is also a row in `docs/dev/deferred.md`"; row 16 is `Open`. | The two lists of open findings give different answers. || **Fixed.** Commit 3 updates row 16 and keeps 10 in DEF-51; commit 4 marks row 10 and drops it. |
| 9 | Beta2 scope missing from conventions table | nit | `conventions.md` "Scopes" lists `Beta1` and `Beta7` but not `Beta2`, and no step adds it. Code will cite `Beta2-D3` and similar. Add the row in commit 1. | CONFIRMED. `docs/dev/conventions.md`, "Scopes". | A reader who meets `Beta2-D3` cannot look up its document. || **Fixed.** Commit 1 adds the `Beta2` scope row. |
| 10 | small inaccuracies in steps 1 and 3 | nit | (a) Step 1 says `designation-check` will flag bare IDs on edited lines, to be marked `designation-ok`. No line holding the old spelling in a checked file has an unmarked bare ID. If one does appear, `AGENTS.md` wants it scoped; the marker is for tokens that are not designations. (b) The retry note lists 429 and 5xx; the SDK also retries 408 and 409. (c) `model_timeout_seconds` has no lower bound, while `model_max_retries` does; require it to be above 0. (d) D5's "five sites" leaves out two importers of `app.testing.db.LOCAL_HOSTS`: `app/testing/e2e_database.py` and `scripts/populated_upgrade.py`. | (a), (b), (d) CONFIRMED: the check's own regex over those lines gives 0 hits; `openai/_base_client.py` `_http_stop_reason`; `git grep LOCAL_HOSTS`. (c) PLAUSIBLE. | (a) invites silencing real bare IDs. (b) puts a wrong fact in a docstring. (c) A zero or negative value is accepted at start-up and fails later, on a model call. (d) Removing the constant from `db.py` breaks both imports. || **Fixed.** (a) reworded to scope a real ID; (b) 408 and 409 added; (c) the timeout must be above 0, tested in T7; (d) both importers named in step 3. |

Rejected: none. Round 2 is not proposed: the fixes are local and change no decision's direction.

## Implementation log

### Round 1 (December 23, 2026, Claude Sonnet 5.6)

Approved by Ari on December 23, 2026, including the comment rules' wording.

**Scope.** `git diff bcac6f9` (branch `beta2-code-quality`), where `bcac6f9` is the merge of `origin/main` into the branch before any code. Four commits: `e4cc2ec` (spelling in comments, docstrings and Markdown), `a74baa3` (identifiers and strings), `3f2d4e1` (the review findings), `a50c0ea` (the comment rules), plus this log and one note in the build plan, uncommitted. The commits are local and not pushed.

**Departures from the plan.**
- The "before" evidence was taken on the branch at `bcac6f9` rather than on `main`; the code was the same.
- Committed as the plan's four commits, though `/build-milestone` says not to commit unless asked: the approved plan lays the commits out.
- T2's compare and act check test watches the data where those two readers pass it on, because what they print does not include the count.
- The rescore comparison spells the old word the new way inside strings as well as keys (label notes are stored in the output), and ignores `labels_sha`.
- `labels.py`'s comment word "labellable" became "labelable", which the plan's pattern does not cover.
- Frozen files carry the one-line "no other words changed" note; in the C7 plan the reworded gloss is the exception.
- `docs/dev/review/` and `docs/dev/issues/` held no use of the old word, so only the tracker rows changed there.
- Tracker rows' PR column is empty until the PR is opened.

**TODO(Ari) gaps.** None.

**Verification.**
- `make check`: passes after each commit's work (2151 Python tests, 662 frontend tests, 113 Playwright tests).
- Commit 1: syntax trees of all 37 changed `.py` files (docstrings removed) and 6 `.ts`/`.tsx` files (comments removed) match their parents. The `Makefile` diff is one `##` help comment.
- `check_glosses --strict`: the three known problems in `beta1-release-tooling.md` only.
- Fingerprints: 99 instruction strings and schemas, before and after, none differ (run again on the final code).
- Rescore: 30 saved graph runs, rescored before and after, none differ (run again on the final code).
- Live run on DeepInfra (`google/gemma-4-26B-A4B-it`, `SET=gated`): before, all pages 100%. After, four pages score the same; `turf_club-2026-11-04` had two wrong-act errors ("The Suburbs" dropped on November 13 and 14). Rerun five times on each side as U2 says: the old code gave the same two errors in 1 of 5 runs, the new code in 0 of 5, with identical instruction and schema hashes. So it is the model's run-to-run variation, not the rename.
- `make eval-report LABEL=c5-baseline` and `make eval-compare LABELS="c5-baseline beta2-after"`: both print.
- Shutdown: `uvicorn` on a spare port answered `/health/db`, then stopped on an interrupt with "Application shutdown complete" and no traceback.

**Where to look hardest.**
- `scoring.upgrade_legacy_keys` and whether any path still parses a results file without it.
- The frozen-plan edits: whether any sentence about the old spelling was renamed into nonsense, or any recorded fact changed meaning.
- `test_spelling.py`'s allow list: whether a whole-file exemption is broader than it needs to be.

## Code review

### Round 1

**Scope:** `git diff bcac6f9` on `beta2-code-quality`: commits `e4cc2ec`, `a74baa3`, `3f2d4e1`, `a50c0ea`, plus the uncommitted note in `beta-build-plan.md` and this file's log (December 23, 2026). Reviewer: Claude Opus 5.6.

**What was checked, and how.** Read: the code and test changes of commits 2 and 3; every Markdown edit that is not a plain swap; and, in context, the swapped words in the alpha plans. Two throwaway worktrees (`bcac6f9` and `a50c0ea`) were used for the comparisons and removed afterwards; output went to a temporary folder.

- `make check`: exit 0 (2151 Python, 662 frontend, 113 Playwright tests). `make designation-check BASE=bcac6f9`: clean. `check_glosses --strict`: the three known problems only.
- Commit 1: the syntax trees of all 37 changed `.py` files match, docstrings removed. The `.ts`/`.tsx` and `Makefile` diffs, read by eye, are comments only.
- Rescore: 33 saved graph runs through the real `run_labeled_pages.rescore`, old code against new: none differ apart from the spelling and `labels_sha`. The older harness, which the log does not cover: 32 saved runs through `run_eval.rescore`, none differ.
- Prompts and schemas: the module-level strings, tables and response-model schemas in `prompts`, `schemas`, `policy`, `status_check`, `act_split` and `artist_match` are the same on both sides (the one difference is a memory address in a `repr`).
- Readers: all five results-file loads call `upgrade_legacy_keys`, and no other non-test code parses a results file. Removing the call at each load in turn makes a test fail at three of the four edited places (finding 4 is the other).
- `make eval-report LABEL=c5-baseline` prints. The live DeepInfra runs and the `uvicorn` shutdown were not repeated; Playwright's own API server did shut down cleanly in `make check`.

**Counts:** 0 blockers, 2 should-fix, 4 nits.

**Verdict:** *proceed after fixes*. Behavior is unchanged as claimed, and the review findings are properly closed. What is left is text.

| # | Gloss | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|---|
| 1 | C5.1 sentences about the spelling were renamed | should-fix | **Two sentences about the old spelling were renamed, and one is now nonsense.** Round 3 of the C5.1 plan reads "`labeled` is standard American English and `labeled` reads as foreign to him". Round 4 describes the deferred option C as covering "the stored `"labeled"` keys, `PageScore.labeled`", which were the old names it proposed to change. D2 keeps the old spelling in exactly these sentences. **Fix:** restore the old word in both, and add the two lines to `ALLOWED_LINES`. | CONFIRMED. `c5.1-model-eval-layout.md:156` and `:164`, against `git show bcac6f9:` of the same file. No other such case was found in the frozen files. | The record of why the repository changed its spelling no longer says what changed, under a note that says "no other words changed". | **Fixed.** The old word is back in both sentences of the C5.1 plan, and both lines are in `ALLOWED_LINES`. |
| 2 | new Beta2 citations have no gloss | should-fix | **The branch breaks the comment rule it adds.** Commit 4 says to cite "one scoped ID, with its gloss", and `conventions.md` ("Where and how often a citation carries a gloss") already required it. Nearly every new `Beta2-D…` and `Beta2-T…` citation in code and tests is bare, for example `(Beta2-D8)` in `llm.py` and `config.py`, `(Beta2-D7)` in `main.py`, `(Beta2-D6)` in `state.py`, `(Beta2-D3)` in `scoring.py`. So are the ones in `environments.md`, `arch-initial.md` §11 and the `model_eval` README. **Fix:** write `[Beta2-D8: explicit model timeout and retries]` and so on. The test table has no Gloss column, so either add one or cite the decision instead of the test. | CONFIRMED. `git diff bcac6f9 -- apps` filtered for `Beta2-[DT]`. `check_glosses` does not report it: a scoped ID in round brackets is not one of the forms it reads. | A reader meets IDs that say nothing about themselves, in the first code written under the new rule, which later authors will copy. | **Fixed.** Every `Beta2-D` and `Beta2-T` citation in code, tests and documents now carries its gloss; the test table got a Gloss column so the tests have one. |
| 3 | comments left behind by the removed host lists | nit | Deleting the two `LOCAL_HOSTS` constants left their comments in place, now describing nothing. Delete them. | CONFIRMED. `scratch_database.py` ("Hosts that are this machine…", under `EVAL_DB_NAME`) and `app/testing/db.py` ("Hosts considered safe when the test URL is derived…", under `TEST_DB_NAME`). | Each reads as a comment on the database name above it, in the two modules that decide what may be dropped. | **Fixed.** Both comments deleted. |
| 4 | one upgrade call has no test | nit | `run_eval.rescore`'s upgrade call can be removed with every test still green. T2 covers the other three readers, although D3 lists this one. Add a case like `test_rescore_reads_a_file_written_with_the_old_key`, with a page that has no label. | CONFIRMED by removing the call: 67 passed in the three test files. The 32 saved runs on this laptop also rescore without it, because every page in them is labeled; `aggregate` calls `PageScore.from_dict` on a stored score only when the page has no label. | A later edit could drop the call unnoticed, and an old file with an unlabeled page would then raise. | **Fixed.** Added `test_the_older_harness_rescore_upgrades_an_old_results_file`, using a failed run, which keeps its stored score. Seen failing with the upgrade call removed. |
| 5 | small wording faults in new comments | nit | (a) `config.py`: "so nothing changed by naming them" is history, which the new rules leave to git. (b) The `constants.py` docstring's "(PQR1-6: every module says what it is)" cites a finding with a made-up gloss, and explains why the docstring exists, not the module. Drop it. (c) `test_every_committed_baseline_still_loads_and_renders` says a skipped upgrade fails because "`PageScore.from_dict` raises on the old key"; what fails is a `KeyError: 'labeled'` in the report. | CONFIRMED. (a), (b) by reading, against `AGENTS.md` "Writing new comments". (c) by removing the call in `load_results`: 17 failures, all `KeyError`. | Minor; (c) sends whoever debugs that test to the wrong function. | **Fixed.** All three: the history clause, the invented gloss and the wrong failure description. |
| 6 | guard skips the whole live build plan | nit | `test_spelling.py` exempts all of `beta-build-plan.md`. The approved D9 lists it, so this is not a departure, but unlike this plan it is a live document that Beta3 to Beta10 will keep editing, and new uses there go unseen. Consider listing its [DEF-54: American spelling: labeled] lines in `ALLOWED_LINES`, or accept it and say so in the comment. | CONFIRMED. `ALLOWED_PATHS` in `test_spelling.py`. The other whole-file exemptions (the baselines, this plan, the test itself) are the right size. | The old spelling can return in the one planning document edited most. | **Fixed.** The build plan is off the whole-file list; its lines about the rename are listed one by one. |

Rejected: none.

**After the fixes** (December 23, 2026): `make check` passes (2152 Python, 662 frontend, 113 Playwright tests); `make designation-check BASE=bcac6f9` is clean; `check_glosses --strict` shows the three known problems only. A second round does not look warranted: the fixes are text and one test.
