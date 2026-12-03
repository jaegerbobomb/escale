"""S025b — what other apps share to Escale on Android becomes the right sheet.

The Dart side (``escale-share``) only reaches Python in a built APK; here the shell's
handler is given the items its event carries."""

from __future__ import annotations

import asyncio
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
from pytest_bdd import given, scenarios, then, when

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.kitinerary_cli import ExtractorNotFoundError
from escale_core.importer import Importer
from escale_core.passes import PassBook
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.shared_place import GoogleLinks
from escale_core.sources import GOOGLE_LINKS
from escale_core.store import InMemoryReservationStore
from escale_flet.share import SharedItem
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, texts

scenarios("S025b.feature")

LOMPOUL = (
    "https://www.google.com/maps/place/Horizons+Lodges+Lompoul,+Desert+Lompoul,+10000/"
    "data=!4m2!3m1!1s0xec0231d00000073:0x36f294d269387d48"
)


class World:
    def __init__(self, folder: Path) -> None:
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(GOOGLE_LINKS, True)
        self.folder = folder
        self.page = FakePage(width=380, platform=ft.PagePlatform.ANDROID)
        store = InMemoryReservationStore()
        no_extractor = FakeExtractor(ExtractorNotFoundError("kitinerary-extractor"))
        self.shell = Shell(
            importer=Importer(no_extractor, store, PassBook(folder)),
            store=store,
            clock=lambda: datetime.fromisoformat("2026-12-03T10:00:00+01:00"),
            sources=sources,
            options=settings,
            google_links=GoogleLinks(lambda url, h: LOMPOUL, allowed=lambda: True),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        self.items: list[SharedItem] = []

    def share(self) -> None:
        asyncio.run(self.shell.receive_shared(self.items))


@given('Escale on Android with "Google Maps links" on', target_fixture="world")
def android(tmp_path: Path) -> World:
    return World(tmp_path)


@when("the user shares a Google Maps place to Escale")
def share_place(world: World) -> None:
    world.items = [SharedItem("https://maps.app.goo.gl/k8YRHgVvC2Mb7EC66", "text", "text/plain")]
    world.share()


@then('the place sheet shows the place, with "Add as a stay"')
def place_sheet(world: World) -> None:
    shown = texts(world.page.dialog)
    assert "Horizons Lodges Lompoul" in shown and "Add as a stay" in shown


@given("an `.itinerary` file in the files app", target_fixture="world")
def itinerary(tmp_path: Path) -> World:
    world = World(tmp_path)
    path = tmp_path / "export.itinerary"
    stay: dict[str, Any] = {
        "@type": "LodgingReservation",
        "reservationNumber": "L1",
        "reservationFor": {"@type": "LodgingBusiness", "name": "Hotel Lisbon"},
        "checkinTime": "2027-08-22T15:00:00+01:00",
        "checkoutTime": "2027-08-24T11:00:00+01:00",
    }
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("reservations/1.json", json.dumps(stay))
    world.items = [SharedItem(str(path), "file", "application/octet-stream")]
    return world


@given("a ticket PDF in a mail app", target_fixture="world")
def pdf(tmp_path: Path) -> World:
    world = World(tmp_path)
    path = tmp_path / "ticket.pdf"
    path.write_bytes(b"%PDF-1.7\n")
    world.items = [SharedItem(str(path), "file", "application/pdf")]
    return world


@when("the user shares it to Escale")
def share_file(world: World) -> None:
    world.share()


@then("its import sheet lists its reservations")
def import_sheet(world: World) -> None:
    shown = texts(world.page.dialog)
    assert "Reservation found" in shown and "Hotel Lisbon" in " ".join(shown)


@then("Escale says this file needs the Linux app to be read")
def needs_linux(world: World) -> None:
    assert "Import on your computer" in texts(world.page.dialog)


# --- details ---


def test_a_wallet_pass_is_read_on_the_phone(tmp_path: Path) -> None:
    """No extractor on Android: a .pkpass with no trip is still a card (S055c)."""
    world = World(tmp_path)
    path = tmp_path / "museum.pkpass"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "pass.json",
            json.dumps(
                {
                    "passTypeIdentifier": "pass.org.example.museum",
                    "serialNumber": "M-1",
                    "organizationName": "Example Museum",
                    "barcodes": [{"format": "PKBarcodeFormatQR", "message": "M-1"}],
                }
            ),
        )
    world.items = [SharedItem(str(path), "file", "application/vnd.apple.pkpass")]
    world.share()
    assert "Card found" in texts(world.page.dialog)


def test_several_items_open_the_first(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.items = [
        SharedItem("geo:48.8721,2.3651?q=48.8721,2.3651(Hôtel du Nord)", "text", "text/plain"),
        SharedItem("geo:1,2", "text", "text/plain"),
    ]
    world.share()
    assert "Hôtel du Nord" in texts(world.page.dialog)


def test_items_from_the_event_payload() -> None:
    from escale_flet.share import items_of

    payload = {"items": [{"path": "geo:1,2", "type": "text", "mime_type": None}, "junk"]}
    assert items_of(payload) == [SharedItem("geo:1,2", "text", None)]
