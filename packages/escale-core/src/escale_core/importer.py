"""Import service: a file in, extracted reservations out, never silently (ADR-0003)."""

from __future__ import annotations

import asyncio
import copy
import hashlib
import mimetypes
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from escale_core.adapters.kitinerary_cli import ExtractorError, ExtractorNotFoundError
from escale_core.extraction import Document, ExtractedReservation, ExtractionResult, Stop
from escale_core.i18n import tr
from escale_core.passes import PassBook, pass_from_jsonld
from escale_core.pkpass import MIME_TYPE, pass_document_id, pass_named, wallet_of
from escale_core.store import ReservationStore, identity


class Extractor(Protocol):
    async def extract(self, path: Path) -> list[dict[str, Any]]: ...


# (departure key, arrival key) of each schema.org trip type.
_ENDS: dict[str, tuple[str, str]] = {
    "TrainTrip": ("departureStation", "arrivalStation"),
    "BusTrip": ("departureBusStop", "arrivalBusStop"),
    "Flight": ("departureAirport", "arrivalAirport"),
    "BoatTrip": ("departureBoatTerminal", "arrivalBoatTerminal"),
}


def parse_datetime(value: object) -> datetime | None:
    """A schema.org date-time, as a string or as kitinerary's ``QDateTime`` object.

    A time with neither offset nor zone is "floating" in KDE Itinerary: local wherever it
    is read. It gets the device's offset for that date, its wall time unchanged, so that
    it can be compared with the others (a naive one raised TypeError in the grouping)."""
    zone: str | None = None
    if isinstance(value, Mapping):
        zone = value.get("timezone")
        value = value.get("@value")
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if isinstance(zone, str):
        try:
            tz = ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError):
            return _floating(parsed)
        return parsed.astimezone(tz) if parsed.tzinfo else parsed.replace(tzinfo=tz)
    return _floating(parsed)


def _floating(parsed: datetime) -> datetime:
    """``parsed`` with the device's offset when it has none."""
    try:
        return parsed if parsed.tzinfo is not None else parsed.astimezone()
    except (OverflowError, OSError, ValueError):  # out of the platform's range
        return parsed.replace(tzinfo=UTC)


def _text(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def _stop(trip: Mapping[str, Any], place_key: str, time_key: str) -> Stop | None:
    place = trip.get(place_key)
    time = parse_datetime(trip.get(time_key))
    if not isinstance(place, Mapping) and time is None:
        return None
    place = place if isinstance(place, Mapping) else {}
    return Stop(name=_text(place.get("name")), time=time, code=_text(place.get("iataCode")))


def reservation_from_jsonld(
    element: Mapping[str, Any], subject_of: tuple[str, ...]
) -> ExtractedReservation | None:
    """An extracted reservation from one JSON-LD element; ``None`` if it is not one."""
    kind = element.get("@type")
    if not isinstance(kind, str) or not kind.endswith("Reservation"):
        return None
    trip = element.get("reservationFor")
    departure = arrival = None
    if isinstance(trip, Mapping) and trip.get("@type") in _ENDS:
        dep_key, arr_key = _ENDS[trip["@type"]]
        departure = _stop(trip, dep_key, "departureTime")
        arrival = _stop(trip, arr_key, "arrivalTime")
    return ExtractedReservation(
        type=kind,
        raw=copy.deepcopy(dict(element)),
        reference=_text(element.get("reservationNumber")),
        departure=departure,
        arrival=arrival,
        subject_of=subject_of,
    )


def document_of(path: Path) -> Document:
    """The document a file is: a pass by its type and serial (S076a), any other file by
    the SHA-256 of its content."""
    named = wallet_of(path) if path.suffix.lower() == ".pkpass" else None
    if named is not None:
        return Document(id=pass_document_id(*named), name=path.name, mime_type=MIME_TYPE)
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            digest.update(chunk)
    mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return Document(id=digest.hexdigest(), name=path.name, mime_type=mime_type)


async def extract(path: Path, extractor: Extractor) -> ExtractionResult:
    """Extract the reservations of one file. Failures are results, not exceptions."""
    try:
        document = document_of(path)
    except OSError as e:
        return ExtractionResult(
            document=None,
            error=tr("Cannot read {name}: {reason}").format(name=path.name, reason=e.strerror),
        )
    try:
        elements = await extractor.extract(path)
    except ExtractorNotFoundError:
        if path.suffix.lower() == ".pkpass":  # on a phone: a pass with no trip (S025b)
            from escale_core.pkpass import generic_pass

            card = generic_pass(path)
            if card is not None:
                return ExtractionResult(document=document, source=path, passes=(card,))
        return ExtractionResult(
            document=document,
            error=tr("The ticket extractor (kitinerary-extractor) is not installed."),
        )
    except ExtractorError as e:
        return ExtractionResult(
            document=document, error=tr("The ticket could not be read: {reason}").format(reason=e)
        )
    named = pass_named(document.id)
    if named is not None:  # the booking names its pass, as KItinerary's does
        for element in elements:
            if str(element.get("@type", "")).endswith("Reservation"):
                element.setdefault("pkpassPassTypeIdentifier", named[0])
                element.setdefault("pkpassSerialNumber", named[1])
    reservations = tuple(
        r
        for r in (reservation_from_jsonld(element, (document.id,)) for element in elements)
        if r is not None
    )
    passes = tuple(p for p in (pass_from_jsonld(e) for e in elements) if p is not None)
    if not reservations and not passes and path.suffix.lower() == ".pkpass":
        from escale_core.pkpass import generic_pass  # a pass that is no trip (S055c)

        card = generic_pass(path)
        passes = (card,) if card is not None else ()
    return ExtractionResult(
        document=document, reservations=reservations, source=path, passes=passes
    )


_GONE = object()


def merged(base: Any, ours: Any, theirs: Any) -> Any:
    """A three-way merge of JSON-LD: what the user changed since ``base`` stays, the
    rest takes ``theirs``. ``_GONE`` stands for a missing key."""
    if all(isinstance(v, Mapping) for v in (base, ours, theirs)):
        found = {}
        for key in dict.fromkeys([*ours, *theirs]):
            value = merged(base.get(key, _GONE), ours.get(key, _GONE), theirs.get(key, _GONE))
            if value is not _GONE:
                found[key] = value
        return found
    return theirs if ours == base else ours


def _empty(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def refreshed(ours: Any, theirs: Any) -> Any:
    """A booking Escale has, and the same booking in a newer file (S079, S005's "same
    reservation" rule): the file's non-empty values win, field by field; a value the
    file leaves empty or out keeps Escale's."""
    if isinstance(ours, Mapping) and isinstance(theirs, Mapping):
        return {
            key: ours[key]
            if key not in theirs
            else theirs[key]
            if key not in ours
            else refreshed(ours[key], theirs[key])
            for key in dict.fromkeys([*ours, *theirs])
        }
    return ours if _empty(theirs) else theirs


Change = Literal["new", "same", "ticket", "updated"]
"""What an import does to one booking (S079): a new one; one Escale has, unchanged,
given its ticket, or otherwise updated."""


def _token(raw: Mapping[str, Any]) -> object:
    ticket = raw.get("reservedTicket")
    return ticket.get("ticketToken") if isinstance(ticket, Mapping) else None


def _change(ours: ExtractedReservation | None, theirs: ExtractedReservation) -> Change:
    if ours is None:
        return "new"
    merged = refreshed(ours.raw, theirs.raw)
    documents = set(theirs.subject_of) - set(ours.subject_of)
    if merged == dict(ours.raw) and not documents:
        return "same"
    return "ticket" if not _token(ours.raw) and _token(merged) else "updated"


def _fold(value: object) -> str:
    return "".join(str(value).split()).casefold() if isinstance(value, str | int) else ""


def _day(r: ExtractedReservation, trip: Mapping[str, Any]) -> date | None:
    if r.departure is not None and r.departure.time is not None:
        return r.departure.time.date()
    try:
        return date.fromisoformat(str(trip.get("departureDay")))
    except ValueError:
        return None


def _journey(r: ExtractedReservation) -> tuple[tuple[str, str, str, str], date] | None:
    """A transport told apart without its time, as KDE Itinerary merges a boarding pass
    it scanned on its own (S079): type, reference, flight or train number and
    travellers, case ignored, and its day. ``None`` when one of them is missing."""
    trip = r.raw.get("reservationFor")
    if not isinstance(trip, Mapping) or trip.get("@type") not in _ENDS:
        return None
    number = _fold(trip.get("flightNumber") or trip.get("trainNumber") or trip.get("busNumber"))
    airline = trip.get("airline")
    code = _fold(airline.get("iataCode")) if isinstance(airline, Mapping) else ""
    if number and not number.startswith(code):
        number = code + number
    day = _day(r, trip)
    if not r.reference or not number or day is None:
        return None
    return (r.type, _fold(r.reference), number, _who(r.raw).casefold()), day


def _dated(r: ExtractedReservation) -> bool:
    return r.departure is not None and r.departure.time is not None


def _close(a: tuple[tuple[str, str, str, str], date] | None, b: tuple[Any, date]) -> bool:
    """The same journey, a day apart at most: a saved time may be in another zone than
    the departure's, where the day can differ."""
    return a is not None and a[0] == b[0] and abs((a[1] - b[1]).days) <= 1


def _match(
    stored: Sequence[ExtractedReservation], r: ExtractedReservation
) -> tuple[ExtractedReservation | None, tuple[ExtractedReservation, ...]]:
    """The saved booking ``r`` is (S079), and the saved copies known only by their day
    that it makes needless. A transport known only by its day is the saved one with a
    time around that day, when exactly one matches."""
    exact = next((s for s in stored if identity(s) == identity(r)), None)
    journey = _journey(r)
    if journey is None or _dated(r):
        return exact, ()
    dated = [s for s in stored if _dated(s) and _close(_journey(s), journey)]
    if len(dated) != 1:
        return exact, ()
    copies = tuple(s for s in stored if not _dated(s) and _journey(s) == journey)
    return dated[0], copies


def counterpart(
    stored: Sequence[ExtractedReservation], r: ExtractedReservation
) -> ExtractedReservation:
    """The saved booking an imported one updates, or the imported one when it is new."""
    return _match(stored, r)[0] or r


def compare(
    stored: Sequence[ExtractedReservation], incoming: Sequence[ExtractedReservation]
) -> list[Change]:
    """For each booking of an import, what confirming it would do (S079)."""
    return [_change(_match(stored, r)[0], r) for r in incoming]


@dataclass(frozen=True)
class Imported:
    """What a confirmed import did (S079): bookings added, updated, unchanged, and saved
    copies known only by their day that were removed."""

    added: int = 0
    updated: int = 0
    same: int = 0
    removed: int = 0


def _who(raw: Mapping[str, Any]) -> str:
    people = raw.get("underName")
    listed = people if isinstance(people, list) else [people]
    return ",".join(sorted(str(p.get("name")) for p in listed if isinstance(p, Mapping)))


def _same_booking(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    return a.get("@type") == b.get("@type") and _who(a) == _who(b)


class Importer:
    """Import in two steps: ``preview`` reads the file, ``confirm`` saves it (S004).

    Nothing is written before ``confirm``; a result with no reservation saves nothing.
    """

    def __init__(
        self, extractor: Extractor, store: ReservationStore, passes: PassBook | None = None
    ) -> None:
        self._extractor = extractor
        self._store = store
        self.passes = passes
        """Where the rail cards an import finds are kept (S055a)."""
        self.on_renewed: (
            Callable[[ExtractedReservation, ExtractedReservation, Path | None], None] | None
        ) = None
        """Told each booking a newer pass updated: the old one, the new one and the newer
        pass's file (S045b: what the pass changed)."""

    @property
    def store(self) -> ReservationStore:
        return self._store

    async def preview(self, path: Path) -> ExtractionResult:
        if path.suffix.lower() == ".itinerary":  # a KDE Itinerary export (S028)
            from escale_core.itinerary_file import read_itinerary

            return await asyncio.to_thread(read_itinerary, path)
        return await extract(path, self._extractor)

    async def _renewed(
        self, result: ExtractionResult
    ) -> tuple[tuple[ExtractedReservation, ...], int, int]:
        """A newer version of a stored pass updates the bookings it holds (S076a): each
        takes the new values, but keeps what the user changed since the old version.
        The bookings that are not stored yet are returned, with how many were updated
        and how many were already as the pass says."""
        document = result.document
        if document is None or pass_named(document.id) is None:
            return result.reservations, 0, 0
        stored = [r for r in await self._store.reservations() if document.id in r.subject_of]
        if not stored:
            return result.reservations, 0, 0
        old = self._store.document_path(document.id)
        try:
            base = await self._extractor.extract(old) if old is not None else []
        except (ExtractorError, ExtractorNotFoundError):
            base = []
        new: list[ExtractedReservation] = []
        updated = same = 0
        for r in result.reservations:
            ours = next((s for s in stored if _same_booking(s.raw, r.raw)), None)
            if ours is None:
                new.append(r)
                continue
            before = next((b for b in base if _same_booking(b, r.raw)), ours.raw)
            renewed = reservation_from_jsonld(merged(before, ours.raw, r.raw), ours.subject_of)
            if renewed is not None and renewed != ours:
                await self._store.replace(ours, renewed)
                updated += 1
                if self.on_renewed is not None:
                    self.on_renewed(ours, renewed, result.source)
            else:
                same += 1
        return tuple(new), updated, same

    async def confirm(self, result: ExtractionResult) -> Imported:
        """Save what ``result`` holds; a booking Escale has takes the file's non-empty
        values (S079). Returns what was done."""
        if result.passes and self.passes is not None:
            book = self.passes
            for card in result.passes:
                kept = await asyncio.to_thread(book.add, card)
                if kept.wallet is not None and result.source is not None:
                    await asyncio.to_thread(book.keep_file, kept, result.source)
        if not result.reservations:
            return Imported()
        reservations, renewed, unchanged = await self._renewed(result)
        stored = await self._store.reservations()
        added = updated = 0
        saved: list[ExtractedReservation] = []
        needless: dict[str, ExtractedReservation] = {}
        for r in reservations:
            ours, copies = _match(stored, r)
            needless.update((identity(c), c) for c in copies)
            change = _change(ours, r)
            if change == "new":
                added += 1
            elif change == "same":
                unchanged += 1
            elif ours is not None:
                updated += 1
                newer = reservation_from_jsonld(refreshed(ours.raw, r.raw), ours.subject_of)
                if newer is not None and newer.raw != ours.raw:
                    await self._store.replace(ours, newer)
                    ours = newer
            if ours is None or identity(ours) == identity(r):
                saved.append(r)
            else:  # known by its day only: the saved booking gets the file's documents
                saved.append(replace(ours, subject_of=(*ours.subject_of, *r.subject_of)))
        if needless:
            await self._store.delete(list(needless.values()))
        if result.documents:
            folder = Path(tempfile.mkdtemp(prefix="escale-import-"))
            for n, (document, content) in enumerate(result.documents):
                source = folder / str(n) / Path(document.name).name  # an id may hold "/"
                source.parent.mkdir()
                source.write_bytes(content)
                await self._store.add(document, (), source)
        await self._store.add(result.document, saved, result.source)
        return Imported(added, updated + renewed, unchanged, len(needless))
