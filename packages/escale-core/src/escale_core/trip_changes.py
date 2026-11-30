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


async def move_booking(
    store: ReservationStore, booking: ExtractedReservation, source: Trip, target: Trip
) -> None:
    """Move ``booking`` from ``source`` to ``target`` (S036c). The bookings left in
    ``source`` keep a trip of their own, so that the grouping does not pull them along;
    the booking takes the name the user gave ``target``, if any."""
    ids, names = await store.trip_ids(), await store.trip_names()
    pinned = {ids.get(identity(r)) for r in target.reservations}
    target_id = pinned.pop() if len(pinned) == 1 and None not in pinned else None
    if target_id is None:
        target_id = _new_id()
        await store.pin_trip(target.reservations, target_id)
    left = tuple(r for r in source.reservations if r != booking)
    if left:
        await store.pin_trip(left, _new_id())
    await store.pin_trip([booking], target_id)
    given = next((names[k] for r in target.reservations if (k := identity(r)) in names), "")
    await store.name_trip([booking], given)


async def delete_trip(store: ReservationStore, trip: Trip) -> None:
    """Delete ``trip``'s bookings, here and, at the next sync, in the calendar (S036d).
    Their documents stay, in Nextcloud too: other bookings may name them."""
    await store.delete(trip.reservations)


async def delete_booking(store: ReservationStore, booking: ExtractedReservation) -> None:
    """Delete one booking, here and, at the next sync, from the calendar (S036e); the
    rest of its trip stays."""
    await store.delete([booking])
