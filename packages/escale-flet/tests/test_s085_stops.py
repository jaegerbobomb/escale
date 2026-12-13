"""S085 — the stops between a train's departure and its arrival, from Transitous."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta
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
from escale_core.transitous import Call, Live, Stop, Transitous
from escale_flet.shell import STOPS_SAID, WELCOMED, Shell
from escale_flet.testing import FakePage, walk

DATA = Path(__file__).parents[2] / "escale-core" / "tests" / "data" / "transitous"
LEAVES = datetime.fromisoformat("2026-12-02T11:52:00+01:00")


class Server:
    """Answers as api.transitous.org did on 2026-12-02 (the S040a fixtures)."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        path = urlparse(url).path
        self.calls.append(path)
        name = {
            "reverse-geocode": "reverse-paris-gare-de-lyon.json",
            "stoptimes": "stoptimes-paris-gare-de-lyon.json",
            "trip": "trip-tgv-6613.json",
        }[path.rsplit("/", 1)[-1]]
        return json.loads((DATA / name).read_text())


def tgv() -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV INOUI 6613",
                "departureStation": {
                    "@type": "TrainStation",
                    "name": "Paris Gare de Lyon",
                    "geo": {"@type": "GeoCoordinates", "latitude": 48.8449, "longitude": 2.3735},
                },
                "arrivalStation": {
                    "@type": "TrainStation",
                    "name": "Lyon Part-Dieu",
                    "geo": {"@type": "GeoCoordinates", "latitude": 45.7606, "longitude": 4.8594},
                },
                "departureTime": LEAVES.isoformat(),
                "arrivalTime": "2026-12-02T13:56:00+01:00",
            },
        },
        (),
    )
    assert r is not None
    return r


class World:
    def __init__(self, folder: Path, on: bool = True, now: datetime | None = None) -> None:
        self.server = Server()
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, on)
        store = InMemoryReservationStore()
        asyncio.run(store.add(None, [tgv()]))
        self.shell = Shell(
            store=store,
            clock=lambda: now or LEAVES - timedelta(days=3),  # days ahead: not followed yet
            sources=sources,
            options=settings,
            live=Transitous(self.server, allowed=lambda: sources.enabled(TRANSIT_LIVE)),
        )
        self.shell.mount(cast(ft.Page, FakePage(width=400)))
        asyncio.run(self.shell.refresh())
        assert self.shell.trip is not None

    def open(self) -> None:
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def stops(self) -> list[Any]:
        return [c for c in walk(self.shell.body) if isinstance(c.data, dict) and "call" in c.data]

    def said(self) -> list[str]:
        return [
            c.data["stops_said"]
            for c in walk(self.shell.body)
            if isinstance(c.data, dict) and "stops_said" in c.data
        ]


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S085.feature", "The stops of a train")
def test_the_stops_of_a_train() -> None:
    pass


@scenario("S085.feature", "Live trains off")
def test_live_trains_off() -> None:
    pass


@given("a followed TGV 6613 from Paris Gare de Lyon to Lyon Part-Dieu")
def followed(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"])


@given('the "Live trains from Transitous" source is off')
def off(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], on=False)


@when("the user opens its detail")
@when("the user opens a train's detail")
def opens(world: dict[str, Any]) -> None:
    world["w"].open()


@then("it lists Le Creusot-TGV between them, at 13:12, platform 3")
def listed(world: dict[str, Any]) -> None:
    [stop] = world["w"].stops()
    shown = [c.value for c in walk(stop) if isinstance(c, ft.Text)]
    assert shown == ["13:12", "Le Creusot-TGV", "Platform 3"]
    assert stop.data["passed"] is False


@then("the stops section says live trains are off, and nothing is asked")
def said_off(world: dict[str, Any]) -> None:
    assert world["w"].said() == [STOPS_SAID["off"]]
    assert world["w"].server.calls == []


# --- around the scenarios ---


def test_asked_once_then_kept(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.open()
    asked = len(world.server.calls)
    assert world.server.calls == ["/api/v1/reverse-geocode", "/api/v1/stoptimes", "/api/v1/trip"]
    world.shell.detail = None
    world.open()
    assert len(world.server.calls) == asked


def test_a_late_stop_struck_through_and_a_passed_one_dimmed(tmp_path: Path) -> None:
    world = World(tmp_path, now=LEAVES + timedelta(hours=2))
    booked = datetime.fromisoformat("2026-12-02T12:30:00+01:00")
    late = Call("Mâcon-Loché TGV", Stop(booked, booked + timedelta(minutes=12), None))
    gone = Call("Le Creusot-TGV", Stop(LEAVES + timedelta(hours=1), None, "3"))
    world.shell._live = {ref: Live(True, stops=(gone, late)) for ref in world_refs(world)}
    world.open()
    first, second = world.stops()
    assert first.data["passed"] is True and first.opacity == 0.5
    times = [c for c in walk(second) if isinstance(c, ft.Text)]
    assert times[0].value == "12:30"
    assert times[0].style is not None
    assert times[0].style.decoration == ft.TextDecoration.LINE_THROUGH
    assert times[1].value == "12:42" and times[1].color == ft.Colors.ERROR


def world_refs(world: World) -> list[str]:
    from escale_flet.timeline import segment_ref

    assert world.shell.trip is not None
    return [segment_ref(r) for r in world.shell.trip.reservations]


def test_a_direct_train_says_so(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.shell._live = {ref: Live(True) for ref in world_refs(world)}
    world.open()
    assert world.said() == [STOPS_SAID["none"]]


def test_a_train_transitous_does_not_know(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.shell._live = {ref: Live(False, "not covered") for ref in world_refs(world)}
    world.open()
    assert world.said() == [STOPS_SAID["not covered"]]


def test_each_stop_at_its_own_time_zone(tmp_path: Path) -> None:
    world = World(tmp_path)
    at = datetime.fromisoformat("2026-12-02T12:00:00+00:00")
    ashford = Call("Ashford International", Stop(at, at, None), "Europe/London")
    world.shell._live = {ref: Live(True, stops=(ashford,)) for ref in world_refs(world)}
    world.open()
    [stop] = world.stops()
    assert next(c.value for c in walk(stop) if isinstance(c, ft.Text)) == "12:00"
