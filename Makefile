# Local development entry points.
#
# The goal is that "run the app" is one command rather than three
# terminals and a remembered incantation. `make dev` is that command;
# everything else here exists because some part of it is occasionally
# needed on its own.
#
# Not a build system — Turborepo handles the JS task graph and uv
# handles Python. This is a front door to both, plus Docker.

SHELL := /bin/bash
API_DIR := apps/api
WEB := calendar

.DEFAULT_GOAL := help
.PHONY: help setup dev api web db db-up db-down db-reset db-shell db-wait worker worker-hosted eval-graph eval-report eval-compare eval-snapshot eval-policy \
        migrate migration rehearse-migration migration-check upgrade-check promote verify-env seed fixtures types flags contract-check designation-check test coverage format lint typecheck \
        e2e check check-docs lighthouse-baseline clean

help: ## Show this help
	@echo "Agentic Live Music Calendar — local development"
	@echo
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'
	@echo

# ---------------------------------------------------------------------
# First run
# ---------------------------------------------------------------------

setup: ## First-time setup: install deps, start Postgres, migrate
	@test -f $(API_DIR)/.env || { \
		echo "Creating $(API_DIR)/.env from .env.example"; \
		cp $(API_DIR)/.env.example $(API_DIR)/.env; \
	}
	pnpm install
	cd $(API_DIR) && uv sync
	$(MAKE) db-up db-wait migrate seed
	@echo
	@echo "Setup complete. Run 'make dev'."

# ---------------------------------------------------------------------
# Running
# ---------------------------------------------------------------------

dev: db-up db-wait ## Run Postgres + FastAPI + Next.js together
	@echo "  API  -> http://localhost:8000  (docs at /docs)"
	@echo "  Web  -> http://localhost:3000"
	@echo "  Ctrl-C stops both."
	@echo
	@trap 'kill 0' EXIT INT TERM; \
	$(MAKE) --no-print-directory api & \
	$(MAKE) --no-print-directory web & \
	wait
# On Ctrl-C the terminal signals the whole foreground process group, so
# uvicorn and next both get the SIGINT directly and shut down cleanly —
# verified, no orphaned listeners on 8000 or 3000. The `kill 0` above
# covers the other exit paths, where only the recipe shell would
# otherwise notice. The gap it does not cover: `kill <make-pid>` from a
# different terminal, which leaves the children running because make
# never runs its trap. Use `kill -- -<pgid>` if you ever need that.

api: ## Run FastAPI alone, with reload
	cd $(API_DIR) && uv run uvicorn app.main:app --reload --port 8000

web: ## Run Next.js alone
	pnpm --filter $(WEB) dev

# ---------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------

db: db-up db-wait ## Start Postgres and wait for it to accept connections

db-up: ## Start the Postgres and MongoDB containers
	@docker info > /dev/null 2>&1 || { \
		echo "Docker isn't running. Start Docker Desktop and try again."; \
		exit 1; \
	}
	docker compose up -d

db-down: ## Stop the Postgres and MongoDB containers (keeps data)
	docker compose down

db-reset: ## Destroy the database volumes (Postgres and MongoDB) and rebuild from migrations
	@echo "This deletes all local database data."
	@read -p "Continue? [y/N] " ok; [ "$$ok" = "y" ] || exit 1
	docker compose down -v
	$(MAKE) db-up db-wait migrate seed

db-shell: ## Open psql against the local database
	docker compose exec postgres psql -U postgres -d calendar_dev

worker: ## Run the agent worker once: all venues, or VENUE=<id> (needs make db-up and Ollama)
	cd $(API_DIR) && uv run python -m agent_worker.main $(if $(VENUE),--venue $(VENUE))

# C8 (docs/dev/implementations/alpha/c8-worker-on-railway.md, C8-D3): a MANUAL worker run against a hosted environment, started from this
# machine with that Railway service's variables (`railway run`). It runs the files checked out HERE, so the script refuses
# unless the tree is clean and HEAD is what the environment deploys; prod also asks for a typed confirmation. Needs the
# Railway CLI (signed in) and RAILWAY_PROJECT_ID in the shell. A run inside Railway's container is typed in its console instead.
worker-hosted: ## Manual worker run on a hosted environment: make worker-hosted ENV=staging|prod [VENUE=<id>]
	@test -n "$(ENV)" || { echo 'Usage: make worker-hosted ENV=staging|prod [VENUE=<id>]'; exit 1; }
	cd $(API_DIR) && uv run python -m scripts.hosted_worker $(ENV) $(if $(VENUE),--venue $(VENUE))

# C5 (docs/dev/implementations/alpha/c5-pipeline-eval-harness.md): scores a full graph run against the hand-written labels. Calls the
# model, so it is local only and NOT part of `make check` or CI. Optional: SET (gated|informational|held_out|all), ONLY, RUNS,
# SCENARIO (repeat|sequence|overlap|perturbed), THRESHOLD, MAX_ATTEMPTS, FORCE_RETRIES=1 (C7: fail every model-judged attempt, so
# every tier the cap allows runs, so add MAX_ATTEMPTS=3 for all three; not with THRESHOLD), ESCALATION_MODEL=<id>|none (C7: override or clear ESCALATION_MODEL_NAME), KEEP_DB=1. The
# scratch database `calendar_eval` is made on the server DATABASE_URL names (or EVAL_DATABASE_URL, if set); it must be local.
eval-graph: ## Score the whole pipeline on labeled pages (local only: needs make db-up, Ollama, the fixtures)
	@test -n "$(LABEL)" || { echo "usage: make eval-graph LABEL=<name> [SET=...] [ONLY=...] [RUNS=n] [SCENARIO=...] [THRESHOLD=x] [MAX_ATTEMPTS=n] [FORCE_RETRIES=1] [ESCALATION_MODEL=<id>|none] [KEEP_DB=1]"; exit 2; }
	cd $(API_DIR) && uv run python -m agent_worker.model_eval.labeled_page_runs --label $(LABEL) $(if $(SET),--set $(SET)) $(if $(ONLY),--only "$(ONLY)") $(if $(RUNS),--runs $(RUNS)) $(if $(SCENARIO),--scenario $(SCENARIO)) $(if $(THRESHOLD),--threshold $(THRESHOLD)) $(if $(MAX_ATTEMPTS),--max-attempts $(MAX_ATTEMPTS)) $(if $(FORCE_RETRIES),--force-retries) $(if $(ESCALATION_MODEL),--escalation-model $(ESCALATION_MODEL)) $(if $(KEEP_DB),--keep-db)

# docs/dev/evaluating-model-performance.md: the sequence of checks. The report reads a saved results file only (no model, database or
# fixtures needed); OUT is relative to apps/api.
eval-report: ## Print a readable Markdown report of a saved graph run (LABEL=<name> [ERRORS=1] [OUT=file.md])
	@test -n "$(LABEL)" || { echo "usage: make eval-report LABEL=<name> [ERRORS=1] [OUT=file.md]"; exit 2; }
	cd $(API_DIR) && uv run python -m agent_worker.model_eval.labeled_page_runs --report $(LABEL) $(if $(ERRORS),--errors) $(if $(OUT),--out $(OUT))

eval-snapshot: ## Write a slim, committable summary of a saved run to docs/dev/eval-baselines/ (LABEL=<name>)
	@test -n "$(LABEL)" || { echo "usage: make eval-snapshot LABEL=<name>"; exit 2; }
	cd $(API_DIR) && uv run python -m agent_worker.model_eval.labeled_page_runs --snapshot $(LABEL)

# C7's policy questions (docs/dev/implementations/alpha/c7-pipeline-eval.md): the confidence, threshold-sweep and retry tables pooled over saved
# runs, refused when they were scored against different labels. Reads saved files only; OUT is relative to apps/api.
eval-policy: ## Print C7's policy tables pooled over saved graph runs (LABELS="a b" [OUT=file.md])
	@test -n "$(LABELS)" || { echo "usage: make eval-policy LABELS=\"label-a label-b\" [OUT=file.md]"; exit 2; }
	cd $(API_DIR) && uv run python -m agent_worker.model_eval.labeled_page_runs --policy-report $(LABELS) $(if $(OUT),--out $(OUT))

eval-compare: ## Compare saved graph runs side by side (LABELS="a b")
	@test -n "$(LABELS)" || { echo "usage: make eval-compare LABELS=\"label-a label-b\""; exit 2; }
	cd $(API_DIR) && uv run python -m agent_worker.model_eval.labeled_page_runs --compare $(LABELS)

db-wait: ## Block until Postgres and MongoDB accept connections
	@echo -n "Waiting for Postgres and MongoDB"
	@for i in $$(seq 1 30); do \
		if docker compose exec -T postgres pg_isready -U postgres -q 2>/dev/null \
			&& docker compose exec -T mongo mongosh --quiet --eval 'db.runCommand({ping:1}).ok' > /dev/null 2>&1; then \
			echo " ready."; exit 0; \
		fi; \
		echo -n "."; sleep 1; \
	done; \
	echo " timed out after 30s."; exit 1

# ---------------------------------------------------------------------
# Schema and fixtures
# ---------------------------------------------------------------------

migrate: ## Apply all pending Alembic migrations
	cd $(API_DIR) && uv run alembic upgrade head

rehearse-migration: ## Rehearse pending migrations on a throwaway Neon branch: make rehearse-migration ENV=staging [ARGS='--sql "select 1"']
	@test -n "$(ENV)" || { echo 'Usage: make rehearse-migration ENV=staging|dev|prod [ARGS="--sql \"select slug from metro\""]'; exit 1; }
	cd $(API_DIR) && uv run python -m scripts.rehearse_migration $(ENV) $(ARGS)

# Beta1 (docs/dev/implementations/beta/beta1-release-tooling.md, [Beta1-D9: The drop check]): fails if a migration this branch adds drops, renames or
# removes something, unless the migration carries a reviewed NON_ADDITIVE_REVIEWED marker. The base is the git ref the branch
# is compared with (not BASE, which `designation-check` uses for the diff base of a milestone branch). Needs `git fetch origin production`.
MIGRATION_BASE ?= origin/production
migration-check: ## Fail if a migration this branch adds drops, renames or removes something (MIGRATION_BASE=origin/production)
	cd $(API_DIR) && uv run python -m scripts.check_migrations --base $(MIGRATION_BASE)

# Beta1 ([Beta1-D12: The environment proof], [Req-OPS-3: environment proof script]): proves a hosted environment by BEHAVIOR (the shared-secret guard, /docs off, the site's gate and pages) and prints
# one PASS or FAIL line per check, never a value. Read the secret for this one command (`read -rs API_SHARED_SECRET; export API_SHARED_SECRET`;
# staging also needs SITE_GATE_PASSWORD), never into apps/api/.env. Staging also needs VERCEL_AUTOMATION_BYPASS_SECRET (Vercel's login is in front of its site; shell only). The two addresses come from variables, never from the code (the site's address begins with a metro's slug): STAGING_SITE_URL and STAGING_API_URL, or PROD_SITE_URL and PROD_API_URL. They can be kept in the gitignored apps/api/.env.hosted (a shell value wins; addresses only). API_BASE_URL and SITE_URL override them for one run.
verify-env: ## Prove a hosted environment's secrets and guards: make verify-env ENV=staging|prod
	@test -n "$(ENV)" || { echo "ENV is required: make verify-env ENV=staging|prod"; exit 2; }
	cd $(API_DIR) && uv run python -m scripts.verify_env "$(ENV)"

# Beta1 ([Beta1-D3: What `make promote` does and does not do], [Req-OPS-2: promotion refuses an unsafe moment], [Req-OPS-4: hotfix lane to production]): the one way production moves. Pins SHA (all 40 characters), runs every refusal (git, migrations,
# CI, staging, the cron schedule, the agent_run table), prints the push line and, after you type `production`, fast-forwards the
# `production` branch to it. DRY_RUN=1 runs every check and pushes nothing. HOTFIX=1 PR=<n> is the hotfix lane (a pull request into
# production). RUN_CHECKED=1 says you read the cron schedule and the runs yourself when the command cannot. Needs `gh` signed in;
# reads PROMOTE_RUNS_DATABASE_URL (a read-only role, docs/dev/environments.md "Releasing") and RAILWAY_PROJECT_ID from the shell, never from .env.
promote: ## Move production to one commit: make promote SHA=<40-hex> [HOTFIX=1 PR=<n>] [DRY_RUN=1] [RUN_CHECKED=1]
	@test -n "$(SHA)" || { echo "SHA is required: make promote SHA=<the full 40-character commit>"; exit 2; }
	@# A switch is on only when it is exactly 1: `RUN_CHECKED=0` used to turn the override ON because the test was "is it non-empty" ([Beta1-CR1-3: a 0 turns a switch on]).
	@for pair in "HOTFIX=$(HOTFIX)" "DRY_RUN=$(DRY_RUN)" "RUN_CHECKED=$(RUN_CHECKED)"; do \
		case "$${pair#*=}" in ""|1) ;; *) echo "$${pair%%=*} takes only the value 1 (got '$${pair#*=}'); leave it out to switch it off."; exit 2;; esac; \
	done
	cd $(API_DIR) && uv run python -m scripts.promote --sha "$(SHA)" $(if $(filter 1,$(HOTFIX)),--hotfix --pr "$(PR)",) $(if $(filter 1,$(DRY_RUN)),--dry-run,) $(if $(filter 1,$(RUN_CHECKED)),--run-checked,)

# Beta1 ([Beta1-D10: The populated-database job], [Req-OPS-5: CI upgrades a populated database]): builds a database the way origin/production's own code builds it (a git worktree runs its
# app.testing.e2e_database), upgrades it with THIS branch's migrations and fails if the upgrade breaks or any table loses rows.
# Drops and recreates the local database `calendar_e2e` (the script refuses any other name and any non-local host), so it
# needs `make db-up` and `git fetch origin production`, and it needs a built `uv` environment in the worktree (a minute the first time).
UPGRADE_DATABASE_URL ?= postgresql+asyncpg://postgres:postgres@localhost:5432/calendar_e2e
upgrade-check: ## Upgrade a database seeded at production's revision with this branch's migrations (needs make db-up)
	cd $(API_DIR) && DATABASE_URL=$(UPGRADE_DATABASE_URL) uv run python -m scripts.populated_upgrade

migration: ## Autogenerate a migration: make migration m="add show table"
	@test -n "$(m)" || { echo 'Usage: make migration m="what changed"'; exit 1; }
	cd $(API_DIR) && uv run alembic revision --autogenerate -m "$(m)"
	@echo
	@echo "Read the generated file before applying it. Alembic's"
	@echo "autogenerate is reliable for tables and columns and unreliable"
	@echo "for enum types and constraint changes."

seed: ## Create the metro and starting venues (safe to re-run)
	cd $(API_DIR) && uv run python -m scripts.seed

fixtures: ## Regenerate the frontend JSON fixtures from app/testing/sample_data.py
	cd $(API_DIR) && uv run python -m scripts.generate_fixtures

types: ## Regenerate lib/api-types.ts (from FastAPI's OpenAPI schema) and lib/flag-registry.ts (from app/flags.py)
	cd $(API_DIR) && uv run python -m scripts.dump_openapi
	pnpm exec openapi-typescript $(API_DIR)/openapi.json -o apps/$(WEB)/lib/api-types.ts
	cd $(API_DIR) && uv run python -m scripts.flags --write-ts

flags: ## List the feature flags; ARGS=--effective (this process's values), --check (hygiene), --write-ts
	cd $(API_DIR) && uv run python -m scripts.flags $(ARGS)

# The commit this branch left main at. Right in CI and for a branch of one milestone; for anything else pass
# BASE=<commit before the work began> (a milestone's Implementation log names it). Fetch first: a stale origin/main
# makes the base too old and the check flags other people's lines.
BASE ?= $(shell git merge-base origin/main HEAD 2>/dev/null)

designation-check: ## Fail if lines added since BASE use a bare D5/K2/PR1-3 outside their plan (docs/dev/conventions.md)
	@python3 scripts/check_designations.py $(BASE)

contract-check: ## Fail if the generated contract output is stale
	@snap=$$(mktemp -d); \
	cp apps/$(WEB)/lib/api-types.ts $$snap/ 2>/dev/null || true; \
	cp apps/$(WEB)/lib/flag-registry.ts $$snap/ 2>/dev/null || true; \
	cp -R apps/$(WEB)/lib/fixtures $$snap/ 2>/dev/null || true; \
	$(MAKE) --no-print-directory types fixtures > /dev/null; \
	if diff -q $$snap/api-types.ts apps/$(WEB)/lib/api-types.ts > /dev/null 2>&1 \
	   && diff -q $$snap/flag-registry.ts apps/$(WEB)/lib/flag-registry.ts > /dev/null 2>&1 \
	   && diff -r -q $$snap/fixtures apps/$(WEB)/lib/fixtures > /dev/null 2>&1; then \
		rm -rf $$snap; \
		echo "Generated contract output is current."; \
	else \
		echo; \
		echo "STALE: the generated contract output did not match."; \
		echo "app/schemas.py, the routers, app/flags.py or app/testing/sample_data.py changed"; \
		echo "without a regen. It has just been regenerated in place —"; \
		echo "review the diff and commit it."; \
		echo; \
		diff -u $$snap/api-types.ts apps/$(WEB)/lib/api-types.ts | head -40 || true; \
		diff -u $$snap/flag-registry.ts apps/$(WEB)/lib/flag-registry.ts | head -40 || true; \
		diff -r -u $$snap/fixtures apps/$(WEB)/lib/fixtures | head -40 || true; \
		rm -rf $$snap; \
		exit 1; \
	fi

# ---------------------------------------------------------------------
# Checks — these mirror .github/workflows/ci.yml
# ---------------------------------------------------------------------

check: lint typecheck test contract-check designation-check e2e ## Run everything CI runs

# The light check for a change that touches Markdown files only. It runs BEFORE you commit; CI still runs everything on
# the PR, so this is a faster local gate, not a way around one. Three steps:
#   1. check_docs_only.py: refuses (and says to run `make check`) if the branch changed anything that is not a .md file.
#      That guard is what makes skipping the rest safe, so it comes first.
#   2. designation-check: the one `make check` step whose subject IS documentation (bare D5/K2 IDs in added lines).
#   3. DOC_TESTS and `flags --check`: the few checks that read a .md file as input. docs/dev/environments.md carries
#      the settings inventory, the feature-flag inventory and the Railway worker runbook, and each is compared with
#      code, so a doc-only edit there can still fail the full suite. Add a test here when a new one reads a doc.
# Needs no Postgres, no browser and no Node. Skipped on purpose: ruff, mypy, the rest of pytest, vitest, tsc, eslint,
# contract-check and e2e, none of which read a .md file.
DOC_TESTS := app/tests/test_environments_doc.py app/tests/test_flag_hygiene.py app/tests/test_worker_image.py scripts/tests/test_environments_doc.py scripts/tests/test_spelling.py

check-docs: ## Light check for documentation-only changes (guard + designations + the tests that read docs)
	@python3 scripts/check_docs_only.py $(BASE)
	@$(MAKE) --no-print-directory designation-check
	cd $(API_DIR) && uv run pytest -q $(DOC_TESTS)
	cd $(API_DIR) && uv run python -m scripts.flags --check

format: ## Auto-format the Python code (ruff format); `make lint` and CI fail on unformatted code
	cd $(API_DIR) && uv run ruff format .

lint: ## ruff (lint and format check) + eslint
	cd $(API_DIR) && uv run ruff check . && uv run ruff format --check .
	pnpm turbo run lint

typecheck: ## mypy + tsc
	cd $(API_DIR) && uv run mypy
	pnpm turbo run check-types

# REQUIRE_DB=1: the DB tests skip when Postgres is down, and `make check` is the
# "done" gate — it must not go green with the whole DB suite skipped.
test: ## pytest (DB tests required) + vitest
	cd $(API_DIR) && REQUIRE_DB=1 uv run pytest
	pnpm turbo run test

# Report only, not part of `make check` or CI (A7-D1): read the Missing column; there is no threshold on purpose.
coverage: ## pytest with branch coverage of app/ and agent_worker/ (report only; needs Postgres)
	cd $(API_DIR) && REQUIRE_DB=1 uv run coverage run -m pytest
	cd $(API_DIR) && uv run coverage report

# End-to-end tests (B6, moved onto Postgres by C2). Playwright starts its own stack, so this
# needs no running `make dev`: the real FastAPI app on a throwaway `calendar_e2e` database
# loaded with the sample world and a frozen clock (8101), a pass-through proxy (8102) and
# `next start` on a production build (3100). Other ports than `make dev` on purpose, so the
# two never collide. It does need Postgres running locally (`make db-up`; a cloud session
# already has it): the harness rebuilds `calendar_e2e` on every run and refuses any other
# database name or a non-local host (apps/api/app/testing/e2e_database.py). Chromium: a laptop runs
# `pnpm --filter calendar exec playwright install chromium` once; a cloud session sets
# E2E_CHROMIUM_PATH (scripts/cloud-setup.sh does). Extra Playwright arguments go in
# E2E_ARGS, e.g. make e2e E2E_ARGS="--repeat-each=3".
# The build's API_BASE_URL only has to exist: every route is dynamic, so nothing is
# fetched at build time (apps/calendar/AGENTS.md).
E2E_ARGS ?=
e2e: ## Playwright end-to-end tests (builds the app, starts API + proxy + Next)
	API_BASE_URL=http://127.0.0.1:8102 pnpm --filter $(WEB) build
	pnpm --filter $(WEB) exec playwright test $(E2E_ARGS)

lighthouse-baseline: ## Lab Core Web Vitals of a live site: make lighthouse-baseline SITE=https://... COMMIT=<sha served>
	@test -n "$(SITE)" -a -n "$(COMMIT)" || { echo "usage: make lighthouse-baseline SITE=<address> COMMIT=<sha served>"; exit 2; }
	LIGHTHOUSE_COMMIT=$(COMMIT) pnpm --filter $(WEB) exec node scripts/lighthouse-baseline.mjs $(SITE)

clean: ## Remove caches and build output
	rm -rf .turbo apps/*/.turbo apps/*/.next
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	rm -rf $(API_DIR)/.mypy_cache $(API_DIR)/.pytest_cache $(API_DIR)/.ruff_cache $(API_DIR)/.coverage $(API_DIR)/htmlcov
