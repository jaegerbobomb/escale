"""S032 — an outing's timeline is in the outings' purple, a trip's stays blue."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import flet as ft

from escale_core.importer import reservation_from_jsonld
from escale_core.trips import Trip, group
from escale_flet.demo import LONDON_TRIP, MORE_TRIPS
from escale_flet.testing import walk
from escale_flet.theme import OUTING, OUTING_BAND
from escale_flet.timeline import segment_ref, trip_view

OUTING_TIME = datetime.fromisoformat("2026-07-18T18:00:00+02:00")
TRIP_TIME = datetime.fromisoformat("2026-07-08T07:00:00+02:00")


def only(elements: list[dict[str, Any]]) -> Trip:
    found = [r for r in (reservation_from_jsonld(e, ()) for e in elements) if r]
    [trip] = group(found)
    return trip


def tagged_card(view: ft.Control, key: str) -> Any:
    [card] = [c for c in walk(view) if isinstance(c.data, dict) and c.data.get(key)]
    return card


def chips(view: ft.Control) -> list[str]:
    return [c.data["chip"] for c in walk(view) if isinstance(c.data, dict) and "chip" in c.data]


def test_an_outing_s_next_card_is_purple() -> None:
    outing = only(MORE_TRIPS[:2])
    assert outing.kind == "outing"
    card = tagged_card(trip_view(outing, OUTING_TIME), "next")
    assert card.border.top.color == OUTING_BAND
    assert card.content.controls[0].bgcolor == OUTING_BAND


def test_an_outing_s_jumped_to_card_is_tinted_purple() -> None:
    outing = only(MORE_TRIPS[:2])
    jumped = segment_ref(outing.reservations[1])
    card = tagged_card(trip_view(outing, OUTING_TIME, highlight=jumped), "highlighted")
    assert card.bgcolor == ft.Colors.with_opacity(0.10, OUTING)


def test_an_outing_says_so_under_its_name() -> None:
    assert "Outing" in chips(trip_view(only(MORE_TRIPS[:2]), OUTING_TIME))


def test_a_trip_stays_blue() -> None:
    trip = only(LONDON_TRIP)
    assert trip.kind == "trip"
    view = trip_view(trip, TRIP_TIME)
    assert tagged_card(view, "next").border.top.color == ft.Colors.PRIMARY
    assert "Outing" not in chips(view)
