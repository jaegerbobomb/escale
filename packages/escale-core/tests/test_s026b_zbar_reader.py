"""S026b — the phone's decoder: zbar, through pyzbar (QR and Code 128 codes)."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

from escale_core.barcodes import Found, UnreadableFile, ZbarReader, reader, zbar_reader

zxingcpp = pytest.importorskip("zxingcpp")
Image = pytest.importorskip("PIL.Image")


def _zbar() -> bool:
    if importlib.util.find_spec("pyzbar") is None:
        return False
    try:
        from pyzbar import zbar_library

        zbar_library.load()
    except ImportError:
        return False
    return True


needs_zbar = pytest.mark.skipif(
    not _zbar() and not os.environ.get("ESCALE_REQUIRE_BARCODES"),
    reason="needs pyzbar and libzbar (apt install libzbar0)",
)


def picture(path: Path, content: str | bytes, kind: str = "QRCode", scale: int = 4) -> Path:
    code = zxingcpp.create_barcode(content, getattr(zxingcpp.BarcodeFormat, kind))
    pixels = memoryview(zxingcpp.write_barcode_to_image(code, scale=scale))
    assert pixels.shape is not None
    height, width = pixels.shape
    Image.frombytes("L", (width, height), bytes(pixels)).save(path)
    return path


@needs_zbar
def test_a_qr_code_is_read(tmp_path: Path) -> None:
    found = ZbarReader().read(picture(tmp_path / "qr.png", "MUSEUM-2027-0042"))
    assert found == [Found("qr", b"MUSEUM-2027-0042", "MUSEUM-2027-0042")]


@needs_zbar
def test_a_code_128_is_read(tmp_path: Path) -> None:
    found = ZbarReader().read(picture(tmp_path / "c128.png", "TK123456", "Code128", scale=3))
    assert found == [Found("code128", b"TK123456", "TK123456")]


@needs_zbar
def test_a_photo_taken_by_the_camera_is_a_jpeg(tmp_path: Path) -> None:
    png = picture(tmp_path / "qr.png", "TICKET-QR-42")
    jpeg = tmp_path / "photo.jpg"
    Image.open(png).convert("RGB").save(jpeg, quality=85)
    assert [f.text for f in ZbarReader().read(jpeg)] == ["TICKET-QR-42"]


@needs_zbar
def test_an_aztec_code_is_not_read_on_a_phone(tmp_path: Path) -> None:
    assert ZbarReader().read(picture(tmp_path / "aztec.png", "TICKET", "Aztec")) == []


@needs_zbar
def test_a_picture_that_is_none_is_said(tmp_path: Path) -> None:
    notes = tmp_path / "notes.png"
    notes.write_text("not a picture")
    with pytest.raises(UnreadableFile, match=r"notes\.png is not a picture"):
        ZbarReader().read(notes)


def test_the_phone_reader_reads_no_pdf(tmp_path: Path) -> None:
    """A PDF is kept for Escale on Linux: the phone has no pdftoppm."""
    assert not ZbarReader().complete
    with pytest.raises(UnreadableFile, match="on Linux"):
        ZbarReader().read(tmp_path / "ticket.pdf")


def test_zxing_is_preferred_where_it_is_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    found = reader()
    assert found is not None and found.complete


def test_without_zxing_the_phone_reader_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util, "find_spec", lambda name, *a: None if name == "zxingcpp" else real(name)
    )
    found = reader()
    if _zbar():
        assert isinstance(found, ZbarReader)
    else:
        assert found is None


def test_without_pyzbar_there_is_no_phone_reader(monkeypatch: pytest.MonkeyPatch) -> None:
    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util, "find_spec", lambda name, *a: None if name == "pyzbar" else real(name)
    )
    assert zbar_reader() is None
