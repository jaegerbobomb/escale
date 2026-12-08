"""S026b — scan a ticket's barcode with the phone's camera.

The camera itself only runs on a phone: here ``Shell.scan`` hands back the picture the
camera would take (or raises ``CameraRefused``), and the phone's decoder, zbar, reads it.
"""

from __future__ import annotations

import asyncio
import io
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.barcodes import ZbarReader, zbar_reader
from escale_core.importer import reservation_from_jsonld
from escale_core.inbox import Inbox
from escale_core.store import InMemoryReservationStore
from escale_core.tickets import Barcode, ticket_of
from escale_core.venue_edit import new_event
from escale_flet.scan_view import PHONE_CODES, CameraRefused, refused_sheet, scan_sheet
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, action, button, click, tagged, texts

zxingcpp = pytest.importorskip("zxingcpp")
Image = pytest.importorskip("PIL.Image")

if zbar_reader() is None and not os.environ.get("ESCALE_REQUIRE_BARCODES"):
    pytest.skip("needs pyzbar and libzbar (apt install libzbar0)", allow_module_level=True)

SCAN = "Scan barcode"
START = datetime.fromisoformat("2027-07-08T08:04:00+02:00")


def photo(content: str, kind: str = "QRCode") -> bytes:
    """A JPEG as the camera takes it, of a code holding ``content``."""
    code = zxingcpp.create_barcode(content, getattr(zxingcpp.BarcodeFormat, kind))
    pixels = memoryview(zxingcpp.write_barcode_to_image(code, scale=6))
    assert pixels.shape is not None
    height, width = pixels.shape
    framed = Image.new("RGB", (width + 200, height + 200), "white")
    framed.paste(Image.frombytes("L", (width, height), bytes(pixels)), (100, 100))
    out = io.BytesIO()
    framed.save(out, "JPEG", quality=85)
    return out.getvalue()


def train() -> dict[str, Any]:
    return {
        "@type": "TrainReservation",
        "reservationNumber": "ABC123",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TER 17717",
            "departureStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "departureTime": START.isoformat(),
            "arrivalStation": {"@type": "TrainStation", "name": "Annecy"},
            "arrivalTime": (START + timedelta(hours=2)).isoformat(),
        },
    }


class World:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.page = FakePage(width=400, platform=ft.PagePlatform.ANDROID)
        self.store = InMemoryReservationStore()
        self.picture: bytes | None = None
        self.refused = False
        self.file: Path | None = None
        self.scans = 0
        self.editor: Any = None

    async def _scan(self) -> bytes | None:
        self.scans += 1
        if self.refused:
            raise CameraRefused("CameraAccessDenied")
        return self.picture

    async def _chosen(self) -> Path | None:
        return self.file

    def keep(self, raw: dict[str, Any]) -> None:
        r = reservation_from_jsonld(raw, ())
        assert r is not None
        asyncio.run(self.store.add(None, [r]))

    def start(self) -> None:
        self.shell = Shell(
            store=self.store,
            choose_file=self._chosen,
            clock=lambda: START - timedelta(days=1),
            barcodes=ZbarReader(),
            scan=self._scan,
            inbox=Inbox(self.folder / "inbox"),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def open_detail(self) -> None:
        self.start()
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def barcodes(self) -> list[Barcode | None]:
        return [ticket_of(r).barcode for r in asyncio.run(self.store.reservations())]

    def said(self) -> str:
        assert isinstance(self.page.dialog, ft.SnackBar)
        return " ".join(texts(self.page.dialog))


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S026b.feature", "Scan a QR code")
def test_scan_a_qr_code() -> None:
    pass


@scenario("S026b.feature", "A museum ticket just bought")
def test_a_museum_ticket_just_bought() -> None:
    pass


@scenario("S026b.feature", "The camera is refused")
def test_the_camera_is_refused() -> None:
    pass


@given("a train reservation without a ticket, on a phone")
def a_train(world: World) -> None:
    world.keep(train())


@when("the user scans a QR code with the camera")
def scans(world: World) -> None:
    world.picture = photo("SNCF-TER-17717-JANE")
    world.open_detail()
    click(action(world.shell.body, SCAN))


@then("the full-screen ticket shows that QR code")
def shows_qr(world: World) -> None:
    assert world.barcodes() == [Barcode("qr", b"SNCF-TER-17717-JANE")]
    assert button(world.shell.body, "Show Ticket") is not None
    assert world.said() == "Barcode added."


@given("the editor of a new event, with its name and time filled in, on a phone")
def museum_editor(world: World) -> None:
    world.start()
    world.shell.new_booking(new_event())
    editor = world.page.dialog
    for name, value in {
        "name": "Musée des Confluences",
        "start_date": "2027-07-08",
        "start_time": "10:00",
    }.items():
        field = tagged(editor, "field", name)
        field.value = value
        field.on_change(None)
    world.editor = editor


@when("the user scans the ticket's QR code and saves")
def scans_and_saves(world: World) -> None:
    world.picture = photo("MUSEE-2027-07-08-0042")
    click(tagged(world.editor, "scan_barcode"))
    assert "Barcode: QR code" in texts(world.editor)
    click(button(world.editor, "Save"))


@then("the event is in the timeline")
def in_the_timeline(world: World) -> None:
    [event] = asyncio.run(world.store.reservations())
    assert event.type == "EventReservation"
    assert any(event in t.reservations for t in world.shell.trips)


@then("its full-screen ticket shows that QR code")
def event_ticket(world: World) -> None:
    assert world.barcodes() == [Barcode("qr", b"MUSEE-2027-07-08-0042")]
    assert world.shell.detail is not None
    assert button(world.shell.body, "Show Ticket") is not None


@given("the user refused Escale the camera")
def refused(world: World) -> None:
    world.keep(train())
    world.refused = True


@when('they tap "Scan barcode"')
def taps_scan(world: World) -> None:
    world.open_detail()
    click(action(world.shell.body, SCAN))


@then("Escale says the camera is needed and offers to pick a picture instead")
def offers_a_picture(world: World) -> None:
    sheet = world.page.dialog
    assert isinstance(sheet, ft.BottomSheet)
    assert "Camera needed" in texts(sheet)
    world.file = world.folder / "ticket.jpg"
    world.file.write_bytes(photo("PICKED-INSTEAD"))
    click(tagged(sheet, "pick_picture"))
    assert world.barcodes() == [Barcode("qr", b"PICKED-INSTEAD")]


# --- details the scenarios do not spell out ---


def test_scanning_is_offered_on_a_phone_only(world: World) -> None:
    world.keep(train())
    world.page.platform = ft.PagePlatform.LINUX
    world.open_detail()
    assert SCAN not in texts(world.shell.body)
    assert "Add barcode…" in texts(world.shell.body)


def test_cancelling_the_camera_changes_nothing(world: World) -> None:
    world.keep(train())
    world.open_detail()
    click(action(world.shell.body, SCAN))
    assert world.scans == 1
    assert world.barcodes() == [None]


def test_a_code_the_phone_cannot_read_is_said(world: World) -> None:
    world.keep(train())
    world.picture = photo("TICKET", "Aztec")
    world.open_detail()
    click(action(world.shell.body, SCAN))
    assert world.said() == f"No barcode found. {PHONE_CODES}"
    assert world.barcodes() == [None]


def test_a_picture_the_phone_cannot_read_waits_for_linux(world: World) -> None:
    world.keep(train())
    world.file = world.folder / "boarding-pass.jpg"
    world.file.write_bytes(photo("TICKET", "Aztec"))
    world.open_detail()
    click(action(world.shell.body, "Add barcode…"))
    sheet = world.page.dialog
    assert isinstance(sheet, ft.BottomSheet)
    assert any(PHONE_CODES in t for t in texts(sheet))
    assert world.shell.inbox is not None
    assert [i.name for i in world.shell.inbox.items()] == ["boarding-pass.jpg"]


def test_a_pdf_on_a_phone_waits_for_linux(world: World) -> None:
    world.keep(train())
    world.file = world.folder / "ticket.pdf"
    world.file.write_bytes(b"%PDF-1.4")
    world.open_detail()
    click(action(world.shell.body, "Add barcode…"))
    assert world.shell.inbox is not None
    assert [i.name for i in world.shell.inbox.items()] == ["ticket.pdf"]


def test_a_new_booking_without_a_scan_has_no_barcode(world: World) -> None:
    world.start()
    world.shell.new_booking(new_event())
    editor = world.page.dialog
    assert "No barcode" in texts(editor)
    tagged(editor, "field", "name").value = "Musée"
    tagged(editor, "field", "start_date").value = "2027-07-08"
    tagged(editor, "field", "start_time").value = "10:00"
    tagged(editor, "field", "name").on_change(None)
    click(button(editor, "Save"))
    assert world.barcodes() == [None]


def test_a_new_stay_takes_no_barcode(world: World) -> None:
    from escale_core.stays import new_stay

    world.start()
    world.shell.new_booking(new_stay())
    assert "No barcode" not in texts(world.page.dialog)


def test_the_scan_sheet() -> None:
    async def take(_: Any) -> None:
        return None

    sheet = scan_sheet(ft.Container(), take, lambda _: None)
    assert "Scan barcode" in texts(sheet)
    assert tagged(sheet, "take") is not None
    assert tagged(sheet, "camera_preview") is not None
    refused = refused_sheet(take, lambda _: None)
    assert "Camera needed" in texts(refused)
