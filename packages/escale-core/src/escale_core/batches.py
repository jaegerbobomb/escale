"""Batches (S005a): the reservations of one incidence — everyone on one train, in one
hotel room's dates, at one table — shown together. Storage is not changed: each
traveller keeps a reservation of their own, as in KDE Itinerary; a batch is a view over
them, a simplified port of KItinerary's MergeUtil "same incidence" rule."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from escale_core.extraction import ExtractedReservation

_TRANSPORT = {
    "TrainReservation": ("trainNumber", "departureStation"),
    "BusReservation": ("busNumber", "departureBusStop"),
    "BoatReservation": ("name", "departureBoatTerminal"),
}


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str:
    return " ".join(value.lower().split()) if isinstance(value, str) else ""


def _digits(value: object) -> str:
    found = re.findall(r"\d+", value) if isinstance(value, str) else []
    return (found[-1].lstrip("0") or "0") if found else ""


def incidence(r: ExtractedReservation) -> str | None:
    """What a booking shares with the others of its batch; ``None`` when it has not
    enough to tell, and is a batch of its own."""
    trip = _m(r.raw.get("reservationFor"))
    if r.type in _TRANSPORT:
        number_key, station_key = _TRANSPORT[r.type]
        number = _digits(trip.get(number_key)) or _text(trip.get(number_key))
        leaves, station = trip.get("departureTime"), _text(_m(trip.get(station_key)).get("name"))
        parts = (number, leaves if isinstance(leaves, str) else "", station)
    elif r.type == "FlightReservation":
        airline = _text(_m(trip.get("airline")).get("iataCode"))
        leaves = trip.get("departureDay") or trip.get("departureTime")
        day = leaves[:10] if isinstance(leaves, str) else ""
        parts = (airline + _text(trip.get("flightNumber")), day, "")
    elif r.type == "LodgingReservation":
        checkin = r.raw.get("checkinTime")
        parts = (_text(trip.get("name")), checkin[:10] if isinstance(checkin, str) else "", "")
    elif r.type in ("FoodEstablishmentReservation", "EventReservation"):
        starts = r.raw.get("startTime") or trip.get("startDate")
        parts = (_text(trip.get("name")), starts if isinstance(starts, str) else "", "")
    else:
        return None
    if not parts[0] or not parts[1]:
        return None
    return "|".join((r.type, *parts))


def batch_of(
    r: ExtractedReservation, reservations: Sequence[ExtractedReservation]
) -> tuple[ExtractedReservation, ...]:
    """``r``'s batch among ``reservations``, in their order; ``(r,)`` when alone."""
    key = incidence(r)
    if key is None:
        return (r,)
    found = tuple(o for o in reservations if incidence(o) == key)
    return found if r in found else (r,)


def firsts(reservations: Sequence[ExtractedReservation]) -> list[ExtractedReservation]:
    """Each batch's first booking, in order: what the timeline shows."""
    seen: set[str] = set()
    found = []
    for r in reservations:
        key = incidence(r)
        if key is not None and key in seen:
            continue
        if key is not None:
            seen.add(key)
        found.append(r)
    return found
