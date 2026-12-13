"""S084 — a warning on a flight to an airport far from the city its name suggests."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, button, texts, walk

LEAVES = datetime.fromisoformat("2026-12-12T10:15:00+01:00")


def flight(number: str, leaves: datetime, departs: str = "BCN", arrives: str = "BVA") -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "FlightReservation",
            "reservationNumber": number,
            "reservationFor": {
                "@type": "Flight",
                "flightNumber": "8312",
                "airline": {"@type": "Airline", "iataCode": "FR"},
                "departureAirport": {"@type": "Airport", "iataCode": departs},
                "departureTime": leaves.isoformat(),
                "arrivalAirport": {"@type": "Airport", "iataCode": arrives},
                "arrivalTime": (leaves + timedelta(hours=2)).isoformat(),
            },
        },
        (),
    )
    assert r is not None
    return r


def warnings(control: Any) -> list[str]:
    """The texts of the warnings in ``control``."""
    return [
        c.data["misleading"]
        for c in walk(control)
        if isinstance(c.data, dict) and "misleading" in c.data
    ]


class World:
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=400)
        self.settings = SettingsFile(folder / "settings.json")
        self.store = InMemoryReservationStore()

    def start(self, *bookings: Any) -> None:
        asyncio.run(self.store.add(None, list(bookings)))
        self.shell = Shell(
            store=self.store,
            clock=lambda: LEAVES - timedelta(hours=3),
            options=self.settings,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def open(self, number: str) -> None:
        found = next(
            r
            for t in self.shell.trips
            for r in t.reservations
            if r.raw["reservationNumber"] == number
        )
        self.shell.browsed = next(t for t in self.shell.trips if found in t.reservations)
        self.shell.selected = Tab.TRIPS
        self.shell.open_detail(found)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S084.feature", "Beauvais")
def test_beauvais() -> None:
    pass


@scenario("S084.feature", "Ignored for the trip")
def test_ignored_for_the_trip() -> None:
    pass


@given("a flight arriving at Beauvais (BVA)")
def to_beauvais(world: World) -> None:
    world.start(flight("F1", LEAVES))


@when("the user opens the flight")
def opens(world: World) -> None:
    world.open("F1")


@then("a warning says Beauvais is about 70 km from Paris")
def warned(world: World) -> None:
    [text] = warnings(world.shell.body)
    assert text == (
        "Beauvais-Tillé Airport (BVA) is about 70 km from Paris as the crow flies."
        " Plan the way there."
    )


@given("that warning")
def that_warning(world: World) -> None:
    # two trips a month apart, each flying to Beauvais and back
    later = LEAVES + timedelta(days=30)
    world.start(
        flight("F1", LEAVES),
        flight("F2", LEAVES + timedelta(days=3), "BVA", "BCN"),
        flight("F3", later),
    )
    world.open("F1")
    assert warnings(world.shell.body)


@when('the user chooses "Ignore for This Trip"')
def ignores_for_the_trip(world: World) -> None:
    button(world.shell.body, "Ignore for This Trip").on_click(None)


@then("it is not shown again in that trip, and still is in another")
def not_again(world: World) -> None:
    assert warnings(world.shell.body) == []
    world.open("F2")
    assert warnings(world.shell.body) == []
    world.open("F3")
    assert len(warnings(world.shell.body)) == 1
    # kept on the device: Escale remembers it when it starts again
    assert SettingsFile(world.settings.path).ignored() == world.shell.ignored != frozenset()


# --- around the scenarios ---


def test_ignore_always_hides_it_in_every_trip(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.start(flight("F1", LEAVES), flight("F3", LEAVES + timedelta(days=30)))
    world.open("F1")
    button(world.shell.body, "Ignore Always").on_click(None)
    world.open("F3")
    assert warnings(world.shell.body) == []
    assert world.settings.ignored() == {"always:BVA"}


def test_the_timeline_card_carries_it(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.start(flight("F1", LEAVES))
    world.shell.selected = Tab.CURRENT
    world.shell.detail = None
    world.shell._apply()
    assert "BVA: about 70 km from Paris" in texts(world.shell.body)


def test_no_warning_for_another_airport(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.start(flight("F1", LEAVES, "BCN", "CDG"))
    world.open("F1")
    assert warnings(world.shell.body) == []
