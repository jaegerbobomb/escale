"""S103 — an outing opens on a page made for one evening out; an event's detail starts
with what, when and where, "Show Ticket" under it."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core import i18n
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, tagged, texts, walk

scenarios("S103.feature")

PARIS = "+01:00"


@pytest.fixture(autouse=True)
def english_after() -> Iterator[None]:
    yield
    i18n.use(None)


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


def _concert(day: str, name: str = "Concert at the Philharmonie") -> dict[str, Any]:
    return {
        "@type": "EventReservation",
        "reservationNumber": f"EV-{day}",
        "underName": {"@type": "Person", "name": "Jane Doe"},
        "reservationFor": {
            "@type": "Event",
            "name": name,
            "startDate": f"{day}T19:30:00{PARIS}",
            "location": {
                "@type": "Place",
                "name": "Philharmonie de Paris",
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "221 avenue Jean Jaurès",
                    "postalCode": "75019",
                    "addressLocality": "Paris",
                    "addressCountry": "FR",
                },
                "geo": {"@type": "GeoCoordinates", "latitude": 48.8919, "longitude": 2.3937},
            },
        },
        "reservedTicket": {"@type": "Ticket", "ticketToken": "qrCode:EV123"},
    }


def _dinner(day: str) -> dict[str, Any]:
    return {
        "@type": "FoodEstablishmentReservation",
        "reservationNumber": f"FD-{day}",
        "startTime": f"{day}T22:30:00{PARIS}",
        "reservationFor": {
            "@type": "FoodEstablishment",
            "name": "Le Grand Café",
            "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
        },
    }


def _shell(
    world: dict[str, Any], elements: list[dict[str, Any]], now: datetime, width: int
) -> None:
    store = InMemoryReservationStore()
    found = [reservation_from_jsonld(e, ()) for e in elements]
    asyncio.run(store.add(None, [r for r in found if r is not None]))
    shell = Shell(store=store, clock=lambda: now)
    page = FakePage(width=width)
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.refresh())
    world.update(shell=shell, page=page)


def _open_outing(world: dict[str, Any]) -> None:
    shell = world["shell"]
    shell.select(Tab.TRIPS)
    [outing] = [t for t in shell.trips if t.kind == "outing"]
    shell.open_trip(outing)


@given('the outing "Concert at the Philharmonie" in 10 days, from 19:30 to 22:30')
def coming(world: dict[str, Any]) -> None:
    now = datetime(2026, 7, 8, 12, 0, tzinfo=UTC)
    _shell(world, [_concert("2026-07-18"), _dinner("2026-07-18")], now, 1000)


@given("an outing that took place last month")
def past(world: dict[str, Any]) -> None:
    now = datetime(2026, 8, 20, 12, 0, tzinfo=UTC)
    _shell(world, [_concert("2026-07-18"), _dinner("2026-07-18")], now, 1000)


@when('it is opened from "My trips"')
def opened(world: dict[str, Any]) -> None:
    _open_outing(world)


@then(
    'its page shows the event\'s icon, the day in full, "19:30 – 22:30", "In 10 days" '
    'and the venue\'s address, without the "Go to" index'
)
def outing_page(world: dict[str, Any]) -> None:
    body = world["shell"].body
    header = tagged(body, "outing_header")
    assert tagged(header, "outing_icon", "EventReservation") is not None
    shown = texts(body)
    assert "Saturday, 18 July 2026" in shown
    assert "19:30 – 22:30" in shown
    assert "In 10 days" in shown
    assert "221 avenue Jean Jaurès, 75019 Paris" in shown
    assert not [c for c in walk(body) if isinstance(c.data, dict) and c.data.get("jump_panel")]


@then('its header says "Past" and no card has the "Next" banner')
def past_page(world: dict[str, Any]) -> None:
    shown = texts(world["shell"].body)
    assert "Past" in shown
    assert not [t for t in shown if t.startswith("NEXT")]


@given('the event "Christmas concert at the church of Saint-Example", with a ticket')
def christmas(world: dict[str, Any]) -> None:
    now = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    world["elements"] = [_concert("2026-12-15", "Christmas concert at the church of Saint-Example")]
    world["now"] = now


@when("its card is opened on a phone")
def on_a_phone(world: dict[str, Any]) -> None:
    _shell(world, world["elements"], world["now"], 380)
    shell = world["shell"]
    _open_outing(world)
    shell.open_detail(shell.trips[0].reservations[0])


@then(
    'its detail shows the event\'s icon, its whole name, "Tuesday, 15 December 2026 · 19:30" '
    'and "Event", then "Show Ticket" across the width'
)
def event_detail(world: dict[str, Any]) -> None:
    body = world["shell"].body
    header = tagged(body, "outing_header")
    assert tagged(header, "outing_icon", "EventReservation") is not None
    title = tagged(header, "outing_title")
    assert title.value == "Christmas concert at the church of Saint-Example"
    assert title.max_lines == 3
    shown = texts(header)
    assert "Tuesday, 15 December 2026 · 19:30" in shown
    assert "Event" in shown
    row = tagged(body, "ticket_row")
    [button] = [c for c in walk(row) if isinstance(c, ft.FilledButton)]
    assert button.content == "Show Ticket" and button.expand
    assert "When" not in texts(body)  # its time is in the header now


def test_a_wide_window_centres_the_ticket_s_button(world: dict[str, Any]) -> None:
    christmas(world)
    _shell(world, world["elements"], world["now"], 1000)
    _open_outing(world)
    world["shell"].open_detail(world["shell"].trips[0].reservations[0])
    row = tagged(world["shell"].body, "ticket_row")
    assert row.alignment == ft.MainAxisAlignment.CENTER


def test_when_an_outing_is() -> None:
    from escale_flet.outing_view import state

    now = datetime(2026, 7, 18, 12, 0, tzinfo=UTC)
    evening = datetime(2026, 7, 18, 19, 30, tzinfo=UTC)
    assert state(evening, evening, now) == ("Tonight", "outing")
    assert state(now.replace(hour=13), now.replace(hour=13), now)[0] == "Today"
    assert state(evening.replace(day=19), evening.replace(day=19), now)[0] == "Tomorrow"
    assert state(now.replace(hour=11), now.replace(hour=14), now)[0] == "Now"
