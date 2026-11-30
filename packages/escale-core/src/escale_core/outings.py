"""Outings planned by hand (S033), before any ticket.

A planned outing is an event booking with the outing's name, covering the whole day in
local time and marked pending (schema.org ``ReservationPending``). The bookings of that
day join it through the outings' rule (S032): they start before it ends. Its name is
given to the outing as the user's own (S036a).
"""

from __future__ import annotations

from datetime import date, datetime, time, tzinfo

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.store import ReservationStore

PENDING = "http://schema.org/ReservationPending"


def new_outing(name: str, day: date, zone: tzinfo) -> ExtractedReservation:
    """A planned outing called ``name`` on ``day``, in the time zone ``zone`` (a
    ``ZoneInfo`` keeps the day's own offsets, summer time included)."""
    name = name.strip()
    if not name:
        raise ValueError("an outing needs a name")
    start = datetime.combine(day, time(0, 0), zone)
    end = datetime.combine(day, time(23, 59), zone)
    planned = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationStatus": PENDING,
            "reservationFor": {
                "@type": "Event",
                "name": name,
                "startDate": start.isoformat(),
                "endDate": end.isoformat(),
            },
        },
        (),
    )
    assert planned is not None
    return planned


def is_planned(r: ExtractedReservation) -> bool:
    """Whether ``r`` is an outing planned by hand rather than a booking."""
    return r.type == "EventReservation" and r.raw.get("reservationStatus") == PENDING


async def create_outing(
    store: ReservationStore, name: str, day: date, zone: tzinfo
) -> ExtractedReservation:
    """Save a planned outing, with ``name`` as the outing's own name."""
    planned = new_outing(name, day, zone)
    await store.add(None, [planned])
    await store.name_trip([planned], name.strip())
    return planned
