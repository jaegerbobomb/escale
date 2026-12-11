"""S043a — "Get There" hands a journey's departure place to the user's routing app."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.maps import departure_place, directions
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, action

LEAVES = datetime.fromisoformat("2026-12-12T10:12:00+01:00")
GARE_DE_LYON = {
    "@type": "TrainStation",
    "name": "Paris Gare de Lyon",
    "geo": {"@type": "GeoCoordinates", "latitude": 48.8443, "longitude": 2.3743},
}


def train(station: dict[str, Any]) -> dict[str, Any]:
    return {
        "@type": "TrainReservation",
        "reservationNumber": "T1",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 6613",
            "departureStation": station,
            "departureTime": LEAVES.isoformat(),
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "arrivalTime": (LEAVES + timedelta(hours=2)).isoformat(),
        },
    }


class World:
    def __init__(self, platform: ft.PagePlatform = ft.PagePlatform.ANDROID) -> None:
        self.page = FakePage(width=400, platform=platform)
        self.launched: list[str] = []
        self.handled = {"geo"}

    async def launch(self, url: str) -> None:
        self.launched.append(url)

    async def can_launch(self, url: str) -> bool:
        return url.split(":", 1)[0] in self.handled

    def show(self, raw: dict[str, Any]) -> None:
        store = InMemoryReservationStore()
        r = reservation_from_jsonld(raw, ())
        assert r is not None
        asyncio.run(store.add(None, [r]))
        self.shell = Shell(
            store=store,
            clock=lambda: LEAVES - timedelta(hours=2),
            launch=self.launch,
            can_launch=self.can_launch,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def get_there(self) -> None:
        asyncio.run(action(self.shell.body, "Get There").on_click(None))


@pytest.fixture
def world() -> World:
    return World()


@scenario("S043a.feature", "To the station")
def test_to_the_station() -> None:
    pass


@scenario("S043a.feature", "Nowhere to go")
def test_nowhere_to_go() -> None:
    pass


@given("a train from Paris Gare de Lyon, the station with coordinates")
def from_gare_de_lyon(world: World) -> None:
    world.show(train(GARE_DE_LYON))


@when('the user chooses "Get There" on the train\'s detail')
def chooses(world: World) -> None:
    world.get_there()


@then("Escale opens a `geo:` link to Paris Gare de Lyon")
def geo_link(world: World) -> None:
    assert world.launched == ["geo:48.8443,2.3743?q=48.8443,2.3743(Paris%20Gare%20de%20Lyon)"]


@given("a train whose departure station has no coordinates and no address")
def nowhere(world: World) -> None:
    world.show(train({"@type": "TrainStation", "name": "Somewhere"}))


@then('its detail offers no "Get There"')
def no_action(world: World) -> None:
    with pytest.raises(LookupError):
        action(world.shell.body, "Get There")


# --- around the scenarios ---


def test_on_linux_the_directions_page() -> None:
    world = World(ft.PagePlatform.LINUX)
    world.show(train(GARE_DE_LYON))
    world.get_there()
    assert world.launched == ["https://www.openstreetmap.org/directions?route=%3B48.8443%2C2.3743"]


def test_a_phone_with_no_map_app_gets_the_directions_page() -> None:
    world = World()
    world.handled = set()
    world.show(train(GARE_DE_LYON))
    world.get_there()
    assert world.launched[0].startswith("https://www.openstreetmap.org/directions")


def test_a_flight_leaves_from_its_airport_and_a_stay_has_no_departure() -> None:
    flight = reservation_from_jsonld(
        {
            "@type": "FlightReservation",
            "reservationFor": {
                "@type": "Flight",
                "departureAirport": {
                    "@type": "Airport",
                    "name": "Paris Charles de Gaulle",
                    "iataCode": "CDG",
                    "geo": {"@type": "GeoCoordinates", "latitude": 49.0097, "longitude": 2.5479},
                },
            },
        },
        (),
    )
    links = directions(departure_place(flight))
    assert links is not None and links.geo.startswith("geo:49.0097,2.5479")
    stay = reservation_from_jsonld(
        {"@type": "LodgingReservation", "reservationFor": {"@type": "LodgingBusiness"}}, ()
    )
    assert departure_place(stay) is None


def test_by_address_only_the_place_itself() -> None:
    station = {
        "@type": "TrainStation",
        "name": "Gare de Lyon",
        "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
    }
    links = directions(station)
    assert links is not None
    assert links.geo == "geo:0,0?q=Paris"
    assert links.web == "https://www.openstreetmap.org/search?query=Paris"
