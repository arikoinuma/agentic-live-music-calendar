"""Tests for what the graph state computes for itself (`agent_worker/state.py`)."""

import datetime

import pytest

from agent_worker import state as state_module
from agent_worker.state import VenueGraphState

# ---------------------------------------------------------------------------
# The fetch date ([Beta2-D6: one helper for the fetch date])
# ---------------------------------------------------------------------------

# 03:30 UTC on October 8 is 22:30 on October 7 in Chicago: the two calendars disagree.
LATE_EVENING = datetime.datetime(2026, 10, 8, 3, 30, tzinfo=datetime.UTC)


def venue_state(fetched_on: datetime.date | None = None) -> VenueGraphState:
    """A state with just the required fields."""
    return VenueGraphState(
        venue_id=1,
        calendar_url="https://venue.example/",
        venue_name="V",
        metro_timezone="America/Chicago",
        fetched_on=fetched_on,
    )


def test_the_fetch_date_is_the_recorded_one_when_there_is_one() -> None:
    # Proves ([Beta2-T5: fetch date fallback]): a captured page's own date wins over the clock, so the year rule reads the page as of its capture.
    assert venue_state(datetime.date(2026, 8, 7)).effective_fetch_date() == datetime.date(2026, 8, 7)


def test_without_one_it_is_today_on_the_metros_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    # Proves ([Beta2-T5: fetch date fallback]): the fallback is the metro's date, not UTC's ([A2.1-D13: supplying the year in code]). A UTC date
    # here would be October 8.
    monkeypatch.setattr(state_module, "get_now", lambda: LATE_EVENING)
    assert venue_state().effective_fetch_date() == datetime.date(2026, 10, 7)
