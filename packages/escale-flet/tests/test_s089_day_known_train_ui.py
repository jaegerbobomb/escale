"""S089 — a train known only by its day, followed and given its times, through the shell."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import parse_qs, urlparse

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_core.transitous import Transitous
from escale_flet.shell import NOT_TRACKED, WELCOMED, Shell
from escale_flet.testing import FakePage, texts

DATA = Path(__file__).parents[2] / "escale-core" / "tests" / "data" / "transitous"
NOW = datetime.fromisoformat("2026-12-23T09:00:00+01:00")


class Server:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        parsed = urlparse(url)
        endpoint = parsed.path.rsplit("/", 1)[-1]
        self.calls.append(endpoint)
        if endpoint == "stoptimes" and "pageCursor" in parse_qs(parsed.query):
            return {"stopTimes": []}
        name = {
            "reverse-geocode": "reverse-paris-montparnasse.json",
            "stoptimes": "stoptimes-paris-montparnasse-long-distance.json",
            "trip": "trip-tgv-8905.json",
        }[endpoint]
        return json.loads((DATA / name).read_text())


def train(number: str | None) -> Any:
    trip: dict[str, Any] = {
        "@type": "TrainTrip",
        "departureDay": "2026-12-23",
        "departureStation": {
            "@type": "TrainStation",
            "name": "Paris Montparnasse Hall 1 & 2",
            "geo": {"@type": "GeoCoordinates", "latitude": 48.8393, "longitude": 2.3183},
        },
        "arrivalStation": {
            "@type": "TrainStation",
            "name": "Saint-Nazaire",
            "geo": {"@type": "GeoCoordinates", "latitude": 47.2866, "longitude": -2.2117},
        },
    }
    if number:
        trip["trainNumber"] = number
    r = reservation_from_jsonld(
        {"@type": "TrainReservation", "reservationNumber": "T1", "reservationFor": trip}, ()
    )
    assert r is not None
    return r


class World:
    def __init__(self, folder: Path, number: str | None) -> None:
        self.server = Server()
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, True)
        self.store = InMemoryReservationStore()
        asyncio.run(self.store.add(None, [train(number)]))
        self.shell = Shell(
            store=self.store,
            clock=lambda: NOW,
            sources=sources,
            options=settings,
            live=Transitous(self.server, allowed=lambda: sources.enabled(TRANSIT_LIVE)),
        )
        self.shell.mount(cast(ft.Page, FakePage(width=1000)))

    def booked(self) -> Any:
        [r] = asyncio.run(self.store.reservations())
        return r


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S089.feature", "A TGV known by its day")
def test_a_tgv_known_by_its_day() -> None:
    pass


@scenario("S089.feature", "No number, no time")
def test_no_number_no_time() -> None:
    pass


@given("a booking for TGV 8905 from Paris Montparnasse on 23 December, with no time")
def tgv_8905(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], "08905")


@given("a train booked for a day, with neither a time nor a number")
def no_number(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], None)


@when("Escale asks Transitous for live trains")
def asks(world: dict[str, Any]) -> None:
    asyncio.run(world["w"].shell.refresh())  # refresh() asks for live data


@then("the train is followed, and its booking gets 17:34 from Paris and 20:34 at Saint-Nazaire")
def followed(world: dict[str, Any]) -> None:
    w: World = world["w"]
    r = w.booked()
    assert r.departure.time == datetime.fromisoformat("2026-12-23T17:34:00+01:00")
    assert r.arrival.time == datetime.fromisoformat("2026-12-23T20:34:00+01:00")
    assert w.shell.tracking(r) == "Live"
    assert "17:34" in texts(w.shell.body) and "20:34" in texts(w.shell.body)


@then("its detail says it is not tracked as it has no departure time, and nothing is asked")
def not_tracked(world: dict[str, Any]) -> None:
    w: World = world["w"]
    r = w.booked()
    assert w.shell.tracking(r) == NOT_TRACKED["no time"]
    assert w.server.calls == []


def test_opening_the_detail_after_its_day_fills_the_times(tmp_path: Path) -> None:
    """The day is over, so the refresh no longer follows the train; opening its detail
    asks Transitous once (S085), and that answer fills the times too."""
    world = World(tmp_path, "08905")
    later = datetime.fromisoformat("2026-12-24T10:00:00+01:00")
    world.shell.clock = lambda: later
    asyncio.run(world.shell.refresh())
    assert world.server.calls == []  # not followed: its day is over
    trip = world.shell.trips[0]
    world.shell.browsed = trip
    from escale_flet.shell import Tab

    world.shell.selected = Tab.TRIPS
    world.shell.open_detail(trip.reservations[0])
    r = world.booked()
    assert r.departure.time == datetime.fromisoformat("2026-12-23T17:34:00+01:00")
    assert r.arrival.time == datetime.fromisoformat("2026-12-23T20:34:00+01:00")
    detail = world.shell.detail
    assert detail is not None and detail.departure is not None
    assert detail.departure.time is not None  # the detail open shows the booking filled
