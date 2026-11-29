"""S052 — export trips as a KDE Itinerary file (``.itinerary``), laid out as KItinerary's
``File`` writes one, so that KDE Itinerary (and Escale) can import it."""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
from typing import Any

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.importer import Importer
from escale_core.itinerary_file import export, read_itinerary, write_itinerary
from escale_core.store import InMemoryReservationStore

PDF_A = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\nLisbon\n"
PDF_B = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\nBerlin\n"
ID_A = hashlib.sha256(PDF_A).hexdigest()
ID_B = hashlib.sha256(PDF_B).hexdigest()


def kde_export(path: Path) -> Path:
    """Two stays and their PDFs, as KDE Itinerary exports them (see S028's tests)."""
    with zipfile.ZipFile(path, "w") as z:
        for ref, town, day, doc_id, name, content in (
            ("L1", "Lisbon", "2026-08-22", ID_A, "lisbon.pdf", PDF_A),
            ("B1", "Berlin", "2026-09-15", ID_B, "berlin.pdf", PDF_B),
        ):
            stay = {
                "@type": "LodgingReservation",
                "reservationNumber": ref,
                "reservationFor": {"@type": "LodgingBusiness", "name": f"Hotel {town}"},
                "checkinTime": f"{day}T15:00:00+02:00",
                "checkoutTime": f"{day}T23:00:00+02:00",
                "subjectOf": [doc_id],
            }
            z.writestr(f"reservations/{ref}.json", json.dumps(stay))
            meta = {"@type": "DigitalDocument", "name": name, "encodingFormat": "application/pdf"}
            z.writestr(f"documents/{doc_id}/meta.json", json.dumps(meta))
            z.writestr(f"documents/{doc_id}/{name}", content)
    return path


def imported(tmp_path: Path) -> InMemoryReservationStore:
    store = InMemoryReservationStore()
    importer = Importer(FakeExtractor([]), store)
    result = asyncio.run(importer.preview(kde_export(tmp_path / "kde.itinerary")))
    asyncio.run(importer.confirm(result))
    return store


def entries(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {name: z.read(name) for name in z.namelist()}


def test_everything_comes_back_from_an_export(tmp_path: Path) -> None:
    store = imported(tmp_path)
    reservations = asyncio.run(store.reservations())
    path = tmp_path / "escale.itinerary"
    path.write_bytes(asyncio.run(export(store, reservations)))
    back = read_itinerary(path)
    assert sorted(r.raw["reservationNumber"] for r in back.reservations) == ["B1", "L1"]
    assert {r.raw["reservationNumber"]: r.subject_of for r in back.reservations} == {
        "L1": (ID_A,),
        "B1": (ID_B,),
    }
    assert {d.id: content for d, content in back.documents} == {ID_A: PDF_A, ID_B: PDF_B}
    assert back.not_imported == ()


def test_the_layout_is_kitinerary_s(tmp_path: Path) -> None:
    store = imported(tmp_path)
    files = entries(asyncio.run(export(store, asyncio.run(store.reservations()))))
    reservations = [n for n in files if n.startswith("reservations/")]
    assert len(reservations) == 2
    for name in reservations:
        assert re.fullmatch(r"reservations/[0-9a-f-]{36}\.json", name), name
        element: Any = json.loads(files[name])
        assert isinstance(element, dict) and element["@type"] == "LodgingReservation"
        assert element["subjectOf"] in ([ID_A], [ID_B])
    meta = json.loads(files[f"documents/{ID_A}/meta.json"])
    assert meta == {
        "@type": "DigitalDocument",
        "name": "lisbon.pdf",
        "encodingFormat": "application/pdf",
    }
    assert files[f"documents/{ID_A}/lisbon.pdf"] == PDF_A


def test_a_trip_takes_only_its_own_documents(tmp_path: Path) -> None:
    store = imported(tmp_path)
    lisbon = [r for r in asyncio.run(store.reservations()) if r.reference == "L1"]
    files = entries(asyncio.run(export(store, lisbon)))
    assert sorted(files) == [
        f"documents/{ID_A}/lisbon.pdf",
        f"documents/{ID_A}/meta.json",
        *[n for n in files if n.startswith("reservations/")],
    ]
    assert len([n for n in files if n.startswith("reservations/")]) == 1


def test_the_same_trips_export_to_the_same_ids(tmp_path: Path) -> None:
    store = imported(tmp_path)
    reservations = asyncio.run(store.reservations())
    first = sorted(entries(asyncio.run(export(store, reservations))))
    assert first == sorted(entries(asyncio.run(export(store, reservations))))


def test_file_names_are_normalised_as_kitinerary_does() -> None:
    from escale_core.extraction import Document

    doc = Document("abc", "my ticket?*.pdf", "application/pdf")
    files = entries(write_itinerary([], [(doc, b"%PDF")]))
    assert json.loads(files["documents/abc/meta.json"])["name"] == "my_ticket__.pdf"
    assert files["documents/abc/my_ticket__.pdf"] == b"%PDF"
