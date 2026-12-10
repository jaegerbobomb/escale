"""S041a — a refresh that finds a change notifies it, while Escale is open on Linux.

The notifier is a fake ``Notifier`` (the port); the freedesktop adapter is tested in the
core on a real D-Bus. Live data and the airline's web service are fakes too.
"""

from __future__ import annotations

import asyncio
import json
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core import http
from escale_core.importer import Importer, reservation_from_jsonld
from escale_core.notifications import Notice
from escale_core.pass_updates import PassUpdates
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import PASS_UPDATES, TRANSIT_LIVE
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.store import InMemoryReservationStore
from escale_core.transitous import Live, Stop
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage

LEAVES = datetime.fromisoformat("2026-12-10T10:12:00+01:00")


class Notifier:
    def __init__(self) -> None:
        self.told: list[Notice] = []

    async def notify(self, notice: Notice) -> None:
        self.told.append(notice)


class Transitous:
    def __init__(self) -> None:
        self.platform = "7"
        self.late = 0

    async def live(self, r: Any) -> Live:
        expected = LEAVES + timedelta(minutes=self.late)
        return Live(True, departure=Stop(LEAVES, expected, self.platform))


def train() -> dict[str, Any]:
    return {
        "@type": "TrainReservation",
        "reservationNumber": "T1",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 6613",
            "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "departurePlatform": "7",
            "departureTime": LEAVES.isoformat(),
            "arrivalTime": (LEAVES + timedelta(hours=2)).isoformat(),
        },
    }


def boarding_pass(folder: Path, gate: str) -> Path:
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": "pass.com.example.air",
        "serialNumber": "AB123",
        "webServiceURL": "https://passes.example.com/",
        "authenticationToken": "0123456789abcdef",
        "boardingPass": {"auxiliaryFields": [{"key": "gate", "value": gate}]},
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "boarding.pkpass"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pass.json", json.dumps(content))
    return path


class Extractor:
    """What KItinerary would read from the pass: the gate it gives."""

    async def extract(self, path: Path) -> list[dict[str, Any]]:
        with zipfile.ZipFile(path) as z:
            [field] = json.loads(z.read("pass.json"))["boardingPass"]["auxiliaryFields"]
        return [
            {
                "@type": "FlightReservation",
                "reservationNumber": "XYZ789",
                "reservationFor": {
                    "@type": "Flight",
                    "flightNumber": "EA 12",
                    "departureGate": field["value"],
                    "departureTime": "2026-12-10T11:00:00+01:00",
                    "arrivalTime": "2026-12-10T13:00:00+01:00",
                    "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                    "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
                },
            }
        ]


class World:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.settings = SettingsFile(tmp / "settings.json")
        self.settings.save_option(WELCOMED, True)
        self.sources = NetworkSources(self.settings)
        self.notifier = Notifier()
        self.page = FakePage(width=1000)
        self.answers: list[http.File] = []

    def issuer(self, url: str, headers: dict[str, str]) -> http.File:
        return self.answers.pop(0)

    def with_train(self) -> None:
        self.sources.set(TRANSIT_LIVE, True)
        store = InMemoryReservationStore()
        r = reservation_from_jsonld(train(), ())
        assert r is not None
        asyncio.run(store.add(None, [r]))
        self.transitous = Transitous()
        self.shell = Shell(
            store=store,
            clock=lambda: LEAVES - timedelta(hours=1),
            sources=self.sources,
            options=self.settings,
            live=self.transitous,
            notifier=self.notifier,
        )
        self.start()

    def with_pass(self) -> None:
        self.sources.set(PASS_UPDATES, True)
        store = SqliteReservationStore(self.tmp / "data")
        importer = Importer(Extractor(), store)
        result = asyncio.run(importer.preview(boarding_pass(self.tmp / "v1", "K32")))
        asyncio.run(importer.confirm(result))
        self.shell = Shell(
            importer=importer,
            store=store,
            clock=lambda: LEAVES - timedelta(hours=2),
            sources=self.sources,
            options=self.settings,
            pass_updates=PassUpdates(
                store, importer, lambda: self.sources.enabled(PASS_UPDATES), self.issuer
            ),
            notifier=self.notifier,
        )
        self.start()

    def start(self) -> None:
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def said(self) -> list[str]:
        return [line for notice in self.notifier.told for line in notice.lines]


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S041a.feature", "Platform change")
def test_platform_change() -> None:
    pass


@scenario("S041a.feature", "Gate change")
def test_gate_change() -> None:
    pass


@given("a tracked train on platform 7")
def on_platform_7(world: World) -> None:
    world.with_train()
    asyncio.run(world.shell.load_live())
    assert world.notifier.told == []  # platform 7, as booked: nothing to tell


@when("a refresh finds platform 9")
def platform_9(world: World) -> None:
    world.transitous.platform = "9"
    asyncio.run(world.shell.load_live())


@then('a notification says "Platform now 9"')
def told_platform(world: World) -> None:
    [notice] = world.notifier.told
    assert notice.lines == ("Platform now 9",)
    assert notice.title == "TGV 6613 · Paris Gare de Lyon → Lyon Part-Dieu"


@given("a boarding pass that the airline updates")
def updatable(world: World) -> None:
    world.with_pass()


@when("a refresh finds gate K40")
def gate_k40(world: World) -> None:
    newer = boarding_pass(world.tmp / "v2", "K40").read_bytes()
    world.answers.append(http.File(200, {}, newer))
    asyncio.run(world.shell.load_passes(world.shell.trip))


@then('a notification says "Gate now K40"')
def told_gate(world: World) -> None:
    assert world.said() == ["Gate now K40"]


# --- around the scenarios ---


def test_the_same_news_is_told_once(world: World) -> None:
    world.with_train()
    world.transitous.platform, world.transitous.late = "9", 15
    asyncio.run(world.shell.load_live())
    asyncio.run(world.shell.load_live())
    assert world.said() == ["Platform now 9", "15 min late: leaves at 10:27"]


def test_the_shell_tells_whichever_notifier_it_has(world: World) -> None:
    """The device picks the notifier (``app.notifier_for``): a phone's tells too (S041c,
    which replaced "a phone is not told here")."""
    world.page = FakePage(width=400, platform=ft.PagePlatform.ANDROID)
    world.with_train()
    world.transitous.platform = "9"
    asyncio.run(world.shell.load_live())
    assert world.said() == ["Platform now 9"]


def test_a_pass_imported_by_hand_is_not_told(world: World) -> None:
    """Only a refresh tells: a pass the user imports is a change they made."""
    world.with_pass()
    importer = world.shell.importer
    result = asyncio.run(importer.preview(boarding_pass(world.tmp / "v3", "K45")))
    asyncio.run(importer.confirm(result))
    assert world.notifier.told == []
