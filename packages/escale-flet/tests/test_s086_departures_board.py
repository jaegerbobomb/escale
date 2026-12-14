"""S086 — "Departures" on a train's detail: the next departures from its station."""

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

from escale_core.adapters.transitous_board import TransitousBoard
from escale_core.connections import Journey, Query
from escale_core.departures import guarded_pair
from escale_core.importer import reservation_from_jsonld
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_flet.connections_view import SAID
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, action, texts, walk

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
        }[path.rsplit("/", 1)[-1]]
        return json.loads((DATA / name).read_text())


class NoPlanner:
    async def plan(self, query: Query) -> list[Journey]:
        return []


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
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "departureTime": LEAVES.isoformat(),
                "arrivalTime": "2026-12-02T13:56:00+01:00",
            },
        },
        (),
    )
    assert r is not None
    return r


class World:
    def __init__(self, folder: Path, on: bool = True) -> None:
        self.server = Server()
        self.page = FakePage(width=400)
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, on)
        store = InMemoryReservationStore()
        asyncio.run(store.add(None, [tgv()]))
        now = LEAVES - timedelta(hours=1)
        planner, departures = guarded_pair(
            NoPlanner(),
            TransitousBoard(self.server),
            lambda: sources.enabled(TRANSIT_LIVE),
            lambda: now,
        )
        self.shell = Shell(
            store=store,
            clock=lambda: now,
            sources=sources,
            options=settings,
            planner=planner,
            departures=departures,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def open_departures(self) -> None:
        asyncio.run(action(self.shell.body, "Departures").on_click(None))

    def sheet(self) -> Any:
        return self.page.dialogs[-1]

    def rows(self) -> list[Any]:
        return [c for c in walk(self.sheet()) if isinstance(c.data, dict) and "departure" in c.data]


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S086.feature", "The board")
def test_the_board() -> None:
    pass


@scenario("S086.feature", "Live trains off")
def test_live_trains_off() -> None:
    pass


@given("a train from Paris Gare de Lyon at 11:52")
def a_train(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"])


@given('the "Live trains from Transitous" source is off')
def off(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], on=False)


@when('the user opens "Departures"')
def opens(world: dict[str, Any]) -> None:
    world["w"].open_departures()


@then("it lists the departures Transitous gives from 11:52, TGV INOUI 6613 on platform 13")
def listed(world: dict[str, Any]) -> None:
    w = world["w"]
    assert "Paris Gare de Lyon · from 11:52" in texts(w.sheet())
    rows = w.rows()
    assert len(rows) == 5  # the four RER leaving before 11:52 are left out
    tgv_row = next(r for r in rows if r.data["departure"].line == "TGV INOUI 6613")
    assert texts(tgv_row) == ["11:52", "TGV INOUI 6613", "Platform 13"]
    assert w.server.calls[-1].endswith("/stoptimes")


@then("it says live trains are off, and nothing is asked")
def said_off(world: dict[str, Any]) -> None:
    w = world["w"]
    assert SAID["off"] in texts(w.sheet())
    assert w.server.calls == []


# --- around the scenarios ---


def test_a_stay_has_no_departures(tmp_path: Path) -> None:
    from escale_flet.detail_view import detail_view

    stay = reservation_from_jsonld(
        {"@type": "LodgingReservation", "reservationFor": {"@type": "Hotel", "name": "H"}}, ()
    )
    assert stay is not None
    with pytest.raises(LookupError):
        action(detail_view(stay, None), "Departures")


def test_a_late_and_a_cancelled_departure(tmp_path: Path) -> None:
    from escale_core.departures import Departure
    from escale_flet.departures_view import departure_row

    at = LEAVES
    late = departure_row(Departure("TER", "Dijon", at, at + timedelta(minutes=7), "4"), at.tzinfo)
    assert texts(late)[:2] == ["11:52", "11:59"]
    gone = departure_row(Departure("TER", "Dijon", at, at, "4", cancelled=True), at.tzinfo)
    assert "Cancelled" in texts(gone) and "Platform 4" not in texts(gone)
