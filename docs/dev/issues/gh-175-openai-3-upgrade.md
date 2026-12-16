# GH-175: Upgrade openai to 3.x (Dependabot #161)

**Status:** Awaiting approval
**Date:** December 16, 2026
**Scope:** GH-175 ([#175](https://github.com/arikoinuma/agentic-live-music-calendar/issues/175)), the work the Dependabot bump to openai 3.x needs before it can merge; delivered by PR #174, which replaces Dependabot #161
**Sources:** GitHub issue [#175](https://github.com/arikoinuma/agentic-live-music-calendar/issues/175), opened December 16, 2026 for Dependabot #161 (`build(deps): Bump openai from 2.54.0 to 3.66.0 in /apps/api`); Ari chose to open our own PR from current `main` ("Let's go with 1")
**Tier:** T2 — a major SDK version change, and a security-relevant design choice: openai 3.x uses httpx2 and no longer carries the certifi bundle, so the worker image's trust store decides whether model calls verify TLS.
**Author model:** Claude Haiku 5.5 (implementation, testing and this record; local session, December 16, 2026)
**Reviewer model:** not yet run. A code review round by `plan-reviewer` on a different model is still owed before merge.
**Branch / PR:** `openai-3-upgrade` / [#174](https://github.com/arikoinuma/agentic-live-music-calendar/pull/174) (draft)

**Designations.** Review items here are bare (`CR1-2`). Outside this record they are `GH-175-CR1-2`
(`docs/dev/issues/README.md`, `docs/dev/conventions.md`).

## Issues

### GH-175: Upgrade openai to 3.x

Dependabot proposed openai 3.66.0. The `openai>=2.54.0` constraint in `apps/api/pyproject.toml` let the resolver take
the newest release, which on this run is **3.71.0**. The change is lock-only: `pyproject.toml` is unchanged, so the
constraint still admits the new major.

What "fixed" means here: the lock moves to a 3.x release, the code and tests still pass against it, the worker image
makes a verified model call from inside the container, and a hosted extraction trial matches the earlier baselines.

## Approach

T2 plan, written after the work because the change was small and mechanical, with the risk concentrated in the
container and the model path rather than in code:

1. Branch from `origin/main` (`cab07a1`), `uv lock --upgrade-package openai`. The lock diff adds `httpx2`,
   `httpcore2`, `httpx2-jsfetch` and `truststore`, updates `openai` and `jiter` (0.14.0 → 0.18.0).
2. Test approach: the existing suite is the regression net (it has no openai-specific behavior tests beyond the error
   helpers). Run `make check`, then `pnpm turbo run test`.
3. Container TLS: build `apps/api/Dockerfile.worker` from the branch, and make one real chat completion from inside it.
   The image's base is `python:3.13-slim` with no explicit `ca-certificates` step, so this is the check that decides
   whether the trust store is good enough.
4. Hosted trial: `make eval-graph LABEL=hosted26-openai3-baseline SET=all` against DeepInfra, compared with
   `hosted26-lg133-baseline` (langgraph 1.3.3, openai 2.54.0) and `hosted26-main-baseline` (main).
5. Review `agent_worker/llm.py` and `agent_worker/tests/fakes.py` against the 3.x SDK surface.

Critical files: `apps/api/uv.lock`, `apps/api/agent_worker/llm.py`, `apps/api/agent_worker/tests/fakes.py`,
`apps/api/Dockerfile.worker`.

## Plan review

Not run. See "Code review" below.

## Implementation log

### Round 1

- **Scope:** diff base `origin/main` (`cab07a1`). Files touched: `apps/api/uv.lock` (commit `b370414`), `apps/api/agent_worker/tests/fakes.py` (a docstring only).
- **Per issue:** GH-175 — the lock moves `openai` 2.54.0 → 3.71.0. No code change was needed for the upgrade itself.
- **Departures from the approach:** the lock resolved to 3.71.0, not the 3.66.0 Dependabot proposed (see Issues above).
  The `fakes.py` docstring claimed one helper builds an error valid for both openai versions. It passes an `httpx.Request`
  to 3.x, which types the field as `httpx2.Request`. The mismatch is harmless because no test reads the stored request,
  so the docstring now says so instead of claiming a fit it does not have. No behavior changed.
- **Verification:**
  - `make check` (run with `-k` so every target ran): lint, typecheck, contract check, designation check and Playwright
    e2e (113 passed) pass. Pytest: 1812 passed, 1 failed.
  - The failure, `agent_worker/tests/model_eval/test_labels.py::test_every_captured_fixture_has_a_label`, is local-only:
    31 gitignored captures under `apps/api/agent_worker/model_eval/captured_pages/` have no label yet. It fails identically
    with `main`'s lock (checked by swapping the lock in and out). It skips on CI, where the captures do not exist. It is
    not caused by this change, and it is not fixed here.
  - `pnpm turbo run test`: 40 files pass.
  - Container: `docker build -f apps/api/Dockerfile.worker apps/api` succeeded, and `python -c "import openai"` inside the image
    reports 3.71.0. The first probe used the `.env` default base URL (a local Ollama address) and failed with
    `APIConnectionError`, which is expected from inside a container. The repeat, pointed at DeepInfra
    (`https://api.deepinfra.com/v1/openai`), returned HTTP 200, so the container's trust store verifies TLS to the hosted
    endpoint.
  - Hosted trial `hosted26-openai3-baseline` (DeepInfra `google/gemma-4-26B-A4B-it`, labels `9a4968e451`, `SET=all`,
    10 pages, harness commit `b370414`, prompt sha `1c13629a64`, response schema sha `078ed17a52`):

    | column | recall | precision | gate |
    |---|---|---|---|
    | raw | 0.950 | 0.950 | PASS |
    | validated | 0.950 | 0.950 | PASS |
    | committed | 0.949 | 0.949 | PASS |

    Retry rate 0.000, escalated 0, validation recall 0.000 (6 silent). Matches `hosted26-lg133-baseline` and
    `hosted26-main-baseline` on the headline numbers.
  - Results file: `apps/api/agent_worker/model_eval/results/graph-hosted26-openai3-baseline.json` (gitignored).
    The report is saved at `/private/tmp/claude-501/s/096948354771/scratchpad/rep-openai3.txt`.
- **Review of call sites against the 3.x SDK** (`llm.py`, `fakes.py`):
  - `OpenAI`, `OpenAIError`, and `APIConnectionError` exist in 3.71.0, and `APIConnectionError` is a subclass of
    `OpenAIError`, so `EXTRACTION_ERRORS` still catches connection failures.
  - `chat.completions.create` in 3.71.0 has no `max_retries` parameter. `llm.py` passes `max_retries` in
    `request_kwargs`, and it is consumed by instructor's wrapper (instructor 1.18.0), not by openai. The trial and the
    tests exercise this path, so it works here. It is worth knowing that the value would not reach openai's own retry
    loop.
  - `Mode.JSON` still exists in instructor 1.18.0.
  - `temperature`, `seed`, `max_tokens` and `extra_body` remain valid `create` parameters in 3.71.0.
- **Where to look hardest:**
  - The trust store. openai 3.x uses httpx2 and no longer ships certifi. The image has no explicit `ca-certificates`
    install, so the one 200 from inside the container is the evidence. Two checks are still open: a hosted worker's
    first real scheduled run, and a model endpoint with a certificate chain the system store does not trust.
  - `max_retries` (see above): instructor consumes it, so openai's own retries are not configured by it.
  - The local label guard. It fails on `main` as well, so it is pre-existing and was not fixed here.

## Code review

Not yet run. Before merge, a `plan-reviewer` round on a different model (not Haiku 5.5) should review the lock diff, the
container check, and this record, and write its findings here.
