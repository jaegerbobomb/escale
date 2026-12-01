"""S049a — the border card in the timeline, after the train that crosses it."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import flet as ft

from escale_core.importer import reservation_from_jsonld
from escale_core.trips import group
from escale_flet.demo import LONDON_TRIP, with_geo
from escale_flet.testing import texts, walk
from escale_flet.timeline import trip_view

LEAVES = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["departureTime"])


def view(elements: list[dict[str, Any]]) -> ft.Control:
    found = [reservation_from_jsonld(e, ()) for e in elements]
    [trip] = group([r for r in found if r])
    return trip_view(trip, LEAVES - timedelta(minutes=40))


def order(shown: ft.Control) -> list[str]:
    keys: list[str] = []
    for c in walk(shown):
        data = c.data if isinstance(c.data, dict) else {}
        for key in ("segment", "border", "clock_change"):
            if key in data and data[key] not in keys:
                keys.append(data[key])
    return keys


def test_the_card_comes_after_the_train_with_what_changes() -> None:
    shown = view(with_geo(LONDON_TRIP))
    keys = order(shown)
    at = keys.index("Entering United Kingdom")
    assert keys[at - 1] == "ESC-T1" and keys[at + 1] == "London time: 1 h behind"
    cards = [c for c in walk(shown) if isinstance(c.data, dict) and "border" in c.data]
    assert [c.data["border"] for c in cards] == ["Entering United Kingdom", "Entering France"]
    card = cards[0]
    lines = texts(card)
    assert any(line.startswith("Currency: GBP") for line in lines)  # a rate may follow
    assert "Plugs: type G; C and E need an adapter" in lines
    assert "Traffic drives on the left" in lines


def test_no_country_no_card() -> None:
    assert "Entering United Kingdom" not in order(view(LONDON_TRIP))
