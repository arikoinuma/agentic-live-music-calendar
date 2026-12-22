"""The staging-proof workflow cannot hand its secrets to a fork or another branch ([Beta1-T13: The workflow cannot leak the secret to a fork], [Beta1-D2: Where the environment proof runs]).

WHAT THIS COVERS
  `.github/workflows/staging-proof.yml` reads three secrets from the GitHub Environment `staging`. The boundary that keeps them from a stranger is that Environment's
  deployment-branch policy (`main` only), which a test cannot see, so this file pins the SHAPE of the workflow that the policy relies on: the only triggers are a push to
  `main` and a manual dispatch (no `pull_request`, `pull_request_target` or `deployment_status`, which run code from another branch or a fork), the job names the `staging`
  environment, and the token can only read contents and deployments. It does not prove the policy is set; that is Ari's check L5.

WHERE THE EXPECTED VALUES COME FROM
  Written here from Beta1-D2: the allowed trigger set and the permission set.
"""

import re
from pathlib import Path
from typing import Any

import yaml

from scripts.gitio import REPO_ROOT

WORKFLOW = REPO_ROOT / ".github" / "workflows" / "staging-proof.yml"


def load() -> dict[Any, Any]:
    """The staging-proof workflow file, parsed."""
    document = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(document, dict)
    return document


def triggers(document: dict[Any, Any]) -> dict[str, Any]:
    """The workflow's triggers, with a failure if there are none (an empty set would make the checks below pass for
    nothing).
    """
    # PyYAML reads the key `on` as the boolean True (YAML 1.1), so look under both.
    found = document.get("on", document.get(True))
    assert found, "the workflow has no triggers (an empty set would make the checks below pass for nothing)"
    return dict(found)


def test_the_workflow_file_exists() -> None:
    """Proves: the path the other tests read is a real file, so they cannot pass on a missing one."""
    assert Path(WORKFLOW).is_file()


def test_the_only_triggers_are_a_push_to_main_and_a_manual_dispatch() -> None:
    """Proves: the workflow runs on `push` to `main` and `workflow_dispatch` only. `pull_request`, `pull_request_target` and `deployment_status` are absent because each
    would run it (and expose the environment's secrets) from a branch the policy does not cover, or a fork."""
    found = triggers(load())
    assert set(found) == {"push", "workflow_dispatch"}
    assert found["push"] == {"branches": ["main"]}


def test_the_job_uses_the_staging_environment_and_a_read_only_token() -> None:
    """Proves: the one job names the `staging` GitHub Environment (where the secrets and the branch policy live), the token can only read contents and deployments, and
    nothing in the file mentions a production secret."""
    document = load()
    jobs = document["jobs"]
    assert len(jobs) == 1
    assert next(iter(jobs.values()))["environment"] == "staging"
    assert document["permissions"] == {"contents": "read", "deployments": "read"}
    # The only secrets the file may reference are the three staging ones (the API's shared secret, the site's gate password, and the Vercel bypass secret that lets the proof past Vercel's login): production's are never given to GitHub.
    referenced = set(re.findall(r"secrets\.([A-Za-z0-9_]+)", WORKFLOW.read_text(encoding="utf-8")))
    assert referenced == {"API_SHARED_SECRET", "SITE_GATE_PASSWORD", "VERCEL_AUTOMATION_BYPASS_SECRET"}


def test_the_two_addresses_come_from_the_environments_variables_not_the_file() -> None:
    """Proves: the staging addresses reach the proof as GitHub Environment variables (`vars.`, which are not secrets), named
    exactly as `scripts/environments.py` names them, and the workflow file holds no address itself. Pinned by literal name,
    not read from the table, so renaming a variable in one place only fails here."""
    text = WORKFLOW.read_text(encoding="utf-8")
    assert set(re.findall(r"vars\.([A-Za-z0-9_]+)", text)) == {"STAGING_SITE_URL", "STAGING_API_URL"}
    assert "pebblebeats" not in text and "up.railway.app" not in text


def test_a_newer_commit_cancels_an_older_proof() -> None:
    """Proves: the concurrency group cancels an in-progress run when a newer commit lands, so a burst of merges does not queue stale proofs."""
    concurrency = load()["concurrency"]
    assert concurrency["cancel-in-progress"] is True and concurrency["group"]
