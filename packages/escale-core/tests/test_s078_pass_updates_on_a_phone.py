"""S078 — on a phone, a newer pass replaces the stored one; what moved is read from
its ``pass.json`` fields, with the issuer's labels (core)."""

from __future__ import annotations

import asyncio
import io
import json
import zipfile
from pathlib import Path
from typing import Any

from escale_core import http
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.kitinerary_cli import ExtractorNotFoundError
from escale_core.extraction import Document, ExtractedReservation
from escale_core.importer import Importer, reservation_from_jsonld
from escale_core.pass_changes import Changed, PassChanges, field_changes
from escale_core.pass_updates import PassUpdates
from escale_core.pkpass import MIME_TYPE
from escale_core.store import InMemoryReservationStore

KIND, SERIAL = "pass.com.example.air", "AB123"
PASS_ID = f"pkpass://{KIND}/{SERIAL}"


def wallet(gate: str, seat: str = "12A", serial: str = SERIAL) -> bytes:
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": KIND,
        "serialNumber": serial,
        "organizationName": "Example Air",
        "webServiceURL": "https://passes.example.com/api/",
        "authenticationToken": "0123456789abcdef",
        "boardingPass": {
            "headerFields": [{"key": "gate", "label": "GATE", "value": gate}],
            "auxiliaryFields": [
                {"key": "seat", "label": "SEAT", "value": seat},
                {"key": "boarding", "value": "2027-03-12T06:35:00+01:00"},
            ],
        },
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("pass.json", (2027, 1, 1, 0, 0, 0)), json.dumps(content))
    return out.getvalue()


def booking() -> ExtractedReservation:
    found = reservation_from_jsonld(
        {
            "@type": "FlightReservation",
            "reservationNumber": "XYZ789",
            "reservationFor": {
                "@type": "Flight",
                "flightNumber": "EA 12",
                "departureTime": "2027-03-12T07:15:00+01:00",
                "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
            },
        },
        (PASS_ID,),
    )
    assert found is not None
    return found


class World:
    """A phone: no extractor; the pass came from the Nextcloud (S009b)."""

    def __init__(self, *answers: http.File) -> None:
        self.store = InMemoryReservationStore()
        no_extractor = FakeExtractor(ExtractorNotFoundError("kitinerary-extractor"))
        importer = Importer(no_extractor, self.store)
        asyncio.run(self.store.add(None, [booking()]))
        document = Document(PASS_ID, f"{SERIAL}.pkpass", MIME_TYPE)
        asyncio.run(self.store.keep_document(document, wallet("K32")))
        self.answers = list(answers)
        self.kept: list[tuple[str, tuple[Changed, ...], str | None]] = []
        self.updates = PassUpdates(
            self.store,
            importer,
            lambda: True,
            lambda url, headers: self.answers.pop(0),
            keeps=lambda: True,
            on_kept=lambda *found: self.kept.append(found),
        )

    def update(self) -> bool:
        [r] = asyncio.run(self.store.reservations())
        return asyncio.run(self.updates.update([r]))

    def stored(self) -> bytes:
        path = self.store.document_path(PASS_ID)
        assert path is not None
        return path.read_bytes()


def test_a_new_gate_replaces_the_pass_and_is_told() -> None:
    world = World(http.File(200, {}, wallet("K40")))
    assert world.update()
    assert world.stored() == wallet("K40")
    [(document_id, changes, issuer)] = world.kept
    assert document_id == PASS_ID and issuer == "Example Air"
    assert [c.text() for c in changes] == ["GATE K32 → K40"]


def test_the_new_pass_waits_to_be_sent_to_the_nextcloud() -> None:
    world = World(http.File(200, {}, wallet("K40")))
    asyncio.run(world.store.document_sent(PASS_ID))
    world.update()
    unsent = asyncio.run(world.store.unsent_documents())
    assert [d.id for d, _ in unsent] == [PASS_ID]


def test_not_modified_changes_nothing() -> None:
    world = World(http.File(304, {}, b""))
    assert not world.update()
    assert world.stored() == wallet("K32") and world.kept == []


def test_another_pass_is_not_kept() -> None:
    other = wallet("K40", serial="ZZ999")
    world = World(http.File(200, {}, other))
    assert not world.update()
    assert world.stored() == wallet("K32")


def test_field_changes_use_the_issuer_s_labels() -> None:
    def fields(**values: str) -> dict[str, Any]:
        return {
            "boardingPass": {
                "primaryFields": [
                    {"key": k, "label": k.upper(), "value": v} for k, v in values.items()
                ]
            }
        }

    moved = field_changes(fields(gate="K32", seat="12A"), fields(gate="K40", seat="12A"))
    assert moved == (Changed("GATE", "K32", "K40"),)
    assert field_changes(fields(gate="K32"), fields()) == ()  # a field that goes


def test_changes_noted_on_a_phone_are_kept_until_seen(tmp_path: Path) -> None:
    from datetime import datetime

    changes = PassChanges(tmp_path / "changes.json", lambda: datetime(2027, 3, 12, 6, 0))
    r = booking()
    changes.noted(r, (Changed("GATE", "K32", "K40"),), "Example Air")
    changes.noted(r, (Changed("GATE", "K40", "K45"),), "Example Air")
    found = changes.of(r)
    assert found is not None and [c.text() for c in found.changes] == ["GATE K32 → K45"]
    changes.seen(r)
    assert changes.of(r) is None
