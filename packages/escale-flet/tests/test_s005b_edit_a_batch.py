"""S005b — edit or delete a batch of travellers."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, walk

NOW = datetime.fromisoformat("2027-07-01T10:00:00+02:00")


def ticket(name: str, ref: str, seat: str) -> Any:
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
                "trainNumber": "TGV 9339",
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


class World:
    def __init__(self, folder: Path) -> None:
        settings = SettingsFile(folder / "s.json")
        settings.save_option(WELCOMED, True)
        self.store = InMemoryReservationStore()
        asyncio.run(self.store.add(None, [ticket("Alix", "A1", "41"), ticket("Léa", "B2", "42")]))
        self.page = FakePage(width=1000)
        self.shell = Shell(store=self.store, clock=lambda: NOW, options=settings)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def booking(self, ref: str) -> Any:
        found = [r for r in asyncio.run(self.store.reservations()) if r.reference == ref]
        return found[0] if found else None

    def click(self, key: str, value: Any = True) -> None:
        [button] = [
            c
            for c in walk(self.page.dialog)
            if isinstance(c.data, dict) and c.data.get(key) == value
        ]
        asyncio.run(button.on_click(None))


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"w": World(tmp_path)}


@scenario("S005b.feature", "A new time for everyone")
def test_a_new_time_for_everyone() -> None:
    pass


@scenario("S005b.feature", "Delete one traveller")
def test_delete_one_traveller() -> None:
    pass


@given("a batch for Alix and Léa on TGV 9339")
def batch(world: dict[str, Any]) -> None:
    w: World = world["w"]
    w.shell.open_detail(w.booking("A1"))


@when("the user changes its departure time to 10:12 and saves")
def new_time(world: dict[str, Any]) -> None:
    w: World = world["w"]
    kind, _ = w.shell._editor_for(w.shell.detail)  # type: ignore[misc, arg-type]
    assert w.shell.detail is not None
    values = replace(kind.read(w.shell.detail), departure_time="10:12")
    w.shell.edit()
    asyncio.run(w.shell.save_edit(values))


@then("both Alix's and Léa's reservations leave at 10:12")
def both_moved(world: dict[str, Any]) -> None:
    w: World = world["w"]
    for ref in ("A1", "B2"):
        assert w.booking(ref).departure.time.strftime("%H:%M") == "10:12", ref
    assert w.booking("B2").raw["underName"]["name"] == "Léa"  # her own fields stay hers
    assert w.booking("B2").raw["reservedTicket"]["ticketedSeat"]["seatNumber"] == "42"


@when('the user deletes it and chooses "Only Léa"')
def delete_lea(world: dict[str, Any]) -> None:
    w: World = world["w"]
    w.shell.open_detail(w.booking("B2"))
    w.shell._on_delete_booking(None)
    w.click("delete_only", "Léa")


@then("Alix's reservation is kept")
def alix_kept(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert w.booking("A1") is not None and w.booking("B2") is None


def test_delete_everyone(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.shell.open_detail(w.booking("A1"))
    w.shell._on_delete_booking(None)
    w.click("delete_everyone")
    assert w.booking("A1") is None and w.booking("B2") is None


def test_a_name_changed_is_only_that_traveller_s(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.shell.open_detail(w.booking("A1"))
    kind, _ = w.shell._editor_for(w.shell.detail)  # type: ignore[misc, arg-type]
    assert w.shell.detail is not None
    values = replace(kind.read(w.shell.detail), under_name="Alix Martin")
    w.shell.edit()
    asyncio.run(w.shell.save_edit(values))
    assert w.booking("B2").raw["underName"]["name"] == "Léa"
