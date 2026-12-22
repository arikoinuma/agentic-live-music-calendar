"""The optional file of public addresses that `make verify-env` reads, so they need not be exported in the shell every time ([Beta1-D17: One table of environment facts]).

WHAT IT IS
  `apps/api/.env.hosted` (gitignored; `apps/api/.env.hosted.example` is the template) holds lines of `KEY=VALUE`: the addresses of the hosted site and API
  (`STAGING_SITE_URL`, `STAGING_API_URL`, `PROD_SITE_URL`, `PROD_API_URL`, and the per-run overrides `API_BASE_URL` and `SITE_URL`). `verify_env.main` merges it
  under the shell, so a variable exported in the shell wins, and an empty one does not hide the file's value.

WHY A SEPARATE FILE, NOT `apps/api/.env`
  The API's settings refuse any key they do not know, so an address in `.env` would stop `make dev` from starting. This file is not read by the API, the worker
  or the site, only by this command.

WHY ADDRESSES ONLY
  A secret in a file on disk is what `verify_env.py` is built to avoid (it reads the secrets from the shell, one command at a time, from the password manager).
  So a key that is not an address variable is refused, whether it is a secret or a typo, and the message names the KEY and the line, never the value. A line that
  is not `KEY=VALUE` is refused by its line number alone, since its text could be a pasted secret.

HOW TO READ IT
  `read_hosted_file` parses one file; `with_hosted_file` lays it under an environment mapping. Both take their path as an argument, and the default is found from
  this module, not from the current directory, so `make verify-env` works from any folder.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Final

from scripts.environments import ADDRESS_VARIABLES

# `apps/api/.env.hosted`, found from this module so the current directory does not matter.
HOSTED_FILE: Final = Path(__file__).resolve().parent.parent / ".env.hosted"

# The per-run overrides `verify_env.py` also understands, which the file may hold too.
OVERRIDE_VARIABLES: Final = frozenset({"API_BASE_URL", "SITE_URL"})

ALLOWED: Final = ADDRESS_VARIABLES | OVERRIDE_VARIABLES


class HostedFileError(Exception):
    """The file cannot be used. The message names a line and a key, never a value."""


def _unquoted(value: str) -> str:
    """A value without one pair of matching quotes around it."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def read_hosted_file(path: Path) -> dict[str, str]:
    """The `KEY=VALUE` lines of the file as a dictionary; an absent file is empty. Blank lines and `#` comments are skipped, a
    leading `export ` and one pair of quotes around a value are allowed. Anything that is not an address variable, or not
    `KEY=VALUE`, raises `HostedFileError` (by line and key only).
    """
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = line.removeprefix("export ").lstrip()
        key, separator, value = line.partition("=")
        if not separator:
            raise HostedFileError(f"{path.name} line {number} is not KEY=VALUE")
        key = key.strip()
        if key not in ALLOWED:
            raise HostedFileError(
                f"{path.name} line {number}: {key} is not an address variable. This file holds addresses only "
                f"(a secret goes in the shell, never in a file); the allowed names are {', '.join(sorted(ALLOWED))}"
            )
        values[key] = _unquoted(value.strip())
    return values


def with_hosted_file(environ: Mapping[str, str], path: Path = HOSTED_FILE) -> dict[str, str]:
    """`environ` with the file's addresses laid under it: a non-empty shell value wins, and an empty or missing one lets the
    file's value show through. Everything else in `environ` is passed on unchanged.
    """
    merged = dict(read_hosted_file(path))
    merged.update({key: value for key, value in environ.items() if value or key not in merged})
    return merged
