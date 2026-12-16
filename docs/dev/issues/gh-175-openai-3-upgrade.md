# GH-175: Upgrade openai to 3.x (Dependabot #161)

**Status:** Approved
**Date:** December 16, 2026
**Scope:** GH-175 ([#175](https://github.com/arikoinuma/agentic-live-music-calendar/issues/175)), the work the Dependabot bump to openai 3.x needs before it can merge; delivered by PR #174, which replaces Dependabot #161
**Sources:** GitHub issue [#175](https://github.com/arikoinuma/agentic-live-music-calendar/issues/175), opened December 16, 2026 for Dependabot #161 (`build(deps): Bump openai from 2.54.0 to 3.66.0 in /apps/api`); Ari chose to open our own PR from current `main` ("Let's go with 1")
**Tier:** T2 — a major SDK version change, and a security-relevant design choice: openai 3.x uses httpx2 and no longer carries the certifi bundle, so the worker image's trust store decides whether model calls verify TLS.
**Author model:** Claude Haiku 5.5 (implementation, testing and this record; local session, December 16, 2026)
**Reviewer model:** Claude Opus 5.5 (code review round 1, December 16, 2026)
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

### Round 2

- **Scope:** fixes to Round 1 from the code review (`## Code review`, Round 1). Files: `.github/workflows/ci.yml` (one new step in
  `worker-image`), `apps/api/agent_worker/tests/test_llm_wire.py` (new), `docs/dev/eval-baselines/hosted26-openai3-baseline.json`
  (new, from `make eval-snapshot`), and this record. The lock is unchanged.
- **Departures from the approach:** the T2 gates were not followed. The code (`b370414`) and this record were written before the
  Approach was agreed, and no plan review ran. Ari approved nothing before the code was written, and this round does not
  count as approval. Status is back to `Awaiting approval`: Ari decides whether to accept the code as built or to ask for a plan
  review first. The PR stays a draft and is not to be merged on this record alone.
- **Corrections to Round 1:**
  - "returned HTTP 200, so the container's trust store verifies TLS" overstated the evidence. **Shown:** verification is on
    (`CERT_REQUIRED`, hostname check); the store is Debian `ca-certificates` 20250419+deb13u1 (148 CAs), which the
    `python:3.13-slim` base installs; self-signed, untrusted-root and wrong-host certificates are refused. **Plausible** (from
    `httpcore2/_ssl.py`): with no store, no CA is loaded and calls fail closed, not unverified. **Not shown:** that the Railway
    worker runs this image with the same environment; `SSL_CERT_FILE` and `SSL_CERT_DIR` override the store and were not
    checked; a first scheduled run; and that the April 2025 Debian bundle trusts every root that certifi 2026.10.18 trusts for the
    provider's chain.
  - `max_retries`: instructor consumed it on openai 2.54.0 too, and the request body is identical on both majors, so this is not a
    3.x change. openai's own client default of 2 transport retries applies on both majors, so one connection failure makes 3
    transport tries inside each instructor attempt.
  - "The trial and the tests exercise this path" was wrong. The unit tests never sent a request through openai and instructor.
    `test_llm_wire.py` now does (see Fixes).
  - Error path: through the instructor client a connection failure reaches the pipeline as `InstructorRetryException`
    (an `InstructorError`), which `EXTRACTION_ERRORS` catches. Round 1 said `Mode.JSON` "still exists", which is the wrong check.
    The check that matters is that the request carries `response_format={"type": "json_object"}`, the same as on 2.54.0.
  - Trust stores: "no longer carries the certifi bundle" holds for openai's own dependency tree, not for the image. certifi
    2026.10.18 is still installed (through `httpx` and `requests`) and the page fetch still uses it (`nodes.py`, `httpx.get`). The
    worker now verifies against two stores: certifi for venue pages, the system store for model calls.
- **Fixes:**
  - **CI (CR1-3):** `.github/workflows/ci.yml`, `worker-image`: new step "The image has a CA store for hosted model calls". It runs
    `httpcore2._ssl.default_ssl_context().cert_store_stats()['x509_ca'] > 0` in the built image and fails if the store is empty. On
    the local image it reports 148 CAs. Forced failure, without removing anything: with `SSL_CERT_FILE=/etc/hostname` and
    `SSL_CERT_DIR=/tmp` the same check raises `SSLError: no certificate or crl found`. A test that deleted the store inside the
    container was refused by a safety check and was not run. It ran in CI on `edc8b39` (run `49910000675`) and passed.
  - **Test (CR1-4):** `apps/api/agent_worker/tests/test_llm_wire.py`, three tests through the real openai 3.71.0 and instructor
    1.18.0, on an `httpx2` MockTransport: the body keys of a hosted request (`model`, `max_tokens`, `messages`,
    `response_format`, with no `max_retries` and no Ollama `options`); `temperature` and `seed` as top-level fields when set; one
    schema failure is one re-ask and the second answer is returned. `3 passed`; `ruff format`, `ruff check` and `mypy` clean.
  - **Snapshot (CR1-8):** `docs/dev/eval-baselines/hosted26-openai3-baseline.json`, from `make eval-snapshot`. Checked for keys
    and secrets: none. Its provenance names the endpoint host (`api.deepinfra.com`), and `request_options` holds the model name and
    sampling settings. The raw results file stays gitignored. The `/private/tmp` report path is no longer the only evidence.
  - **AST check (CR1-8):** the reviewer's Round 1 check (syntax trees of `fakes.py` match `origin/main` once docstrings are
    ignored) is recorded here as the verification for the docstring change.
- **Verification:**
  - `make -k check` on the branch: lint, typecheck, contract check and e2e (113 passed) pass. Pytest: 1815 passed, 1 failed. The
    failure is `test_every_captured_fixture_has_a_label`, the local-only label guard, which also fails on main's lock.
  - `make designation-check`: passes after the review item IDs in the new CI comment and test docstring were written in scoped
    form (`GH-175-CR1-3`, `GH-175-CR1-4`). The first run caught the bare IDs.
  - `make eval-snapshot`, and `ruff`/`mypy` on the new test file, as above.
  - The new CI step ran in CI on `edc8b39` (run `49910000675`) and passed, reporting 148 CA certificates.
- **Where to look hardest:** the Railway environment is still unverified, and so is a first scheduled run. The CI step's fail-first
  is shown locally through an environment override, not by removing the store.

### Round 3

- **Scope:** the commits after the code review, `cacf645` and `edc8b39` (`.github/workflows/ci.yml` only). Round 2 and the review
  resolution (`3f584dc`) are earlier. This round was not reviewed by `plan-reviewer`.
- **Why this round exists:** CI on the PR failed in the Python, E2E and Worker image jobs. The runner could not pull
  `postgres:18`, `mongo:7.0` or `python:3.13-slim` from Docker Hub: 429 Too Many Requests, and 401 "incorrect username or
  password" on anonymous pulls. The same commit (`b370414`) that passed at 19:33 UTC failed when re-run later, so the cause was on
  the Docker Hub and runner side, not the commit.
- **Departures from the approach, each with its reason:**
  - **The record's review rule.** AGENTS.md's "One round per run" says not to start another review round after substantive
    changes without Ari's decision. These commits are a second implementation pass made after the review, without asking first.
    Ari reviewed them and approved this record on the basis of this round.
  - **Service containers became steps.** GitHub starts `services:` containers before any step runs, so a login step cannot
    authenticate their pulls. The Python and E2E jobs start Postgres (and Mongo, for Python) in a step that runs after
    `docker/login-action`, with the same images, ports and health checks.
  - **Python service step at the repo root.** The first version of that step ran before the checkout, in a job whose default
    directory is `apps/api`. `edc8b39` moves it to the workspace root.
  - **Login is conditional.** The login step is skipped when the secret is absent, because Dependabot's PRs receive no secrets.
- **Verification:**
  - The workflow YAML parses and each changed job lists its steps as intended.
  - CI run `49910000675` on `edc8b39`: all checks pass (Worker image, Python, E2E, JS, Contract, Designations, the Analyze jobs,
    CodeQL and Vercel).
  - The `Python` failure before `edc8b39` (the `apps/api` directory missing) is reproduced in the run log and fixed by `edc8b39`.
- **Where to look hardest:** the Docker Hub login depends on the two repository secrets, `DOCKERHUB_USERNAME` and
  `DOCKERHUB_TOKEN`. Until they are set, the login step is skipped and the jobs fall back to anonymous pulls, which is what failed.

## Code review

Not yet run. Before merge, a `plan-reviewer` round on a different model (not Haiku 5.5) should review the lock diff, the
container check, and this record, and write its findings here.

### Round 1

**Scope.** `git diff origin/main..HEAD` (`cab07a1..82c2919`, four commits: `b370414`, `b913ada`, `5d2dfab`, `82c2919`):
`apps/api/uv.lock`, `apps/api/agent_worker/tests/fakes.py` (docstring), and this record. Reviewed against Implementation
log Round 1, `docs/dev/issues/README.md`, `docs/dev/conventions.md`, and the installed SDKs (openai 3.71.0, instructor
1.18.0, httpx2/httpcore2 2.18.1, truststore 0.10.5).

**What was checked and how.**
- `make -k check` on the branch: ruff check and format, turbo lint, mypy (174 files), turbo check-types, contract check
  ("Generated contract output is current") and Playwright e2e (113 passed) all pass. Pytest: 1812 passed, 1 failed,
  the same `test_every_captured_fixture_has_a_label` the log names (31 unlabeled gitignored captures). That test only
  compares the files in `captured_pages/` with `labels.PAGE_LABELS`, so the lock cannot affect it. CONFIRMED.
  `make designation-check BASE=origin/main`: exit 0, nothing listed. CONFIRMED. `pnpm turbo run test` was not rerun
  (the diff touches no JS).
- SDK surface (branch venv): `OpenAI`, `OpenAIError` and `APIConnectionError` import, and `APIConnectionError` subclasses
  `OpenAIError`. `chat.completions.create` has `temperature`, `seed`, `max_tokens`, `extra_body` and no `max_retries`.
  `OpenAI.__init__` still defaults `max_retries=2`. instructor's `from_openai` returns `instructor.v2.core.client.Instructor`,
  whose `create(response_model, messages, max_retries=3, ...)` takes `max_retries` itself. instructor declares
  `openai<4.0.0,>=2.0.0`. `Mode.JSON` and `instructor.core.exceptions.InstructorError` resolve. CONFIRMED.
- Request seam, same probe on both majors: a scratch script (scratchpad, not in the repo) sent `request_kwargs(...)` for
  both providers through `instructor.from_openai(OpenAI(http_client=<MockTransport>), mode=Mode.JSON)`, with the first answer
  failing the schema. On 3.71.0 (branch) and on 2.54.0 (a throwaway `git worktree` at `origin/main`, removed afterwards) the
  result was the same: identical body keys (`max_tokens, messages, model, response_format, seed, temperature`, plus
  `options` for Ollama only), `response_format={"type": "json_object"}`, no `max_retries` in the body, 2 attempts (one
  re-ask). A transport `ConnectError` made 3 transport tries (openai's own default of 2 retries) and surfaced as
  `InstructorRetryException`, which `EXTRACTION_ERRORS` catches. CONFIRMED.
- Container TLS: ran the image `worker-openai3:latest` (created 19:39 UTC, after `b370414` at 19:33 UTC; it reports
  openai 3.71.0 and httpx2 2.18.1). Inside it: Debian `ca-certificates` 20250419+deb13u1 is installed (from the
  `python:3.13-slim` base); `httpcore2.default_ssl_context()` has `verify_mode` CERT_REQUIRED, `check_hostname` True, and
  148 CA certificates loaded from `/usr/lib/ssl/cert.pem`. `httpx2.get` reached `https://api.deepinfra.com/v1/openai/models`
  with 200, and refused `self-signed.badssl.com`, `untrusted-root.badssl.com` and `wrong.host.badssl.com` with
  `CERTIFICATE_VERIFY_FAILED`. certifi 2026.10.18 is still in the image. CONFIRMED.
- Hosted trial: `results/graph-hosted26-openai3-baseline.json` and the saved report match the log's table (harness
  `b370414113`, labels `9a4968e451`, prompt `1c13629a64`, schema `078ed17a52`). `--report` on the two baselines (found
  only in scratchpad worktrees `deps-langgraph` and `eval-main`) gives the same headline: raw/validated 114/120 (0.950),
  committed 111/117 (0.949), 0 retries, 6 silent `acts_wrong`. The difference is that main's baseline fired
  `excluded_no_acts` 5 times, against 2 here and in lg133. CONFIRMED.
- `fakes.py`: the syntax trees match `origin/main` once docstrings are ignored, and `APIConnectionError.__init__` in 3.71.0
  types `request: httpx2.Request`. No test reads `.request` (grep). The new docstring is accurate. CONFIRMED.
- Record against `docs/dev/issues/README.md`: ID form, file name, the Designations line and `Closes #175` in the PR #174
  body are correct. Gates and status: see CR1-1.

**Counts:** 1 blocker, 3 should-fix, 4 nit. **Verdict:** proceed after fixes. The upgrade itself is sound: the request,
the retries and the error path behave the same on both majors, and the worker image verifies TLS. The findings are about
the T2 gate this run skipped, overclaimed or missing evidence, and a durable check for the one real new dependency (the
image's system trust store).

| # | Sev | Finding | Evidence | What goes wrong | Resolution |
|---|---|---|---|---|---|
| CR1-1 | blocker | The record is T2 but skipped the T2 gates without saying so. The code was written before the Approach ("written after the work"), so Ari never approved anything before code. The plan review was skipped with no stated reason ("Not run. See 'Code review' below."). The PR was opened before the code review, and its body is now stale: its "Not yet checked" section still lists the TLS check, the hosted trial and the SDK review, which this record reports as done. The header Status said `Awaiting approval` while the work sat at code review. | `docs/dev/issues/README.md` Tiers (T2: "Plan review: Yes by default (skipping it needs a stated reason)"; "Ari approves before code: Yes") and the rules row "The PR opens automatically after the code review is resolved". `gh pr view 174` body. CONFIRMED | Ari's approval gate for a change the record itself calls a security design choice was skipped silently. A reader of the record or the PR can't tell what Ari has and hasn't approved, and the PR body tells him checks are outstanding when they are not. | **Partly fixed; the gate cannot be backfilled here.** The T2 gates were skipped and Ari has not approved the code. The header is `Awaiting approval`, the PR body is corrected, and the PR stays a draft. Round 2 records the departure. Ari decides whether to accept the code as built or ask for a plan review. |
| CR1-2 | should-fix | The TLS conclusion goes further than the evidence. "returned HTTP 200, so the container's trust store verifies TLS" doesn't follow: a 200 shows the handshake succeeded, which it would also do with verification off. The framing "no explicit `ca-certificates` install" also misses that the base image ships the package, so the real dependency is `python:3.13-slim` keeping it. **Shown (this round):** verification is on (CERT_REQUIRED, hostname check), the store is Debian `ca-certificates` 20250419+deb13u1 (148 CAs), and self-signed, untrusted-root and wrong-host certificates are refused. **Plausible, from reading `httpcore2/_ssl.py:29-43`:** with no store, no CA is loaded, so calls fail closed (every one raises `CERTIFICATE_VERIFY_FAILED`) rather than going out unverified. **Not shown:** that the Railway worker gets this same image and environment. `SSL_CERT_FILE` and `SSL_CERT_DIR` override the store (`_ssl.py:22-25`) and aren't checked. Also not shown: a first scheduled run, and that the April 2025 Debian bundle trusts every root that certifi 2026.10.18 did for the provider's chain. | Probe inside `worker-openai3:latest` (preamble). Record, Implementation log "Container" and "Where to look hardest". CONFIRMED | Ari approves a security-relevant change on evidence that doesn't prove the property claimed. The fail-closed behavior, the main reason the risk is low, isn't written down. | **Fixed (Round 2, Corrections).** The claim is narrowed to shown, plausible and not shown, with the fail-closed behavior marked as plausible from `httpcore2/_ssl.py`. The CI step (CR1-3) adds a durable check. |
| CR1-3 | should-fix | The only check of the new trust dependency is a one-off manual probe. Nothing durable fails if a future base-image change, or an `apt` cleanup step added to `Dockerfile.worker`, removes the system CA store. Model calls would then break on the first hosted run, not in CI. This record also names no check that failed first (README "Always required"). Proposal: CI's `worker-image` job already builds and runs the image (`Dockerfile.worker` header), so it could also run `python -c "import httpcore2._ssl as s; assert s.default_ssl_context().cert_store_stats()['x509_ca'] > 0"`. That check fails in an image with `ca-certificates` removed, which provides the "fails first" demonstration. Alternatively, say in the record why no such check is warranted. | `Dockerfile.worker` lines 9-10 (the CI job) and 15 (`FROM python:3.13-slim`, no CA step). `httpcore2/_ssl.py`. `docs/dev/issues/README.md` rules table. PLAUSIBLE (the proposed check was not run in CI) | Losing the trust store goes unnoticed until the scheduled 10:00 UTC run fails every model call. | **Fixed (Round 2, Fixes).** A CI step in `worker-image` asserts the image has CA certificates. Forced failure shown locally with `SSL_CERT_FILE` and `SSL_CERT_DIR` overrides. Ran in CI on `edc8b39` (run `49910000675`): success, 148 CA certificates. |
| CR1-4 | should-fix | "The trial and the tests exercise this path" is half right. The unit tests never send a request through real instructor and openai: model calls go through `ScriptedCompletions` / a monkeypatched `instructor_client`, and `test_llm_config.py` builds the clients but sends nothing. Only the hosted trial covers the seam a major SDK bump changes (instructor consuming `max_retries`, `response_format` for `Mode.JSON`, `extra_body` merged into the body). Suggest one MockTransport test through `build_clients`-shaped clients and `request_kwargs` that asserts the body keys and one re-ask, the probe in this round's preamble written as a test. Or at least correct the sentence. | `agent_worker/tests/fakes.py:44-67`. `agent_worker/tests/test_llm_config.py:162, 325, 377, 406`. Preamble probe. CONFIRMED | The next openai or instructor major could change what gets sent (for example, `max_retries` leaking into the body, which a strict hosted endpoint rejects), and `make check` would stay green. | **Fixed (Round 2, Fixes).** `agent_worker/tests/test_llm_wire.py` sends requests through real openai 3.71.0 and instructor 1.18.0 on an httpx2 MockTransport and pins the body keys, `response_format`, the absence of `max_retries`, top-level `temperature` and `seed`, and one re-ask. 3 passed. |
| CR1-5 | nit | The `max_retries` wording presents an unchanged behavior as a 3.x finding, and leaves out the retries that do happen. instructor consumed `max_retries` on 2.54.0 too (identical body, CONFIRMED). openai's own client-level default of 2 transport retries applies on both majors, so a connection failure makes 3 transport tries inside each instructor attempt. Reword it as "unchanged from 2.x" and drop it from "Where to look hardest", or keep it there as a note that isn't specific to 3.x. | `OpenAI.__init__` signature (`max_retries: int = 2`). Probe: 3 tries on both majors. CONFIRMED | A reader goes looking for a regression that isn't there, and misses that openai's own retry loop is active. | **Fixed (Round 2, Corrections).** Stated as unchanged from 2.x and removed from Where to look hardest; openai's two transport retries are noted. |
| CR1-6 | nit | Two SDK-review bullets give the right conclusion for the wrong reason. (a) Through the instructor client, a connection failure reaches the pipeline as `InstructorRetryException` (an `InstructorError`), not as `APIConnectionError`. `EXTRACTION_ERRORS` still catches it, through its first member. (b) "`Mode.JSON` still exists" is weaker than what matters, which is that the request still carries `response_format={"type": "json_object"}`, the same as on 2.54.0. | Preamble probe (both majors). `llm.py:172` `EXTRACTION_ERRORS`. CONFIRMED | Minor: the record's reasoning about the error path doesn't match the path the code actually takes. `test_graph.py:185-190`'s fake raises `APIConnectionError` directly, which bypasses instructor. | **Fixed (Round 2, Corrections).** The error path is `InstructorRetryException`, caught by `EXTRACTION_ERRORS`. The check is `response_format` json_object, not the existence of `Mode.JSON`. |
| CR1-7 | nit | "no longer carries the certifi bundle" is true for openai's own dependency tree but not for the image. certifi 2026.10.18 is still installed (through `httpx`, `requests`) and still used by the page fetch (`nodes.py:132` `httpx.get`). The worker now verifies TLS against two stores: certifi for venue pages, the system store for model calls. Say so. | `uv.lock` (`httpx` depends on `certifi`). Image probe. CONFIRMED | A later TLS failure gets debugged against the wrong store. | **Fixed (Round 2, Corrections).** Both stores are stated: certifi for venue pages and httpx, the system store for model calls. |
| CR1-8 | nit | Evidence durability. The report is cited at a machine-local scratchpad path (`/private/tmp/claude-501/...`), and the two baselines it is compared with exist only in scratchpad worktrees, with no location given. A session cleanup loses all three. Put the three headline rows side by side in the record, or commit a snapshot (`results_file.py`'s committable snapshot), and drop the `/private/tmp` path. The log also doesn't mention the AST comparison for the docstring-only `fakes.py` edit (the template's Verification line). It passes (this round), so just record it. | Implementation log "Results file". `find` for `graph-hosted26-*`. AST comparison in the preamble. CONFIRMED | The "matches the baselines" claim can't be re-checked once the scratchpad is cleared. | **Fixed (Round 2, Fixes).** The headline results are committed as `docs/dev/eval-baselines/hosted26-openai3-baseline.json` (checked for secrets), the AST check is recorded, and the `/private/tmp` path is no longer the only evidence. |
