"""S078 — pass updates on a phone: the newer pass kept, its moved fields marked."""

from __future__ import annotations

import asyncio
import io
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core import http
from escale_core.account import Account
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.adapters.kitinerary_cli import ExtractorNotFoundError
from escale_core.extraction import Document
from escale_core.importer import Importer, reservation_from_jsonld
from escale_core.pass_changes import PassChanges
from escale_core.pass_updates import PassUpdates
from escale_core.passwords import MemoryPasswords
from escale_core.pkpass import MIME_TYPE, pass_path
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import PASS_UPDATES
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.sync import Sync
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, texts, walk

scenarios("S078.feature")

KIND, SERIAL = "pass.com.example.air", "AB123"
PASS_ID = f"pkpass://{KIND}/{SERIAL}"
NOW = datetime.fromisoformat("2027-03-12T04:00:00+00:00")


def wallet(gate: str) -> bytes:
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": KIND,
        "serialNumber": SERIAL,
        "organizationName": "Example Air",
        "webServiceURL": "https://passes.example.com/",
        "authenticationToken": "0123456789abcdef",
        "boardingPass": {"headerFields": [{"key": "gate", "label": "GATE", "value": gate}]},
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("pass.json", (2027, 1, 1, 0, 0, 0)), json.dumps(content))
    return out.getvalue()


FLIGHT: dict[str, Any] = {
    "@type": "FlightReservation",
    "reservationNumber": "XYZ789",
    "reservationFor": {
        "@type": "Flight",
        "flightNumber": "EA 12",
        "departureTime": "2027-03-12T07:15:00+01:00",
        "arrivalTime": "2027-03-12T12:00:00+00:00",
        "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
        "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
    },
}


class World:
    def __init__(self, tmp: Path) -> None:
        self.server = FakeNextcloud(["Personal"], {"Escale"})
        settings = SettingsFile(tmp / "settings.json")
        self.sources = NetworkSources(settings)
        self.sources.set(PASS_UPDATES, True)
        self.account = Account(settings, MemoryPasswords(True), lambda *_: self.server)
        self.store = SqliteReservationStore(tmp / "data")
        no_extractor = FakeExtractor(ExtractorNotFoundError("kitinerary-extractor"))
        importer = Importer(no_extractor, self.store)
        self.answers: list[http.File] = []
        self.page = FakePage(width=380, platform=ft.PagePlatform.ANDROID)
        updates = PassUpdates(
            self.store,
            importer,
            lambda: self.sources.enabled(PASS_UPDATES),
            lambda url, headers: self.answers.pop(0),
        )
        self.shell = Shell(
            importer=importer,
            store=self.store,
            clock=lambda: NOW,
            sources=self.sources,
            pass_updates=updates,
            pass_changes=PassChanges(tmp / "pass-changes.json", lambda: NOW),
            sync=Sync(self.store, self.account).run,
            account=self.account,
        )
        booking = reservation_from_jsonld(FLIGHT, (PASS_ID,))
        assert booking is not None
        asyncio.run(self.store.add(None, [booking]))
        document = Document(PASS_ID, f"{SERIAL}.pkpass", MIME_TYPE)
        asyncio.run(self.store.keep_document(document, wallet("K32")))  # from the Nextcloud
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def serves(self, answer: http.File) -> None:
        self.answers.append(answer)
        asyncio.run(self.shell.load_passes(self.shell.trip))

    def stored(self) -> bytes:
        path = self.store.document_path(PASS_ID)
        assert path is not None
        return path.read_bytes()

    def marks(self) -> list[str]:
        found = walk(self.shell._timeline)
        return [
            t
            for c in found
            if isinstance(c.data, dict) and "pass_changed" in c.data
            for t in texts(c)
        ]


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("Escale on a phone, pass updates on, and an updatable boarding pass whose gate is K32")
def gate_k32(world: World) -> None:
    assert world.shell.trip is not None


@given("Escale on a phone, pass updates on and a Nextcloud account")
def with_nextcloud(world: World) -> None:
    assert asyncio.run(world.account.connect("cloud.example.org", "jane", "pw"))
    asyncio.run(world.account.choose(world.account.calendars[0]))


@given("Escale on a phone and an updatable boarding pass")
def phone_pass(world: World) -> None:
    assert world.shell.trip is not None


@when("the issuer serves a new version whose gate field says K40")
def gate_k40(world: World) -> None:
    world.serves(http.File(200, {}, wallet("K40")))


@when("the issuer serves a new version of a pass")
def new_version(world: World) -> None:
    gate_k40(world)


@when("the issuer answers that the pass is not modified")
def not_modified(world: World) -> None:
    world.serves(http.File(304, {}, b""))


@then('the booking shows the chip "GATE K32 → K40"')
def chip(world: World) -> None:
    assert world.marks() == ["GATE K32 → K40"]


@then("the stored pass is the new version")
def stored_new(world: World) -> None:
    assert world.stored() == wallet("K40")


@then("the new pass replaces the old one on the Nextcloud")
def on_nextcloud(world: World) -> None:
    asyncio.run(world.shell.synchronise())
    assert world.server.files[f"Escale/{pass_path(KIND, SERIAL)}"] == wallet("K40")


@then("the stored pass and the booking are unchanged")
def unchanged(world: World) -> None:
    assert world.stored() == wallet("K32") and world.marks() == []
