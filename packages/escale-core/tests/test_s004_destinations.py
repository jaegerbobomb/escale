"""S004 — the trip an imported booking would join, shown before it is saved."""

from __future__ import annotations

from typing import Any

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.store import identity
from escale_core.trips import destinations as found


def destinations(*args: Any) -> list[str | None]:
    return [d.name for d in found(*args)]


def stay(ref: str, town: str, start: str, end: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {ref}",
                "address": {"@type": "PostalAddress", "addressLocality": town},
            },
            "checkinTime": f"2027-07-{start}T15:00:00+02:00",
            "checkoutTime": f"2027-07-{end}T11:00:00+02:00",
        },
        (),
    )
    assert r is not None
    return r


LYON = stay("L1", "Lyon", "03", "05")


def test_a_booking_on_its_own_makes_a_new_trip() -> None:
    assert destinations([LYON], [stay("B1", "Berlin", "20", "22")]) == [None]


def test_a_booking_that_joins_a_trip_gets_its_name() -> None:
    assert destinations([LYON], [stay("L2", "Lyon", "05", "07")]) == ["Lyon"]


def test_the_name_the_user_gave_wins() -> None:
    names = {identity(LYON): "Wedding"}
    assert destinations([LYON], [stay("L2", "Lyon", "05", "07")], names) == ["Wedding"]


def test_a_booking_imported_again_names_its_trip() -> None:
    assert destinations([LYON], [LYON]) == ["Lyon"]


def test_nothing_stored_means_new_trips() -> None:
    assert destinations([], [LYON, stay("L2", "Lyon", "05", "07")]) == [None, None]
