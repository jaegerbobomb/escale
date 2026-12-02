"""S055c — a wallet pass that belongs to no trip, kept with the rail cards."""

from __future__ import annotations

import asyncio
import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.importer import Importer
from escale_core.passes import PassBook, pass_from_jsonld
from escale_core.pkpass import generic_pass
from escale_core.store import InMemoryReservationStore
from escale_core.tickets import Barcode

MUSEUM: dict[str, Any] = {
    "formatVersion": 1,
    "passTypeIdentifier": "pass.org.example.museum",
    "serialNumber": "M-2026-0042",
    "teamIdentifier": "ABCDE12345",
    "organizationName": "Example Museum",
    "description": "Annual pass",
    "expirationDate": "2027-06-30T23:59:59+02:00",
    "barcodes": [{"format": "PKBarcodeFormatQR", "message": "MUSEUM-0042"}],
    "generic": {"primaryFields": [{"key": "name", "label": "Member", "value": "Jane Doe"}]},
}


def pkpass(folder: Path, content: dict[str, Any], name: str = "museum.pkpass") -> Path:
    path = folder / name
    data = json.dumps(content).encode()
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pass.json", data)
        z.writestr("manifest.json", json.dumps({"pass.json": hashlib.sha1(data).hexdigest()}))
    return path


def test_a_generic_pass_is_read_from_its_pass_json(tmp_path: Path) -> None:
    card = generic_pass(pkpass(tmp_path, MUSEUM))
    assert card is not None
    assert card.raw["@type"] == "GenericPkPass"
    assert card.name == "Example Museum"
    assert card.raw["description"] == "Annual pass"
    assert card.barcode == Barcode("qr", b"MUSEUM-0042")
    assert card.valid_until is not None and card.valid_until.year == 2027
    assert card.member == "Jane Doe"


def test_older_passes_name_their_barcode_in_the_singular(tmp_path: Path) -> None:
    old = {k: v for k, v in MUSEUM.items() if k != "barcodes"}
    old["barcode"] = {"format": "PKBarcodeFormatAztec", "message": "AZ-1"}
    card = generic_pass(pkpass(tmp_path, old))
    assert card is not None and card.barcode == Barcode("aztec", b"AZ-1")


def test_not_a_pass_gives_nothing(tmp_path: Path) -> None:
    broken = tmp_path / "broken.pkpass"
    broken.write_bytes(b"not a zip")
    assert generic_pass(broken) is None
    assert generic_pass(pkpass(tmp_path, {"description": "no type id"}, "x.pkpass")) is None


def test_the_same_pass_imported_again_replaces_it(tmp_path: Path) -> None:
    book = PassBook(tmp_path)
    first = book.add(generic_pass(pkpass(tmp_path, MUSEUM)))  # type: ignore[arg-type]
    renewed = dict(MUSEUM, expirationDate="2028-06-30T23:59:59+02:00")
    again = book.add(generic_pass(pkpass(tmp_path, renewed, "again.pkpass")))  # type: ignore[arg-type]
    assert again.id == first.id and len(book.all()) == 1


def test_a_pass_the_extractor_reads_nothing_in_is_kept_as_a_card(tmp_path: Path) -> None:
    path = pkpass(tmp_path, MUSEUM)
    book = PassBook(tmp_path / "data")
    importer = Importer(FakeExtractor([]), InMemoryReservationStore(), book)
    result = asyncio.run(importer.preview(path))
    assert not result.nothing_recognised
    assert len(result.passes) == 1
    asyncio.run(importer.confirm(result))
    [kept] = book.all()
    assert kept.name == "Example Museum"
    stored = tmp_path / "data" / "passes" / "pass.org.example.museum" / "M-2026-0042.pkpass"
    assert stored.read_bytes() == path.read_bytes()  # kept whole, where KDE Itinerary keeps it


def test_a_boarding_pass_is_still_a_reservation(tmp_path: Path) -> None:
    """A pkpass the extractor reads stays a booking, not a card."""
    flight = {
        "@type": "FlightReservation",
        "reservationFor": {"@type": "Flight", "departureTime": "2027-03-12T07:15:00+01:00"},
    }
    importer = Importer(FakeExtractor([flight]), InMemoryReservationStore(), PassBook(tmp_path))
    result = asyncio.run(importer.preview(pkpass(tmp_path, MUSEUM)))
    assert result.passes == () and len(result.reservations) == 1


def test_a_generic_pass_survives_its_json_round_trip(tmp_path: Path) -> None:
    card = generic_pass(pkpass(tmp_path, MUSEUM))
    assert card is not None
    again = pass_from_jsonld(json.loads(json.dumps(dict(card.raw))), card.id)
    assert again is not None and again.name == card.name and again.barcode == card.barcode
