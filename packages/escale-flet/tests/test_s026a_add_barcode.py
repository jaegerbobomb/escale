"""S026a — "Add barcode…" on a booking: a picture or a PDF, read on Linux."""

from __future__ import annotations

import asyncio
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.barcodes import BarcodeReader, ZxingReader
from escale_core.importer import reservation_from_jsonld
from escale_core.inbox import Inbox
from escale_core.store import InMemoryReservationStore
from escale_core.tickets import Barcode, ticket_of
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, action, button, tagged, texts

zxingcpp = pytest.importorskip("zxingcpp")
Image = pytest.importorskip("PIL.Image")

ADD = "Add barcode…"
START = datetime.fromisoformat("2027-07-08T08:04:00+02:00")
BCBP = "M1DOE/JANE            EABC123 CDGLHRAF 1680 341Y012A0042 100"


def picture(path: Path, content: str, kind: str = "QRCode", scale: int = 4) -> Path:
    code = zxingcpp.create_barcode(content, getattr(zxingcpp.BarcodeFormat, kind))
    pixels = memoryview(zxingcpp.write_barcode_to_image(code, scale=scale))
    assert pixels.shape is not None
    height, width = pixels.shape
    Image.frombytes("L", (width, height), bytes(pixels)).save(path)
    return path


def train() -> dict[str, Any]:
    return {
        "@type": "TrainReservation",
        "reservationNumber": "ABC123",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 9339",
            "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
            "departureTime": START.isoformat(),
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "arrivalTime": (START + timedelta(hours=2)).isoformat(),
        },
    }


def flight() -> dict[str, Any]:
    return {
        "@type": "FlightReservation",
        "reservationNumber": "ABC123",
        "reservationFor": {
            "@type": "Flight",
            "flightNumber": "1680",
            "airline": {"@type": "Airline", "iataCode": "AF"},
            "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
            "departureTime": START.isoformat(),
            "arrivalAirport": {"@type": "Airport", "iataCode": "LHR"},
            "arrivalTime": (START + timedelta(hours=1)).isoformat(),
        },
    }


class World:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.file: Path | None = None
        self.inbox: Inbox | None = None
        self.reader: BarcodeReader | None = ZxingReader()

    async def _chosen(self) -> Path | None:
        return self.file

    def keep(self, raw: dict[str, Any]) -> None:
        r = reservation_from_jsonld(raw, ())
        assert r is not None
        asyncio.run(self.store.add(None, [r]))

    def open_detail(self) -> None:
        self.shell = Shell(
            store=self.store,
            choose_file=self._chosen,
            clock=lambda: START - timedelta(days=1),
            barcodes=self.reader,
            inbox=self.inbox,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def add_barcode(self, file: Path) -> None:
        self.file = file
        if not hasattr(self, "shell"):
            self.open_detail()
        asyncio.run(action(self.shell.body, ADD).on_click(None))

    def barcode(self) -> Barcode | None:
        [r] = asyncio.run(self.store.reservations())
        return ticket_of(r).barcode

    def said(self) -> str:
        assert isinstance(self.page.dialog, ft.SnackBar)
        return " ".join(texts(self.page.dialog))


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S026a.feature", "A screenshot of a QR code")
def test_a_screenshot_of_a_qr_code() -> None:
    pass


@scenario("S026a.feature", "A boarding pass PDF")
def test_a_boarding_pass_pdf() -> None:
    pass


@scenario("S026a.feature", "Nothing recognised")
def test_nothing_recognised() -> None:
    pass


@given("a train reservation without a ticket")
def a_train(world: World) -> None:
    world.keep(train())


@given("a flight reservation without a ticket")
def a_flight(world: World) -> None:
    world.keep(flight())


@when("the user adds a barcode from a picture of a QR code")
def adds_qr(world: World) -> None:
    world.add_barcode(picture(world.folder / "screenshot.png", "TICKET-QR-42"))


@when("the user adds a barcode from a PDF holding a PDF417 boarding pass code")
def adds_pdf(world: World) -> None:
    if shutil.which("pdftoppm") is None:
        pytest.skip("needs pdftoppm (poppler)")
    png = picture(world.folder / "bcbp.png", BCBP, "PDF417", scale=3)
    pdf = world.folder / "boarding-pass.pdf"
    Image.open(png).convert("RGB").save(pdf)
    world.add_barcode(pdf)


@then("the full-screen ticket shows that QR code")
def shows_qr(world: World) -> None:
    assert world.barcode() == Barcode("qr", b"TICKET-QR-42")
    assert world.shell.detail is not None
    assert button(world.shell.body, "Show Ticket") is not None
    assert world.said() == "Barcode added."


@then("the full-screen ticket shows that PDF417 code")
def shows_pdf417(world: World) -> None:
    assert world.barcode() == Barcode("pdf417", BCBP.encode())


@given("a picture without any barcode")
def a_blank_picture(world: World) -> None:
    world.keep(train())
    world.file = world.folder / "holiday.png"
    Image.new("L", (300, 200), 255).save(world.file)


@when("the user picks it")
def picks_it(world: World) -> None:
    assert world.file is not None
    world.add_barcode(world.file)


@then("Escale says no barcode was found and changes nothing")
def nothing_found(world: World) -> None:
    assert world.said() == "No barcode found in holiday.png."
    assert world.barcode() is None


# --- details the scenarios do not spell out ---


def test_a_booking_with_a_barcode_offers_no_other(world: World) -> None:
    world.keep({**train(), "reservedTicket": {"@type": "Ticket", "ticketToken": "qrCode:X"}})
    world.open_detail()
    assert ADD not in texts(world.shell.body)


def test_two_codes_let_the_user_choose(world: World) -> None:
    world.keep(train())
    a = Image.open(picture(world.folder / "a.png", "FIRST"))
    b = Image.open(picture(world.folder / "b.png", "SECOND"))
    both = Image.new("L", (a.width + b.width + 40, max(a.height, b.height)), 255)
    both.paste(a, (0, 0))
    both.paste(b, (a.width + 40, 0))
    both.save(world.folder / "both.png")
    world.add_barcode(world.folder / "both.png")
    assert world.barcode() is None
    sheet = world.page.dialog
    assert isinstance(sheet, ft.BottomSheet) and "2 barcodes found" in texts(sheet)
    asyncio.run(tagged(sheet, "barcode", 1).on_click(None))
    assert world.barcode() in (Barcode("qr", b"FIRST"), Barcode("qr", b"SECOND"))


def test_a_file_that_is_no_picture_is_said(world: World) -> None:
    world.keep(train())
    notes = world.folder / "notes.png"
    notes.write_text("not a picture")
    world.add_barcode(notes)
    assert world.said() == "notes.png is not a picture Escale can read."


def test_on_a_phone_the_picture_waits_in_the_inbox(world: World) -> None:
    """A phone without a decoder (S026b brought one, for QR and Code 128 codes)."""
    world.keep(train())
    world.page.platform = ft.PagePlatform.ANDROID
    world.reader = None
    world.inbox = Inbox(world.folder / "inbox")
    world.add_barcode(picture(world.folder / "screenshot.png", "TICKET-QR-42"))
    assert [i.name for i in world.inbox.items()] == ["screenshot.png"]
    assert world.barcode() is None
