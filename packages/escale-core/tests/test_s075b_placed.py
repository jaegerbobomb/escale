"""S075b — a shared place given to a booking: what can take one, and what it fills."""

from __future__ import annotations

from typing import Any

from escale_core.importer import reservation_from_jsonld
from escale_core.maps import map_links, place_of
from escale_core.osm import Candidate, needs_coordinates, placed
from escale_core.stays import fields_of
from escale_core.venue_edit import event_fields

SHARED = Candidate(name="Réserve de Bandia", kind="", latitude="14.5891", longitude="-17.0094")


def booking(kind: str, place: dict[str, Any]) -> Any:
    elements: dict[str, dict[str, Any]] = {
        "event": {
            "@type": "EventReservation",
            "reservationFor": {
                "@type": "Event",
                "name": "Safari",
                "startDate": "2027-07-08T16:00:00+00:00",
                "location": {"@type": "Place", **place},
            },
        },
        "table": {
            "@type": "FoodEstablishmentReservation",
            "startTime": "2027-07-08T20:00:00+00:00",
            "reservationFor": {"@type": "FoodEstablishment", **place},
        },
        "stay": {
            "@type": "LodgingReservation",
            "checkinTime": "2027-07-08T15:00:00+00:00",
            "checkoutTime": "2027-07-10T11:00:00+00:00",
            "reservationFor": {"@type": "LodgingBusiness", **place},
        },
        "train": {
            "@type": "TrainReservation",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureTime": "2027-07-08T09:00:00+00:00",
                "departureStation": {"@type": "TrainStation", "name": "Dakar"},
                "arrivalStation": {"@type": "TrainStation", "name": "Thiès"},
            },
        },
    }
    r = reservation_from_jsonld(elements[kind], ())
    assert r is not None
    return r


GEO = {"geo": {"@type": "GeoCoordinates", "latitude": 14.7, "longitude": -17.4}}


def test_what_can_take_a_shared_place() -> None:
    for kind in ("event", "table", "stay"):
        assert needs_coordinates(booking(kind, {"name": "Somewhere"}))
        assert not needs_coordinates(booking(kind, {"name": "Somewhere", **GEO}))
    assert not needs_coordinates(booking("train", {}))


def test_an_event_takes_the_shared_coordinates_and_keeps_its_venue_name() -> None:
    r = placed(booking("event", {"name": "Réserve naturelle de Bandia"}), SHARED)
    f = event_fields(r)
    assert (f.venue_latitude, f.venue_longitude) == ("14.5891", "-17.0094")
    assert f.venue_name == "Réserve naturelle de Bandia"
    assert map_links(place_of(r)) is not None


def test_an_event_without_a_venue_takes_the_shared_name() -> None:
    f = event_fields(placed(booking("event", {}), SHARED))
    assert f.venue_name == "Réserve de Bandia"


def test_a_stay_takes_the_shared_coordinates() -> None:
    f = fields_of(placed(booking("stay", {"name": "Lodge"}), SHARED))
    assert (f.name, f.latitude, f.longitude) == ("Lodge", "14.5891", "-17.0094")
