"""Wallet passes (``.pkpass``), read from their ``pass.json``.

KItinerary's extractor (5.24.5) returns nothing for a pass that is not a booking: a
museum's annual pass, a loyalty card. Escale reads such a pass itself, with ``zipfile``
(so this also works where no extractor runs), and keeps it as a card (S055c).

A booking's pass is a document named by its type and serial, ``pkpass://<type>/<serial>``
(SPEC.md § Documents), kept as ``passes/<type>/<serial>.pkpass`` as KDE Itinerary keeps
it (S076a).
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from escale_core.passes import WALLET, Pass, pass_from_jsonld

MAX_BYTES = 1024 * 1024
"""A ``pass.json`` larger than this is not read."""
_FORMATS = {
    "PKBarcodeFormatQR": "qrCode:",
    "PKBarcodeFormatAztec": "aztecCode:",
    "PKBarcodeFormatPDF417": "pdf417:",
    "PKBarcodeFormatCode128": "barcode128:",
}
"""Apple's barcode formats -> KItinerary's token prefixes (S015)."""
MIME_TYPE = "application/vnd.apple.pkpass"
_SCHEME = "pkpass://"
_PART = re.compile(r"^(?!\.+$)[A-Za-z0-9._-]{1,128}$")
"""A type or a serial that can name a file: no ``/``, never ``.`` or ``..``."""


def pass_document_id(kind: str, serial: str) -> str:
    """The id of a booking's pass, KDE Itinerary's: ``pkpass://<type>/<serial>``."""
    return f"{_SCHEME}{kind}/{serial}"


def pass_named(document_id: str) -> tuple[str, str] | None:
    """The type and serial a document id names; ``None`` for any other document, or for
    parts that cannot name a file."""
    if not document_id.startswith(_SCHEME):
        return None
    parts = document_id[len(_SCHEME) :].split("/")
    if len(parts) != 2 or not all(_PART.match(p) for p in parts):
        return None
    return parts[0], parts[1]


def pass_path(kind: str, serial: str) -> str:
    """Where a pass is kept, relative to Escale's folder: ``passes/<type>/<serial>.pkpass``."""
    return f"passes/{kind}/{serial}.pkpass"


def read_pass(source: Path | bytes) -> Mapping[str, Any] | None:
    """The ``pass.json`` of a ``.pkpass`` file or content; ``None`` when it is not one."""
    try:
        opened = io.BytesIO(source) if isinstance(source, bytes) else source
        with zipfile.ZipFile(opened) as z:
            info = z.getinfo("pass.json")
            if info.file_size > MAX_BYTES:
                return None
            found = json.loads(z.read(info))
    except (KeyError, OSError, ValueError, zipfile.BadZipFile):
        return None
    return found if isinstance(found, Mapping) else None


def wallet_of(source: Path | bytes) -> tuple[str, str] | None:
    """The type and serial of a pass that can be kept under them."""
    found = read_pass(source)
    if found is None:
        return None
    kind, serial = _text(found.get("passTypeIdentifier")), _text(found.get("serialNumber"))
    if kind is None or serial is None or not (_PART.match(kind) and _PART.match(serial)):
        return None
    return kind, serial


def updatable(source: Path | bytes) -> bool:
    """The issuer can send newer versions of the pass: it names a web service and a
    token (Apple's protocol, S045)."""
    found = read_pass(source) or {}
    return bool(_text(found.get("webServiceURL")) and _text(found.get("authenticationToken")))


def _text(value: object) -> str | None:
    return value.strip() or None if isinstance(value, str) else None


def _token(found: Mapping[str, Any]) -> str | None:
    codes = found.get("barcodes")
    code = codes[0] if isinstance(codes, list) and codes else found.get("barcode")
    if not isinstance(code, Mapping):
        return None
    prefix = _FORMATS.get(str(code.get("format")))
    message = _text(code.get("message"))
    return prefix + message if prefix and message else None


def _member(found: Mapping[str, Any]) -> str | None:
    """A name in the pass's fields, when one is labelled as the holder's."""
    for style in ("generic", "storeCard", "eventTicket", "coupon"):
        part = found.get(style)
        if not isinstance(part, Mapping):
            continue
        for group in ("primaryFields", "secondaryFields", "auxiliaryFields"):
            for field in part.get(group) or ():
                if not isinstance(field, Mapping):
                    continue
                label = f"{field.get('key', '')} {field.get('label', '')}".casefold()
                if any(w in label for w in ("member", "holder", "name", "titulaire", "nom")):
                    value = _text(field.get("value"))
                    if value:
                        return value
    return None


def generic_pass(path: Path) -> Pass | None:
    """The card a ``.pkpass`` makes; ``None`` when it is not a readable pass."""
    found = read_pass(path)
    if found is None:
        return None
    kind, serial = _text(found.get("passTypeIdentifier")), _text(found.get("serialNumber"))
    if not kind or not serial:
        return None
    element: dict[str, Any] = {
        "@type": WALLET,
        "name": _text(found.get("organizationName")) or _text(found.get("description")),
        "pkpassPassTypeIdentifier": kind,
        "pkpassSerialNumber": serial,
    }
    for key, value in (
        ("description", _text(found.get("description"))),
        ("validUntil", _text(found.get("expirationDate"))),
        ("token", _token(found)),
    ):
        if value:
            element[key] = value
    member = _member(found)
    if member:
        element["member"] = {"@type": "Person", "name": member}
    # the same pass gets the same id on every device (S055b)
    same = hashlib.sha256(f"{kind}/{serial}".encode()).hexdigest()[:32]
    return pass_from_jsonld({k: v for k, v in element.items() if v is not None}, same)
