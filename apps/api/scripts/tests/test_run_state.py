"""Run state: is a run in progress, and is a scheduled start near ([Beta1-T1: The run-state verdict], [Beta1-T2: The no-deploy buffer from the schedule], Beta1-D7, [Beta1-D16: Where `make promote` gets the cron schedule], [Req-OPS-2: promotion refuses an unsafe moment]).

WHAT THIS COVERS
  `scripts/run_state.py`'s two questions and the places their answers come from. T1 (`judge_run_state`, [Beta1-K1: what a set of run rows means]) is the verdict on a
  set of rows. T2 (the window from the cron expression), the schedule readers and the database reader's safety are
  written around it.

WHERE THE EXPECTED VALUES COME FROM
  Every expected verdict and every edge time is written out in this file by hand from [Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold]'s numbers (30 minutes before a
  scheduled start, 10 minutes of grace after, 3 hours to stale, 10 minutes of recent activity). The tests import the module's
  constants only to place a row on each side of a threshold, never to compute what the answer should be.
"""

import datetime
from typing import Any

import asyncpg  # type: ignore[import-untyped]  # ships no stubs or py.typed
import httpx
import pytest

from scripts import run_state
from scripts.run_state import (
    RECENT_ACTIVITY,
    STALE_AFTER,
    DatabaseRuns,
    FirstSchedule,
    NoRuns,
    NoSchedule,
    RailwayApiSchedule,
    RailwayCliSchedule,
    RunRow,
    RunState,
    WindowState,
    asyncpg_arguments,
    judge_run_state,
    near_scheduled_run,
    parse_cron_list,
)

UTC = datetime.UTC
NOW = datetime.datetime(2026, 12, 22, 14, 0, tzinfo=UTC)  # mid-afternoon: no scheduled start near it


def ago(**kwargs: float) -> datetime.datetime:
    """The instant `kwargs` before NOW (minutes=5, hours=4, ...)."""
    return NOW - datetime.timedelta(**kwargs)


# ---------------------------------------------------------------------------
# T1: the verdict on a set of rows ([Beta1-K1: what a set of run rows means])
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "rows", "expected"),
    [
        ("no rows is idle", [], RunState.IDLE),
        ("an open row 5 minutes old is running", [RunRow(1, ago(minutes=5), None)], RunState.RUNNING),
        ("an open row 4 hours old is stale, not running", [RunRow(1, ago(hours=4), None)], RunState.STALE),
        (
            "a stale open row plus a row finished 9 minutes ago is running (the gap between venues)",
            [RunRow(1, ago(hours=4), None), RunRow(2, ago(minutes=20), ago(minutes=9))],
            RunState.RUNNING,
        ),
        (
            "the same row finished 11 minutes ago leaves only the stale one",
            [RunRow(1, ago(hours=4), None), RunRow(2, ago(minutes=30), ago(minutes=11))],
            RunState.STALE,
        ),
        (
            "a row started 2 minutes ago and already finished is running",
            [RunRow(1, ago(minutes=2), ago(seconds=30))],
            RunState.RUNNING,
        ),
        ("only old finished rows is idle", [RunRow(1, ago(hours=9), ago(hours=8))], RunState.IDLE),
        (
            "a started_at in the future (clock skew) counts as live",
            [RunRow(1, NOW + datetime.timedelta(minutes=3), None)],
            RunState.RUNNING,
        ),
        (
            "an open row just under 3 hours old is still running",
            [RunRow(1, NOW - STALE_AFTER + datetime.timedelta(minutes=1), None)],
            RunState.RUNNING,
        ),
        (
            "an open row just over 3 hours old is stale",
            [RunRow(1, NOW - STALE_AFTER - datetime.timedelta(minutes=1), None)],
            RunState.STALE,
        ),
        (
            "a row finished just over 10 minutes ago is not recent",
            [RunRow(1, ago(hours=1), NOW - RECENT_ACTIVITY - datetime.timedelta(seconds=1))],
            RunState.IDLE,
        ),
    ],
)
def test_judge_run_state(label: str, rows: list[RunRow], expected: RunState) -> None:
    """Proves: each situation in [Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold] and [Beta1-F6: A run is many rows, so "no open row" is not "idle"] gets its verdict: an open young row, or any row touched in the last 10
    minutes, is RUNNING; only open rows older than 3 hours is STALE (reported, not blocking); otherwise IDLE. `label` names the
    case in a failure. The gap between two venues (nothing open, one finished 9 minutes ago) is the case a plain
    "is any row open" check gets wrong."""
    assert judge_run_state(rows, NOW).state is expected, label


def test_judge_run_state_unreadable_rows_are_unknown() -> None:
    """Proves: `None` (the source could not read `agent_run`) is UNKNOWN and never IDLE, so "cannot tell" refuses
    ([Req-OPS-2: promotion refuses an unsafe moment]). Mutation check M2 makes it IDLE and this test must fail."""
    assert judge_run_state(None, NOW).state is RunState.UNKNOWN


def test_judge_run_state_naive_datetime_raises() -> None:
    """Proves: a row time without a zone is an error, not a quiet comparison against the wrong clock (Python refuses to
    subtract a naive time from an aware one; the test pins that this stays true of the verdict)."""
    naive = datetime.datetime(2026, 12, 22, 13, 55)  # noqa: DTZ001 - naive on purpose
    with pytest.raises(TypeError):
        judge_run_state([RunRow(1, naive, None)], NOW)


# ---------------------------------------------------------------------------
# T2: the window around a scheduled start, from the cron expression alone
# ---------------------------------------------------------------------------


def at(hour: int, minute: int, second: int = 0, *, day: int = 22) -> datetime.datetime:
    """A moment on December 22, 2026, UTC, at this clock time."""
    return datetime.datetime(2026, 12, day, hour, minute, second, tzinfo=UTC)


@pytest.mark.parametrize(
    ("schedule", "now", "expected"),
    [
        # `0 10 * * *`, edges written by hand from [Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold]: 30 minutes before, 10 minutes after.
        ("0 10 * * *", at(9, 29, 59), WindowState.CLEAR),
        ("0 10 * * *", at(9, 30, 0), WindowState.BLOCKED),
        ("0 10 * * *", at(10, 0, 0), WindowState.BLOCKED),
        ("0 10 * * *", at(10, 9, 59), WindowState.BLOCKED),
        ("0 10 * * *", at(10, 10, 0), WindowState.CLEAR),
        ("0 10 * * *", at(14, 0), WindowState.CLEAR),
        ("0 10 * * *", at(0, 0), WindowState.CLEAR),
        # A different expression moves every edge with it.
        ("30 3 * * *", at(2, 59, 59), WindowState.CLEAR),
        ("30 3 * * *", at(3, 0, 0), WindowState.BLOCKED),
        ("30 3 * * *", at(3, 39, 59), WindowState.BLOCKED),
        ("30 3 * * *", at(3, 40, 0), WindowState.CLEAR),
        ("30 3 * * *", at(9, 30, 0), WindowState.CLEAR),  # the old 10:00 buffer no longer applies
        # Two starts a day buffer both.
        ("0 10,22 * * *", at(21, 30, 0), WindowState.BLOCKED),
        ("0 10,22 * * *", at(22, 5, 0), WindowState.BLOCKED),
        ("0 10,22 * * *", at(9, 45, 0), WindowState.BLOCKED),
        ("0 10,22 * * *", at(16, 0, 0), WindowState.CLEAR),
        # The buffer crosses midnight.
        ("0 0 * * *", at(23, 45, 0), WindowState.BLOCKED),
        ("0 0 * * *", at(0, 5, 0, day=23), WindowState.BLOCKED),
    ],
)
def test_near_scheduled_run(schedule: str, now: datetime.datetime, expected: WindowState) -> None:
    """Proves: the no-deploy window is 30 minutes before and 10 minutes after each scheduled start, computed from whatever
    expression the schedule holds (never from a fixed clock time), with the edges where [Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold] puts them: 30 minutes exactly
    is blocked and 30 minutes and 1 second is not; 10 minutes exactly after a start is clear."""
    assert near_scheduled_run(now, schedule).state is expected


def test_near_scheduled_run_converts_the_callers_zone_to_utc() -> None:
    """Proves: a time given in Minneapolis's zone is read as the same instant in UTC, so a local clock cannot shift the window.
    03:45 Central (UTC-6 in December) is 09:45 UTC, 15 minutes before a `0 10 * * *` start."""
    central = datetime.timezone(datetime.timedelta(hours=-6))
    assert (
        near_scheduled_run(datetime.datetime(2026, 12, 22, 3, 45, tzinfo=central), "0 10 * * *").state
        is WindowState.BLOCKED
    )
    assert (
        near_scheduled_run(datetime.datetime(2026, 12, 22, 8, 0, tzinfo=central), "0 10 * * *").state
        is WindowState.CLEAR
    )


def test_near_scheduled_run_unknown_schedule_is_unknown() -> None:
    """Proves: no schedule, or one that is not a cron expression, is UNKNOWN (refused unless overridden), the same fail-closed rule as
    an unreadable `agent_run`."""
    assert near_scheduled_run(NOW, None).state is WindowState.UNKNOWN
    assert near_scheduled_run(NOW, "not a schedule").state is WindowState.UNKNOWN


def test_near_scheduled_run_needs_an_aware_time() -> None:
    """Proves: a naive `now` raises instead of being read as UTC by accident."""
    with pytest.raises(ValueError, match="timezone"):
        near_scheduled_run(datetime.datetime(2026, 12, 22, 9, 0), "0 10 * * *")  # noqa: DTZ001 - naive on purpose


# ---------------------------------------------------------------------------
# The schedule readers
# ---------------------------------------------------------------------------

# Taken from the real output Ari pasted on December 21, 2026 (Beta1-L2): the schedule line, then runs.
CRON_LIST = """Service: worker-prod
Schedule: 0 10 * * * (at 10:00)
Recent runs:
  2026-12-21 10:00 EXITED
"""


def test_parse_cron_list_reads_the_expression_from_the_real_output_shape() -> None:
    """Proves: the expression is the five fields after `Schedule:`, with the CLI's `(at 10:00)` commentary left off, and
    output with no schedule line, or an invalid one, is None."""
    assert parse_cron_list(CRON_LIST) == "0 10 * * *"
    assert parse_cron_list("Schedule: */15 * * * *") == "*/15 * * * *"
    assert parse_cron_list("no schedule here") is None
    assert parse_cron_list("Schedule: not a cron line at all") is None


def test_railway_cli_schedule_runs_the_documented_command_and_fails_closed() -> None:
    """Proves: the CLI source runs `railway cron list -s worker-prod -e production`, returns its expression, and returns None when the CLI exits non-zero."""
    calls: list[list[str]] = []

    def ok(argv: list[str]) -> tuple[int, str]:
        """A Railway CLI that succeeds and prints the cron list; records its command."""
        calls.append(argv)
        return 0, CRON_LIST

    assert RailwayCliSchedule(ok).read() == "0 10 * * *"
    assert calls == [["railway", "cron", "list", "-s", "worker-prod", "-e", "production"]]
    assert RailwayCliSchedule(lambda argv: (1, CRON_LIST)).read() is None


def test_railway_api_schedule_reads_the_matching_service_and_never_leaks_the_token() -> None:
    """Proves: the API source sends the token as a bearer header, picks `worker-prod` in `production` out of the response, and
    returns None for no token, a non-200 reply, a different shape, or a transport error, all without ever putting the token
    in what it returns. The response shape is written here from Railway's public schema and is UNVERIFIED ([Beta1-U10: The production cron schedule can be read by a command])."""
    body = {
        "data": {
            "project": {
                "environments": {
                    "edges": [
                        {
                            "node": {
                                "name": "staging",
                                "serviceInstances": {
                                    "edges": [{"node": {"serviceName": "worker", "cronSchedule": "0 5 * * *"}}]
                                },
                            }
                        },
                        {
                            "node": {
                                "name": "production",
                                "serviceInstances": {
                                    "edges": [{"node": {"serviceName": "worker-prod", "cronSchedule": "0 10 * * *"}}]
                                },
                            }
                        },
                    ]
                }
            }
        }
    }
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        """A Railway API that answers with the canned body; records each request."""
        seen.append(request)
        return httpx.Response(200, json=body)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert RailwayApiSchedule("sentinel-token", "proj", client).read() == "0 10 * * *"
    assert seen[0].headers["authorization"] == "Bearer sentinel-token"
    assert RailwayApiSchedule(None, "proj", client).read() is None
    assert RailwayApiSchedule("sentinel-token", None, client).read() is None
    for response in (
        httpx.Response(500, json={}),
        httpx.Response(200, json={"data": None}),
        httpx.Response(200, text="not json"),
    ):
        failing = httpx.Client(transport=httpx.MockTransport(lambda request, r=response: r))
        assert RailwayApiSchedule("sentinel-token", "proj", failing).read() is None

    def boom(request: httpx.Request) -> httpx.Response:
        """A Railway API that cannot be reached; its error text contains an address."""
        raise httpx.ConnectError("could not reach https://backboard.railway.com", request=request)

    assert (
        RailwayApiSchedule("sentinel-token", "proj", httpx.Client(transport=httpx.MockTransport(boom))).read() is None
    )


def test_first_schedule_takes_the_first_answer_and_no_schedule_is_none() -> None:
    """Proves: sources are tried in order and the first expression wins (CLI before API), and with none answering the result is None."""

    class Fixed:
        """A schedule source that always gives the same answer."""

        def __init__(self, value: str | None) -> None:
            """The expression this source returns (or None)."""
            self.value = value

        def read(self) -> str | None:
            """Give the fixed answer."""
            return self.value

    assert FirstSchedule(Fixed(None), Fixed("0 10 * * *"), Fixed("0 11 * * *")).read() == "0 10 * * *"
    assert FirstSchedule(Fixed(None), NoSchedule()).read() is None


# ---------------------------------------------------------------------------
# The row readers
# ---------------------------------------------------------------------------


def test_asyncpg_arguments_removes_what_asyncpg_refuses() -> None:
    """Proves: a string copied from Neon's page (`?sslmode=require&channel_binding=require`) becomes a plain DSN plus an ssl mode
    for asyncpg, other parameters are kept, and a SQLAlchemy `+asyncpg` suffix is dropped. Expected strings are written here."""
    dsn, ssl = asyncpg_arguments("postgresql://reader:pw@ep-x.neon.tech/neondb?sslmode=require&channel_binding=require")
    assert dsn == "postgresql://reader:pw@ep-x.neon.tech/neondb"
    assert ssl == "require"
    dsn, ssl = asyncpg_arguments("postgresql+asyncpg://u:p@h/db?application_name=promote")
    assert (dsn, ssl) == ("postgresql://u:p@h/db?application_name=promote", None)


def test_no_runs_is_unreadable() -> None:
    """Proves: the default source with nothing configured is unreadable (fail closed) and says which variable is missing."""
    reading = NoRuns().read(NOW)
    assert reading.rows is None and reading.problem is not None and "PROMOTE_RUNS_DATABASE_URL" in reading.problem
    assert DatabaseRuns(None).read(NOW).rows is None


def test_database_runs_maps_records_and_asks_for_the_right_window(monkeypatch: pytest.MonkeyPatch) -> None:
    """Proves: the reader turns records into `RunRow`s, passes the connection string split into a plain DSN and an ssl mode,
    queries from `now` minus the stale threshold plus the activity window (so every row that could matter is fetched), and closes the connection."""
    calls: dict[str, Any] = {}

    class FakeConnection:
        """A database connection that holds one open run and records what it was asked."""

        async def fetch(self, query: str, since: datetime.datetime) -> list[dict[str, Any]]:
            """Record the query and the `since` bound, and return one open run started three minutes ago."""
            calls["query"], calls["since"] = query, since
            return [{"id": 7, "started_at": ago(minutes=3), "finished_at": None}]

        async def close(self) -> None:
            """Record that the connection was closed."""
            calls["closed"] = True

    async def fake_connect(dsn: str, **kwargs: Any) -> FakeConnection:
        """Stand in for `asyncpg.connect`: record the connection string and options, and return the fake connection."""
        calls["dsn"], calls["kwargs"] = dsn, kwargs
        return FakeConnection()

    monkeypatch.setattr(run_state.asyncpg, "connect", fake_connect)
    reading = DatabaseRuns("postgresql://r:pw@h/db?sslmode=require&channel_binding=require").read(NOW)
    assert reading.rows == [RunRow(7, ago(minutes=3), None)]
    assert calls["dsn"] == "postgresql://r:pw@h/db" and calls["kwargs"]["ssl"] == "require"
    assert calls["since"] == NOW - STALE_AFTER - RECENT_ACTIVITY
    assert "finished_at IS NULL" in calls["query"] and calls["closed"] is True


@pytest.mark.parametrize(
    "failure",
    [
        OSError("cannot reach postgresql://reader:sentinel-password@host/db"),
        asyncpg.InvalidPasswordError("password authentication failed for user reader"),
        ValueError("bad dsn sentinel-password"),
    ],
    ids=["unreachable", "refused role", "malformed"],
)
def test_database_runs_failure_is_unreadable_and_never_prints_the_string(
    monkeypatch: pytest.MonkeyPatch, failure: Exception
) -> None:
    """Proves: a connection that fails, whatever the reason, gives an unreadable result whose problem line names the exception's CLASS and
    never the connection string, its password or the exception's own text (asyncpg's messages carry user names, and a
    connection error can carry the whole URL)."""

    async def broken(dsn: str, **kwargs: Any) -> None:
        """A connect that fails with the error the test chose."""
        raise failure

    monkeypatch.setattr(run_state.asyncpg, "connect", broken)
    reading = DatabaseRuns("postgresql://reader:sentinel-password@host/db").read(NOW)
    assert reading.rows is None
    assert (
        reading.problem is not None and "sentinel-password" not in reading.problem and "reader" not in reading.problem
    )
