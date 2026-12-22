"""The environment proof: each check, each failure by name, and no secret anywhere in the output ([Beta1-T12: The environment proof], Beta1-D12, [Req-OPS-3: environment proof script]).

WHAT THIS COVERS
  `scripts/verify_env.py` run against `httpx.MockTransport`, a fake server whose faults are switched on one at a time. A correct environment passes every check; each
  fault is reported under the NAME of the check it breaks. The second half is the leak test: sentinel secrets are placed in the environment, and every line the command
  prints, every log record, every result and every exception text is searched for them, including against a server that echoes the request headers back in an error
  page and a transport error whose message carries the URL and the headers. Mutation check M6 prints the secret in an error path and these tests must fail.

WHERE THE EXPECTED VALUES COME FROM
  The check names, status codes and wording are written here from [Beta1-D12: The environment proof]. The addresses and secrets are made-up values that exist only in this file.
"""

import logging
from pathlib import Path
from typing import Any

import httpx
import pytest

from scripts import verify_env
from scripts.verify_env import CHECKS, CHECKS_FOR, EXIT_FAILED, EXIT_OK, EXIT_USAGE, SECRETS_BY_ENV, verify

API = "https://api.example.test"
SITE = "https://site.example.test"
SECRET = "sentinel-secret-9f3a1c-do-not-print"
GATE_PASSWORD = "sentinel-gate-7d2e55-do-not-print"
BYPASS = "sentinel-bypass-5b8c02-do-not-print"
# The one-time value Vercel puts in its login redirect's address; it must never be printed either.
NONCE = "sentinel-nonce-e41d97-do-not-print"
ENVIRON = {
    "API_BASE_URL": API,
    "SITE_URL": SITE,
    "API_SHARED_SECRET": SECRET,
    "SITE_GATE_PASSWORD": GATE_PASSWORD,
    "VERCEL_AUTOMATION_BYPASS_SECRET": BYPASS,
}


class Server:
    """A fake of the API and the site with switchable faults, recording each request it served."""

    def __init__(self, env: str = "staging", **faults: Any) -> None:
        """The environment this fake pretends to be, and the faults to inject; `requests` records everything it was
        sent.
        """
        self.env, self.faults = env, faults
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        """Answer a request the way a correct environment would, unless a fault says otherwise, and remember the
        request.
        """
        self.requests.append(request)
        fault = self.faults
        if "transport_error" in fault:
            raise httpx.ConnectError(
                f"cannot reach {request.url} with headers {dict(request.headers)}", request=request
            )
        if fault.get("echo"):
            # The worst case: an error page that repeats the request, secret header and form body included.
            return httpx.Response(500, text=f"boom {request.url} {dict(request.headers)} {request.content!r}")
        url = str(request.url)
        if url == f"{API}/health":
            return httpx.Response(200, json={"message": "up", "app_env": fault.get("app_env", self.env)})
        if url == f"{API}/metro":
            sent = request.headers.get("x-api-secret")
            if fault.get("guard_open"):
                return httpx.Response(200, json={})
            if sent == SECRET and not fault.get("secret_refused"):
                return httpx.Response(200, json={})
            return httpx.Response(401, json={"detail": "no"})
        if url in (f"{API}/docs", f"{API}/openapi.json"):
            return httpx.Response(200 if fault.get("docs_open") else 404)
        # Vercel Authentication in front of the staging site: a request without the right bypass header is sent to Vercel's login (a 302), never reaching the app.
        # Production's domains are not behind it.
        walled = fault.get("bypass_refused") or request.headers.get("x-vercel-protection-bypass") != BYPASS
        if self.env == "staging" and url.startswith(SITE) and walled:
            return httpx.Response(302, headers={"location": f"https://vercel.com/sso-api?url={url}&nonce={NONCE}"})
        if url == f"{SITE}/gate/enter":
            if fault.get("gate_rejects") or b"password=" + GATE_PASSWORD.encode() not in request.content:
                return httpx.Response(303, headers={"location": "/gate?error=1"})
            return httpx.Response(
                303, headers={"location": "/", "set-cookie": "__Host-gate=ok; Path=/; Secure; HttpOnly"}
            )
        if url in (f"{SITE}/health", f"{SITE}/"):
            if fault.get("site_down"):
                return httpx.Response(503)
            if self.env == "staging" and "__Host-gate=ok" not in request.headers.get("cookie", ""):
                return httpx.Response(303, headers={"location": "/gate"})
            return httpx.Response(200, text=self.page(url))
        return httpx.Response(404)

    def page(self, url: str) -> str:
        """A site page's body: with data, or (fault `site_no_data`) the 200 shell a page serves when it cannot read the API."""
        no_data = self.faults.get("site_no_data")
        if url.endswith("/health"):
            row = "unavailable" if no_data else ("not checked" if self.env == "prod" else "ok")
            return f"<dt>API data access</dt><dd><span>{row}</span></dd>"
        return (
            "<main>skeleton</main>" if no_data else "<p>Showing <!-- -->Mon, Sep 28<!-- --> – <!-- -->Sun, Oct 25</p>"
        )


def run(env: str = "staging", environ: dict[str, str] | None = None, **faults: Any) -> tuple[int, list[str], Server]:
    """Run `verify` against a fake server and return the exit status, the printed lines and the server."""
    server = Server(env, **faults)
    lines: list[str] = []
    status = verify(env, ENVIRON if environ is None else environ, lines.append, transport=httpx.MockTransport(server))
    return status, lines, server


def line_for(lines: list[str], name: str) -> str:
    """The printed line for one check."""
    return next(line for line in lines if f" {name}:" in line)


# ---------------------------------------------------------------------------
# A correct environment, and each failure by name
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("env", ["staging", "prod"])
def test_a_correct_environment_passes_every_check(env: str) -> None:
    """Proves: with a correct fake of each environment every check passes and the exit status is 0. Production skips the gate check (it has no gate) and so runs one fewer."""
    status, lines, _server = run(env)
    assert status == EXIT_OK, lines
    assert sum(line.startswith("PASS ") for line in lines) == len(CHECKS_FOR[env])
    assert not any(line.startswith("FAIL ") for line in lines)
    assert (len(CHECKS_FOR["staging"]) - len(CHECKS_FOR["prod"])) == 1


FAULTS: list[tuple[str, dict[str, Any], str, str]] = [
    ("wrong app_env", {"app_env": "prod"}, "api health", "app_env is 'prod', expected 'staging'"),
    ("an app_env that is not a known name", {"app_env": "x-" + SECRET}, "api health", "an unexpected value"),
    ("the guard open", {"guard_open": True}, "guard closed without a header", "expected 401, got 200"),
    (
        "the guard open (wrong header)",
        {"guard_open": True},
        "guard closed with a wrong header",
        "expected 401, got 200",
    ),
    ("the right secret refused", {"secret_refused": True}, "guard open with the secret", "expected 200, got 401"),
    ("docs open", {"docs_open": True}, "docs off", "expected 404, got 200"),
    ("the site down", {"site_down": True}, "site health page", "expected 200, got 503"),
    # Beta1-CR1-1: a 200 page that cannot read the API (the shell with no data, the data-access row not ok) must fail.
    (
        "the status page cannot read the API",
        {"site_no_data": True},
        "site health page",
        "does not report API data access ok",
    ),
    ("the home page has no data", {"site_no_data": True}, "site home page", "shows no calendar data"),
    (
        "the gate rejecting the password",
        {"gate_rejects": True},
        "gate takes the password",
        "POST /gate/enter set no __Host-gate cookie",
    ),
]


@pytest.mark.parametrize(("label", "faults", "check", "reason"), FAULTS, ids=[f[0] for f in FAULTS])
def test_each_failure_is_reported_under_its_check(label: str, faults: dict[str, Any], check: str, reason: str) -> None:
    """Proves: a fault in the environment fails exactly the check that observes it, by name and with a reason from the fixed vocabulary, and the exit status is 1."""
    status, lines, _server = run(**faults)
    assert status == EXIT_FAILED, label
    assert line_for(lines, check).startswith("FAIL ")
    assert reason in line_for(lines, check)


@pytest.mark.parametrize(
    ("missing", "check"),
    [
        ("API_SHARED_SECRET", "guard open with the secret"),
        ("SITE_GATE_PASSWORD", "gate takes the password"),
        ("VERCEL_AUTOMATION_BYPASS_SECRET", "gate takes the password"),
    ],
)
def test_a_missing_secret_is_a_fail_that_names_the_variable(missing: str, check: str) -> None:
    """Proves: a secret missing from the shell fails the check that needs it, naming the VARIABLE (never a value), instead of crashing or passing; the other checks still run."""
    status, lines, _server = run(environ={k: v for k, v in ENVIRON.items() if k != missing})
    assert status == EXIT_FAILED
    assert f"FAIL {check}: {missing} is not set in the shell" in lines
    assert sum(line.startswith("PASS ") for line in lines) >= 5


def test_an_environment_with_no_address_set_fails_naming_its_variables_and_asks_nothing() -> None:
    """Proves: no address is built in. With neither the per-run override nor the environment's own variable set, the API and
    site checks fail and each names the variable to set (`STAGING_API_URL`, `STAGING_SITE_URL`), and the run sends no request
    at all, so it cannot check a host nobody chose."""
    status, lines, server = run(environ={"API_SHARED_SECRET": SECRET, "SITE_GATE_PASSWORD": GATE_PASSWORD})
    assert status == EXIT_FAILED
    assert "STAGING_API_URL" in line_for(lines, "api health")
    assert "STAGING_SITE_URL" in line_for(lines, "gate takes the password")
    assert server.requests == []


def test_production_names_its_own_variables_not_staging() -> None:
    """Proves: for `prod` the failure names `PROD_API_URL`, never staging's variable, so a missing address is fixed on the right
    environment."""
    status, lines, _server = run("prod", environ={"API_SHARED_SECRET": SECRET, "SITE_URL": SITE})
    assert status == EXIT_FAILED
    assert "PROD_API_URL" in line_for(lines, "api health")
    assert "STAGING" not in line_for(lines, "api health")


def test_the_environments_own_variables_supply_the_addresses() -> None:
    """Proves: with only the environment's variables set (`STAGING_API_URL`, `STAGING_SITE_URL`, which is how the GitHub
    workflow supplies them), every check passes and the requests go to those addresses, a trailing slash included or not."""
    environ = {
        "STAGING_API_URL": API + "/",
        "STAGING_SITE_URL": SITE,
        "API_SHARED_SECRET": SECRET,
        "SITE_GATE_PASSWORD": GATE_PASSWORD,
        "VERCEL_AUTOMATION_BYPASS_SECRET": BYPASS,
    }
    status, _lines, server = run(environ=environ)
    assert status == EXIT_OK
    assert {r.url.host for r in server.requests} == {"api.example.test", "site.example.test"}


def test_a_per_run_override_beats_the_environments_variable() -> None:
    """Proves: `API_BASE_URL` and `SITE_URL` still win for one run (checking a preview, or a second metro), over the variable
    the environment normally uses."""
    environ = {
        **ENVIRON,
        "STAGING_API_URL": "https://wrong.example.test",
        "STAGING_SITE_URL": "https://wrong.example.test",
    }
    status, _lines, server = run(environ=environ)
    assert status == EXIT_OK
    assert all(r.url.host != "wrong.example.test" for r in server.requests)


def test_an_unknown_environment_is_a_usage_error() -> None:
    """Proves: an environment other than staging or prod exits 2 and runs nothing."""
    status, _lines, server = run("dev")
    assert status == EXIT_USAGE and server.requests == []


def test_the_gate_cookie_carries_to_the_site_pages_on_staging() -> None:
    """Proves: on staging the site pages are only reachable with the gate cookie the earlier check obtained (the fake answers 303 without it), so the run really logs in first."""
    status, _lines, server = run()
    assert status == EXIT_OK
    pages = [r for r in server.requests if r.url.path in ("/health", "/") and str(r.url).startswith(SITE)]
    assert pages and all("__Host-gate=ok" in r.headers.get("cookie", "") for r in pages)


def test_the_registry_names_only_checks_that_exist_and_covers_every_secret_variable() -> None:
    """Proves: every check a registered secret points at exists and runs in that environment, and every secret variable the module reads is registered, so a secret added
    later without a proof fails here ([Beta1-D12: The environment proof])."""
    for env, secrets in SECRETS_BY_ENV.items():
        for variable, names in secrets.items():
            assert names, f"{variable} has no proof"
            for name in names:
                assert name in CHECKS and name in CHECKS_FOR[env], (env, variable, name)
    source = Path(verify_env.__file__).read_text(encoding="utf-8")
    for variable in ("API_SHARED_SECRET", "SITE_GATE_PASSWORD", "VERCEL_AUTOMATION_BYPASS_SECRET"):
        assert variable in source and variable in SECRETS_BY_ENV["staging"]
    # Production's domains are not behind Vercel's login, and its secrets are never given to GitHub, so it has no bypass secret.
    assert "VERCEL_AUTOMATION_BYPASS_SECRET" not in SECRETS_BY_ENV["prod"]


# ---------------------------------------------------------------------------
# Vercel Authentication in front of the staging site, and the bypass secret that lets the proof through
# ---------------------------------------------------------------------------


def test_the_bypass_secret_goes_to_the_site_and_never_to_the_api() -> None:
    """Proves: every request to the staging SITE carries the bypass header with the secret, and no request to the API does. The
    API is a different host (Railway), and a secret sent there would be handed to a service it was not made for."""
    status, _lines, server = run()
    assert status == EXIT_OK
    to_site = [r for r in server.requests if str(r.url).startswith(SITE)]
    to_api = [r for r in server.requests if str(r.url).startswith(API)]
    assert to_site and all(r.headers.get("x-vercel-protection-bypass") == BYPASS for r in to_site)
    assert to_api and not any("x-vercel-protection-bypass" in r.headers for r in to_api)


def test_a_missing_bypass_secret_fails_the_three_site_checks_and_sends_nothing_to_the_site() -> None:
    """Proves: without the bypass secret the gate, health-page and home-page checks each FAIL by naming the variable, the API
    checks still pass, and no request reaches the site (it would only be sent to Vercel's login)."""
    environ = {k: v for k, v in ENVIRON.items() if k != "VERCEL_AUTOMATION_BYPASS_SECRET"}
    status, lines, server = run(environ=environ)
    assert status == EXIT_FAILED
    for check in ("gate takes the password", "site health page", "site home page"):
        assert "VERCEL_AUTOMATION_BYPASS_SECRET is not set in the shell" in line_for(lines, check)
    assert sum(line.startswith("PASS ") for line in lines) == 5
    assert not [r for r in server.requests if str(r.url).startswith(SITE)]


def test_a_refused_bypass_secret_says_where_the_redirect_went_and_prints_no_secret() -> None:
    """Proves: when Vercel's login still redirects (a wrong or revoked bypass secret), each site check reports the 302 AND the host
    it was sent to (`vercel.com`), which is what makes the cause obvious. Only the host is printed: not the address, whose query
    holds a one-time nonce, and not any secret."""
    status, lines, _server = run(bypass_refused=True)
    assert status == EXIT_FAILED
    for check in ("gate takes the password", "site health page", "site home page"):
        line = line_for(lines, check)
        assert "got 302" in line and "redirected to vercel.com" in line
    everything = "\n".join(lines)
    assert NONCE not in everything and BYPASS not in everything and "sso-api" not in everything


def test_production_runs_without_a_bypass_secret() -> None:
    """Proves: production's proof needs no bypass secret (its domains are not behind Vercel's login, and its secrets are never
    given to GitHub), so it passes with the variable absent."""
    environ = {k: v for k, v in ENVIRON.items() if k != "VERCEL_AUTOMATION_BYPASS_SECRET"}
    status, lines, _server = run("prod", environ=environ)
    assert status == EXIT_OK, lines


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("https://vercel.com/sso-api?url=x&nonce=" + NONCE, ", redirected to vercel.com"),
        ("https://Example.Test:8443/a/b", ", redirected to example.test"),
        ("/gate?error=1", ", redirected to another page on the same site"),
        ("https://exa mple.test/a", ", redirected to another address"),
        ("https://user:" + SECRET + "@host.example.test/", ", redirected to host.example.test"),
        (None, ""),
    ],
)
def test_the_redirect_note_names_only_a_host(location: str | None, expected: str) -> None:
    """Proves: the note added to an unexpected redirect is a bare host name (lower-cased, no port, no user, path or query), the
    words for a same-site path, or "another address" for anything that does not look like a host, and nothing when there is no
    `location`. A sentinel secret placed in the user part of an address is dropped."""
    headers = {} if location is None else {"location": location}
    note = verify_env._redirect_note(httpx.Response(302, headers=headers))
    assert note == expected
    assert SECRET not in note and NONCE not in note


# ---------------------------------------------------------------------------
# No secret in any outcome
# ---------------------------------------------------------------------------

SCENARIOS: list[tuple[str, str, dict[str, Any]]] = [
    ("all pass (staging)", "staging", {}),
    ("all pass (prod)", "prod", {}),
    ("guard open", "staging", {"guard_open": True}),
    ("secret refused", "staging", {"secret_refused": True}),
    ("gate rejects", "staging", {"gate_rejects": True}),
    ("server echoes the request in a 500 body", "staging", {"echo": True}),
    ("transport error carrying url and headers", "staging", {"transport_error": True}),
    ("app_env echoing a secret", "staging", {"app_env": "x-" + SECRET}),
    ("vercel login refuses the bypass secret", "staging", {"bypass_refused": True}),
]


@pytest.mark.parametrize(("label", "env", "faults"), SCENARIOS, ids=[s[0] for s in SCENARIOS])
def test_no_secret_appears_in_any_outcome(
    label: str, env: str, faults: dict[str, Any], caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    """Proves: whatever the environment does (all fine, each fault, a server that repeats the request back in a 500 page, a transport error whose message holds the URL and
    the headers) neither sentinel secret appears in a printed line, a log record, captured stdout or stderr, or the final summary. Mutation check M6 adds a print of the
    secret to an error path and this test must fail. The sentinels are made-up values that exist only in this file."""
    caplog.set_level(logging.DEBUG)
    _status, lines, _server = run(env, **faults)
    everything = "\n".join(lines) + "\n" + caplog.text + "\n" + "".join(capsys.readouterr())
    for sentinel in (SECRET, GATE_PASSWORD, BYPASS, NONCE):
        assert sentinel not in everything, label
    assert "x-sentinel" not in everything


def test_main_prints_nothing_but_the_check_lines(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Proves: the command-line entry point, given a wrong argument count, prints a usage line and exits 2, and run for real against an unreachable address it prints only
    fixed-vocabulary lines (no URL, no secret)."""
    assert verify_env.main([]) == EXIT_USAGE
    monkeypatch.setenv("API_SHARED_SECRET", SECRET)
    monkeypatch.setenv("API_BASE_URL", "http://127.0.0.1:9")  # nothing listens on the discard port
    monkeypatch.setenv("SITE_URL", "http://127.0.0.1:9")
    assert verify_env.main(["prod"]) == EXIT_FAILED
    printed = capsys.readouterr().out
    assert "could not connect" in printed and SECRET not in printed and "127.0.0.1" not in printed


def test_production_needs_data_on_the_home_page_not_the_status_row() -> None:
    """Proves ([Beta1-CR1-1: site checks pass without the API]): production's status page says "not checked" for the data row, so that row is not asserted there, and its data is proved by the home page; a production site that cannot read the API fails the home-page check."""
    status, lines, _server = run("prod")
    assert status == EXIT_OK, lines
    status, lines, _server = run("prod", site_no_data=True)
    assert status == EXIT_FAILED
    assert line_for(lines, "site home page").startswith("FAIL ")
