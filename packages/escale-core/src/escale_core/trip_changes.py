"""Merge and split trips by hand (S036b).

Escale's grouping guesses; when it guesses wrong, the user merges two trips or splits
one. The choice is a trip id on each booking (``ReservationStore.pin_trip``), sent with
its calendar event, which ``trips.group`` follows before its own rules.
"""

from __future__ import annotations

import uuid

from escale_core.extraction import ExtractedReservation
from escale_core.store import ReservationStore, identity
from escale_core.trips import Trip


def _new_id() -> str:
    return str(uuid.uuid4())


async def split_trip(store: ReservationStore, trip: Trip, before: ExtractedReservation) -> None:
    """Cut ``trip`` in two before ``before``: it and the bookings after it make a new
    trip. The name the user gave stays with the first part."""
    at = trip.reservations.index(before)
    if at == 0:
        raise ValueError("a trip is split before one of its bookings, not its first")
    first, second = trip.reservations[:at], trip.reservations[at:]
    await store.pin_trip(first, _new_id())
    await store.pin_trip(second, _new_id())
    names = await store.trip_names()
    if any(identity(r) in names for r in second):
        await store.name_trip(second, "")


async def merge_trips(store: ReservationStore, first: Trip, second: Trip) -> None:
    """Make ``first`` and ``second`` one trip, called by the name the user gave the
    first (else the second's, else its town)."""
    names = await store.trip_names()
    both = first.reservations + second.reservations
    given = next((names[k] for r in both if (k := identity(r)) in names), "")
    await store.pin_trip(both, _new_id())
    await store.name_trip(both, given)
