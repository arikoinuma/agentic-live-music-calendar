"""The optional file that holds the public addresses `make verify-env` checks, so they need not be exported in the shell each time ([Beta1-D17: One table of environment facts]).

WHAT THIS COVERS
  `scripts/hosted_addresses.py` reads `apps/api/.env.hosted` (gitignored) and lets `make verify-env` take the addresses from it. The file is
  deliberately separate from `apps/api/.env`: the API's settings refuse any key they do not know, so an address in `.env` would stop `make dev`
  from starting. It holds ADDRESSES ONLY: a secret there is refused, because a secret in a file on disk is what `verify_env.py` is built to avoid.

  Four groups: how the file is read; what it may not hold; how it combines with the shell (the shell wins); and how `verify_env.main` uses it.
  Every test writes its own file under `tmp_path`, so none of them reads the real `.env.hosted` of whoever runs the suite.
"""

from pathlib import Path

import pytest

from scripts import hosted_addresses, verify_env
from scripts.hosted_addresses import HostedFileError, read_hosted_file, with_hosted_file

# A value no test expects to see in any message: if it appears in output, a refusal printed what it should only have named.
SENTINEL = "sentinel-value-4c9e1a-do-not-print"


def write(tmp_path: Path, text: str) -> Path:
    """A file with this text in a fresh temporary folder, and its path."""
    path = tmp_path / ".env.hosted"
    path.write_text(text, encoding="utf-8")
    return path


# ----- how the file is read -----


def test_comments_blank_lines_quotes_and_export_are_read_as_one_would_expect(tmp_path: Path) -> None:
    """Proves: the plain `KEY=VALUE` shape works with the habits people bring to such a file (a `#` comment line, a blank line, a
    value in quotes, a leading `export`), and the value comes back without the quotes or surrounding spaces."""
    path = write(
        tmp_path,
        "# staging\n\nSTAGING_SITE_URL=https://site.example.test\n"
        "export STAGING_API_URL = \"https://api.example.test\"\n  SITE_URL='https://other.example.test'\n",
    )
    assert read_hosted_file(path) == {
        "STAGING_SITE_URL": "https://site.example.test",
        "STAGING_API_URL": "https://api.example.test",
        "SITE_URL": "https://other.example.test",
    }


def test_a_missing_file_is_simply_empty(tmp_path: Path) -> None:
    """Proves: no file is the normal case (the shell may hold the addresses instead), not an error."""
    assert read_hosted_file(tmp_path / "nope") == {}


def test_the_default_location_is_beside_the_api_env_file() -> None:
    """Proves: the file is `apps/api/.env.hosted` whatever folder the command runs from (it is found from the module, not from
    the current directory), next to `apps/api/.env`, and its name is covered by that folder's `.env*` ignore rule."""
    assert Path(hosted_addresses.__file__).resolve().parent.parent / ".env.hosted" == hosted_addresses.HOSTED_FILE
    ignore = (hosted_addresses.HOSTED_FILE.parent / ".gitignore").read_text(encoding="utf-8")
    assert ".env*" in ignore.splitlines()


# ----- what it may not hold -----


@pytest.mark.parametrize("key", ["API_SHARED_SECRET", "SITE_GATE_PASSWORD", "STAGING_SITE_URI", "DATABASE_URL"])
def test_anything_but_an_address_is_refused_by_name_never_by_value(tmp_path: Path, key: str) -> None:
    """Proves: a key that is not an address variable (a secret, a typo, or another setting) is refused, the message names the
    KEY and line, and the value never appears in it. Without this the file could become a second place for secrets, or a typo
    would silently leave an address unset."""
    path = write(tmp_path, f"STAGING_SITE_URL=https://site.example.test\n{key}={SENTINEL}\n")
    with pytest.raises(HostedFileError) as refusal:
        read_hosted_file(path)
    assert key in str(refusal.value) and "line 2" in str(refusal.value)
    assert SENTINEL not in str(refusal.value)


def test_a_line_that_is_not_key_equals_value_is_refused_without_quoting_it(tmp_path: Path) -> None:
    """Proves: a line with no `=` (a pasted secret, say) is refused by its line number only, because its text could be the secret."""
    path = write(tmp_path, f"{SENTINEL}\n")
    with pytest.raises(HostedFileError) as refusal:
        read_hosted_file(path)
    assert "line 1" in str(refusal.value)
    assert SENTINEL not in str(refusal.value)


# ----- how it combines with the shell -----


def test_a_variable_in_the_shell_beats_the_file(tmp_path: Path) -> None:
    """Proves: an address exported in the shell wins over the file's, so one run can point somewhere else without editing the file."""
    path = write(tmp_path, "STAGING_SITE_URL=https://from-file.example.test\n")
    merged = with_hosted_file({"STAGING_SITE_URL": "https://from-shell.example.test"}, path)
    assert merged["STAGING_SITE_URL"] == "https://from-shell.example.test"


def test_the_file_fills_what_the_shell_lacks_and_a_blank_shell_value_does_not_hide_it(tmp_path: Path) -> None:
    """Proves: the file supplies an address the shell does not have, and an exported-but-empty variable counts as not set, so it
    cannot mask the file. Everything else in the shell passes through untouched (the secrets stay there)."""
    path = write(
        tmp_path,
        "STAGING_SITE_URL=https://from-file.example.test\nSTAGING_API_URL=https://api-from-file.example.test\n",
    )
    merged = with_hosted_file({"STAGING_SITE_URL": "", "API_SHARED_SECRET": "kept"}, path)
    assert merged["STAGING_SITE_URL"] == "https://from-file.example.test"
    assert merged["STAGING_API_URL"] == "https://api-from-file.example.test"
    assert merged["API_SHARED_SECRET"] == "kept"


# ----- how `verify_env.main` uses it -----


def test_main_hands_verify_the_merged_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Proves: `make verify-env` passes the file's addresses to the checks (the merged mapping reaches `verify`), and the exit
    status is `verify`'s."""
    seen: dict[str, str] = {}

    def fake_verify(env: str, environ: dict[str, str], say: object) -> int:
        seen.update(environ)
        return 0

    monkeypatch.setattr(verify_env, "verify", fake_verify)
    path = write(tmp_path, "STAGING_SITE_URL=https://from-file.example.test\n")
    assert verify_env.main(["staging"], environ={"API_SHARED_SECRET": "s"}, hosted_file=path) == verify_env.EXIT_OK
    assert seen["STAGING_SITE_URL"] == "https://from-file.example.test" and seen["API_SHARED_SECRET"] == "s"


def test_main_stops_with_a_usage_error_on_a_bad_file_and_runs_no_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Proves: a refused file ends the run with exit 2 and a message naming the problem, before any request is made, and the
    value that was refused is not printed."""
    called: list[str] = []

    def fake_verify(*args: object, **kwargs: object) -> int:
        called.append("ran")
        return 0

    monkeypatch.setattr(verify_env, "verify", fake_verify)
    path = write(tmp_path, f"API_SHARED_SECRET={SENTINEL}\n")
    assert verify_env.main(["staging"], environ={}, hosted_file=path) == verify_env.EXIT_USAGE
    out = capsys.readouterr().out
    assert "API_SHARED_SECRET" in out and SENTINEL not in out
    assert called == []


def test_main_leaves_the_file_alone_when_the_caller_supplies_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Proves: a caller that passes its own environment (every test, and any script) never has the real `.env.hosted` of the
    machine mixed in. Only a plain command-line run, with no environment given, reads the file."""
    read: list[Path] = []

    def fake_read(path: Path) -> dict[str, str]:
        read.append(path)
        return {}

    monkeypatch.setattr(hosted_addresses, "read_hosted_file", fake_read)
    monkeypatch.setattr(verify_env, "verify", lambda *args, **kwargs: 0)
    verify_env.main(["staging"], environ={})
    assert read == []
