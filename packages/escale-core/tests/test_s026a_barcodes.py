"""S026a — reading a ticket's barcode from a picture or a PDF (zxing-cpp, on Linux)."""

from __future__ import annotations

import base64
import shutil
from pathlib import Path

import pytest

from escale_core.barcodes import Found, UnreadableFile, ZxingReader, token, with_token
from escale_core.importer import reservation_from_jsonld
from escale_core.tickets import Barcode, parse_token, ticket_of

zxingcpp = pytest.importorskip("zxingcpp")
Image = pytest.importorskip("PIL.Image")

BCBP = "M1DOE/JANE            EABC123 CDGLHRAF 1680 341Y012A0042 100"


def picture(path: Path, content: str | bytes, kind: str = "QRCode", scale: int = 4) -> Path:
    """A PNG of a barcode, as a screenshot of a ticket would hold it."""
    code = zxingcpp.create_barcode(content, getattr(zxingcpp.BarcodeFormat, kind))
    pixels = memoryview(zxingcpp.write_barcode_to_image(code, scale=scale))
    assert pixels.shape is not None
    height, width = pixels.shape
    Image.frombytes("L", (width, height), bytes(pixels)).save(path)
    return path


def blank(path: Path) -> Path:
    Image.new("L", (200, 120), 255).save(path)
    return path


def test_a_qr_code_in_a_picture(tmp_path: Path) -> None:
    [found] = ZxingReader().read(picture(tmp_path / "qr.png", "MUSEE-123"))
    assert found == Found("qr", b"MUSEE-123", "MUSEE-123")
    assert token(found) == "qrCode:MUSEE-123"


@pytest.mark.skipif(shutil.which("pdftoppm") is None, reason="needs pdftoppm (poppler)")
def test_a_pdf417_boarding_pass_in_a_pdf(tmp_path: Path) -> None:
    png = picture(tmp_path / "bcbp.png", BCBP, "PDF417", scale=3)
    pdf = tmp_path / "boarding.pdf"
    Image.open(png).convert("RGB").save(pdf)
    [found] = ZxingReader().read(pdf)
    assert found.kind == "pdf417" and found.text == BCBP
    assert token(found) == f"pdf417:{BCBP}"


def test_binary_content_is_kept_as_base64(tmp_path: Path) -> None:
    data = bytes([0, 1, 2, 255, 10])
    [found] = ZxingReader().read(picture(tmp_path / "rail.png", data, "Aztec"))
    assert found == Found("aztec", data, None)
    assert token(found) == "aztecBin:" + base64.b64encode(data).decode()
    assert parse_token(token(found)) == Barcode("aztec", data)


def test_every_kind_reads_back_as_the_full_screen_ticket_draws_it() -> None:
    for kind in ("qr", "aztec", "pdf417", "code128", "datamatrix"):
        assert parse_token(token(Found(kind, b"ABC", "ABC"))) == Barcode(kind, b"ABC")


def test_nothing_in_a_blank_picture(tmp_path: Path) -> None:
    assert ZxingReader().read(blank(tmp_path / "blank.png")) == []


@pytest.mark.parametrize(("kind", "content"), [("EAN13", "4006381333931"), ("DataMatrix", "X1")])
def test_a_code_the_ticket_cannot_draw_is_left_out(tmp_path: Path, kind: str, content: str) -> None:
    assert ZxingReader().read(picture(tmp_path / "code.png", content, kind)) == []


def test_two_codes_are_both_found(tmp_path: Path) -> None:
    a = Image.open(picture(tmp_path / "a.png", "FIRST"))
    b = Image.open(picture(tmp_path / "b.png", "SECOND"))
    both = Image.new("L", (a.width + b.width + 40, max(a.height, b.height)), 255)
    both.paste(a, (0, 0))
    both.paste(b, (a.width + 40, 0))
    both.save(tmp_path / "both.png")
    assert sorted(f.text or "" for f in ZxingReader().read(tmp_path / "both.png")) == [
        "FIRST",
        "SECOND",
    ]


def test_a_file_that_is_no_picture_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "notes.png"
    path.write_text("not a picture")
    with pytest.raises(UnreadableFile):
        ZxingReader().read(path)


def test_the_token_goes_to_the_reservation_s_ticket() -> None:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "ABC123",
            "reservedTicket": {
                "@type": "Ticket",
                "ticketedSeat": {"@type": "Seat", "seatNumber": "42"},
            },
            "reservationFor": {
                "@type": "TrainTrip",
                "departureTime": "2027-07-08T08:04:00+02:00",
            },
        },
        ("doc",),
    )
    assert r is not None
    new = with_token(r, "qrCode:X")
    assert ticket_of(new).barcode == Barcode("qr", b"X")
    assert new.raw["reservedTicket"]["ticketedSeat"]["seatNumber"] == "42"
    assert new.subject_of == ("doc",)
    assert "reservedTicket" in r.raw and "ticketToken" not in r.raw["reservedTicket"]
