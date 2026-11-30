"""S050 — the timeline shows clock changes between the cards, where they happen."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from escale_core.importer import reservation_from_jsonld
from escale_core.trips import group
from escale_flet.demo import LONDON_TRIP_FULL
from escale_flet.testing import walk
from escale_flet.timeline import trip_view


def markers_and_cards(view: Any) -> list[str]:
    """In order: each card's data tag, and each clock marker's text."""
    found: list[str] = []
    for c in walk(view):
        data = c.data if isinstance(c.data, dict) else {}
        if "clock_change" in data:
            found.append(data["clock_change"])
        elif "segment" in data:
            found.append(f"card {data['segment']}")
    return found


def test_the_london_trip_shows_both_changes_after_their_trains() -> None:
    found = [reservation_from_jsonld(e, ()) for e in LONDON_TRIP_FULL]
    [trip] = group([r for r in found if r])
    view = trip_view(trip, datetime.fromisoformat("2026-07-01T09:00:00+02:00"))
    shown = markers_and_cards(view)
    assert "London time: 1 h behind" in shown and "Paris time: 1 h ahead" in shown
    out = shown.index("London time: 1 h behind")
    assert shown[out - 1].startswith("card ")  # after the outbound train, not first
    assert shown[-1] == "Paris time: 1 h ahead"  # after the last train
