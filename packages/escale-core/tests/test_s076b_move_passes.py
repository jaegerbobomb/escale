"""S076b — passes stored before S076a move to their pass id; passes in .itinerary files."""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import sqlite3
import zipfile
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.extraction import Document
from escale_core.importer import Importer, reservation_from_jsonld
from escale_core.itinerary_file import export
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.store import InMemoryReservationStore

scenarios("S076b.feature")

KIND, SERIAL = "pass.com.example.air", "AB123"
PASS_ID = f"pkpass://{KIND}/{SERIAL}"
FLIGHT: dict[str, Any] = {
    "@type": "FlightReservation",
    "reservationNumber": "XYZ789",
    "underName": {"@type": "Person", "name": "Jane Doe"},
    "reservationFor": {
        "@type": "Flight",
        "flightNumber": "EA 12",
        "departureTime": "2027-03-12T07:15:00+01:00",
        "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
        "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
    },
}


def pass_content(serial: str = SERIAL) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(  # a fixed date: the same pass, the same bytes
            zipfile.ZipInfo("pass.json", (2027, 1, 1, 0, 0, 0)),
            json.dumps({"formatVersion": 1, "passTypeIdentifier": KIND, "serialNumber": serial}),
        )
    return out.getvalue()


def stored_before(data: Path) -> str:
    """A boarding pass kept as S076a's predecessors kept it: a document under its
    SHA-256, in a database at schema version 7."""
    content = pass_content()
    old_id = hashlib.sha256(content).hexdigest()
    source = data.parent / "boarding.pkpass"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(content)
    store = SqliteReservationStore(data)
    r = reservation_from_jsonld(FLIGHT, (old_id,))
    assert r is not None
    asyncio.run(
        store.add(Document(old_id, "boarding.pkpass", "application/vnd.apple.pkpass"), [r], source)
    )
    store.close()
    # what the store looked like before: no pass folder, schema version 7
    for kept in (data / "passes").rglob("*.pkpass"):
        kept.unlink()
    folder = data / "documents" / old_id
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "boarding.pkpass").write_bytes(content)
    meta = {"@type": "DigitalDocument", "name": "boarding.pkpass"}
    (folder / "meta.json").write_text(
        json.dumps(meta | {"encodingFormat": "application/vnd.apple.pkpass"})
    )
    with sqlite3.connect(data / "escale.sqlite") as db:
        db.execute("UPDATE meta SET value = '7' WHERE key = 'schema_version'")
        db.execute("UPDATE documents SET id = ?, uploaded = 1", (old_id,))
        db.execute("UPDATE reservations SET subject_of = ?", (json.dumps([old_id]),))
    return old_id


def kde_export(path: Path, with_pass: bool = True) -> Path:
    """A flight and its boarding pass, laid out as KDE Itinerary exports them."""
    with zipfile.ZipFile(path, "w") as z:
        flight = dict(FLIGHT, pkpassPassTypeIdentifier=KIND, pkpassSerialNumber=SERIAL)
        z.writestr("reservations/f1.json", json.dumps(flight))
        if with_pass:
            z.writestr(f"passes/{KIND}/{SERIAL}.pkpass", pass_content())
        z.writestr("passes/pass.org.example.museum/M1.pkpass", pass_content("M1"))
    return path


# --- unit ---


def test_the_old_document_is_gone_and_the_pass_waits_to_be_sent(tmp_path: Path) -> None:
    data = tmp_path / "data"
    old_id = stored_before(data)
    store = SqliteReservationStore(data)
    [r] = asyncio.run(store.reservations())
    assert r.subject_of == (PASS_ID,)
    assert r.raw["pkpassSerialNumber"] == SERIAL
    assert not (data / "documents" / old_id).exists()
    assert [d.id for d in asyncio.run(store.documents())] == [PASS_ID]
    [(document, _)] = asyncio.run(store.unsent_documents())
    assert document.id == PASS_ID


def test_the_move_happens_once(tmp_path: Path) -> None:
    data = tmp_path / "data"
    stored_before(data)
    SqliteReservationStore(data).close()
    store = SqliteReservationStore(data)
    asyncio.run(store.document_sent(PASS_ID))
    store.close()
    again = SqliteReservationStore(data)
    assert asyncio.run(again.unsent_documents()) == ()
    assert again.schema_version() == 8


def test_a_kde_export_brings_the_boarding_pass(tmp_path: Path) -> None:
    store = InMemoryReservationStore()
    importer = Importer(FakeExtractor([]), store)
    result = asyncio.run(importer.preview(kde_export(tmp_path / "kde.itinerary")))
    assert result.not_imported == ("1 pass",)  # the museum's, which no booking names
    asyncio.run(importer.confirm(result))
    [r] = asyncio.run(store.reservations())
    assert r.subject_of == (PASS_ID,)
    path = store.document_path(PASS_ID)
    assert path is not None and path.read_bytes() == pass_content()


def test_a_pass_named_in_subject_of_only_is_read(tmp_path: Path) -> None:
    path = tmp_path / "kde.itinerary"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("reservations/f1.json", json.dumps(dict(FLIGHT, subjectOf=[PASS_ID])))
        z.writestr(f"passes/{KIND}/{SERIAL}.pkpass", pass_content())
    store = InMemoryReservationStore()
    importer = Importer(FakeExtractor([]), store)
    asyncio.run(importer.confirm(asyncio.run(importer.preview(path))))
    assert store.document_path(PASS_ID) is not None


def test_a_booking_whose_pass_is_missing_names_none(tmp_path: Path) -> None:
    store = InMemoryReservationStore()
    importer = Importer(FakeExtractor([]), store)
    result = asyncio.run(importer.preview(kde_export(tmp_path / "kde.itinerary", False)))
    asyncio.run(importer.confirm(result))
    [r] = asyncio.run(store.reservations())
    assert r.subject_of == ()


def test_a_pass_goes_back_and_forth(tmp_path: Path) -> None:
    store = InMemoryReservationStore()
    importer = Importer(FakeExtractor([]), store)
    asyncio.run(
        importer.confirm(asyncio.run(importer.preview(kde_export(tmp_path / "a.itinerary"))))
    )
    out = tmp_path / "b.itinerary"
    out.write_bytes(asyncio.run(export(store, asyncio.run(store.reservations()))))
    again = InMemoryReservationStore()
    second = Importer(FakeExtractor([]), again)
    asyncio.run(second.confirm(asyncio.run(second.preview(out))))
    [r] = asyncio.run(again.reservations())
    path = again.document_path(r.subject_of[0])
    assert r.subject_of == (PASS_ID,) and path is not None
    assert path.read_bytes() == pass_content()


# --- BDD ---


class World:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.data = tmp / "data"
        self.store: SqliteReservationStore | None = None
        self.exported: dict[str, bytes] = {}


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("a boarding pass stored as a document under its SHA-256")
def stored_as_document(world: World) -> None:
    stored_before(world.data)


@when("Escale starts")
def starts(world: World) -> None:
    world.store = SqliteReservationStore(world.data)
    asyncio.run(world.store.reservations())


@then(parsers.parse("the pass is kept as `passes/<type>/<serial>.pkpass`"))
def kept_by_pass_id(world: World) -> None:
    assert (world.data / "passes" / KIND / f"{SERIAL}.pkpass").read_bytes() == pass_content()


@then("the booking still opens it")
def still_opens(world: World) -> None:
    assert world.store is not None
    [r] = asyncio.run(world.store.reservations())
    path = world.store.document_path(r.subject_of[0])
    assert path is not None and path.read_bytes() == pass_content()


@given(parsers.parse("a flight with its boarding pass `{serial}`"))
def flight_with_pass(world: World, serial: str) -> None:
    store = InMemoryReservationStore()
    importer = Importer(FakeExtractor([]), store)
    asyncio.run(
        importer.confirm(asyncio.run(importer.preview(kde_export(world.tmp / "in.itinerary"))))
    )
    world.memory = store  # type: ignore[attr-defined]


@when("the user exports the trip")
def exports(world: World) -> None:
    store = world.memory  # type: ignore[attr-defined]
    data = asyncio.run(export(store, asyncio.run(store.reservations())))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        world.exported = {n: z.read(n) for n in z.namelist()}


@then(parsers.parse("the file holds `{entry}`"))
def holds(world: World, entry: str) -> None:
    assert world.exported[entry] == pass_content()
    assert not any(n.startswith("documents/pkpass") for n in world.exported)
