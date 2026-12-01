"""S055a — program memberships (rail cards): read, kept on the device, imported."""

from __future__ import annotations

import asyncio
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.importer import Importer, extract
from escale_core.itinerary_file import read_itinerary
from escale_core.passes import PassBook, pass_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_core.tickets import Barcode

NOW = datetime.fromisoformat("2026-12-01T10:00:00+01:00")


def card(
    name: str = "Carte Avantage Jeune",
    number: str = "29090100112345678",
    until: str | None = "2027-03-14T23:59:59+01:00",
    token: str | None = "qrCode:CAJ-29090100112345678",
) -> dict[str, Any]:
    element: dict[str, Any] = {
        "@type": "ProgramMembership",
        "programName": name,
        "membershipNumber": number,
        "member": {"@type": "Person", "name": "Jane Doe"},
        "validFrom": "2026-03-15T00:00:00+01:00",
    }
    if until:
        element["validUntil"] = until
    if token:
        element["token"] = token
    return element


def test_a_program_membership_is_read() -> None:
    found = pass_from_jsonld(card())
    assert found is not None
    assert found.name == "Carte Avantage Jeune"
    assert found.number == "29090100112345678"
    assert found.member == "Jane Doe"
    assert found.valid_until == datetime.fromisoformat("2027-03-14T23:59:59+01:00")
    assert found.barcode == Barcode("qr", b"CAJ-29090100112345678")
    assert not found.expired(NOW)
    assert found.raw["@type"] == "ProgramMembership"


def test_anything_else_is_not_a_pass() -> None:
    assert pass_from_jsonld({"@type": "TrainReservation"}) is None
    assert pass_from_jsonld({"@type": "ProgramMembership"}) is None  # nothing to show


def test_an_expired_card() -> None:
    found = pass_from_jsonld(card(until="2025-06-30T23:59:59+02:00"))
    assert found is not None and found.expired(NOW)


def test_the_book_keeps_cards_across_starts(tmp_path: Path) -> None:
    book = PassBook(tmp_path)
    added = book.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    assert (tmp_path / "programs" / f"{added.id}.json").exists()
    [again] = PassBook(tmp_path).all()
    assert again.id == added.id and again.raw == added.raw


def test_the_same_card_again_replaces_it(tmp_path: Path) -> None:
    book = PassBook(tmp_path)
    first = book.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    renewed = book.add(pass_from_jsonld(card(until="2028-03-14T23:59:59+01:00")))  # type: ignore[arg-type]
    [kept] = book.all()
    assert kept.id == first.id == renewed.id
    assert kept.valid_until is not None and kept.valid_until.year == 2028


def test_valid_cards_come_first_then_by_name(tmp_path: Path) -> None:
    book = PassBook(tmp_path)
    for element in (
        card("Railcard 16-25", "1", until="2025-01-01T00:00:00+00:00"),
        card("Interrail", "2"),
        card("BahnCard 25", "3", until=None),
    ):
        book.add(pass_from_jsonld(element))  # type: ignore[arg-type]
    assert [p.name for p in book.all(NOW)] == ["BahnCard 25", "Interrail", "Railcard 16-25"]


def test_a_card_is_removed(tmp_path: Path) -> None:
    book = PassBook(tmp_path)
    added = book.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    book.remove(added.id)
    assert book.all() == []
    assert not (tmp_path / "programs" / f"{added.id}.json").exists()


def test_an_unreadable_file_is_skipped(tmp_path: Path) -> None:
    (tmp_path / "programs").mkdir()
    (tmp_path / "programs" / "broken.json").write_text("{")
    assert PassBook(tmp_path).all() == []


def test_the_extractor_s_card_is_found_and_added(tmp_path: Path) -> None:
    ticket = tmp_path / "carte.pdf"
    ticket.write_bytes(b"%PDF-1.7\n")
    result = asyncio.run(extract(ticket, FakeExtractor([card()])))
    assert not result.nothing_recognised
    [found] = result.passes
    assert found.name == "Carte Avantage Jeune"
    book = PassBook(tmp_path)
    store = InMemoryReservationStore()
    asyncio.run(Importer(FakeExtractor([]), store, book).confirm(result))
    assert [p.name for p in book.all()] == ["Carte Avantage Jeune"]
    assert asyncio.run(store.reservations()) == ()


def test_a_kde_itinerary_export_s_card_keeps_its_id(tmp_path: Path) -> None:
    path = tmp_path / "e.itinerary"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("custom/org.kde.itinerary/programs/7f3c-11aa", json.dumps(card()))
    result = read_itinerary(path)
    [found] = result.passes
    assert found.id == "7f3c-11aa"
    assert result.not_imported == ()
    assert not result.nothing_recognised
