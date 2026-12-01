"""S054 — a trip's places as KML, for the user's maps app."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

from escale_core.importer import reservation_from_jsonld
from escale_core.kml import trip_kml
from escale_core.trips import group

NS = {"k": "http://www.opengis.net/kml/2.2"}


def station(name: str, lat: float, lon: float) -> dict[str, Any]:
    return {
        "@type": "TrainStation",
        "name": name,
        "geo": {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon},
    }


TRAIN: dict[str, Any] = {
    "@type": "TrainReservation",
    "reservationNumber": "T1",
    "reservationFor": {
        "@type": "TrainTrip",
        "trainNumber": "IC 9014",
        "departureStation": station("Paris Gare du Nord", 48.8809, 2.3553),
        "arrivalStation": station("London St Pancras", 51.5319, -0.1263),
        "departureTime": "2026-07-08T08:01:00+02:00",
        "arrivalTime": "2026-07-08T09:30:00+01:00",
    },
}
HOTEL: dict[str, Any] = {
    "@type": "LodgingReservation",
    "reservationNumber": "H1",
    "reservationFor": {
        "@type": "LodgingBusiness",
        "name": "The Hoxton, Holborn",
        "geo": {"@type": "GeoCoordinates", "latitude": "51.5178", "longitude": "-0.1192"},
    },
    "checkinTime": "2026-07-08T15:00:00+01:00",
    "checkoutTime": "2026-07-10T11:00:00+01:00",
}


def trip(*elements: dict[str, Any]) -> Any:
    [found] = group([r for r in (reservation_from_jsonld(e, ()) for e in elements) if r])
    return found


def test_the_places_and_the_route() -> None:
    london = trip(TRAIN, HOTEL)
    content = trip_kml(london)
    assert content is not None
    root = ET.fromstring(content)
    names = [p.findtext("k:name", namespaces=NS) for p in root.iterfind(".//k:Placemark", NS)]
    *places, route_name = names
    assert places == ["Paris Gare du Nord", "London St Pancras", "The Hoxton, Holborn"]
    assert route_name == london.name
    points = [c.text for c in root.iterfind(".//k:Point/k:coordinates", NS)]
    assert points[0] == "2.3553,48.8809"  # KML is longitude first
    route = root.findtext(".//k:LineString/k:coordinates", namespaces=NS)
    assert route == "2.3553,48.8809 -0.1263,51.5319 -0.1192,51.5178"
    descriptions = [d.text for d in root.iterfind(".//k:Placemark/k:description", NS)]
    assert "IC 9014" in (descriptions[0] or "")


def test_a_place_twice_once() -> None:
    back = dict(TRAIN, reservationNumber="T2")
    back["reservationFor"] = dict(
        TRAIN["reservationFor"],
        departureStation=station("London St Pancras", 51.5319, -0.1263),
        arrivalStation=station("Paris Gare du Nord", 48.8809, 2.3553),
        departureTime="2026-07-10T17:04:00+01:00",
        arrivalTime="2026-07-10T20:30:00+02:00",
    )
    content = trip_kml(trip(TRAIN, back))
    assert content is not None
    root = ET.fromstring(content)
    assert len(list(root.iterfind(".//k:Point", NS))) == 2
    route = root.findtext(".//k:LineString/k:coordinates", namespaces=NS) or ""
    assert route.split() == ["2.3553,48.8809", "-0.1263,51.5319", "2.3553,48.8809"]  # and back


def test_no_coordinates_no_file() -> None:
    bare = {
        "@type": "EventReservation",
        "reservationNumber": "E1",
        "reservationFor": {"@type": "Event", "name": "Concert", "startDate": "2026-07-09"},
    }
    assert trip_kml(trip(bare)) is None


def test_names_are_escaped() -> None:
    odd = dict(HOTEL, reservationFor=dict(HOTEL["reservationFor"], name="Bed & <Breakfast>"))
    content = trip_kml(trip(odd))
    assert content is not None and b"Bed &amp; &lt;Breakfast&gt;" in content
