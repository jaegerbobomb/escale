"""Editing a train, coach or ferry trip (S012, S030): the fields of KDE Itinerary's
``TrainEditor.qml``, ``BusEditor.qml`` and ``BoatEditor.qml`` in manual mode, each stop
with its address (``FormPlaceEditorDelegate.qml``).

Times are entered in the stop's local time and keep the offset or time zone the
reservation had; a trip added by hand takes the device's offset (S018).
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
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
from escale_core.i18n import N_, tr
from escale_core.importer import parse_datetime, reservation_from_jsonld


@dataclass(frozen=True)
class BoatFields:
    """What the ferry editor shows, as text; each stop's fields start with its end."""

    departure_name: str = ""
    departure_date: str = ""
    """``YYYY-MM-DD``, at the departure."""
    departure_time: str = ""
    """``HH:MM``."""
    departure_street: str = ""
    departure_postal_code: str = ""
    departure_city: str = ""
    departure_region: str = ""
    departure_country: str = ""
    departure_latitude: str = ""
    departure_longitude: str = ""
    arrival_name: str = ""
    arrival_date: str = ""
    arrival_time: str = ""
    arrival_street: str = ""
    arrival_postal_code: str = ""
    arrival_city: str = ""
    arrival_region: str = ""
    arrival_country: str = ""
    arrival_latitude: str = ""
    arrival_longitude: str = ""
    reference: str = ""
    under_name: str = ""


@dataclass(frozen=True)
class BusFields(BoatFields):
    """The ferry's fields, plus the line's number, the platforms and the seat."""

    number: str = ""
    """``N705``; the train or bus name and number, as KDE Itinerary shows them."""
    departure_platform: str = ""
    arrival_platform: str = ""
    seat: str = ""


@dataclass(frozen=True)
class TrainFields(BusFields):
    """The bus's fields, plus the coach and the class (S012)."""

    coach: str = ""
    travel_class: str = ""


@dataclass(frozen=True)
class _Mode:
    trip: str
    place: str
    stops: tuple[str, str]
    word: str
    """What a stop is called in the editor's messages."""
    line: str = ""
    """``bus`` or ``train``: ``busName``/``busNumber``, ``trainName``/``trainNumber``."""


_MODES = {
    "TrainReservation": _Mode(
        "TrainTrip",
        "TrainStation",
        ("departureStation", "arrivalStation"),
        "station",
        "train",
    ),
    "BusReservation": _Mode(
        "BusTrip", "BusStation", ("departureBusStop", "arrivalBusStop"), "stop", "bus"
    ),
    "BoatReservation": _Mode(
        "BoatTrip", "BoatTerminal", ("departureBoatTerminal", "arrivalBoatTerminal"), "terminal"
    ),
}
_ENDS = (("departure", "departureTime"), ("arrival", "arrivalTime"))
_REQUIRED = {
    ("departure", "station"): N_("The departure station is required."),
    ("arrival", "station"): N_("The arrival station is required."),
    ("departure", "stop"): N_("The departure stop is required."),
    ("arrival", "stop"): N_("The arrival stop is required."),
    ("departure", "terminal"): N_("The departure terminal is required."),
    ("arrival", "terminal"): N_("The arrival terminal is required."),
}
_INVALID_POINT = {
    "departure": N_("The departure coordinates are not valid."),
    "arrival": N_("The arrival coordinates are not valid."),
}


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _new(kind: str) -> ExtractedReservation:
    blank = reservation_from_jsonld(
        {"@type": kind, "reservationFor": {"@type": _MODES[kind].trip}}, ()
    )
    assert blank is not None
    return blank


def new_bus() -> ExtractedReservation:
    """A blank coach trip for the editor to fill: added by hand, it has no document."""
    return _new("BusReservation")


def new_boat() -> ExtractedReservation:
    """A blank ferry crossing for the editor to fill."""
    return _new("BoatReservation")


def new_train() -> ExtractedReservation:
    """A blank train trip for the editor to fill."""
    return _new("TrainReservation")


def _common(r: ExtractedReservation) -> dict[str, str]:
    mode = _MODES[r.type]
    trip = _m(r.raw.get("reservationFor"))
    found = {"reference": r.reference or "", "under_name": names(r.raw.get("underName"))}
    for (end, time_key), stop_key in zip(_ENDS, mode.stops, strict=True):
        stop, moment = _m(trip.get(stop_key)), parse_datetime(trip.get(time_key))
        found[f"{end}_name"] = _text(stop.get("name"))
        found[f"{end}_date"] = f"{moment:%Y-%m-%d}" if moment else ""
        found[f"{end}_time"] = f"{moment:%H:%M}" if moment else ""
        found |= place_fields(stop, f"{end}_")
    return found


def boat_fields(r: ExtractedReservation) -> BoatFields:
    return BoatFields(**_common(r))


def _seat(r: ExtractedReservation) -> Mapping[str, Any]:
    return _m(_m(r.raw.get("reservedTicket")).get("ticketedSeat"))


def _line(r: ExtractedReservation) -> dict[str, str]:
    line = _MODES[r.type].line
    trip = _m(r.raw.get("reservationFor"))
    return {
        **_common(r),
        "number": " ".join(
            p for p in (_text(trip.get(f"{line}Name")), _text(trip.get(f"{line}Number"))) if p
        ),
        "departure_platform": _text(trip.get("departurePlatform")),
        "arrival_platform": _text(trip.get("arrivalPlatform")),
        "seat": _text(_seat(r).get("seatNumber")),
    }


def bus_fields(r: ExtractedReservation) -> BusFields:
    return BusFields(**_line(r))


def train_fields(r: ExtractedReservation) -> TrainFields:
    seat = _seat(r)
    return TrainFields(
        **_line(r),
        coach=_text(seat.get("seatSection")),
        travel_class=_text(seat.get("seatingType")),
    )


_SEAT = {"seat": "seatNumber", "coach": "seatSection", "travel_class": "seatingType"}


def _moments(f: BoatFields, trip: Mapping[str, Any]) -> tuple[datetime | None, datetime | None]:
    leave = local_moment(f.departure_date, f.departure_time, trip.get("departureTime"))
    original = trip.get("arrivalTime") or trip.get("departureTime")
    return leave, local_moment(f.arrival_date, f.arrival_time, original)


def problems(f: BoatFields, r: ExtractedReservation) -> list[str]:
    """Why the trip cannot be saved, as in KDE Itinerary; empty when it can."""
    word = _MODES[r.type].word
    trip = _m(r.raw.get("reservationFor"))
    leave, reach = _moments(f, trip)
    found = [tr(_REQUIRED[end, word]) for end, _ in _ENDS if not getattr(f, f"{end}_name").strip()]
    if not f.departure_date.strip() or not f.departure_time.strip():
        found.append(tr("The departure time is required."))
    elif leave is None:
        found.append(tr("The departure is not a valid date and time."))
    if f.arrival_date.strip() or f.arrival_time.strip():
        if reach is None:
            found.append(tr("The arrival is not a valid date and time."))
        elif leave is not None and reach <= leave:
            found.append(tr("The arrival must be after the departure."))
    for end, _ in _ENDS:
        if coordinates(getattr(f, f"{end}_latitude"), getattr(f, f"{end}_longitude")) is False:
            found.append(tr(_INVALID_POINT[end]))
    return found


def edited(r: ExtractedReservation, f: BoatFields) -> ExtractedReservation:
    """``r`` with the editor's fields written into its JSON-LD; untouched fields stay as
    they were. Call only when ``problems(f, r)`` is empty."""
    mode = _MODES[r.type]
    read = {TrainFields: train_fields, BusFields: bus_fields, BoatFields: boat_fields}[type(f)]
    before = read(r)
    values = vars(f)
    changed = {k for k, v in values.items() if v != getattr(before, k)}
    raw = copy.deepcopy(dict(r.raw))
    trip = dict(_m(raw.get("reservationFor"))) or {"@type": mode.trip}
    leave, reach = _moments(f, trip)
    for (end, time_key), stop_key, moment in zip(_ENDS, mode.stops, (leave, reach), strict=True):
        if changed & {f"{end}_date", f"{end}_time"}:
            if moment is not None:
                trip[time_key] = with_moment(moment, trip.get(time_key))
            else:
                trip.pop(time_key, None)  # an arrival left empty
        if changed & {f"{end}_{n}" for n in ("name", *PLACE_FIELDS)}:
            stop = dict(_m(trip.get(stop_key))) or {"@type": mode.place}
            if f"{end}_name" in changed:
                put_text(stop, "name", values[f"{end}_name"])
            write_place(stop, values, changed, f"{end}_")
            trip[stop_key] = stop
    if isinstance(f, BusFields):
        if "number" in changed:  # as KDE writes it
            trip.pop(f"{mode.line}Name", None)
            put_text(trip, f"{mode.line}Number", f.number)
        for end in ("departure", "arrival"):
            if f"{end}_platform" in changed:
                put_text(trip, f"{end}Platform", values[f"{end}_platform"])
        if changed & _SEAT.keys():
            ticket = dict(_m(raw.get("reservedTicket"))) or {"@type": "Ticket"}
            seat = dict(_m(ticket.get("ticketedSeat"))) or {"@type": "Seat"}
            for field, key in _SEAT.items():
                if field in changed:
                    put_text(seat, key, values[field])
            ticket["ticketedSeat"] = seat
            raw["reservedTicket"] = ticket
    raw["reservationFor"] = trip
    if "reference" in changed:
        put_text(raw, "reservationNumber", f.reference)
    if "under_name" in changed:
        put_names(raw, f.under_name)
    new = reservation_from_jsonld(raw, r.subject_of)
    assert new is not None
    return new
