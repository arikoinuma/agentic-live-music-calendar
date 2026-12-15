"""Tests for the database scenarios and scoring the rows they leave (`model_eval/labeled_page_runs/two_run_scenarios.py`, with the `model_eval/labeled_page_runs/scratch_calendar_rows.py` helpers they
rely on), against a real Postgres.

Milestone C5 (docs/dev/implementations/alpha/c5-pipeline-eval-harness.md, Test approach §5). The harness runs the graph on a page, then
again, and holds the rows left behind to what a perfect pipeline would have left. These tests use the real reader, writer and
audit writer on the `calendar_test` database (the savepoint pattern of test_run_venue.py), the real compiled graph, and a
scripted model: JSON-LD pages, so the act splitter is the only call.

How to read it, in four sections (sections 1 and 3 test `scratch_calendar_rows`, and sit here because they share this file's venue, savepoint
factory and page-building helpers, which need the scenarios' machinery):
  1. `scratch_calendar_rows.committed_extraction`: rows into the extraction shape the scorer reads.
  2. The scenarios' MECHANICS (repeat, sequence, overlap, perturbed): what the pipeline did, asserted on the rows directly and
     on reconcile's decisions.
  3. `scratch_calendar_rows.reset`, the one destructive statement the harness runs.
  4. `expected_rows` ([C5-K3: what database holds after scenarios]): what the database SHOULD hold after the second run.

Expected values are the literal pages, the scripted answers, and the rules of reconcile (docs/dev/implementations/alpha/a5-reconcile.md:
the window is the second fetch's date to the latest date the page evidences; a changed non-null time is a remove plus an insert;
a time that appears later is an update). Dates are 2026; JSON-LD events are 9 PM Central.
"""

import datetime
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, async_sessionmaker

from agent_worker import nodes
from agent_worker.audit import PostgresAuditWriter
from agent_worker.calendar_reader import PostgresCalendarReader
from agent_worker.calendar_writer import PostgresCalendarWriter
from agent_worker.context import WorkerContext
from agent_worker.main import VenueFacts
from agent_worker.model_eval.labeled_page_runs import (
    scratch_calendar_rows,
    two_run_scenarios,
)
from agent_worker.model_eval.labeled_page_runs.run_one_page import InMemoryStager
from agent_worker.model_eval.labeled_page_runs.two_run_scenarios import (
    Scenario,
    ScenarioPage,
)
from agent_worker.model_eval.labels import LabelledShow, NonShow, PageLabel
from agent_worker.model_eval.labels import VenueFacts as LabelVenueFacts
from agent_worker.tests.fakes import (
    SPLITTER,
    event,
    jsonld_page,
    scripted_client,
    split_answer,
)
from app.db.models import Artist, AuditLog, Show, ShowArtist, Venue
from app.enums import ShowStatus

D = datetime.date
T = datetime.time


@pytest.fixture
def factory(db_conn: AsyncConnection) -> async_sessionmaker[AsyncSession]:
    """A session factory on the test connection, in savepoint mode: the writers `commit()` as in production, and the outer
    rollback (app/testing/db.py) leaves nothing behind."""
    return async_sessionmaker(bind=db_conn, join_transaction_mode="create_savepoint", expire_on_commit=False)


@pytest.fixture
def ctx(factory: async_sessionmaker[AsyncSession]) -> WorkerContext:
    """The real Postgres stores, and the in-memory stager the harness uses in place of MongoDB ([C5-D2: scratch Postgres scores the database])."""
    return WorkerContext(
        audit=PostgresAuditWriter(factory),
        stager=InMemoryStager(),
        reader=PostgresCalendarReader(factory),
        writer=PostgresCalendarWriter(factory),
    )


@pytest_asyncio.fixture(loop_scope="session")
async def venue(factory: async_sessionmaker[AsyncSession]) -> VenueFacts:
    """A venue row made by the harness's own `ensure_venue` (and the metro it needs)."""
    return await scratch_calendar_rows.ensure_venue(
        factory, LabelVenueFacts("The Test Venue", "https://example.test/calendar")
    )


def page(
    tmp_path: Path,
    name: str,
    days: list[tuple[str, str]],
    captured_on: datetime.date,
    *,
    extra: list[dict[str, Any]] | None = None,
) -> ScenarioPage:
    """A JSON-LD fixture file with one 9 PM event per (date, act) and its label. `extra` events are added to the page only
    (not labelled as shows), for a case like a cancelled listing, which the caller labels itself."""
    events = [event(act, f"{day}T21:00:00-05:00") for day, act in days] + (extra or [])
    path = tmp_path / f"{name}.html"
    path.write_text(jsonld_page(*events))
    shows = tuple(LabelledShow(D.fromisoformat(day), (act,), act, T(21, 0)) for day, act in days)
    label = PageLabel(venue="test_venue", gated=True, captured_on=captured_on, shows=shows)
    return ScenarioPage(label=label, fixture=path)


def script_for(*pages: ScenarioPage) -> Any:
    """The act splitter's answer for each page, in the order the pages run: one call per page, each title splitting to itself.
    The script repeats its last step, so a scenario that runs one page twice needs one answer."""
    return {SPLITTER: [split_answer(*[(s.acts[0], [s.acts[0]]) for s in p.label.shows]) for p in pages]}


async def active_rows(
    factory: async_sessionmaker[AsyncSession], venue_id: int
) -> list[tuple[datetime.date, datetime.time | None]]:
    """The venue's active shows as (date, start time), oldest first, read straight from the table."""
    async with factory() as session:
        rows = await session.execute(
            select(Show.date, Show.start_time)
            .where(Show.venue_id == venue_id, Show.status == ShowStatus.ACTIVE)
            .order_by(Show.date, Show.start_time)
        )
        return [(d, t) for d, t in rows.all()]


# ---------------------------------------------------------------------------
# 1. committed_extraction: rows into the shape the scorer reads
# ---------------------------------------------------------------------------


async def test_committed_extraction_reads_active_shows_with_acts_in_sequence_order(
    factory: async_sessionmaker[AsyncSession],
    venue: VenueFacts,
) -> None:
    # Proves: [C5-M5: committed column counts removed rows] and the lineup order. The rows left are the venue's ACTIVE shows (a removed show is not "left"), each with
    # its acts in `sequence_number` order, times as ISO text and prices as floats, so the dict goes through `score_page` and
    # `json.dumps` unchanged (a Decimal would not). Expected values are the literal rows inserted here.
    async with factory() as session:
        opener, headliner = Artist(name="Opener"), Artist(name="Headliner")
        live = Show(
            venue_id=venue.id,
            date=D(2026, 10, 20),
            start_time=T(21, 0),
            admission_day=Decimal("12.50"),
            status=ShowStatus.ACTIVE,
        )
        gone = Show(venue_id=venue.id, date=D(2026, 10, 21), status=ShowStatus.REMOVED)
        session.add_all([opener, headliner, live, gone])
        await session.flush()
        session.add_all(
            [
                ShowArtist(show_id=live.id, artist_id=headliner.id, sequence_number=2),
                ShowArtist(show_id=live.id, artist_id=opener.id, sequence_number=1),
            ]
        )
        await session.commit()
    extraction = await scratch_calendar_rows.committed_extraction(factory, venue.id)
    [show] = extraction["shows"]
    assert (show["date"], show["time"], show["admission_day"]) == ("2026-10-20", "21:00:00", 12.5)
    assert [a["name"] for a in show["acts"]] == ["Opener", "Headliner"]
    import json

    json.dumps(extraction)  # serialisable as is


# ---------------------------------------------------------------------------
# 2. The scenarios' mechanics
# ---------------------------------------------------------------------------


async def test_the_same_page_twice_changes_nothing_the_second_time(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: the REPEAT scenario (A5 idempotence; local_test.py's stated expectation). Run 1 inserts every show; run 2 finds
    # every one already stored and does nothing: all no-ops, the same rows, and `count_differences` (the harness's report of
    # where reality departs from this expectation) is empty.
    first = page(
        tmp_path, "a", [("2026-10-20", "Nona"), ("2026-10-21", "Lent"), ("2026-10-22", "Chicken Wire")], D(2026, 10, 12)
    )
    monkeypatch.setattr(nodes, "instructor_client", scripted_client(script_for(first)))
    result = await two_run_scenarios.run_scenario(
        Scenario.REPEAT, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    run1, run2 = result.runs
    assert run1.reconcile_counts is not None and run2.reconcile_counts is not None
    assert (run1.reconcile_counts["insert"], run2.reconcile_counts["insert"]) == (3, 0)
    assert run2.reconcile_counts["no_op"] == 3
    assert result.count_differences == []
    assert run1.committed == run2.committed


async def test_a_second_page_in_a_later_month_leaves_the_first_pages_rows_alone(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: the SEQUENCE scenario, the "a page listing two weeks must not remove week three" case. Page A lists October 20
    # and 21 (fetched Oct 12); page B lists November 20 and 21 (fetched Nov 19). B's window starts at ITS fetch date, Nov 19,
    # after A's last date, so A's rows are neither read nor removed: four active rows. Pinned to this shape because with B's
    # dates before A's the window would cover A (reconcile.covered_window starts at fetched_on).
    first = page(tmp_path, "a", [("2026-10-20", "Nona"), ("2026-10-21", "Lent")], D(2026, 10, 12))
    second = page(tmp_path, "b", [("2026-11-20", "Sunny Day"), ("2026-11-21", "Poliça")], D(2026, 11, 19))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client(script_for(first, second)))
    await two_run_scenarios.run_scenario(
        Scenario.SEQUENCE, first=first, second=second, venue=venue, ctx=ctx, factory=factory
    )
    assert [d for d, _ in await active_rows(factory, venue.id)] == [
        D(2026, 10, 20),
        D(2026, 10, 21),
        D(2026, 11, 20),
        D(2026, 11, 21),
    ]


async def test_a_second_page_that_drops_a_show_inside_its_window_removes_only_that_show(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: the OVERLAP scenario. Both pages are fetched Oct 12; A lists the 20th, 21st and 22nd, B only the 20th and 22nd.
    # The 21st is inside B's window (Oct 12 to Oct 22) and no longer listed, so it is soft-deleted (`removed`); the shared
    # shows are no-ops and nothing appears twice. One removal is below the mass-removal guard ([A5-D10: guard against removing most shows]: at least 3).
    first = page(
        tmp_path, "a", [("2026-10-20", "Nona"), ("2026-10-21", "Lent"), ("2026-10-22", "Chicken Wire")], D(2026, 10, 12)
    )
    second = page(tmp_path, "b", [("2026-10-20", "Nona"), ("2026-10-22", "Chicken Wire")], D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client(script_for(first, second)))
    result = await two_run_scenarios.run_scenario(
        Scenario.OVERLAP, first=first, second=second, venue=venue, ctx=ctx, factory=factory
    )
    assert [d for d, _ in await active_rows(factory, venue.id)] == [D(2026, 10, 20), D(2026, 10, 22)]
    counts = result.runs[1].reconcile_counts
    assert counts is not None and (counts["remove"], counts["no_op"], counts["insert"]) == (1, 2, 0)
    async with factory() as session:
        removed = (
            await session.execute(select(func.count()).select_from(Show).where(Show.status == ShowStatus.REMOVED))
        ).scalar_one()
    assert removed == 1


async def test_a_perturbed_database_is_repaired_by_the_next_run_with_an_update_a_remove_and_an_insert(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: [C5-PR1-3: perturbed scenario update count wrong]. After run 1 the harness sets one row's start time to NULL, deletes another row, and adds a stale row
    # inside the window; run 2 on the same page then does exactly: 1 UPDATE (a time that appears later is an update, A5), 1
    # INSERT (the deleted row comes back), 1 REMOVE (the stale row) and a no-op for the rest. A changed non-null time would be a
    # remove plus an insert ([A5-D3: an untimed show matches its stored twin]) and never exercise an update, which is why the perturbation is "time to NULL". The rows
    # after run 2 are the rows after run 1.
    first = page(
        tmp_path, "a", [("2026-10-20", "Nona"), ("2026-10-21", "Lent"), ("2026-10-22", "Chicken Wire")], D(2026, 10, 12)
    )
    monkeypatch.setattr(nodes, "instructor_client", scripted_client(script_for(first)))
    result = await two_run_scenarios.run_scenario(
        Scenario.PERTURBED, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    counts = result.runs[1].reconcile_counts
    assert counts is not None
    assert (counts["update"], counts["insert"], counts["remove"], counts["no_op"]) == (1, 1, 1, 1)
    assert result.count_differences == []
    assert await active_rows(factory, venue.id) == [
        (D(2026, 10, 20), T(21, 0)),
        (D(2026, 10, 21), T(21, 0)),
        (D(2026, 10, 22), T(21, 0)),
    ]


async def test_a_cancelled_listing_is_not_in_the_rows_and_is_not_counted_missed(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: [C5-PR1-5: single-page columns scored against full label] and [C5-M6: cancelled show counted as missed]. A page lists one live show and one cancelled one (labelled with its status, [A2.1-D12: cancelled and postponed listings]).
    # Reconcile skips the cancelled listing with nothing stored, and `ShowStatus` has no cancelled value, so the database holds
    # one row. Scored against the full label that would be a missed show on every run; the committed column is scored against
    # `scheduled_only(label)`, so it is 0 missed.
    cancelled = event("Gone Band", "2026-10-21T21:00:00-05:00", eventStatus="https://schema.org/EventCancelled")
    first = page(tmp_path, "a", [("2026-10-20", "Nona")], D(2026, 10, 12), extra=[cancelled])
    label = replace(
        first.label,
        shows=(
            *first.label.shows,
            LabelledShow(D(2026, 10, 21), ("Gone Band",), "Gone Band", T(21, 0), status="cancelled"),
        ),
    )
    first = ScenarioPage(label=label, fixture=first.fixture)
    monkeypatch.setattr(
        nodes,
        "instructor_client",
        scripted_client({SPLITTER: [split_answer(("Nona", ["Nona"]), ("Gone Band", ["Gone Band"]))]}),
    )
    result = await two_run_scenarios.run_scenario(
        Scenario.REPEAT, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    run1 = result.runs[0]
    assert len(run1.committed["shows"]) == 1
    assert run1.committed_score["missed"] == 0
    assert run1.reconcile_counts is not None and run1.reconcile_counts["skip"] == 1


# ---------------------------------------------------------------------------
# 3. The reset between independent pages
# ---------------------------------------------------------------------------


async def test_reset_empties_the_calendar_and_audit_tables_but_keeps_venues_and_the_metro(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: [C5-PR1-12: serialisation and policy gaps] (e). Between independent pages the harness truncates what a run writes (shows, lineups, artists, the
    # audit trail and runs) so one page's artists cannot change how the next page's artists are matched; it must never touch
    # `venue` or `metro`, which are the harness's own setup. This is the one destructive statement the harness runs.
    first = page(tmp_path, "a", [("2026-10-20", "Nona")], D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client(script_for(first)))
    await two_run_scenarios.run_scenario(
        Scenario.REPEAT, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    await scratch_calendar_rows.reset(factory)
    async with factory() as session:
        for model in (Show, ShowArtist, Artist, AuditLog):
            assert (await session.execute(select(func.count()).select_from(model))).scalar_one() == 0, model.__name__
        assert (
            await session.execute(select(func.count()).select_from(Venue).where(Venue.id == venue.id))
        ).scalar_one() == 1


# ---------------------------------------------------------------------------
# 4. [C5-K3: what database holds after scenarios]: what the database SHOULD hold
# ---------------------------------------------------------------------------


def labelled_page(
    captured_on: datetime.date, *days: str, status: str = "scheduled", non_show_days: tuple[str, ...] = ()
) -> PageLabel:
    """A label with one show per ISO date (acts named for the day), all with the given status."""
    return PageLabel(
        venue="test_venue",
        gated=True,
        captured_on=captured_on,
        shows=tuple(LabelledShow(D.fromisoformat(d), (f"Act {d}",), d, status=status) for d in days),
        non_shows=tuple(NonShow(f"Open mic {d}", D.fromisoformat(d), None, "open mic") for d in non_show_days),
    )


def dates(shows: list[LabelledShow]) -> list[str]:
    return sorted(s.date.isoformat() for s in shows)


def test_expected_rows_for_a_repeat_or_perturbed_run_are_the_one_pages_scheduled_shows() -> None:
    # Proves: [C5-K3: what database holds after scenarios], the simple half. A repeat and a perturbed run both converge on the single page's live shows, and a
    # labelled cancelled or postponed show is ABSENT (ShowStatus has no such value; reconcile skips it, [A2.1-D12: cancelled and postponed listings] +
    # Action.SKIP). Expected: the page's three scheduled dates.
    first = replace(
        labelled_page(D(2026, 10, 12), "2026-10-20", "2026-10-21"),
        shows=(
            *labelled_page(D(2026, 10, 12), "2026-10-20", "2026-10-21").shows,
            *labelled_page(D(2026, 10, 12), "2026-10-22", status="cancelled").shows,
        ),
    )
    for scenario in (Scenario.REPEAT, Scenario.PERTURBED):
        assert dates(two_run_scenarios.expected_rows(scenario, first, None)) == ["2026-10-20", "2026-10-21"]


def test_expected_rows_after_pages_a_month_apart_hold_both_pages() -> None:
    # Proves: [C5-K3: what database holds after scenarios], the window rule. The second fetch's window starts at ITS date (Nov 19), after the first page's last date,
    # so the first page's shows survive and the database holds both pages' shows. The likeliest mistake is returning only the
    # second page's shows, which scores the first page's surviving rows as invented shows.
    first = labelled_page(D(2026, 10, 12), "2026-10-20", "2026-10-21")
    second = labelled_page(D(2026, 11, 19), "2026-11-20", "2026-11-21")
    assert dates(two_run_scenarios.expected_rows(Scenario.SEQUENCE, first, second)) == [
        "2026-10-20",
        "2026-10-21",
        "2026-11-20",
        "2026-11-21",
    ]


def test_expected_rows_after_overlapping_pages_drop_what_the_window_removes_and_list_shared_shows_once() -> None:
    # Proves: [C5-K3: what database holds after scenarios], the overlap case. The second page (fetched Oct 12) lists the 20th and 22nd; its window is Oct 12 to Oct 22,
    # so the first page's show on the 21st is removed, and a show on both pages is ONE row, not two. A first-page show on Oct 10,
    # before the window starts, survives. The likeliest mistake is concatenating both lists (the shared dates would appear
    # twice and score as missing rows).
    first = labelled_page(D(2026, 10, 12), "2026-10-10", "2026-10-20", "2026-10-21", "2026-10-22")
    second = labelled_page(D(2026, 10, 12), "2026-10-20", "2026-10-22")
    rows = two_run_scenarios.expected_rows(Scenario.OVERLAP, first, second)
    assert dates(rows) == ["2026-10-10", "2026-10-20", "2026-10-22"]


def test_expected_rows_window_end_includes_the_dates_of_listed_non_shows() -> None:
    # Proves: [C5-K3: what database holds after scenarios]. A listing the pipeline leaves out (an open mic, a cancelled night) still evidences how far the page
    # reaches (reconcile's `excluded_listing_dates`), so it extends the window: the second page lists shows on the 20th and a
    # non-show on the 25th, so a first-page show on the 24th is INSIDE the window and removed; without the non-show date the
    # window would end on the 20th and the 24th would survive.
    first = labelled_page(D(2026, 10, 12), "2026-10-20", "2026-10-24")
    second = labelled_page(D(2026, 10, 12), "2026-10-20", non_show_days=("2026-10-25",))
    assert dates(two_run_scenarios.expected_rows(Scenario.OVERLAP, first, second)) == ["2026-10-20"]


# ---------------------------------------------------------------------------
# Code review round 1 ([C5-CR1-2: perturbed scenario crashes evaluation]): a scenario that cannot be perturbed is reported, not fatal
# ---------------------------------------------------------------------------


async def test_a_perturbed_scenario_whose_first_run_left_nothing_to_perturb_is_reported_not_raised(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: [C5-CR1-2: perturbed scenario crashes evaluation]. When the first run escalates (here the splitter drops a title on every attempt) it commits nothing, so
    # there are no rows to damage. That is an OUTCOME of the model, not an infrastructure failure, so the scenario returns with
    # `not_run` set and the first run's record, instead of raising and losing every page already run in the invocation.
    first = page(tmp_path, "a", [("2026-10-20", "Nona"), ("2026-10-21", "Lent")], D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client({SPLITTER: [split_answer(("Nona", ["Nona"]))]}))
    result = await two_run_scenarios.run_scenario(
        Scenario.PERTURBED, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    assert result.not_run is not None and "perturbed" in result.not_run
    assert len(result.runs) == 1 and result.runs[0].escalated
    assert result.perturbation is None


async def test_the_runner_skips_the_database_score_of_a_scenario_that_was_not_run(
    factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: [C5-CR1-2: perturbed scenario crashes evaluation] through `run_labeled_pages.run_scenarios`: the instance is recorded with its reason, has no database score
    # (there is nothing to score against an expectation), and the loop goes on to the next page.
    from agent_worker.model_eval.labeled_page_runs import run_labeled_pages

    page_a = page(tmp_path, "a", [("2026-10-20", "Nona"), ("2026-10-21", "Lent")], D(2026, 10, 12))
    monkeypatch.setattr(run_labeled_pages, "PAGE_LABELS", {"a.html": page_a.label})
    monkeypatch.setattr(run_labeled_pages.run_eval, "CAPTURED_PAGES_DIR", tmp_path)
    monkeypatch.setattr(
        run_labeled_pages,
        "VENUE_FACTS",
        {"test_venue": LabelVenueFacts("The Test Venue", "https://example.test/calendar")},
    )
    monkeypatch.setattr(nodes, "instructor_client", scripted_client({SPLITTER: [split_answer(("Nona", ["Nona"]))]}))
    out = await run_labeled_pages.run_scenarios(Scenario.PERTURBED, ["a.html"], factory=factory, policy=None)
    assert out[0]["database_score"] is None
    assert out[0]["result"]["not_run"] is not None


# ---------------------------------------------------------------------------
# Found in Ari's first baseline: the database score must not judge image links
# ---------------------------------------------------------------------------


def test_the_database_score_does_not_judge_image_links() -> None:
    # Proves: a baseline bug. `score_database` handed the scorer an empty page, so every stored `image_url` looked invented
    # ("is not on the page"): 19 phantom errors on White Squirrel's sequence, and a wrong-value tally that would fail any gate
    # on the database score. The database holds rows from several pages, so there is no one page to check a link against; the
    # check happens per run, on the page each link came from (`PageRun.committed_score`). Database scoring is about which shows
    # and acts are left. Expected values: one labelled show, returned with an image link, scores no error.
    label = labelled_page(D(2026, 10, 12), "2026-10-20")
    rows = {
        "page_readable": True,
        "shows": [
            {
                "date": "2026-10-20",
                "time": None,
                "end_time": None,
                "acts": [{"name": "Act 2026-10-20"}],
                "admission_advance": None,
                "admission_day": None,
                "free_admission": None,
                "status": "scheduled",
                "image_url": "https://example.test/poster.png",
            }
        ],
    }
    result = two_run_scenarios.score_database(Scenario.REPEAT, label, None, rows)
    assert result["errors"] == []
    assert result["fields"]["image_url"]["wrong"] == 0


async def test_the_runner_prints_each_scenarios_database_score(
    factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Proves: the console shows what a scenario is for. After a scenario the runner prints the database score against what a
    # perfect pipeline would leave (labelled, returned, missed, wrong acts, invented), because the aggregate lines at the end of
    # a scenario run mix first and second runs and say nothing about the rows left. Expected: a repeat of a two-show page that
    # the scripted model reads correctly prints 2 labelled, 2 returned and no errors.
    from agent_worker.model_eval.labeled_page_runs import run_labeled_pages

    page_a = page(tmp_path, "a", [("2026-10-20", "Nona"), ("2026-10-21", "Lent")], D(2026, 10, 12))
    monkeypatch.setattr(run_labeled_pages, "PAGE_LABELS", {"a.html": page_a.label})
    monkeypatch.setattr(run_labeled_pages.run_eval, "CAPTURED_PAGES_DIR", tmp_path)
    monkeypatch.setattr(
        run_labeled_pages,
        "VENUE_FACTS",
        {"test_venue": LabelVenueFacts("The Test Venue", "https://example.test/calendar")},
    )
    monkeypatch.setattr(nodes, "instructor_client", scripted_client(script_for(page_a)))
    await run_labeled_pages.run_scenarios(Scenario.REPEAT, ["a.html"], factory=factory, policy=None)
    assert "database vs expected: labelled 2, returned 2, missed 0, wrong acts 0, invented 0" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Found in Ari's perturbed baseline: expected counts come from run 1's output, and a changed extraction is reported as one
# ---------------------------------------------------------------------------

THREE_DAYS = [("2026-10-20", "Nona"), ("2026-10-21", "Lent"), ("2026-10-22", "Chicken Wire")]
READ_ALL = split_answer(("Nona", ["Nona"]), ("Lent", ["Lent"]), ("Chicken Wire", ["Chicken Wire"]))
MISS_LAST = split_answer(
    ("Nona", ["Nona"]), ("Lent", ["Lent"]), ("Chicken Wire", [])
)  # the last title is judged no act: left out


async def test_a_model_that_misses_a_show_both_times_is_not_a_reconcile_difference(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: the expected counts follow what run 1 ACTUALLY extracted, not the label. The label has three live shows; the scripted
    # model leaves one out both times, so run 1 inserts 2. After the perturbation run 2 must update 1, insert 1 (the deleted row),
    # remove 1 (the stale row) and no-op 0 (2 shows minus the two it touched). Computed from the label (3 shows), the harness
    # expected a no-op of 1 and reported a difference for correct behaviour (Ari's first perturbed baseline).
    first = page(tmp_path, "a", THREE_DAYS, D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client({SPLITTER: [MISS_LAST]}))
    result = await two_run_scenarios.run_scenario(
        Scenario.PERTURBED, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    counts = result.runs[1].reconcile_counts
    assert counts is not None and (counts["update"], counts["insert"], counts["remove"], counts["no_op"]) == (
        1,
        1,
        1,
        0,
    )
    assert result.count_differences == [] and result.model_changed is False


async def test_a_model_that_changes_its_answer_between_runs_is_reported_as_that(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: the local model is not repeatable even at temperature 0 (White Squirrel's October page gave 10, 11, 10, 10 and 11 shows in five
    # extractions), so a scenario can see a different page reading on its second run. Run 1 leaves a show out and run 2 finds it:
    # 2 shows then 3. Reconcile then inserts the newly found show as well as the deleted row (insert 2), which is correct. The
    # harness must say the EXTRACTION changed, in one line, instead of listing count mismatches that look like reconcile faults.
    first = page(tmp_path, "a", THREE_DAYS, D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client({SPLITTER: [MISS_LAST, READ_ALL]}))
    result = await two_run_scenarios.run_scenario(
        Scenario.PERTURBED, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    counts = result.runs[1].reconcile_counts
    assert counts is not None and (counts["update"], counts["insert"], counts["remove"]) == (1, 2, 1)
    assert result.model_changed is True
    assert len(result.count_differences) == 1
    assert "2 shows on run 1 and 3 on run 2" in result.count_differences[0]


async def test_a_repeat_whose_second_reading_differs_is_reported_as_a_changed_extraction(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: the same rule for the repeat scenario, whose whole expectation is "run 2 changes nothing". If the model finds a show on
    # the second reading, run 2 inserts it, which is the model changing its answer, not reconcile failing to be idempotent.
    first = page(tmp_path, "a", THREE_DAYS, D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client({SPLITTER: [MISS_LAST, READ_ALL]}))
    result = await two_run_scenarios.run_scenario(
        Scenario.REPEAT, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    assert result.model_changed is True
    assert "2 shows on run 1 and 3 on run 2" in result.count_differences[0]


# ---------------------------------------------------------------------------
# Ari's review of PR 78: "the same number of listings does not mean the model repeated its extraction"
# ---------------------------------------------------------------------------

READ_ALL_RENAMED = split_answer(
    ("Nona", ["Nona"]), ("Lent", ["Lent"]), ("Chicken Wire", ["Sunday Marching Band"])
)  # same 3 shows, one act differs


async def test_a_repeat_with_the_same_number_of_shows_but_a_different_act_is_still_a_changed_extraction(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: whether the model changed its answer is decided by comparing the two extractions' shows, not by counting them.
    # Both readings find three shows, but the second names one act differently, so reconcile updates that show on run 2. Counting
    # alone calls the model unchanged and reports "update: expected 0, got 1" as if reconcile were not idempotent; the harness must
    # blame the extraction instead. Expected: model_changed, and one difference that says the shows differ.
    first = page(tmp_path, "a", THREE_DAYS, D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client({SPLITTER: [READ_ALL, READ_ALL_RENAMED]}))
    result = await two_run_scenarios.run_scenario(
        Scenario.REPEAT, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    assert result.model_changed is True
    assert len(result.count_differences) == 1 and "differ" in result.count_differences[0]


async def test_an_identical_extraction_twice_is_held_to_reconcile_counts(
    factory: async_sessionmaker[AsyncSession],
    ctx: WorkerContext,
    venue: VenueFacts,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Proves: the other side of the rule above. When the two extractions are identical (as a repeatable hosted model would give),
    # nothing is excused: the run is held to reconcile's expected counts, and a clean repeat reports no differences.
    first = page(tmp_path, "a", THREE_DAYS, D(2026, 10, 12))
    monkeypatch.setattr(nodes, "instructor_client", scripted_client({SPLITTER: [READ_ALL]}))
    result = await two_run_scenarios.run_scenario(
        Scenario.REPEAT, first=first, second=None, venue=venue, ctx=ctx, factory=factory
    )
    assert result.model_changed is False and result.count_differences == []
