"""Reading (S028) and writing (S052) a KDE Itinerary export, an ``.itinerary`` file.

The file is a zip laid out as KItinerary's ``File`` class writes it (read in its source,
``src/lib/file.cpp``, and in KDE Itinerary's ``src/app/importexport.cpp``):

- ``reservations/<id>.json``: one schema.org reservation, as an object or an array of
  one; its documents are named in ``subjectOf``;
- ``documents/<id>/meta.json`` (``name``, ``encodingFormat``) and the file it names;
- ``passes/<passTypeId>/<serial>.pkpass``;
- ``custom/<domain>/<id>``: KDE Itinerary's own data (trips, transfers, program
  memberships, health certificates, settings, …).

Escale takes the reservations, the documents and the program memberships (S055a), ids
unchanged, and says what it leaves out. KDE Itinerary keeps no batch in the file: it
puts batches together again on import, and so does Escale's store, by identity. Only the
standard ``zipfile`` module is used, so that this also works where no extractor runs
(Android).
"""

from __future__ import annotations

import asyncio
import io
import json
import mimetypes
import re
import uuid
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from escale_core.documents import jsonld, split
from escale_core.extraction import Document, ExtractedReservation, ExtractionResult
from escale_core.importer import reservation_from_jsonld
from escale_core.passes import Pass, pass_from_jsonld
from escale_core.pkpass import pass_named
from escale_core.store import ReservationStore, identity

SUFFIX = ".itinerary"
MAX_ENTRY_BYTES = 64 * 1024 * 1024
"""A larger entry is left out: an export holds tickets, not videos."""

_RESERVATION = re.compile(r"^reservations/[^/]+\.json$")
_META = re.compile(r"^documents/([^/]+)/meta\.json$")
_LEFT_OUT = (
    (re.compile(r"^passes/[^/]+/[^/]+\.pkpass$"), "pass"),
    (re.compile(r"^custom/org\.kde\.itinerary/programs/[^/]+$"), "program membership"),
    (re.compile(r"^custom/org\.kde\.itinerary/health-certificates/[^/]+$"), "health certificate"),
)
_SETTINGS = re.compile(r"^custom/org\.kde\.itinerary/settings/")
_PROGRAM = re.compile(r"^custom/org\.kde\.itinerary/programs/([^/]+)$")


def _json(z: zipfile.ZipFile, info: zipfile.ZipInfo) -> Any:
    if info.file_size > MAX_ENTRY_BYTES:
        return None
    try:
        return json.loads(z.read(info))
    except (ValueError, zipfile.BadZipFile):
        return None


def _element(found: Any) -> Mapping[str, Any] | None:
    if isinstance(found, list) and len(found) == 1:
        found = found[0]
    return found if isinstance(found, Mapping) else None


def _document(z: zipfile.ZipFile, doc_id: str, meta: Any) -> tuple[Document, bytes] | None:
    if not isinstance(meta, Mapping) or not isinstance(meta.get("name"), str):
        return None
    name = Path(meta["name"]).name
    try:
        info = z.getinfo(f"documents/{doc_id}/{name}")
    except KeyError:
        return None
    if not name or info.file_size > MAX_ENTRY_BYTES:
        return None
    kind = meta.get("encodingFormat")
    mime_type = kind if isinstance(kind, str) else mimetypes.guess_type(name)[0]
    return Document(doc_id, name, mime_type or "application/octet-stream"), z.read(info)


def _plural(n: int, word: str) -> str:
    if n == 1:
        return f"1 {word}"
    return f"{n} {word}{'es' if word.endswith('s') else 's'}"


def read_itinerary(path: Path) -> ExtractionResult:
    """The reservations and documents of an export; an error result if it is not one."""
    try:
        with zipfile.ZipFile(path) as z:
            infos = sorted(z.infolist(), key=lambda i: i.filename)
            reservations: list[ExtractedReservation] = []
            documents: list[tuple[Document, bytes]] = []
            passes: list[Pass] = []
            counts = {word: 0 for _, word in _LEFT_OUT}
            settings = False
            for info in infos:
                name = info.filename
                if _RESERVATION.match(name):
                    element = _element(_json(z, info))
                    r = reservation_from_jsonld(*split(element)) if element else None
                    if r is not None:
                        reservations.append(r)
                elif meta := _META.match(name):
                    found = _document(z, meta[1], _json(z, info))
                    if found is not None:
                        documents.append(found)
                elif _SETTINGS.match(name):
                    settings = True
                elif (program := _PROGRAM.match(name)) and (
                    card := _card(_json(z, info), program[1])
                ):
                    passes.append(card)  # S055a; other kinds are counted below
                else:
                    for pattern, word in _LEFT_OUT:
                        if pattern.match(name):
                            counts[word] += 1
    except (zipfile.BadZipFile, OSError):
        return ExtractionResult(document=None, error=f"{path.name} is not a KDE Itinerary export.")
    left_out = [_plural(n, word) for word, n in counts.items() if n]
    if settings:
        left_out.append("settings")
    return ExtractionResult(
        document=None,
        reservations=tuple(reservations),
        documents=tuple(documents),
        not_imported=tuple(left_out),
        passes=tuple(passes),
    )


def _card(found: Any, program_id: str) -> Pass | None:
    element = _element(found)
    return pass_from_jsonld(element, program_id) if element else None


# --- writing (S052) ---

_IDS = uuid.UUID("5b0c7a2e-4b8e-4c55-9a3f-0e5ca1e0e5ca")
"""Namespace of the reservation ids: the same reservation exports to the same id."""


def file_name(name: str) -> str:
    """A document's file name as KItinerary's ``File::normalizeDocumentFileName``
    writes it."""
    found = name.rsplit("/", 1)[-1]
    for c in "?* \\":
        found = found.replace(c, "_")
    return "file" if found in ("", "meta.json") else found


def write_itinerary(
    reservations: Sequence[ExtractedReservation], documents: Sequence[tuple[Document, bytes]]
) -> bytes:
    """An export as KItinerary's ``File`` writes one: ``reservations/<uuid>.json`` with
    the JSON-LD (``subjectOf`` naming the documents) and ``documents/<id>/`` with
    ``meta.json`` and the file."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for r in reservations:
            name = uuid.uuid5(_IDS, identity(r))
            z.writestr(f"reservations/{name}.json", json.dumps(jsonld(r), indent=2))
        for doc, content in documents:
            stored = file_name(doc.name)
            meta = {"@type": "DigitalDocument", "name": stored, "encodingFormat": doc.mime_type}
            z.writestr(f"documents/{doc.id}/meta.json", json.dumps(meta, indent=2))
            z.writestr(f"documents/{doc.id}/{stored}", content)
    return out.getvalue()


async def export(store: ReservationStore, reservations: Sequence[ExtractedReservation]) -> bytes:
    """``reservations`` and the documents they name that are on this device. A booking's
    pass is not a ``documents/`` entry: it goes under ``passes/`` (S076b)."""
    wanted = {d for r in reservations for d in r.subject_of if pass_named(d) is None}
    documents: list[tuple[Document, bytes]] = []
    for doc in await store.documents():
        path = store.document_path(doc.id) if doc.id in wanted else None
        if path is not None and path.exists():
            documents.append((doc, await asyncio.to_thread(path.read_bytes)))
    return await asyncio.to_thread(write_itinerary, reservations, documents)
