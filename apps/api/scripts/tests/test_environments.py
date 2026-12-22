"""The one table of per-environment facts: staging and production, and who reads it ([Beta1-D17: one table of environment facts]).

WHAT THIS COVERS
  `scripts/environments.py` holds what the release and environment scripts need to know about each environment (its
  name on `/health`, Railway's name for it, its branch, its worker service, its public addresses). Before it, four
  files wrote those facts down separately (`hosted_worker.py`, `run_state.py`, `verify_env.py`, and the Makefile's
  `ENV=` values), and a mismatch between two of them was a real bug once (GH-123: one shared service name sent
  `-s worker -e production` and found no service).

  The expected values below are written out here from `docs/dev/environments.md` ("Current state") and from the
  dictionaries `hosted_worker.py` held before this table existed, not read from the table, so a wrong edit to the
  table fails here instead of agreeing with itself.

  Three groups: the table's contents; every reader takes its values from the table; and nothing else writes a
  service name or public address as a string again.
"""

import ast
import typing
from pathlib import Path

import pytest

from app.config import AppEnv
from scripts import environments, hosted_worker, promote, run_state, verify_env

SCRIPTS_DIR = Path(__file__).resolve().parent.parent

# ----- the table's contents -----


def test_the_table_holds_what_environments_md_records() -> None:
    """Proves: each environment's row is exactly what `docs/dev/environments.md` records for it (the `/health` name, Railway's
    name, the branch it deploys from, its worker service, its two public addresses). Catches a typo in a value that every
    reader would then share."""
    staging = environments.ENVIRONMENTS["staging"]
    assert (staging.name, staging.app_env, staging.railway_environment) == ("staging", "staging", "staging")
    assert (staging.git_branch, staging.worker_service) == ("main", "worker")
    assert staging.api_url == "https://kind-spontaneity-staging.up.railway.app"
    assert staging.site_url == "https://msp.staging.pebblebeats.com"
    assert (
        staging.api_deployment == "agentic-live-music-calendar-api / staging"
    )  # the GitHub Deployment name Railway writes
    assert staging.site_deployment == "Preview"  # Vercel writes staging's site as its Preview environment

    prod = environments.ENVIRONMENTS["prod"]
    assert (prod.name, prod.app_env, prod.railway_environment) == ("prod", "prod", "production")
    assert (prod.git_branch, prod.worker_service) == ("production", "worker-prod")
    assert prod.api_url is None  # production's API address is not recorded; the operator passes API_BASE_URL
    assert prod.site_url == "https://msp.pebblebeats.com"
    assert prod.api_deployment == "agentic-live-music-calendar-api / production"
    assert prod.site_deployment == "Production"


def test_the_names_the_app_accepts_are_the_names_the_table_checks_against() -> None:
    """Proves: `KNOWN_APP_ENVS` is the API's own `AppEnv` list, so a new environment added to `app/config.py` is not
    silently reported as "an unexpected value" by `make verify-env`. The expected set is read from the app, because the app
    is the source of that list."""
    assert set(typing.get_args(AppEnv)) == set(environments.KNOWN_APP_ENVS)


# ----- every reader takes its values from the table -----


def test_hosted_worker_reads_the_table() -> None:
    """Proves: the three maps `hosted_worker.py` used to hard-code are unchanged in value now that they come from the table
    (the expected dictionaries are the ones it held before). `make worker-hosted` would send a wrong service to Railway
    otherwise."""
    assert hosted_worker.BRANCH_FOR_ENV == {"staging": "main", "prod": "production"}
    assert hosted_worker.RAILWAY_ENV == {"staging": "staging", "prod": "production"}
    assert hosted_worker.SERVICE_FOR_ENV == {"staging": "worker", "prod": "worker-prod"}


def test_the_cron_schedule_sources_default_to_the_production_worker() -> None:
    """Proves: `make promote` reads the cron schedule of production's worker (`worker-prod` in `production`) without the
    caller naming them, and gets both names from the table. Reading staging's schedule instead would judge the window against
    the wrong cron."""
    calls: list[list[str]] = []

    def fake_run(argv: list[str]) -> tuple[int, str]:
        calls.append(argv)
        return 1, ""

    run_state.RailwayCliSchedule(fake_run).read()
    assert calls == [["railway", "cron", "list", "-s", "worker-prod", "-e", "production"]]


def test_promote_reads_the_deployment_names_from_the_table() -> None:
    """Proves: the four GitHub Deployment names `make promote` watches (Railway's for staging and production, Vercel's for the
    two sites) are the table's, written out here from the deployments GitHub lists for this repository
    (`docs/dev/environments.md`, "Checks recorded", December 21). A wrong name would make the watch wait for a deployment that
    never appears."""
    assert promote.RAILWAY_STAGING == "agentic-live-music-calendar-api / staging"
    assert promote.RAILWAY_PRODUCTION == "agentic-live-music-calendar-api / production"
    assert promote.VERCEL_PREVIEW == "Preview"
    assert promote.VERCEL_PRODUCTION == "Production"


def test_verify_env_reads_the_table() -> None:
    """Proves: the names and addresses `make verify-env` compares against are the table's values: the `/health` name of each
    environment, staging's default API address, and both default site addresses (production has no default API address)."""
    assert verify_env.APP_ENV_FOR == {"staging": "staging", "prod": "prod"}
    assert verify_env.DEFAULT_API_URL == {"staging": "https://kind-spontaneity-staging.up.railway.app"}
    assert verify_env.DEFAULT_SITE_URL == {
        "staging": "https://msp.staging.pebblebeats.com",
        "prod": "https://msp.pebblebeats.com",
    }


# ----- nothing else writes them down again -----

# The values that must live only in `environments.py`. A fragment of an address stands for the address.
SCATTERED = (
    "worker-prod",
    "kind-spontaneity-staging",
    "msp.staging.pebblebeats.com",
    "msp.pebblebeats.com",
    "agentic-live-music-calendar-api /",
)


def _string_literals_outside_docstrings(path: Path) -> list[tuple[int, str]]:
    """Every string constant in a module except docstrings, with its line number: the places a value could be repeated as code."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                docstrings.add(id(first.value))
    return [
        (node.lineno, node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings
    ]


@pytest.mark.parametrize(
    "script", sorted(p.name for p in SCRIPTS_DIR.glob("*.py") if p.name not in {"environments.py", "__init__.py"})
)
def test_no_script_repeats_an_environment_fact_as_a_string(script: str) -> None:
    """Proves: apart from `environments.py`, no module under `scripts/` holds a worker service name or a public address as a
    string in its code, so the next script that needs one imports it instead of copying it. Docstrings and comments may still
    mention them (they explain, they do not decide)."""
    repeated = [
        (line, text)
        for line, text in _string_literals_outside_docstrings(SCRIPTS_DIR / script)
        if any(fact in text for fact in SCATTERED)
    ]
    assert not repeated, f"{script} repeats an environment fact as a string: {repeated}"
