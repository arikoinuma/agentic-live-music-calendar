"""The one table of facts about each hosted environment that the release and environment scripts share ([Beta1-D17: one table of environment facts]).

WHAT IT IS
  Staging and production differ in a handful of names: what the API calls itself on `/health`, what Railway calls the
  environment, which git branch deploys to it, which Railway service its worker runs as, and which variables hold its two
  public addresses. Before this module, four scripts each wrote some of those down (`hosted_worker.py`, `run_state.py`, `verify_env.py`),
  and two of them disagreeing was a real bug once (GH-123: one shared service name sent `-s worker -e production`, and
  Railway found no such service). Now there is one row per environment here, and the scripts read it.

HOW TO READ IT
  `ENVIRONMENTS` maps this project's name for an environment (`staging`, `prod`, the value of `ENV=` on every make target) to its
  `Environment` row. The expected values are recorded in `docs/dev/environments.md` ("Current state"), and
  `tests/test_environments.py` pins every field against that document and fails if another script writes one of these facts
  down again as a string.

WHY NO WEB ADDRESS IS IN IT
  The site's address starts with a metro's slug (`msp.` for Minneapolis/St. Paul), and there will be more metros, so an address
  written in code is one more place to edit for each of them. A row therefore holds only the NAME of the variable that holds
  each address (`STAGING_SITE_URL`, `STAGING_API_URL`, `PROD_SITE_URL`, `PROD_API_URL`), and `site_url(environ)` /
  `api_url(environ)` read it. Whoever runs `make verify-env` sets those in the shell, and the staging-proof workflow reads them
  from the GitHub Environment `staging`'s variables (they are not secrets). `tests/test_environments.py` fails if any script,
  this one included, holds an address as a string. If a second metro ever needs its own proof, the variable names are the one
  thing to extend (a metro dimension, a decision for that milestone, not built here).

WHAT IS DELIBERATELY NOT HERE
  - `app/config.py` keeps its own map from Railway's environment name to `APP_ENV` (it is the API's start-up check that a
    copied variable set is refused). The API must not import from `scripts/`, so that copy stays, and `test_environments.py`
    pins this table's list of valid names to the app's own `AppEnv`.
  - Git ref names such as `origin/production`, which branch protection fixes, and `dev`, which has no hosted services yet
    (`docs/dev/implementations/alpha/c8-hosted-worker.md`, [C8-D1: which environments get a worker now]).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True)
class Environment:
    """One hosted environment: the names and addresses that differ between staging and production."""

    name: str  # this project's name for it, the value of `ENV=`: "staging" or "prod"
    app_env: str  # what the API reports as `app_env` on `/health` (the `APP_ENV` setting, `app/config.py`)
    railway_environment: str  # Railway's own name for the environment: "staging" or "production"
    git_branch: str  # the branch it deploys from
    worker_service: str  # the Railway service its worker runs as ("worker-prod" because Railway refused a second "worker", C11 Step 5)
    # The names of the variables that hold the two public addresses (never the addresses themselves; see the module docstring).
    site_url_var: str  # the calendar site's address, e.g. a metro's home page
    api_url_var: str  # the API's address
    # The GitHub Deployment environment names the two hosts write, which `make promote` watches: Railway's for the API service,
    # and Vercel's for the site (staging is Vercel's "Preview" environment, production its "Production").
    api_deployment: str
    site_deployment: str

    def site_url(self, environ: Mapping[str, str]) -> str | None:
        """The site's address from this row's variable in `environ` (no trailing slash), or None when it is unset or blank."""
        return _address(environ, self.site_url_var)

    def api_url(self, environ: Mapping[str, str]) -> str | None:
        """The API's address from this row's variable in `environ` (no trailing slash), or None when it is unset or blank."""
        return _address(environ, self.api_url_var)


def _address(environ: Mapping[str, str], variable: str) -> str | None:
    """One address variable read as a clean address: surrounding spaces and a trailing slash removed, and a variable that is
    missing or blank treated as "not set" so the caller can fail by naming it instead of building a request from nothing.
    """
    return (environ.get(variable) or "").strip().rstrip("/") or None


ENVIRONMENTS: Final[dict[str, Environment]] = {
    "staging": Environment(
        name="staging",
        app_env="staging",
        railway_environment="staging",
        git_branch="main",
        worker_service="worker",
        site_url_var="STAGING_SITE_URL",
        api_url_var="STAGING_API_URL",
        api_deployment="agentic-live-music-calendar-api / staging",
        site_deployment="Preview",
    ),
    "prod": Environment(
        name="prod",
        app_env="prod",
        railway_environment="production",
        git_branch="production",
        worker_service="worker-prod",
        site_url_var="PROD_SITE_URL",
        api_url_var="PROD_API_URL",
        api_deployment="agentic-live-music-calendar-api / production",
        site_deployment="Production",
    ),
}

# Every variable that holds a public address, from the rows above. `scripts/hosted_addresses.py` lets the optional address file hold these and nothing else.
ADDRESS_VARIABLES: Final = frozenset(
    variable for row in ENVIRONMENTS.values() for variable in (row.site_url_var, row.api_url_var)
)

# Every value `APP_ENV` may take, including the two that have no hosted services (`local` on a laptop, `dev` before its API exists).
# `tests/test_environments.py` compares it with `app.config.AppEnv`, the app's own list, so the two cannot drift apart.
KNOWN_APP_ENVS: Final = frozenset({"local", "dev", "staging", "prod"})
