"""Prove that a hosted environment behaves as configured, without printing a secret ([Beta1-D12: the environment proof], [Req-OPS-3: environment proof script]).

Run, from the repository root:   make verify-env ENV=staging|prod
or from apps/api:                uv run python -m scripts.verify_env staging

WHAT IT CHECKS, and why only behavior: a secret's presence on Railway or Vercel cannot be read without printing it, but what it DOES can be
observed. Each check is one request and one fixed question:
  - the API answers `/health` 200 and says it is the environment it should be (a copied variable set shows up here);
  - the shared-secret guard is on: `/metro` is 401 with no header, 401 with a wrong one, 200 with the real one ([Beta1-U4: a bad secret keeps the old deploy] is why this runs after every drop);
  - the interactive docs are off (`/docs` and `/openapi.json` are 404 on a hosted API);
  - staging only: the site's gate takes the password (`POST /gate/enter`, 303 and a `__Host-gate` cookie), then the site's `/health` page and its home page answer 200.

WHAT YOU NEED IN THE SHELL (names only; the values are never printed): `API_SHARED_SECRET`, and for staging `SITE_GATE_PASSWORD`. The two public addresses default to the
ones in `docs/dev/environments.md` and can be overridden with `API_BASE_URL` and `SITE_URL` (production's API address has no default: set `API_BASE_URL`). Read each secret from the password manager
for this one command (`read -rs API_SHARED_SECRET; export API_SHARED_SECRET`), never into `apps/api/.env`.

WHY NO VALUE CAN LEAK: every message is built from a fixed vocabulary (a status code, a name, "expected X"), never from a response body, a header, a URL or an exception's own text
(`str(exc)` can carry the URL, and a server can echo a header back in an error page). A secret that is missing is a FAIL that names the variable. `test_verify_env.py` plants
sentinel secrets and searches all output, log records and results for them, including against a server that echoes the request back.

HOW TO ADD A SECRET (a later milestone's job): add the variable to `SECRETS_BY_ENV` with the name of the check that proves it, and write that check; a test fails if an entry names no check.

EXIT STATUS: 0 every check passed; 1 at least one failed; 2 usage (an unknown environment).

docs/dev/implementations/beta/beta1-release-tooling.md, Beta1-D12, Beta1-T12.
"""

import logging
import os
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Final

import httpx

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2

# What each environment should report as its own name on `/health`, and where its public addresses are (docs/dev/environments.md).
APP_ENV_FOR: Final = {"staging": "staging", "prod": "prod"}
DEFAULT_API_URL: Final = {"staging": "https://kind-spontaneity-staging.up.railway.app"}
DEFAULT_SITE_URL: Final = {"staging": "https://msp.staging.pebblebeats.com", "prod": "https://msp.pebblebeats.com"}
KNOWN_APP_ENVS: Final = {"local", "dev", "staging", "prod"}

# A value that is not the secret, sent to prove the guard refuses a wrong one.
WRONG_SECRET: Final = "verify-env-wrong-value"  # noqa: S105 - deliberately not a secret
GATE_COOKIE: Final = "__Host-gate"
TIMEOUT_SECONDS: Final = 15.0


@dataclass(frozen=True)
class Result:
    """One check's outcome. `reason` comes from a fixed vocabulary and never holds a value from the network."""

    name: str
    passed: bool
    reason: str


@dataclass
class Context:
    """What a check needs: the environment, the two addresses (None when unset), the secrets (None when unset) and one HTTP client."""

    env: str
    api: str | None
    site: str | None
    secret: str | None
    gate_password: str | None
    client: httpx.Client


class CheckFailedError(Exception):
    """A check's failure; the message is already in the fixed vocabulary."""


def _need(value: str | None, variable: str) -> str:
    if not value:
        raise CheckFailedError(f"{variable} is not set in the shell")
    return value


def _status(response: httpx.Response, expected: int, what: str) -> None:
    if response.status_code != expected:
        raise CheckFailedError(f"{what}: expected {expected}, got {response.status_code}")


# ----- the checks: each takes the context, returns a short PASS reason or raises CheckFailedError -----


def api_health(ctx: Context) -> str:
    api = _need(ctx.api, "API_BASE_URL")
    response = ctx.client.get(f"{api}/health")
    _status(response, 200, "/health")
    try:
        reported = response.json().get("app_env")
    except (ValueError, AttributeError):
        raise CheckFailedError("/health did not answer JSON with an app_env") from None
    expected = APP_ENV_FOR[ctx.env]
    if reported != expected:
        shown = reported if reported in KNOWN_APP_ENVS else "an unexpected value"
        raise CheckFailedError(f"app_env is {shown!r}, expected {expected!r}")
    return f"200, app_env {expected!r}"


def guard_closed_without_header(ctx: Context) -> str:
    api = _need(ctx.api, "API_BASE_URL")
    _status(ctx.client.get(f"{api}/metro"), 401, "/metro with no header")
    return "/metro with no header is 401"


def guard_closed_with_wrong_header(ctx: Context) -> str:
    api = _need(ctx.api, "API_BASE_URL")
    _status(ctx.client.get(f"{api}/metro", headers={"X-Api-Secret": WRONG_SECRET}), 401, "/metro with a wrong header")
    return "/metro with a wrong header is 401"


def guard_open_with_secret(ctx: Context) -> str:
    api = _need(ctx.api, "API_BASE_URL")
    secret = _need(ctx.secret, "API_SHARED_SECRET")
    _status(ctx.client.get(f"{api}/metro", headers={"X-Api-Secret": secret}), 200, "/metro with the real secret")
    return "/metro with the real secret is 200"


def docs_off(ctx: Context) -> str:
    api = _need(ctx.api, "API_BASE_URL")
    for path in ("/docs", "/openapi.json"):
        _status(ctx.client.get(f"{api}{path}"), 404, path)
    return "/docs and /openapi.json are 404"


def gate_takes_password(ctx: Context) -> str:
    site = _need(ctx.site, "SITE_URL")
    password = _need(ctx.gate_password, "SITE_GATE_PASSWORD")
    response = ctx.client.post(f"{site}/gate/enter", data={"password": password, "next": "/"})
    _status(response, 303, "POST /gate/enter")
    if GATE_COOKIE not in ctx.client.cookies:
        raise CheckFailedError(f"POST /gate/enter set no {GATE_COOKIE} cookie")
    return f"303 and a {GATE_COOKIE} cookie"


# What a site page must contain to show that the SITE can read the API (Beta1-CR1-1). A status of 200 alone is not enough: the home page streams its
# shell before it calls the API, and the status page never throws, so both answer 200 with the API down or with a wrong `API_SHARED_SECRET` on Vercel.
# The markers are fixed text the pages render only with data. The proof tests the operator's copy of the secret against Railway; these check Vercel's copy.
DATA_ACCESS_OK = re.compile(r"API data access</dt>\s*<dd[^>]*>\s*<span[^>]*>ok</span>")
HOME_HAS_DATA = "Showing "  # the "Showing <start> – <end>" line that `CalendarBody` renders only once the API answered


def site_health_page(ctx: Context) -> str:
    site = _need(ctx.site, "SITE_URL")
    response = ctx.client.get(f"{site}/health")
    _status(response, 200, "the site's /health page")
    # Production's page does not make the data probe (it reads "not checked"), so only staging can assert the row; production's data is proved by the home page.
    if ctx.env != "prod" and not DATA_ACCESS_OK.search(response.text):
        raise CheckFailedError("the site's /health page does not report API data access ok")
    return "the site's /health page is 200" + ("" if ctx.env == "prod" else ", API data access ok")


def site_home_page(ctx: Context) -> str:
    site = _need(ctx.site, "SITE_URL")
    response = ctx.client.get(f"{site}/")
    _status(response, 200, "the site's home page")
    if HOME_HAS_DATA not in response.text:
        raise CheckFailedError("the site's home page shows no calendar data")
    return "the site's home page is 200 and shows calendar data"


Check = Callable[[Context], str]

# Every check by name, in the order they run. A name is what `SECRETS_BY_ENV` points at.
CHECKS: Final[dict[str, Check]] = {
    "api health": api_health,
    "guard closed without a header": guard_closed_without_header,
    "guard closed with a wrong header": guard_closed_with_wrong_header,
    "guard open with the secret": guard_open_with_secret,
    "docs off": docs_off,
    "gate takes the password": gate_takes_password,
    "site health page": site_health_page,
    "site home page": site_home_page,
}

# Which checks each environment runs. Production has no gate (`proxy.ts`: no gate where there is no password), so it skips that one.
CHECKS_FOR: Final = {
    "staging": list(CHECKS),
    "prod": [name for name in CHECKS if name != "gate takes the password"],
}

# Each secret a drop needs, and the checks that prove it works. Beta4 appends the admin secret and the basic-auth credential and Beta9
# appends Turnstile's keys (`docs/dev/beta-build-plan.md`, DEF-8 part 2). `test_verify_env.py` fails if a name here is not a check.
SECRETS_BY_ENV: Final = {
    "staging": {
        "API_SHARED_SECRET": ["guard open with the secret", "guard closed with a wrong header"],
        "SITE_GATE_PASSWORD": ["gate takes the password"],
    },
    "prod": {
        "API_SHARED_SECRET": ["guard open with the secret", "guard closed with a wrong header"],
    },
}


def _fixed_reason(exc: Exception) -> str:
    """An exception reduced to words that cannot carry a secret: its class decides, its text is never used."""
    if isinstance(exc, httpx.TimeoutException):
        return "the request timed out"
    if isinstance(exc, httpx.ConnectError):
        return "could not connect"
    if isinstance(exc, httpx.HTTPError):
        return f"the request failed ({type(exc).__name__})"
    return f"the check crashed ({type(exc).__name__})"


def run_check(name: str, ctx: Context) -> Result:
    try:
        return Result(name, True, CHECKS[name](ctx))
    except CheckFailedError as failure:
        return Result(name, False, str(failure))
    except Exception as exc:  # one check's crash must not stop the others, and its text is never shown
        return Result(name, False, _fixed_reason(exc))


def verify(
    env: str, environ: Mapping[str, str], say: Callable[[str], None], transport: httpx.BaseTransport | None = None
) -> int:
    """Run every check for `env`, print one line each (never a value) and return the exit status."""
    if env not in CHECKS_FOR:
        say(f"Unknown environment {env!r}; use one of: {', '.join(CHECKS_FOR)}.")
        return EXIT_USAGE
    api = (environ.get("API_BASE_URL") or DEFAULT_API_URL.get(env) or "").rstrip("/") or None
    site = (environ.get("SITE_URL") or DEFAULT_SITE_URL.get(env) or "").rstrip("/") or None
    # No redirects followed (a 303 is itself the answer to the gate check), one cookie jar for the whole run so the gate cookie carries to the site pages.
    with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False, transport=transport) as client:
        ctx = Context(
            env, api, site, environ.get("API_SHARED_SECRET") or None, environ.get("SITE_GATE_PASSWORD") or None, client
        )
        results = [run_check(name, ctx) for name in CHECKS_FOR[env]]
    for result in results:
        say(f"{'PASS' if result.passed else 'FAIL'} {result.name}: {result.reason}")
    failed = [r for r in results if not r.passed]
    say(f"{env}: {len(results) - len(failed)} passed, {len(failed)} failed")
    return EXIT_FAILED if failed else EXIT_OK


def main(argv: list[str], environ: Mapping[str, str] | None = None) -> int:
    # httpx logs each request line at INFO if logging is configured by something else; keep it quiet whatever the caller did.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if len(argv) != 1:
        print("usage: python -m scripts.verify_env staging|prod")
        return EXIT_USAGE
    return verify(argv[0], os.environ if environ is None else environ, print)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
