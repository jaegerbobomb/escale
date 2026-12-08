"""S079 — the import sheet and a toast say what a newer file does to known bookings."""

from __future__ import annotations

import asyncio
import json
import zipfile
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.extraction import ExtractedReservation
from escale_core.importer import Importer, reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_core.tickets import ticket_of
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, texts

TOKEN = "aztecCode:M1DOE/JANE            EABC123 CDGLHRAF 1680 341Y012A0042 100"


def flight(token: str | None = None) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "@type": "FlightReservation",
        "reservationNumber": "ABC123",
        "underName": {"@type": "Person", "name": "Jane Doe"},
        "reservationFor": {
            "@type": "Flight",
            "flightNumber": "1680",
            "airline": {"@type": "Airline", "iataCode": "AF"},
            "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
            "departureTime": "2027-12-07T10:30:00+01:00",
            "arrivalAirport": {"@type": "Airport", "iataCode": "LHR"},
            "arrivalTime": "2027-12-07T11:00:00+00:00",
        },
    }
    if token:
        raw["reservedTicket"] = {"@type": "Ticket", "ticketToken": token}
    return raw


def export(path: Path, *reservations: dict[str, Any]) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        for n, r in enumerate(reservations):
            z.writestr(f"reservations/{n}.json", json.dumps(r))
    return path


class World:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.file = folder / "none.itinerary"
        self.shell = Shell(
            importer=Importer(FakeExtractor([]), self.store), choose_file=self._chosen
        )
        self.shell.mount(cast(ft.Page, self.page))

    async def _chosen(self) -> Path | None:
        return self.file

    def opens(self, name: str, *reservations: dict[str, Any]) -> list[str]:
        self.file = export(self.folder / name, *reservations)
        asyncio.run(self.shell.start_import())
        return texts(self.page.dialog)

    def confirms(self, label: str) -> None:
        click(button(self.page.dialog, label))

    def toast(self) -> str:
        assert isinstance(self.page.dialog, ft.SnackBar)
        return " ".join(texts(self.page.dialog))


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S079.feature", "A newer export adds the ticket")
def test_a_newer_export_adds_the_ticket() -> None:
    pass


@scenario("S079.feature", "Nothing new")
def test_nothing_new() -> None:
    pass


@given("a flight imported from an `.itinerary` file, without its ticket")
def flight_without_ticket(world: World) -> None:
    world.opens("first.itinerary", flight())
    world.confirms("Add to trip")


@when("a newer export, in which the boarding pass was scanned, is imported")
def newer_export(world: World) -> None:
    world.opens("newer.itinerary", flight(TOKEN))


@then("the confirmation says the flight gets its ticket")
def says_gets_ticket(world: World) -> None:
    shown = texts(world.page.dialog)
    assert "In Escale" in shown and "Gets its ticket" in shown


@then("after confirming, the flight's full-screen ticket shows the boarding pass barcode")
def has_ticket(world: World) -> None:
    world.confirms("Update")
    [stored] = asyncio.run(world.store.reservations())
    barcode = ticket_of(stored).barcode
    assert barcode is not None and barcode.kind == "aztec"


@then("Escale says one booking was updated")
def says_updated(world: World) -> None:
    assert world.toast() == "1 booking updated."


@given("the same `.itinerary` file was already imported")
def imported_once(world: World) -> None:
    flight_without_ticket(world)


@when("it is imported again and confirmed")
def imported_again(world: World) -> None:
    shown = world.opens("again.itinerary", flight())
    assert "Nothing new" in shown
    world.confirms("Add to trip")


@then("Escale says nothing was new")
def says_nothing_new(world: World) -> None:
    assert world.toast() == "Nothing new: already in Escale."


# --- details the scenarios do not spell out ---


def test_a_first_import_says_it_was_added(world: World) -> None:
    world.opens("first.itinerary", flight())
    world.confirms("Add to trip")
    assert world.toast() == "1 booking added."


def test_a_new_and_an_updated_booking_are_both_counted(world: World) -> None:
    flight_without_ticket(world)
    other = {**flight(), "reservationNumber": "XYZ789"}
    shown = world.opens("both.itinerary", flight(TOKEN), other)
    assert "Gets its ticket" in shown
    world.confirms("Add to trip")
    assert world.toast() == "1 booking added, 1 updated."


def boarding_pass() -> dict[str, Any]:
    """The flight as KDE Itinerary keeps a boarding pass it scanned on its own: the day,
    no time, the name in capitals (the maintainer's export, 2026-12-08)."""
    raw = flight(TOKEN)
    trip = raw["reservationFor"]
    del trip["departureTime"], trip["arrivalTime"]
    trip["departureDay"] = "2027-12-07"
    raw["underName"] = {"@type": "Person", "name": "JANE DOE"}
    return raw


def test_a_boarding_pass_known_by_its_day_updates_the_flight_in_its_trip(world: World) -> None:
    flight_without_ticket(world)
    shown = world.opens("scanned.itinerary", boarding_pass())
    assert "Gets its ticket" in shown
    assert "New trip" not in shown
    world.confirms("Update")
    assert world.toast() == "1 booking updated."
    [stored] = asyncio.run(world.store.reservations())
    assert ticket_of(stored).barcode is not None
    assert stored.departure is not None and stored.departure.time is not None


def parsed(raw: dict[str, Any]) -> ExtractedReservation:
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def test_the_copy_an_older_import_left_is_removed(world: World) -> None:
    flight_without_ticket(world)
    asyncio.run(world.store.add(None, [parsed(boarding_pass())]))
    world.opens("scanned.itinerary", boarding_pass())
    world.confirms("Update")
    assert world.toast() == "1 booking updated, 1 duplicate removed."
    assert len(asyncio.run(world.store.reservations())) == 1
