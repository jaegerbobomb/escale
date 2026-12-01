"""S073 — under the Travellers field, the names already on Escale's bookings."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any, cast

import flet as ft

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_core.venue_edit import new_event
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts, walk
from escale_flet.timeline import trip_view

LEAVES = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["departureTime"])


def shell() -> tuple[Shell, FakePage]:
    page = FakePage(width=1000)
    store = InMemoryReservationStore()
    found = [reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP]  # Jane Doe, Alex Martin
    asyncio.run(store.add(Document("d", "t.pdf", "application/pdf"), [r for r in found if r]))
    s = Shell(store=store, clock=lambda: LEAVES - timedelta(hours=3))
    s.mount(cast(ft.Page, page))
    asyncio.run(s.refresh())
    s.new_booking(new_event())
    return s, page


def chips(page: FakePage) -> list[Any]:
    return [c for c in walk(page.dialog) if isinstance(c.data, dict) and "suggest" in c.data]


def type_in(page: FakePage, value: str) -> Any:
    field = tagged(page.dialog, "field", "under_name")
    field.value = value
    field.on_change(None)
    return field


def test_known_travellers_are_suggested_as_typed() -> None:
    _, page = shell()
    assert {c.data["suggest"] for c in chips(page)} == {"Jane Doe", "Alex Martin"}
    type_in(page, "ja")
    assert [c.data["suggest"] for c in chips(page)] == ["Jane Doe"]


def test_a_click_completes_the_name() -> None:
    _, page = shell()
    field = type_in(page, "Alex Martin, JA")
    [jane] = chips(page)
    click(jane)
    assert field.value == "Alex Martin, Jane Doe, "
    assert chips(page) == []  # everyone is in


def test_a_trip_counts_a_name_once_whatever_its_case() -> None:
    found = [reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP]
    shouting = dict(LONDON_TRIP[1], underName=[{"@type": "Person", "name": "JANE DOE"}])
    found.append(reservation_from_jsonld(dict(shouting, reservationNumber="X"), ()))
    from escale_core.trips import group

    [trip] = group([r for r in found if r])
    assert "2 travellers" in " ".join(texts(trip_view(trip, LEAVES)))
