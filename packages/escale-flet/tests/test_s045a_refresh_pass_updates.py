"""S045a — newer versions of updatable passes, on "Refresh" and while the trip is current."""

from __future__ import annotations

import asyncio
import json
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core import http
from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import ExtractedReservation
from escale_core.importer import Importer
from escale_core.pass_updates import REFUSED, PassUpdates
from escale_core.passwords import MemoryPasswords
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import PASS_UPDATES
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.sync import Sync
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts
from escale_flet.transport_view import PASS_FOLLOWED

scenarios("S045a.feature")

KIND, SERIAL = "pass.com.example.air", "AB123"
NOW = datetime.fromisoformat("2027-03-12T04:00:00+00:00")


def boarding_pass(folder: Path, departure: str = "07:15") -> Path:
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": KIND,
        "serialNumber": SERIAL,
        "webServiceURL": "https://passes.example.com/",
        "authenticationToken": "0123456789abcdef",
        "boardingPass": {"auxiliaryFields": [{"key": "departure", "value": departure}]},
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "boarding.pkpass"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pass.json", json.dumps(content))
    return path


class Extractor:
    async def extract(self, path: Path) -> list[dict[str, Any]]:
        with zipfile.ZipFile(path) as z:
            [field] = json.loads(z.read("pass.json"))["boardingPass"]["auxiliaryFields"]
        return [
            {
                "@type": "FlightReservation",
                "reservationNumber": "XYZ789",
                "underName": {"@type": "Person", "name": "Jane Doe"},
                "reservationFor": {
                    "@type": "Flight",
                    "flightNumber": "EA 12",
                    "departureTime": f"2027-03-12T{field['value']}:00+01:00",
                    "arrivalTime": "2027-03-12T12:00:00+00:00",
                    "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                    "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
                },
            }
        ]


class World:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.now = NOW
        self.server = FakeNextcloud(["Personal"], {"Escale"})
        settings = SettingsFile(tmp / "settings.json")
        self.sources = NetworkSources(settings)
        self.account = Account(settings, MemoryPasswords(True), lambda *_: self.server)
        self.store = SqliteReservationStore(tmp / "data")
        self.importer = Importer(Extractor(), self.store)
        self.answers: list[http.File] = []
        self.asked: list[str] = []
        self.page = FakePage(width=1000)
        updates = PassUpdates(
            self.store, self.importer, lambda: self.sources.enabled(PASS_UPDATES), self.issuer
        )
        self.shell = Shell(
            importer=self.importer,
            store=self.store,
            clock=lambda: self.now,
            sources=self.sources,
            pass_updates=updates,
            sync=Sync(self.store, self.account).run,
            account=self.account,
        )

    def issuer(self, url: str, headers: dict[str, str]) -> http.File:
        self.asked.append(url)
        return self.answers.pop(0)

    def has_pass(self, synced: bool = False) -> None:
        if synced:
            assert asyncio.run(self.account.connect("cloud.example.org", "jane", "pw"))
            asyncio.run(self.account.choose(self.account.calendars[0]))
        result = asyncio.run(self.importer.preview(boarding_pass(self.tmp / "v1")))
        asyncio.run(self.importer.confirm(result))
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        if synced:
            asyncio.run(self.shell.synchronise())

    def refresh_button(self) -> Any:
        assert self.page.appbar is not None
        return tagged(self.page.appbar.actions, "refresh")

    def refresh(self) -> None:
        click(self.refresh_button())

    def booking(self) -> ExtractedReservation:
        [r] = asyncio.run(self.store.reservations())
        return r

    def events(self) -> list[bytes]:
        return [ics for found in self.server.events.values() for ics, _ in found.values()]


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("an updatable boarding pass and pass updates on")
def updatable_on(world: World) -> None:
    world.sources.set(PASS_UPDATES, True)
    world.has_pass()
    world.before = world.booking()  # type: ignore[attr-defined]


@when("the issuer answers that the pass is not modified")
def not_modified(world: World) -> None:
    world.answers.append(http.File(304, {}, b""))
    world.refresh()


@then("the booking is unchanged")
def unchanged(world: World) -> None:
    assert world.booking() == world.before  # type: ignore[attr-defined]
    assert len(world.asked) == 1


@given('the "Pass updates" source is off')
def source_off(world: World) -> None:
    world.has_pass()


@when("the user refreshes")
def refreshes(world: World) -> None:
    asyncio.run(world.shell._on_refresh_live(None))
    assert not world.shell.passes_due()


@then("no request is made to the issuer")
def no_request(world: World) -> None:
    assert world.asked == []


@given("an updatable boarding pass on a synced account, and pass updates on")
def synced_on(world: World) -> None:
    world.sources.set(PASS_UPDATES, True)
    world.has_pass(synced=True)
    [ics] = world.events()
    assert b"20270312T061500Z" in ics or b"20270312T071500" in ics


@when("the issuer serves a new version with a new departure time")
def new_version(world: World) -> None:
    newer = boarding_pass(world.tmp / "v2", departure="07:45").read_bytes()
    world.answers.append(http.File(200, {}, newer))
    world.refresh()


@then("the booking's calendar event has the new departure time after the next sync")
def calendar_has_it(world: World) -> None:
    [ics] = world.events()
    assert b"20270312T064500Z" in ics or b"20270312T074500" in ics


# --- details ---


def test_the_flight_says_its_pass_is_followed_or_why_not(world: World) -> None:
    world.sources.set(PASS_UPDATES, True)
    world.has_pass()
    r = world.booking()
    assert world.shell.tracking(r) == PASS_FOLLOWED
    world.answers.append(http.File(401, {}, b""))
    world.refresh()
    assert world.shell.tracking(world.booking()) == f"Pass not updated: {REFUSED}"
    world.sources.set(PASS_UPDATES, False)
    assert world.shell.tracking(r) == "Not tracked: flights are not followed yet"


def test_refresh_is_offered_for_an_updatable_pass(world: World) -> None:
    world.has_pass()
    assert world.refresh_button().disabled  # source off, no train
    world.sources.set(PASS_UPDATES, True)
    world.shell._apply()
    assert not world.refresh_button().disabled


def test_the_current_trip_is_asked_every_15_minutes(world: World) -> None:
    world.sources.set(PASS_UPDATES, True)
    world.has_pass()
    assert world.shell.passes_due()
    world.answers.append(http.File(304, {}, b""))
    asyncio.run(world.shell.load_passes(world.shell.trip))
    world.now += timedelta(minutes=14)
    assert not world.shell.passes_due()
    world.now += timedelta(minutes=1)
    assert world.shell.passes_due()
    world.now = NOW + timedelta(hours=9)  # landed long ago
    assert not world.shell.passes_due()


def test_a_newer_pass_updates_the_detail_on_screen(world: World) -> None:
    world.sources.set(PASS_UPDATES, True)
    world.has_pass()
    world.shell.open_detail(world.booking())
    newer = boarding_pass(world.tmp / "v2", departure="07:45").read_bytes()
    world.answers.append(http.File(200, {}, newer))
    asyncio.run(world.shell.load_passes(world.shell.trip))  # the periodic ask
    assert world.shell.detail is not None
    assert world.shell.detail.raw["reservationFor"]["departureTime"].startswith("2027-03-12T07:45")
    assert "07:45" in texts(world.shell.body)
