"""Editing an event or a restaurant table (S031a): the fields of KDE Itinerary's
``EventEditor.qml`` and ``RestaurantEditor.qml``, plus the party size.

An event's times are on the event (``startDate``, ``endDate``, ``doorTime``), its venue
is its ``location``; a table's times are on the reservation (``startTime``,
``endTime``), its place is the ``FoodEstablishment`` itself. Times are entered in the
place's local time and keep the offset or zone the booking had; a booking added by hand
takes the device's offset (S018).
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from escale_core.editing import (
    PLACE_FIELDS,
    coordinates,
    local_moment,
    names,
    place_fields,
    put_names,
    put_text,
    with_moment,
    write_place,
)
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.importer import parse_datetime, reservation_from_jsonld


@dataclass(frozen=True)
class EventFields:
    name: str = ""
    door_date: str = ""
    door_time: str = ""
    start_date: str = ""
    """``YYYY-MM-DD``, at the venue."""
    start_time: str = ""
    """``HH:MM``."""
    end_date: str = ""
    end_time: str = ""
    website: str = ""
    venue_name: str = ""
    venue_street: str = ""
    venue_postal_code: str = ""
    venue_city: str = ""
    venue_region: str = ""
    venue_country: str = ""
    venue_latitude: str = ""
    venue_longitude: str = ""
    reference: str = ""
    under_name: str = ""


@dataclass(frozen=True)
class RestaurantFields:
    name: str = ""
    street: str = ""
    postal_code: str = ""
    city: str = ""
    region: str = ""
    country: str = ""
    latitude: str = ""
    longitude: str = ""
    telephone: str = ""
    email: str = ""
    website: str = ""
    start_date: str = ""
    start_time: str = ""
    end_date: str = ""
    end_time: str = ""
    party_size: str = ""
    reference: str = ""
    under_name: str = ""


_CONTACT = {"telephone": "telephone", "email": "email", "website": "url"}


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _day_time(value: object) -> tuple[str, str]:
    moment = parse_datetime(value)
    return (f"{moment:%Y-%m-%d}", f"{moment:%H:%M}") if moment else ("", "")


def _new(kind: str, place: str) -> ExtractedReservation:
    blank = reservation_from_jsonld({"@type": kind, "reservationFor": {"@type": place}}, ())
    assert blank is not None
    return blank


def new_event() -> ExtractedReservation:
    """A blank event for the editor to fill: added by hand, it has no document."""
    return _new("EventReservation", "Event")


def new_restaurant() -> ExtractedReservation:
    """A blank restaurant table for the editor to fill."""
    return _new("FoodEstablishmentReservation", "FoodEstablishment")


def event_fields(r: ExtractedReservation) -> EventFields:
    target = _m(r.raw.get("reservationFor"))
    venue = _m(target.get("location"))
    door, start, end = (_day_time(target.get(k)) for k in ("doorTime", "startDate", "endDate"))
    return EventFields(
        name=_text(target.get("name")),
        door_date=door[0],
        door_time=door[1],
        start_date=start[0],
        start_time=start[1],
        end_date=end[0],
        end_time=end[1],
        website=_text(target.get("url")),
        venue_name=_text(venue.get("name")),
        **place_fields(venue, "venue_"),
        reference=r.reference or "",
        under_name=names(r.raw.get("underName")),
    )


def restaurant_fields(r: ExtractedReservation) -> RestaurantFields:
    place = _m(r.raw.get("reservationFor"))
    start, end = (_day_time(r.raw.get(k)) for k in ("startTime", "endTime"))
    size = r.raw.get("partySize")
    return RestaurantFields(
        name=_text(place.get("name")),
        **place_fields(place),
        **{field: _text(place.get(key)) for field, key in _CONTACT.items()},
        start_date=start[0],
        start_time=start[1],
        end_date=end[0],
        end_time=end[1],
        party_size=str(size) if isinstance(size, int) and not isinstance(size, bool) else "",
        reference=r.reference or "",
        under_name=names(r.raw.get("underName")),
    )


def _times(f: EventFields | RestaurantFields, r: ExtractedReservation) -> dict[str, Any]:
    """Where the times live, and their keys: start, end, door."""
    if isinstance(f, EventFields):
        return {"holder": _m(r.raw.get("reservationFor")), "start": "startDate", "end": "endDate"}
    return {"holder": r.raw, "start": "startTime", "end": "endTime"}


def _moments(
    f: EventFields | RestaurantFields, r: ExtractedReservation
) -> tuple[datetime | None, datetime | None]:
    t = _times(f, r)
    holder = t["holder"]
    start = local_moment(f.start_date, f.start_time, holder.get(t["start"]))
    end = local_moment(f.end_date, f.end_time, holder.get(t["end"]) or holder.get(t["start"]))
    return start, end


def problems(f: EventFields | RestaurantFields, r: ExtractedReservation) -> list[str]:
    """Why the booking cannot be saved, as in KDE Itinerary; empty when it can."""
    start, end = _moments(f, r)
    found = [] if f.name.strip() else [tr("The name is required.")]
    if not f.start_date.strip() or not f.start_time.strip():
        found.append(tr("The start is required."))
    elif start is None:
        found.append(tr("The start is not a valid date and time."))
    if f.end_date.strip() or f.end_time.strip():
        if end is None:
            found.append(tr("The end is not a valid date and time."))
        elif start is not None and end <= start:
            found.append(tr("The end must be after the start."))
    if isinstance(f, EventFields):
        if (f.door_date.strip() or f.door_time.strip()) and local_moment(
            f.door_date, f.door_time, None
        ) is None:
            found.append(tr("The entrance is not a valid date and time."))
        if coordinates(f.venue_latitude, f.venue_longitude) is False:
            found.append(tr("The venue's coordinates are not valid."))
    else:
        if coordinates(f.latitude, f.longitude) is False:
            found.append(tr("The coordinates are not valid."))
        size = f.party_size.strip()
        if size and not (size.isdigit() and int(size) > 0):
            found.append(tr("The party size is not a number."))
    return found


def _put_moment(
    holder: MutableMapping[str, Any], key: str, day: str, time: str, original: object
) -> None:
    if not day.strip() and not time.strip():
        holder.pop(key, None)
        return
    moment = local_moment(day, time, original)
    if moment is not None:
        holder[key] = with_moment(moment, holder.get(key))


def edited(r: ExtractedReservation, f: EventFields | RestaurantFields) -> ExtractedReservation:
    """``r`` with the editor's fields written into its JSON-LD; untouched fields stay as
    they were. Call only when ``problems(f, r)`` is empty."""
    before = event_fields(r) if isinstance(f, EventFields) else restaurant_fields(r)
    values = vars(f)
    changed = {k for k, v in values.items() if v != getattr(before, k)}
    raw = copy.deepcopy(dict(r.raw))
    target = dict(_m(raw.get("reservationFor")))
    if "name" in changed:
        put_text(target, "name", f.name)
    if isinstance(f, EventFields):
        target.setdefault("@type", "Event")
        holder: MutableMapping[str, Any] = target
        keys = {"start": "startDate", "end": "endDate"}
        if changed & {"door_date", "door_time"}:
            zone = target.get("doorTime") or target.get("startDate")
            _put_moment(target, "doorTime", f.door_date, f.door_time, zone)
        if "website" in changed:
            put_text(target, "url", f.website)
        if changed & {"venue_name", *(f"venue_{n}" for n in PLACE_FIELDS)}:
            venue = dict(_m(target.get("location"))) or {"@type": "Place"}
            if "venue_name" in changed:
                put_text(venue, "name", f.venue_name)
            write_place(venue, values, changed, "venue_")
            target["location"] = venue
    else:
        target.setdefault("@type", "FoodEstablishment")
        holder, keys = raw, {"start": "startTime", "end": "endTime"}
        write_place(target, values, changed)
        for field, key in _CONTACT.items():
            if field in changed:
                put_text(target, key, values[field])
        if "party_size" in changed:
            if f.party_size.strip():
                raw["partySize"] = int(f.party_size)
            else:
                raw.pop("partySize", None)
    for end in ("start", "end"):
        if changed & {f"{end}_date", f"{end}_time"}:
            key = keys[end]
            original = holder.get(key) or holder.get(keys["start"])
            _put_moment(holder, key, values[f"{end}_date"], values[f"{end}_time"], original)
    raw["reservationFor"] = target
    if "reference" in changed:
        put_text(raw, "reservationNumber", f.reference)
    if "under_name" in changed:
        put_names(raw, f.under_name)
    new = reservation_from_jsonld(raw, r.subject_of)
    assert new is not None
    return new
