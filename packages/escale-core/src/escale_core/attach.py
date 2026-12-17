"""Add any document to a booking (S088), beside its ticket.

The file becomes a ``Document`` as an imported one does (the SHA-256 of its content, or
a pass's type and serial) and joins the booking's ``subjectOf`` after the documents it
has: the first one stays the booking's own, the ticket's when it is a document. The file
is not given to the extractor, so no booking changes but this one's list of documents.
The store sends the file to Nextcloud and the booking to the calendar again, as any
document and any change (S009a, S008).
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from escale_core.extraction import ExtractedReservation
from escale_core.importer import document_of
from escale_core.store import ReservationStore


async def attach(
    store: ReservationStore, r: ExtractedReservation, path: Path
) -> ExtractedReservation:
    """``r`` with the document of ``path`` added; ``r`` itself when it has it already.
    Raises ``OSError`` when the file cannot be read."""
    document = document_of(path)
    if document.id in r.subject_of:
        return r
    added = replace(r, subject_of=(*r.subject_of, document.id))
    await store.add(document, [added], source=path)
    return added
