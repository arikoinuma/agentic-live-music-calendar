"""Tests for the one definition of "a host on this machine" (`app/local_hosts.py`, [Beta2-D5: one home for local hosts]).

Several safety checks depend on it (a scratch or test database must never be a hosted one), so it is pinned here with literal
hosts, and a scan keeps a second copy of the list from appearing.
"""

import ast
from pathlib import Path

import pytest

API = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "::1"])
def test_a_local_host_is_local(host: str) -> None:
    # Proves ([Beta2-T4: one local-host list]): the three spellings of this machine are accepted.
    from app.local_hosts import is_local_host

    assert is_local_host(host)


@pytest.mark.parametrize("host", ["ep-example.neon.tech", "", None, "localhost.example.com"])
def test_anything_else_is_not(host: str | None) -> None:
    # Proves ([Beta2-T4: one local-host list]): a hosted name, a look-alike and a missing host are refused. A missing host must not count as
    # local, or a malformed URL would pass a "local only" safety check.
    from app.local_hosts import is_local_host

    assert not is_local_host(host)


def test_no_other_module_holds_its_own_list_of_local_hosts() -> None:
    # Proves ([Beta2-T4: one local-host list]): one definition. It fails if a module writes its own tuple, list or set containing "127.0.0.1".
    copies = []
    for path in API.rglob("*.py"):
        relative = path.relative_to(API).as_posix()
        if "/tests/" in f"/{relative}" or relative.startswith(".venv") or relative == "app/local_hosts.py":
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Tuple | ast.List | ast.Set) and any(
                isinstance(item, ast.Constant) and item.value == "127.0.0.1" for item in node.elts
            ):
                copies.append(f"{relative}:{node.lineno}")
    assert not copies
