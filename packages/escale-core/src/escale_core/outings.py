"""Outings planned by hand (S033), before any ticket.

A planned outing is an event booking with the outing's name, covering the whole day in
local time and marked pending (schema.org ``ReservationPending``). The bookings of that
day join it through the outings' rule (S032): they start before it ends. Its name is
given to the outing as the user's own (S036a).

A trip planned by hand (S074) is the same event over its days, from the first at 00:00
to the last at 23:59: the bookings of those days join it by the trip rules.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, time, tzinfo

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.store import ReservationStore

PENDING = "http://schema.org/ReservationPending"


def _planned(name: str, first: date, last: date, zone: tzinfo) -> ExtractedReservation:
    name = name.strip()
    if not name:
        raise ValueError("a plan needs a name")
    if last < first:
        raise ValueError("the last day comes before the first")
    start = datetime.combine(first, time(0, 0), zone)
    end = datetime.combine(last, time(23, 59), zone)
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


def new_outing(name: str, day: date, zone: tzinfo) -> ExtractedReservation:
    """A planned outing called ``name`` on ``day``, in the time zone ``zone`` (a
    ``ZoneInfo`` keeps the day's own offsets, summer time included)."""
    return _planned(name, day, day, zone)


def new_trip(name: str, first: date, last: date, zone: tzinfo) -> ExtractedReservation:
    """A planned trip called ``name`` from ``first`` to ``last`` (S074)."""
    return _planned(name, first, last, zone)


def is_planned(r: ExtractedReservation) -> bool:
    """Whether ``r`` is an outing or a trip planned by hand rather than a booking."""
    return r.type == "EventReservation" and r.raw.get("reservationStatus") == PENDING


def is_planned_trip(r: ExtractedReservation) -> bool:
    """Whether ``r`` is a trip planned by hand (S074): planned, over more than a day."""
    from escale_core.trips import span  # trips groups what this module makes

    timing = span(r) if is_planned(r) else None
    return timing is not None and timing[0].date() != timing[1].date()


def bookings(reservations: Sequence[ExtractedReservation]) -> tuple[ExtractedReservation, ...]:
    """What a trip shows: its bookings, without a planned trip's own event once anything
    else is in it (S074)."""
    real = tuple(r for r in reservations if not is_planned_trip(r))
    return real or tuple(reservations)


async def create_outing(
    store: ReservationStore, name: str, day: date, zone: tzinfo
) -> ExtractedReservation:
    """Save a planned outing, with ``name`` as the outing's own name."""
    return await _keep(store, new_outing(name, day, zone))


async def create_trip(
    store: ReservationStore, name: str, first: date, last: date, zone: tzinfo
) -> ExtractedReservation:
    """Save a planned trip, with ``name`` as the trip's own name (S074)."""
    return await _keep(store, new_trip(name, first, last, zone))


async def _keep(store: ReservationStore, planned: ExtractedReservation) -> ExtractedReservation:
    await store.add(None, [planned])
    name = planned.raw["reservationFor"]["name"]
    await store.name_trip([planned], name)
    return planned
