"""The one definition of which database and service hosts are on this machine ([Beta2-D5: one home for local hosts]).

Several safety checks turn on it: the environment check in `app/config.py`, the hosted worker's start-up rule, and the
scratch and test database helpers that refuse to drop anything remote. It imports nothing from the app, so `config.py`
can use it without building anything, and `app/testing/` is not the home because `app/` may not import from there.
"""

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def is_local_host(host: str | None) -> bool:
    """Whether `host` is this machine. A missing or empty host is not: a malformed URL must not pass a "local only" check."""
    return host in LOCAL_HOSTS
