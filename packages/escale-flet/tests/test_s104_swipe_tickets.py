"""S104 — swipe between the travellers' tickets of one booking."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, tagged, texts, walk

scenarios("S104.feature")

NOW = datetime.fromisoformat("2027-07-01T10:00:00+02:00")


def _ticket(name: str, ref: str) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": ref,
            "underName": {"@type": "Person", "name": name},
            "reservedTicket": {"@type": "Ticket", "ticketToken": f"qrCode:{ref}"},
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 9339",
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "departureTime": "2027-07-08T08:00:00+02:00",
                "arrivalTime": "2027-07-08T10:00:00+02:00",
            },
        },
        (),
    )
    assert r is not None
    return r


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


def _shell(world: dict[str, Any], bookings: list[Any], tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "s.json")
    settings.save_option(WELCOMED, True)
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, bookings))
    page = FakePage(width=400)
    shell = Shell(store=store, clock=lambda: NOW, options=settings)
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.refresh())
    world.update(shell=shell, page=page)


@given("a train with Jane Doe's and Alex Martin's tickets")
def two(world: dict[str, Any], tmp_path: Path) -> None:
    _shell(world, [_ticket("Jane Doe", "A1"), _ticket("Alex Martin", "B2")], tmp_path)


@given("a train with one ticket")
def one(world: dict[str, Any], tmp_path: Path) -> None:
    _shell(world, [_ticket("Jane Doe", "A1")], tmp_path)


def _open(world: dict[str, Any]) -> None:
    shell: Shell = world["shell"]
    first = next(r for t in shell.trips for r in t.reservations if r.reference == "A1")
    shell._on_ticket(first)


@when('the user opens "Ticket" and swipes left')
def swipes(world: dict[str, Any]) -> None:
    _open(world)
    page: FakePage = world["page"]
    assert page.dialog is None  # no "Whose ticket?" any more
    view = next(c for c in walk(world["shell"].body) if isinstance(c, ft.PageView))
    assert view.selected_index == 0
    view.selected_index = 1  # what Flutter sends once the user has swiped
    cast(Any, view.on_change)(None)


@when('the user opens "Ticket"')
def opens(world: dict[str, Any]) -> None:
    _open(world)


@then('Alex Martin\'s ticket is shown, with "2 of 2 · Alex Martin"')
def second(world: dict[str, Any]) -> None:
    shell: Shell = world["shell"]
    assert shell.ticket is not None and shell.ticket.reference == "B2"
    assert tagged(shell.body, "ticket_position").value == "2 of 2 · Alex Martin"
    dots = tagged(shell.body, "ticket_dots")
    assert [d.data["dot"] for d in dots.controls] == [False, True]


@then("the ticket is shown without dots")
def no_dots(world: dict[str, Any]) -> None:
    body = world["shell"].body
    assert world["shell"].ticket is not None
    assert not [c for c in walk(body) if isinstance(c, ft.PageView)]
    assert not [c for c in walk(body) if isinstance(c.data, dict) and "ticket_dots" in c.data]
    assert "TGV 9339" in texts(body)


def test_the_carousel_opens_on_the_ticket_chosen(world: dict[str, Any], tmp_path: Path) -> None:
    """A ticket chosen from a notification or a traveller's row opens on its page."""
    two(world, tmp_path)
    shell: Shell = world["shell"]
    second_one = next(r for t in shell.trips for r in t.reservations if r.reference == "B2")
    asyncio.run(shell.show_ticket(second_one))
    shell._on_ticket(second_one)
    view = next(c for c in walk(shell.body) if isinstance(c, ft.PageView))
    assert view.selected_index == 1
