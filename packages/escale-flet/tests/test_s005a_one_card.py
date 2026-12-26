"""S005a — one card for everyone on a train."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.batches import batch_of, incidence
from escale_core.importer import reservation_from_jsonld
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.trips import group
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, texts, walk
from escale_flet.timeline import trip_view

NOW = datetime.fromisoformat("2027-07-01T10:00:00+02:00")


def ticket(name: str, ref: str, number: str = "TGV 9339", seat: str = "41") -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": ref,
            "underName": {"@type": "Person", "name": name},
            "reservedTicket": {
                "@type": "Ticket",
                "ticketToken": f"qrCode:{ref}",
                "ticketedSeat": {"@type": "Seat", "seatSection": "12", "seatNumber": seat},
            },
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": number,
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "departureTime": "2027-07-08T10:00:00+02:00",
                "arrivalTime": "2027-07-08T12:00:00+02:00",
            },
        },
        (),
    )
    assert r is not None
    return r


def cards(view: ft.Control) -> list[Any]:
    return [c for c in walk(view) if isinstance(c.data, dict) and "segment" in c.data]


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


@scenario("S005a.feature", "Two travellers on one train")
def test_two_travellers_on_one_train() -> None:
    pass


@scenario("S005a.feature", "Each traveller's ticket")
def test_each_travellers_ticket() -> None:
    pass


@scenario("S005a.feature", "Another train is another card")
def test_another_train_is_another_card() -> None:
    pass


@given("a ticket for Alix and a ticket for Léa on TGV 9339 on 8 July")
@given("that train's card")
def alix_and_lea(world: dict[str, Any]) -> None:
    world["bookings"] = [ticket("Alix", "A1"), ticket("Léa", "B2", seat="42")]


@given("a ticket for Alix on TGV 9339 and one on IC 9264 on 8 July")
def two_trains(world: dict[str, Any]) -> None:
    world["bookings"] = [ticket("Alix", "A1"), ticket("Alix", "C3", "IC 9264")]


@when("the trip is shown")
def shown(world: dict[str, Any]) -> None:
    [trip] = group(world["bookings"])
    world["view"] = trip_view(trip, NOW)


@then("there is one card for that train, saying 2 travellers")
def one_card(world: dict[str, Any]) -> None:
    assert len(cards(world["view"])) == 1
    assert "2 travellers" in texts(world["view"])


@then("there are two cards")
def two_cards(world: dict[str, Any]) -> None:
    assert len(cards(world["view"])) == 2


@when('the user chooses "Ticket"')
def choose_ticket(world: dict[str, Any], tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "s.json")
    settings.save_option(WELCOMED, True)
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, world["bookings"]))
    page = FakePage(width=1000)
    shell = Shell(store=store, clock=lambda: NOW, options=settings)
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.refresh())
    [first] = [r for t in shell.trips for r in t.reservations if r.reference == "A1"]
    shell._on_ticket(first)
    world["page"], world["shell"] = page, shell


@then("Escale asks whose ticket: Alix or Léa")
def asks_whose(world: dict[str, Any]) -> None:
    page: FakePage = world["page"]
    shown = texts(page.dialog)
    assert "Whose ticket?" in shown and "Alix" in shown and "Léa" in shown
    [lea] = [
        c for c in walk(page.dialog) if isinstance(c.data, dict) and c.data.get("whose") == "Léa"
    ]
    asyncio.run(lea.on_click(None))
    shell: Shell = world["shell"]
    assert shell.ticket is not None and shell.ticket.reference == "B2"


# --- around the scenarios ---


def test_a_batch_needs_the_same_train_time_and_station() -> None:
    alix, lea, other = ticket("Alix", "A1"), ticket("Léa", "B2"), ticket("Léa", "C3", "IC 1")
    assert incidence(alix) == incidence(lea) and incidence(alix) != incidence(other)
    assert batch_of(lea, [alix, lea, other]) == (alix, lea)


def test_the_detail_lists_every_traveller_and_their_seat(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "s.json")
    settings.save_option(WELCOMED, True)
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [ticket("Alix", "A1"), ticket("Léa", "B2", seat="42")]))
    shell = Shell(store=store, clock=lambda: NOW, options=settings)
    shell.mount(cast(ft.Page, FakePage(width=1000)))
    asyncio.run(shell.refresh())
    [first] = [r for t in shell.trips for r in t.reservations if r.reference == "A1"]
    shell.open_detail(first)
    shown = texts(shell.body)
    assert any("Alix (seat 41)" in t and "Léa (seat 42)" in t for t in shown)


def test_the_jump_index_and_the_clock_line_come_once() -> None:
    from escale_flet.timeline import jump_entries

    [trip] = group([ticket("Alix", "A1"), ticket("Léa", "B2")])
    assert len(jump_entries(trip, lambda r: None)) == 1
