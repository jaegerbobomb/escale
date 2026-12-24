"""S090 — the timetable's times offered on the detail, used, or not now."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlparse

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_core.transitous import Transitous
from escale_flet.shell import WELCOMED, Shell, Tab
from escale_flet.testing import FakePage, button, texts, walk

DATA = Path(__file__).parents[2] / "escale-core" / "tests" / "data" / "transitous"
NOW = datetime.fromisoformat("2026-12-23T15:00:00+01:00")


class Server:
    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        endpoint = urlparse(url).path.rsplit("/", 1)[-1]
        if "pageCursor" in url:
            return {"stopTimes": []}
        name = {
            "reverse-geocode": "reverse-paris-montparnasse.json",
            "stoptimes": "stoptimes-paris-montparnasse-long-distance.json",
            "trip": "trip-tgv-8905.json",
        }[endpoint]
        return json.loads((DATA / name).read_text())


def tgv(leaves: str, arrives: str) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 8905",
                "departureStation": {
                    "@type": "TrainStation",
                    "name": "Paris Montparnasse",
                    "geo": {"@type": "GeoCoordinates", "latitude": 48.8393, "longitude": 2.3183},
                },
                "arrivalStation": {
                    "@type": "TrainStation",
                    "name": "Saint-Nazaire",
                    "geo": {"@type": "GeoCoordinates", "latitude": 47.2866, "longitude": -2.2117},
                },
                "departureTime": leaves,
                "arrivalTime": arrives,
            },
        },
        (),
    )
    assert r is not None
    return r


class World:
    def __init__(self, folder: Path, leaves: str, arrives: str) -> None:
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, True)
        self.settings = settings
        self.store = InMemoryReservationStore()
        asyncio.run(self.store.add(None, [tgv(leaves, arrives)]))
        self.shell = Shell(
            store=self.store,
            clock=lambda: NOW,
            sources=sources,
            options=settings,
            live=Transitous(Server(), allowed=lambda: sources.enabled(TRANSIT_LIVE)),
        )
        self.shell.mount(cast(ft.Page, FakePage(width=1000)))
        asyncio.run(self.shell.refresh())

    def open(self) -> None:
        assert self.shell.trip is not None
        self.shell.selected = Tab.CURRENT
        self.shell.open_detail(self.shell.trip.reservations[0])

    def offers(self) -> list[str]:
        return [
            c.data["timetable"]
            for c in walk(self.shell.body)
            if isinstance(c.data, dict) and "timetable" in c.data
        ]

    def booked(self) -> Any:
        [r] = asyncio.run(self.store.reservations())
        return r


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S090.feature", "A wrong time")
def test_a_wrong_time() -> None:
    pass


@scenario("S090.feature", "Using them")
def test_using_them() -> None:
    pass


@given("a booking for TGV 8905 from Paris Montparnasse on 23 December at 17:30")
def wrong(world: dict[str, Any]) -> None:
    world["leaves"] = "2026-12-23T17:30:00+01:00"


@when("Escale asks Transitous for live trains")
def asks(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], world["leaves"], "2026-12-23T20:30:00+01:00")


@then("its detail offers the timetable's 17:34 → 20:34")
def offered(world: dict[str, Any]) -> None:
    w: World = world["w"]
    w.open()
    assert w.offers() == ["The timetable says 17:34 → 20:34"]


@given("that offer")
def that_offer(world: dict[str, Any]) -> None:
    w = World(world["folder"], "2026-12-23T17:30:00+01:00", "2026-12-23T20:30:00+01:00")
    w.open()
    assert w.offers()
    world["w"] = w


@when('the user chooses "Use These Times"')
def uses(world: dict[str, Any]) -> None:
    asyncio.run(button(world["w"].shell.body, "Use These Times").on_click(None))


@then("the booking leaves at 17:34 and arrives at 20:34")
def used(world: dict[str, Any]) -> None:
    w: World = world["w"]
    r = w.booked()
    assert r.departure.time == datetime.fromisoformat("2026-12-23T17:34:00+01:00")
    assert r.arrival.time == datetime.fromisoformat("2026-12-23T20:34:00+01:00")
    assert w.offers() == []  # the detail, open on it, offers nothing more


# --- around the scenarios ---


def test_a_wrong_arrival_shows_on_the_card(tmp_path: Path) -> None:
    w = World(tmp_path, "2026-12-23T17:34:00+01:00", "2026-12-23T20:00:00+01:00")
    assert "Timetable: arrives 20:34" in texts(w.shell.body)


def test_not_now_hides_it_and_is_kept(tmp_path: Path) -> None:
    w = World(tmp_path, "2026-12-23T17:30:00+01:00", "2026-12-23T20:30:00+01:00")
    w.open()
    button(w.shell.body, "Not Now").on_click(None)
    assert w.offers() == []
    assert any(k.startswith("timetable:") for k in w.settings.ignored())
    assert w.booked().departure.time == datetime.fromisoformat("2026-12-23T17:30:00+01:00")


def test_right_times_offer_nothing(tmp_path: Path) -> None:
    w = World(tmp_path, "2026-12-23T17:34:00+01:00", "2026-12-23T20:34:00+01:00")
    w.open()
    assert w.offers() == []
