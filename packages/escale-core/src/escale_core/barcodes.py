"""A ticket's barcode read from a picture or a PDF (S026a), kept as KItinerary keeps it.

The decoder is zxing-cpp (Apache-2.0), the library KItinerary uses too. It comes with
the ``barcodes`` extra of ``escale-core``, on Linux only: there is no Android wheel
(investigation #90), so the APK is built without it and nothing here imports it before
a picture is read. On a phone the decoder is zbar (LGPL-2.1-or-later) through pyzbar
(MIT), both built by Flet's mobile-forge (S026b, ADR-0013): QR and Code 128 codes only,
from a picture; Aztec and PDF417 codes, and PDFs, are left to Escale on Linux. A PDF's
pages are rendered with ``pdftoppm`` (poppler) rather than with PyMuPDF, which is AGPL.

The content goes to the reservation's ``reservedTicket.ticketToken`` with KItinerary's
prefix (``datatypes/token.cpp``), which ``tickets.parse_token`` reads back; binary
content is kept as base64 in the ``…Bin:`` forms. The picture itself is not kept.
"""

from __future__ import annotations

import base64
import importlib.util
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Protocol

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.tickets import BarcodeKind

_PREFIX: dict[BarcodeKind, str] = {
    "qr": "qrCode:",
    "aztec": "aztecCode:",
    "pdf417": "pdf417:",
    "code128": "barcode128:",
    "datamatrix": "dataMatrix:",
}
_BINARY: dict[BarcodeKind, str] = {"qr": "qrCodeBin:", "aztec": "aztecBin:", "pdf417": "pdf417Bin:"}
_KINDS: dict[str, BarcodeKind] = {
    "QRCode": "qr",
    "Aztec": "aztec",
    "PDF417": "pdf417",
    "Code128": "code128",
}
"""The zxing-cpp formats the full-screen ticket can draw (S015); others, Data Matrix
included, are left out: the picture is not kept, so a code Escale cannot draw would be
lost behind an empty ticket."""


class UnreadableFile(Exception):
    """The file is neither a picture nor a PDF that can be read."""


@dataclass(frozen=True)
class Found:
    kind: BarcodeKind
    data: bytes
    text: str | None
    """The content as text, ``None`` when it is binary."""


class BarcodeReader(Protocol):
    complete: bool
    """Whether it reads every code the ticket draws, and PDFs; the phone's does not."""

    def read(self, path: Path) -> list[Found]: ...


def token(found: Found) -> str:
    """``reservedTicket.ticketToken`` for ``found``, as KItinerary writes it."""
    if found.text is None and found.kind in _BINARY:
        return _BINARY[found.kind] + base64.b64encode(found.data).decode("ascii")
    text = found.text if found.text is not None else found.data.decode("latin-1")
    return _PREFIX[found.kind] + text


def with_token(reservation: ExtractedReservation, ticket_token: str) -> ExtractedReservation:
    """``reservation`` with ``ticket_token`` as its ticket's code; the rest is kept."""
    raw = dict(reservation.raw)
    ticket = raw.get("reservedTicket")
    raw["reservedTicket"] = {
        **(ticket if isinstance(ticket, dict) else {"@type": "Ticket"}),
        "ticketToken": ticket_token,
    }
    return replace(reservation, raw=raw)


def zxing_reader() -> BarcodeReader | None:
    """The decoder, or ``None`` when the ``barcodes`` extra is not installed (a phone)."""
    if importlib.util.find_spec("zxingcpp") is None or importlib.util.find_spec("PIL") is None:
        return None
    return ZxingReader()


def reader() -> BarcodeReader | None:
    """The best decoder installed: zxing-cpp on Linux, else zbar (a phone), else none."""
    return zxing_reader() or zbar_reader()


class ZxingReader:
    complete = True

    def read(self, path: Path) -> list[Found]:
        """Every barcode the ticket can draw, in a picture or in a PDF's pages."""
        if path.suffix.lower() == ".pdf":
            with tempfile.TemporaryDirectory(prefix="escale-pages-") as folder:
                return _unique(f for page in _pages(path, Path(folder)) for f in _decode(page))
        return _unique(_decode(path))


def _pages(pdf: Path, folder: Path) -> list[Path]:
    command = shutil.which("pdftoppm")
    if command is None:
        raise UnreadableFile(tr("Reading a PDF needs pdftoppm (the poppler-utils package)."))
    try:
        subprocess.run(
            [command, "-r", "200", "-png", str(pdf), str(folder / "page")],
            check=True,
            capture_output=True,
            timeout=60,
        )
    except (subprocess.SubprocessError, OSError) as error:
        raise UnreadableFile(
            tr("{name} could not be read as a PDF.").format(name=pdf.name)
        ) from error
    return sorted(folder.glob("page*.png"))


def _decode(path: Path) -> list[Found]:
    import zxingcpp
    from PIL import Image, UnidentifiedImageError

    try:
        with Image.open(path) as image:
            image.load()
            results: list[Any] = zxingcpp.read_barcodes(image)
    except (UnidentifiedImageError, OSError) as error:
        raise UnreadableFile(
            tr("{name} is not a picture Escale can read.").format(name=path.name)
        ) from error
    found: list[Found] = []
    for result in results:
        kind = _KINDS.get(result.format.name)
        if kind is None or not result.valid:
            continue
        binary = result.content_type != zxingcpp.ContentType.Text
        found.append(Found(kind, result.bytes, None if binary else result.text))
    return found


def _unique(found: Any) -> list[Found]:
    return list(dict.fromkeys(found))


def zbar_reader() -> BarcodeReader | None:
    """The phone's decoder, or ``None`` without pyzbar or its libzbar (S026b)."""
    if importlib.util.find_spec("pyzbar") is None or importlib.util.find_spec("PIL") is None:
        return None
    try:
        from pyzbar import zbar_library

        zbar_library.load()
    except (ImportError, OSError):
        return None
    return ZbarReader()


_ZBAR: dict[str, BarcodeKind] = {"QRCODE": "qr", "CODE128": "code128"}
"""zbar reads no Aztec code, and its PDF417 decoder is unfinished."""


class ZbarReader:
    complete = False

    def read(self, path: Path) -> list[Found]:
        """The QR and Code 128 codes in a picture; a PDF is for Escale on Linux."""
        if path.suffix.lower() == ".pdf":
            raise UnreadableFile(tr("A PDF's barcode is read by Escale on Linux."))
        from PIL import Image, UnidentifiedImageError
        from pyzbar.pyzbar import ZBarSymbol, decode

        try:
            with Image.open(path) as image:
                image.load()
                results: list[Any] = decode(
                    image.convert("L"), symbols=[ZBarSymbol.QRCODE, ZBarSymbol.CODE128]
                )
        except (UnidentifiedImageError, OSError) as error:
            raise UnreadableFile(
                tr("{name} is not a picture Escale can read.").format(name=path.name)
            ) from error
        found: list[Found] = []
        for result in results:
            kind = _ZBAR.get(result.type)
            if kind is None:
                continue
            data: bytes = result.data
            try:
                text: str | None = data.decode("utf-8")
            except UnicodeDecodeError:
                text = None
            found.append(Found(kind, data, text))
        return _unique(found)
