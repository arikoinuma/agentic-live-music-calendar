"""Prove that a hosted environment behaves as configured, without printing a secret ([Beta1-D12: The environment proof], [Req-OPS-3: environment proof script]).

Run, from the repository root:   make verify-env ENV=staging|prod
or from apps/api:                uv run python -m scripts.verify_env staging

WHAT IT CHECKS, and why only behavior: a secret's presence on Railway or Vercel cannot be read without printing it, but what it DOES can be
observed. Each check is one request and one fixed question:
  - the API answers `/health` 200 and says it is the environment it should be (a copied variable set shows up here);
  - the shared-secret guard is on: `/metro` is 401 with no header, 401 with a wrong one, 200 with the real one ([Beta1-U4: Railway keeps the old deploy when the new one's lifespan refuses to start] is why this runs after every drop);
  - the interactive docs are off (`/docs` and `/openapi.json` are 404 on a hosted API);
  - staging only: the site's gate takes the password (`POST /gate/enter`, 303 and a `__Host-gate` cookie), then the site's `/health` page and its home page answer 200.

WHAT YOU NEED (names only; the values are never printed): `API_SHARED_SECRET`, and for staging `SITE_GATE_PASSWORD` and `VERCEL_AUTOMATION_BYPASS_SECRET`, in the shell; and the two public addresses, in the shell or in the
optional file `apps/api/.env.hosted` (gitignored, addresses only, `scripts/hosted_addresses.py`; a shell value wins), in the variables `scripts/environments.py` names for the environment (`STAGING_SITE_URL` and `STAGING_API_URL`, or `PROD_SITE_URL` and `PROD_API_URL`). No address is built into the code,
because the site's address begins with a metro's slug and there will be more metros; the current ones are in `docs/dev/environments.md` ("Current state"). `API_BASE_URL` and `SITE_URL`
override the environment's variable for one run (a preview, or another metro). A missing address is a FAIL that names the variable and sends no request. Read each secret from the
password manager for this one command (`read -rs API_SHARED_SECRET; export API_SHARED_SECRET`), never into `apps/api/.env`.

WHY STAGING NEEDS THE BYPASS SECRET: Vercel Authentication sits in front of the staging site (its domains are tied to the `main` branch, which Vercel treats as a Preview environment). Without the project's
"Protection Bypass for Automation" secret, sent as the header `x-vercel-protection-bypass` on requests to the SITE only (never the API, a different host), every site request is redirected to Vercel's login and the
app's own gate is never reached. A redirect that is not expected is reported with the host it went to (`vercel.com` here), never the address, which carries a one-time nonce. Production's domains are not behind that login.

WHY NO VALUE CAN LEAK: every message is built from a fixed vocabulary (a status code, a name, "expected X"), never from a response body, a header, a URL or an exception's own text
(`str(exc)` can carry the URL, and a server can echo a header back in an error page). A secret that is missing is a FAIL that names the variable. `test_verify_env.py` plants
sentinel secrets and searches all output, log records and results for them, including against a server that echoes the request back.

HOW TO ADD A SECRET (a later milestone's job): add the variable to `SECRETS_BY_ENV` with the name of the check that proves it, and write that check; a test fails if an entry names no check.

EXIT STATUS: 0 every check passed; 1 at least one failed; 2 usage (an unknown environment).

docs/dev/implementations/beta/beta1-release-tooling.md, Beta1-D12, [Beta1-T12: The environment proof].
"""

import logging
import os
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final
from urllib.parse import urlsplit

import httpx

from scripts import hosted_addresses
from scripts.environments import ENVIRONMENTS, KNOWN_APP_ENVS
from scripts.hosted_addresses import HostedFileError

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2

# What each environment should report as its own name on `/health` (docs/dev/environments.md), from `scripts/environments.py`
# ([Beta1-D17: One table of environment facts]). The public addresses are not kept here or in that table: they are read from
# variables (`STAGING_SITE_URL` and so on), because the site's address begins with a metro's slug and there will be more metros.
APP_ENV_FOR: Final = {name: row.app_env for name, row in ENVIRONMENTS.items()}

# A value that is not the secret, sent to prove the guard refuses a wrong one.
WRONG_SECRET: Final = "verify-env-wrong-value"  # noqa: S105 - deliberately not a secret
GATE_COOKIE: Final = "__Host-gate"
# Vercel Authentication sits in front of the staging site (the staging domains are tied to the `main` branch, which Vercel treats as a Preview environment, and the project's
# protection covers those). Without this header a script is redirected to Vercel's login (a 302 to vercel.com) and never reaches the app. The header carries the project's
# "Protection Bypass for Automation" secret. It is sent to the SITE only, never to the API, which is a different host.
BYPASS_HEADER: Final = "x-vercel-protection-bypass"
BYPASS_VARIABLE: Final = "VERCEL_AUTOMATION_BYPASS_SECRET"
# The environments whose site is behind that login. Production's domains are not, and its secrets are never given to GitHub, so it neither needs nor sends one.
SITE_BYPASS_ENVS: Final = frozenset({"staging"})
# What a host name looks like; anything else is reported as "another address" rather than echoed.
HOST_NAME: Final = re.compile(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?")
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
    # What a check names when its address is missing: the environment's own variable first, then the per-run override.
    bypass_secret: str | None = None
    api_var: str = "API_BASE_URL"
    site_var: str = "SITE_URL"
    # Where an address can come from, for the message: a secret is only ever read from the shell, an address also from `.env.hosted`.
    address_where: str = "in the shell or in apps/api/.env.hosted"


class CheckFailedError(Exception):
    """A check's failure; the message is already in the fixed vocabulary."""


def _need(value: str | None, variable: str, where: str = "in the shell") -> str:
    """A value the check cannot run without, or a failure that names the variable that is missing and where it can be set
    (never its value).
    """
    if not value:
        raise CheckFailedError(f"{variable} is not set {where}")
    return value


def _redirect_note(response: httpx.Response) -> str:
    """For a redirect, the one fact that says WHERE it went, as words from a fixed vocabulary: the destination's bare host name
    (lower-case, no port, user, path or query), "another page on the same site" for a relative address, or "another address" when
    what follows does not look like a host. The address itself is never printed: it can carry a one-time nonce or a secret.
    Empty for anything that is not a redirect with a `location`.
    """
    location = response.headers.get("location")
    if not 300 <= response.status_code < 400 or not location:
        return ""
    try:
        host = urlsplit(location).hostname
    except ValueError:
        return ", redirected to another address"
    if host is None:
        return ", redirected to another page on the same site"
    return f", redirected to {host}" if HOST_NAME.fullmatch(host) else ", redirected to another address"


def _status(response: httpx.Response, expected: int, what: str) -> None:
    """Fail with a fixed message when a response's status is not the expected one; the body is never read into the
    message. An unexpected redirect also names the host it went to (`_redirect_note`), since that is usually the whole
    explanation (for example Vercel's login).
    """
    if response.status_code != expected:
        raise CheckFailedError(f"{what}: expected {expected}, got {response.status_code}{_redirect_note(response)}")


def _site_headers(ctx: Context) -> dict[str, str]:
    """The headers every request to the SITE carries: where the site is behind Vercel's login, the bypass secret, or a failure
    that names the variable if it is not set (never its value). Empty where there is no such login.
    """
    if ctx.env not in SITE_BYPASS_ENVS:
        return {}
    return {BYPASS_HEADER: _need(ctx.bypass_secret, BYPASS_VARIABLE)}


# ----- the checks: each takes the context, returns a short PASS reason or raises CheckFailedError -----


def api_health(ctx: Context) -> str:
    """The API answers `/health` with 200 and names the environment it believes it is, which is the environment the
    operator meant to check.
    """
    api = _need(ctx.api, ctx.api_var, ctx.address_where)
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
    """The shared-secret guard refuses a request that carries no secret."""
    api = _need(ctx.api, ctx.api_var, ctx.address_where)
    _status(ctx.client.get(f"{api}/metro"), 401, "/metro with no header")
    return "/metro with no header is 401"


def guard_closed_with_wrong_header(ctx: Context) -> str:
    """The guard refuses a request that carries the wrong secret (a fixed value that is not the secret)."""
    api = _need(ctx.api, ctx.api_var, ctx.address_where)
    _status(ctx.client.get(f"{api}/metro", headers={"X-Api-Secret": WRONG_SECRET}), 401, "/metro with a wrong header")
    return "/metro with a wrong header is 401"


def guard_open_with_secret(ctx: Context) -> str:
    """The guard lets a request through with the operator's copy of the real secret, which proves the secret in the
    shell matches the one the API holds.
    """
    api = _need(ctx.api, ctx.api_var, ctx.address_where)
    secret = _need(ctx.secret, "API_SHARED_SECRET")
    _status(ctx.client.get(f"{api}/metro", headers={"X-Api-Secret": secret}), 200, "/metro with the real secret")
    return "/metro with the real secret is 200"


def docs_off(ctx: Context) -> str:
    """The interactive API docs and the OpenAPI document are not served outside local development."""
    api = _need(ctx.api, ctx.api_var, ctx.address_where)
    for path in ("/docs", "/openapi.json"):
        _status(ctx.client.get(f"{api}{path}"), 404, path)
    return "/docs and /openapi.json are 404"


def gate_takes_password(ctx: Context) -> str:
    """The site's password gate accepts the staging password: it answers with a redirect and sets the gate cookie that
    the later page checks carry.
    """
    site = _need(ctx.site, ctx.site_var, ctx.address_where)
    password = _need(ctx.gate_password, "SITE_GATE_PASSWORD")
    response = ctx.client.post(
        f"{site}/gate/enter", data={"password": password, "next": "/"}, headers=_site_headers(ctx)
    )
    _status(response, 303, "POST /gate/enter")
    if GATE_COOKIE not in ctx.client.cookies:
        raise CheckFailedError(f"POST /gate/enter set no {GATE_COOKIE} cookie")
    return f"303 and a {GATE_COOKIE} cookie"


# What a site page must contain to show that the SITE can read the API ([Beta1-CR1-1: site checks pass without the API]). A status of 200 alone is not enough: the home page streams its
# shell before it calls the API, and the status page never throws, so both answer 200 with the API down or with a wrong `API_SHARED_SECRET` on Vercel.
# The markers are fixed text the pages render only with data. The proof tests the operator's copy of the secret against Railway; these check Vercel's copy.
DATA_ACCESS_OK = re.compile(r"API data access</dt>\s*<dd[^>]*>\s*<span[^>]*>ok</span>")
HOME_HAS_DATA = "Showing "  # the "Showing <start> – <end>" line that `CalendarBody` renders only once the API answered


def site_health_page(ctx: Context) -> str:
    """The site's own health page loads and, on staging, reports that the site can read the API (production's page does
    not make that probe).
    """
    site = _need(ctx.site, ctx.site_var, ctx.address_where)
    response = ctx.client.get(f"{site}/health", headers=_site_headers(ctx))
    _status(response, 200, "the site's /health page")
    # Production's page does not make the data probe (it reads "not checked"), so only staging can assert the row; production's data is proved by the home page.
    if ctx.env != "prod" and not DATA_ACCESS_OK.search(response.text):
        raise CheckFailedError("the site's /health page does not report API data access ok")
    return "the site's /health page is 200" + ("" if ctx.env == "prod" else ", API data access ok")


def site_home_page(ctx: Context) -> str:
    """The site's home page loads and shows calendar data, which it only does when the site's copy of the shared secret
    is accepted by the API.
    """
    site = _need(ctx.site, ctx.site_var, ctx.address_where)
    response = ctx.client.get(f"{site}/", headers=_site_headers(ctx))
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
# appends Turnstile's keys (`docs/dev/beta-build-plan.md`, [DEF-8: Automating the promotion and its proofs] part 2). `test_verify_env.py` fails if a name here is not a check.
SECRETS_BY_ENV: Final = {
    "staging": {
        "API_SHARED_SECRET": ["guard open with the secret", "guard closed with a wrong header"],
        "SITE_GATE_PASSWORD": ["gate takes the password"],
        # Vercel's "Protection Bypass for Automation" secret: without it every site request is redirected to Vercel's login, so all three site checks prove it.
        "VERCEL_AUTOMATION_BYPASS_SECRET": ["gate takes the password", "site health page", "site home page"],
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
    """Run one check by name and report it as passed or failed. A check that raises is a failure with a fixed message,
    and its text is never shown, so one broken check neither stops the others nor leaks a value.
    """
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
    # An address is the per-run override if one is set, else the environment's own variable (`scripts/environments.py`), else unset.
    row = ENVIRONMENTS[env]
    api = (environ.get("API_BASE_URL") or "").strip().rstrip("/") or row.api_url(environ)
    site = (environ.get("SITE_URL") or "").strip().rstrip("/") or row.site_url(environ)
    # No redirects followed (a 303 is itself the answer to the gate check), one cookie jar for the whole run so the gate cookie carries to the site pages.
    with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False, transport=transport) as client:
        ctx = Context(
            env,
            api,
            site,
            environ.get("API_SHARED_SECRET") or None,
            environ.get("SITE_GATE_PASSWORD") or None,
            client,
            bypass_secret=environ.get(BYPASS_VARIABLE) or None,
            api_var=f"{row.api_url_var} (or API_BASE_URL)",
            site_var=f"{row.site_url_var} (or SITE_URL)",
        )
        results = [run_check(name, ctx) for name in CHECKS_FOR[env]]
    for result in results:
        say(f"{'PASS' if result.passed else 'FAIL'} {result.name}: {result.reason}")
    failed = [r for r in results if not r.passed]
    say(f"{env}: {len(results) - len(failed)} passed, {len(failed)} failed")
    return EXIT_FAILED if failed else EXIT_OK


def main(argv: list[str], environ: Mapping[str, str] | None = None, hosted_file: Path | None = None) -> int:
    """Command line for `make verify-env`: one argument, the environment name. Anything else is a usage error.

    A plain run (no `environ` given) also reads `apps/api/.env.hosted` for the public addresses, under the shell. A caller that
    supplies its own `environ` gets no file unless it names one in `hosted_file`, so a test never picks up the real file.
    """
    # httpx logs each request line at INFO if logging is configured by something else; keep it quiet whatever the caller did.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if len(argv) != 1:
        print("usage: python -m scripts.verify_env staging|prod")
        return EXIT_USAGE
    use_file = hosted_file if hosted_file is not None else (hosted_addresses.HOSTED_FILE if environ is None else None)
    shell = os.environ if environ is None else environ
    try:
        merged = hosted_addresses.with_hosted_file(shell, use_file) if use_file is not None else shell
    except HostedFileError as refusal:
        print(str(refusal))
        return EXIT_USAGE
    return verify(argv[0], merged, print)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
