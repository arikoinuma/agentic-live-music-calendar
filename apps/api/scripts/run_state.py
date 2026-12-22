"""Is a worker run in progress, and is a scheduled one about to start? The two questions `make promote` asks before it moves production ([Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold], [Beta1-D6: Source of "a run is in progress"], [Beta1-D16: Where `make promote` gets the cron schedule], [Req-OPS-2: promotion refuses an unsafe moment]).

HOW TO READ IT, top to bottom:
  1. The numbers (`STALE_AFTER`, `RECENT_ACTIVITY`, `BEFORE_START`, `AFTER_START_GRACE`): provisional, until the pre-Drop-B whole-set run measures real ones.
  2. `judge_run_state` ([Beta1-K1: what a set of run rows means]): turns the rows the database holds into RUNNING, STALE, IDLE or UNKNOWN.
  3. `near_scheduled_run`: from the cron expression alone, is a scheduled start too close in either direction? No fixed clock time is written
     anywhere: the buffer moves with the schedule, so changing the schedule in Railway changes the window with no code change.
  4. The sources: where the cron expression comes from (`RailwayCliSchedule`, `RailwayApiSchedule`, `NoSchedule`) and where the rows come
     from (`DatabaseRuns`, `NoRuns`). Each is a small class behind a Protocol, so `scripts/promote.py` and its tests run on fakes.

THE RULE BOTH QUESTIONS SHARE: "cannot tell" is never "fine". A schedule that cannot be read and rows that cannot be read are each a
refusal, which only `RUN_CHECKED=1` (the operator saying "I looked") overrides, and `promote` says when it was used.

WHY THE DATABASE, NOT RAILWAY'S VIEW: `railway cron list` shows a scheduled run, but a manual laptop run (`make worker-hosted`) is not a Railway
execution at all ([Beta1-F5: `railway cron list` cannot see a manual run]), and the point of the check is to refuse during that too. The worker writes one
`agent_run` row per venue, the first when the venue starts and `finished_at` when it ends, so the table sees both kinds. A one-venue-at-a-time
run leaves a gap between two venues in which no row is open ([Beta1-F6: A run is many rows, so "no open row" is not "idle"]), which is why "recent activity" counts as running.

docs/dev/implementations/beta/beta1-release-tooling.md, Beta1-D7, Beta1-D16, Beta1-K1, Beta1-F5, Beta1-F6.
"""

import asyncio
import datetime
import enum
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import asyncpg  # type: ignore[import-untyped]  # ships no stubs or py.typed
import httpx
from croniter import croniter

from scripts.environments import ENVIRONMENTS

# The schedule that matters to `make promote` is production's worker, so its service and Railway environment come from the shared table ([Beta1-D17: One table of environment facts]).
PRODUCTION = ENVIRONMENTS["prod"]

# ---------------------------------------------------------------------------
# The time thresholds that decide running, stale and too close to a start ([Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold]). Provisional: the pre-Drop-B whole-set run replaces them with measured ones.
# ---------------------------------------------------------------------------

# An open `agent_run` row older than this is a crashed run, not a live one: reported, never blocking.
STALE_AFTER = datetime.timedelta(hours=3)
# Any row that started or finished this recently means a run is in progress, even with no row open: between two venues nothing is open.
RECENT_ACTIVITY = datetime.timedelta(minutes=10)
# Refuse when a scheduled start is this close or closer: a deploy needs room to finish before the worker boots.
BEFORE_START = datetime.timedelta(minutes=30)
# Refuse for this long after a scheduled start: the container needs time to boot and write its first row, and until it
# does the database looks idle.
AFTER_START_GRACE = datetime.timedelta(minutes=10)


# ---------------------------------------------------------------------------
# The rows, and their meaning ([Beta1-K1: what a set of run rows means])
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RunRow:
    """The three columns of one `agent_run` row that the verdict needs."""

    run_id: int
    started_at: datetime.datetime
    finished_at: datetime.datetime | None  # None while the venue's run is in progress


class RunState(enum.Enum):
    """What the database says about the worker: running, stale, idle, or unknown because it could not be read. The
    comment beside each member says what `make promote` does about it.
    """

    RUNNING = "running"  # a run is in progress: refuse
    STALE = "stale"  # only open rows older than STALE_AFTER: warn and continue
    IDLE = "idle"  # nothing is happening: go on
    UNKNOWN = "unknown"  # the rows could not be read: refuse, unless the operator overrides


@dataclass(frozen=True)
class RunVerdict:
    """The judgement on a set of run rows: a state and one line of reason for the operator (never a connection string)."""

    state: RunState
    reason: str  # one line for the operator, never a connection string


def judge_run_state(
    rows: Sequence[RunRow] | None,
    now: datetime.datetime,
    stale_after: datetime.timedelta = STALE_AFTER,
    recent: datetime.timedelta = RECENT_ACTIVITY,
) -> RunVerdict:
    """What a set of `agent_run` rows says about whether a run is in progress. `rows` is None when the database could not be read."""
    # An open row is NOT the whole signal ([Beta1-K1: what a set of run rows means]). A run is one row per venue, written one after another, so between two
    # venues no row is open ([Beta1-F6: A run is many rows, so "no open row" is not "idle"]), and a crashed run leaves an open row forever, so an old open row is not a run either.
    # The verdict is therefore: RUNNING if an open row is younger than STALE_AFTER, or if ANY row started or finished within
    # RECENT_ACTIVITY; STALE if the only open rows are older (reported, does not block); IDLE otherwise; and UNKNOWN when the
    # rows could not be read at all (rows is None), which the caller refuses on, because "cannot tell" must never read as
    # "idle" ([Req-OPS-2: promotion refuses an unsafe moment], [Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold]). The likeliest ways to get it wrong are checking only `finished_at is None` (misses the
    # gap between venues), returning IDLE for None, and reading a future `started_at` as a negative age.
    if rows is None:
        return RunVerdict(RunState.UNKNOWN, "agent_run could not be read")
    open_rows = [r for r in rows if r.finished_at is None]
    live = [r for r in open_rows if now - r.started_at <= stale_after]
    if live:
        return RunVerdict(RunState.RUNNING, f"run {live[0].run_id} is open")
    newest = max((max(r.started_at, r.finished_at or r.started_at) for r in rows), default=None)
    if newest is not None and now - newest <= recent:
        return RunVerdict(RunState.RUNNING, "a venue's row started or finished a moment ago")
    if open_rows:
        return RunVerdict(RunState.STALE, f"{len(open_rows)} open row(s) older than {stale_after}")
    return RunVerdict(RunState.IDLE, "no open rows and no recent activity")


# ---------------------------------------------------------------------------
# The scheduled-start window ([Beta1-D7: The no-deploy buffer, the start-up grace and the stale threshold]), from the cron expression alone
# ---------------------------------------------------------------------------


class WindowState(enum.Enum):
    """Whether the moment is close to a scheduled worker start: clear, blocked, or unknown because there is no usable
    schedule.
    """

    CLEAR = "clear"  # no scheduled start is near: go on to the database check
    BLOCKED = "blocked"  # too close to a scheduled start: refuse
    UNKNOWN = "unknown"  # no usable schedule: refuse, unless the operator overrides


@dataclass(frozen=True)
class WindowVerdict:
    """The judgement on the clock against the schedule: a state and one line of reason for the operator."""

    state: WindowState
    reason: str


def near_scheduled_run(
    now: datetime.datetime,
    schedule: str | None,
    before: datetime.timedelta = BEFORE_START,
    after: datetime.timedelta = AFTER_START_GRACE,
) -> WindowVerdict:
    """Is `now` within `before` of the next scheduled start, or within `after` of the latest one? `schedule` is a cron expression (UTC), or None.

    Edges, for `0 10 * * *`: 09:29:59 clear (the start is 30 minutes and 1 second away), 09:30:00 blocked, 10:00:00 blocked, 10:09:59 blocked, 10:10:00 clear.
    """
    if now.tzinfo is None:
        raise ValueError("near_scheduled_run needs a timezone-aware time")
    if schedule is None:
        return WindowVerdict(WindowState.UNKNOWN, "the cron schedule could not be read")
    if not croniter.is_valid(schedule):
        return WindowVerdict(WindowState.UNKNOWN, f"the cron schedule {schedule!r} is not a valid expression")
    utc = now.astimezone(datetime.UTC)
    # The first start strictly after now, and the one before it: the latest start at or before now. Taken this way, a `now`
    # that falls exactly on a start counts that start as the previous one, which is what makes 10:00:00 blocked.
    upcoming = croniter(schedule, utc).get_next(datetime.datetime)
    previous = croniter(schedule, upcoming).get_prev(datetime.datetime)
    if upcoming - utc <= before:
        return WindowVerdict(
            WindowState.BLOCKED, f"a scheduled run starts at {upcoming:%H:%M} UTC, {_minutes(upcoming - utc)} from now"
        )
    if utc - previous < after:
        return WindowVerdict(
            WindowState.BLOCKED,
            f"a scheduled run started at {previous:%H:%M} UTC, {_minutes(utc - previous)} ago (the worker is still starting)",
        )
    return WindowVerdict(WindowState.CLEAR, f"the next scheduled start is {upcoming:%H:%M} UTC")


def _minutes(delta: datetime.timedelta) -> str:
    """A duration as whole minutes for a message to the operator (`12 min`)."""
    return f"{int(delta.total_seconds() // 60)} min"


# ---------------------------------------------------------------------------
# Where the cron expression comes from ([Beta1-D16: Where `make promote` gets the cron schedule]): live, never a recorded copy
# ---------------------------------------------------------------------------


class ScheduleSource(Protocol):
    """Reads the worker's cron expression from where Railway holds it. Returns None when it cannot."""

    # The cron expression this source knows (five fields), or None when it cannot say.
    def read(self) -> str | None: ...


# `railway cron list` prints a line like `Schedule: 0 10 * * * (at 10:00)` (seen on production, Beta1-L2). The expression is
# the five fields after `Schedule:`; whatever the CLI adds in brackets after it is not part of it.
_SCHEDULE_LINE = re.compile(r"Schedule:\s*(\S+\s+\S+\s+\S+\s+\S+\s+\S+)")


def parse_cron_list(output: str) -> str | None:
    """The cron expression in `railway cron list`'s output, or None when there is none or it is not a valid expression."""
    match = _SCHEDULE_LINE.search(output)
    if match is None:
        return None
    expression = " ".join(match.group(1).split())
    return expression if croniter.is_valid(expression) else None


class RailwayCliSchedule:
    """Reads the schedule from the Railway CLI: `railway cron list -s worker-prod -e production` ([Beta1-D16: Where `make promote` gets the cron schedule], first choice)."""

    def __init__(
        self,
        run: Callable[[list[str]], tuple[int, str]],
        service: str = PRODUCTION.worker_service,
        environment: str = PRODUCTION.railway_environment,
    ) -> None:
        """`run` is the function that executes the Railway CLI and returns its exit status and output; it is injected so
        tests need no CLI. The service and environment default to production's worker.
        """
        self._run = run  # argv -> (exit status, what it printed); injected so tests need no Railway CLI
        self._argv = ["railway", "cron", "list", "-s", service, "-e", environment]

    def read(self) -> str | None:
        """Run `railway cron list` and return the schedule it prints, or None when the CLI failed or printed none."""
        status, output = self._run(self._argv)
        return parse_cron_list(output) if status == 0 else None


class RailwayApiSchedule:
    """Reads the schedule from Railway's GraphQL API with a token from the laptop's environment ([Beta1-D16: Where `make promote` gets the cron schedule], second choice).

    UNVERIFIED against the real API ([Beta1-U10: The production cron schedule can be read by a command]): the query below is written from Railway's public schema, and the CLI
    (`RailwayCliSchedule`) is what actually ran on production, so this class is the fallback that is only exercised if the
    CLI stops printing the expression. Any surprise (an HTTP error, a different shape) returns None, which refuses. The token is
    sent in one header and never printed; `str(exc)` of an HTTP error can carry the URL, so nothing from one is shown either.
    """

    URL = "https://backboard.railway.com/graphql/v2"
    QUERY = "query($id: String!) { project(id: $id) { environments { edges { node { name serviceInstances { edges { node { serviceName cronSchedule } } } } } } } }"

    def __init__(
        self,
        token: str | None,
        project_id: str | None,
        client: httpx.Client | None = None,
        service: str = PRODUCTION.worker_service,
        environment: str = PRODUCTION.railway_environment,
    ) -> None:
        """The token and project id come from the laptop's environment and are None when unset; `client` is injected so
        tests send no request. The service and environment default to production's worker.
        """
        self._token, self._project_id, self._client = token, project_id, client
        self._service, self._environment = service, environment

    def read(self) -> str | None:
        """Ask Railway's GraphQL API for the worker service's cron schedule and return it, or None on a missing token or
        project, a failed request, or a response without that service. The token is never put in a message.
        """
        if not self._token or not self._project_id:
            return None
        client = self._client or httpx.Client(timeout=10)
        try:
            response = client.post(
                self.URL,
                json={"query": self.QUERY, "variables": {"id": self._project_id}},
                headers={"Authorization": f"Bearer {self._token}"},
            )
            data = response.json()
            if response.status_code != 200:
                return None
            for env_edge in data["data"]["project"]["environments"]["edges"]:
                if env_edge["node"]["name"] != self._environment:
                    continue
                for svc_edge in env_edge["node"]["serviceInstances"]["edges"]:
                    if svc_edge["node"]["serviceName"] == self._service:
                        value = svc_edge["node"]["cronSchedule"]
                        return value if isinstance(value, str) and croniter.is_valid(value) else None
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return None
        return None


class NoSchedule:
    """The fail-closed default: no source, so the schedule is unknown."""

    def read(self) -> str | None:
        """Always None: no source configured, so `make promote` refuses (or needs the override)."""
        return None


class FirstSchedule:
    """Tries each source in order and returns the first expression one of them gives."""

    def __init__(self, *sources: ScheduleSource) -> None:
        """The sources to try, in order of preference."""
        self._sources = sources

    def read(self) -> str | None:
        """Ask each source in turn and return the first expression given, or None when none has one."""
        for source in self._sources:
            expression = source.read()
            if expression is not None:
                return expression
        return None


# ---------------------------------------------------------------------------
# Where the rows come from ([Beta1-D6: Source of "a run is in progress"])
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RunReading:
    """What a source found: the rows (None when it could not read) and, then, a hint at why that is safe to print."""

    rows: list[RunRow] | None
    problem: str | None = None


class RunSource(Protocol):
    """Reads the `agent_run` rows that are open or were touched recently."""

    # Read the recent `agent_run` rows as of `now`; the reading says why when it could not.
    def read(self, now: datetime.datetime) -> RunReading: ...


class NoRuns:
    """The fail-closed default: no source configured, so the rows are unreadable."""

    def read(self, now: datetime.datetime) -> RunReading:
        """Always unreadable, with the reason: `PROMOTE_RUNS_DATABASE_URL` is not set."""
        return RunReading(None, "PROMOTE_RUNS_DATABASE_URL is not set")


def asyncpg_arguments(dsn: str) -> tuple[str, str | None]:
    """A Neon connection string, made acceptable to raw asyncpg: `(dsn without the two parameters, ssl mode or None)`.

    Neon's copied string ends `?sslmode=require&channel_binding=require`. asyncpg refuses `channel_binding` (it would pass it to the
    server as a setting) and takes SSL as an argument, the same trap `apps/api/AGENTS.md` records for `DATABASE_URL`. Both are removed here and the
    mode is returned separately. A `+asyncpg` driver suffix, which SQLAlchemy URLs carry, is also dropped.
    """
    parts = urlsplit(dsn)
    kept: list[tuple[str, str]] = []
    ssl: str | None = None
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key == "sslmode":
            ssl = value
        elif key != "channel_binding":
            kept.append((key, value))
    scheme = parts.scheme.split("+", 1)[0]
    return urlunsplit((scheme, parts.netloc, parts.path, urlencode(kept), parts.fragment)), ssl


class DatabaseRuns:
    """Reads `agent_run` through a read-only database role ([Beta1-D6: Source of "a run is in progress"]).

    One query for every row open or touched within the window that could still matter. Any failure returns an unreadable result with a
    problem line naming the exception CLASS only: asyncpg's messages can carry a user name or host, and the connection string is a secret.
    """

    QUERY = "SELECT id, started_at, finished_at FROM agent_run WHERE finished_at IS NULL OR started_at >= $1 OR finished_at >= $1"

    def __init__(self, dsn: str | None, window: datetime.timedelta = STALE_AFTER + RECENT_ACTIVITY) -> None:
        """`dsn` is the read-only role's connection string (None when unset); `window` is how far back to read: far
        enough to see an open row that is still current and any row that finished a moment ago.
        """
        self._dsn, self._window = dsn, window

    def read(self, now: datetime.datetime) -> RunReading:
        """Read the rows started inside the window. Any failure to connect or query becomes an unreadable reading whose
        reason never contains the connection string.
        """
        if not self._dsn:
            return RunReading(None, "PROMOTE_RUNS_DATABASE_URL is not set")
        try:
            dsn, ssl = asyncpg_arguments(self._dsn)
            return RunReading(asyncio.run(self._fetch(dsn, ssl, now - self._window)))
        except (OSError, TimeoutError, ValueError, asyncpg.PostgresError, asyncpg.InterfaceError) as exc:
            return RunReading(
                None,
                f"{type(exc).__name__}: check the role's password and that the string is a plain postgresql:// one",
            )

    @staticmethod
    async def _fetch(dsn: str, ssl: str | None, since: datetime.datetime) -> list[RunRow]:
        """Connect with a 10-second timeout, fetch the rows started since `since`, and always close the connection."""
        connection = await asyncpg.connect(dsn, ssl=ssl, timeout=10)
        try:
            records = await connection.fetch(DatabaseRuns.QUERY, since)
        finally:
            await connection.close()
        return [RunRow(r["id"], r["started_at"], r["finished_at"]) for r in records]
