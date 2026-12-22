"""The one table of facts about each hosted environment that the release and environment scripts share ([Beta1-D17: one table of environment facts]).

WHAT IT IS
  Staging and production differ in a handful of names: what the API calls itself on `/health`, what Railway calls the
  environment, which git branch deploys to it, which Railway service its worker runs as, and where its public addresses
  are. Before this module, four scripts each wrote some of those down (`hosted_worker.py`, `run_state.py`, `verify_env.py`),
  and two of them disagreeing was a real bug once (GH-123: one shared service name sent `-s worker -e production`, and
  Railway found no such service). Now there is one row per environment here, and the scripts read it.

HOW TO READ IT
  `ENVIRONMENTS` maps this project's name for an environment (`staging`, `prod`, the value of `ENV=` on every make target) to its
  `Environment` row. The expected values are recorded in `docs/dev/environments.md` ("Current state"), and
  `tests/test_environments.py` pins every field against that document and fails if another script writes one of these facts
  down again as a string.

WHAT IS DELIBERATELY NOT HERE
  - `app/config.py` keeps its own map from Railway's environment name to `APP_ENV` (it is the API's start-up check that a
    copied variable set is refused). The API must not import from `scripts/`, so that copy stays, and `test_environments.py`
    pins this table's list of valid names to the app's own `AppEnv`.
  - Git ref names such as `origin/production`, which branch protection fixes, and `dev`, which has no hosted services yet
    (`docs/dev/implementations/alpha/c8-hosted-worker.md`, [C8-D1: which environments get a worker now]).
"""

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
    site_url: str  # the public address of the calendar site
    # the API's public address; None where it is not recorded, so the operator passes `API_BASE_URL`
    api_url: str | None
    # The GitHub Deployment environment names the two hosts write, which `make promote` watches: Railway's for the API service,
    # and Vercel's for the site (staging is Vercel's "Preview" environment, production its "Production").
    api_deployment: str
    site_deployment: str


ENVIRONMENTS: Final[dict[str, Environment]] = {
    "staging": Environment(
        name="staging",
        app_env="staging",
        railway_environment="staging",
        git_branch="main",
        worker_service="worker",
        site_url="https://msp.staging.pebblebeats.com",
        api_url="https://kind-spontaneity-staging.up.railway.app",
        api_deployment="agentic-live-music-calendar-api / staging",
        site_deployment="Preview",
    ),
    "prod": Environment(
        name="prod",
        app_env="prod",
        railway_environment="production",
        git_branch="production",
        worker_service="worker-prod",
        site_url="https://msp.pebblebeats.com",
        api_url=None,
        api_deployment="agentic-live-music-calendar-api / production",
        site_deployment="Production",
    ),
}

# Every value `APP_ENV` may take, including the two that have no hosted services (`local` on a laptop, `dev` before its API exists).
# `tests/test_environments.py` compares it with `app.config.AppEnv`, the app's own list, so the two cannot drift apart.
KNOWN_APP_ENVS: Final = frozenset({"local", "dev", "staging", "prod"})
