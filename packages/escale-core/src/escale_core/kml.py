"""A trip's places as KML (S054), for the user's maps app to show offline.

One placemark per place with coordinates, in time order, a place seen twice once, and a
line through them all: the trip's route. Places without coordinates are left out; a
trip without any gives no file.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from escale_core import i18n
from escale_core.clocks import places
from escale_core.extraction import ExtractedReservation
from escale_core.geo import coordinates
from escale_core.trips import Trip

KML = "http://www.opengis.net/kml/2.2"
MIME_TYPE = "application/vnd.google-earth.kml+xml"


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _label(r: ExtractedReservation) -> str:
    """What the booking is: a train or flight number, else the name of what is booked."""
    target = _m(r.raw.get("reservationFor"))
    for key in ("trainNumber", "busNumber", "flightNumber"):
        number = target.get(key)
        if isinstance(number, str) and number:
            airline = _m(target.get("airline")).get("iataCode")
            return f"{airline} {number}" if key == "flightNumber" and airline else number
    name = target.get("name")
    return name if isinstance(name, str) and name else r.type.removesuffix("Reservation")


def _place_name(place: Mapping[str, Any]) -> str:
    for value in (place.get("name"), _m(place.get("address")).get("addressLocality")):
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "Place"


def _when(moment: datetime) -> str:
    return f"{i18n.day(moment)} {moment:%H:%M}"


def trip_kml(trip: Trip) -> bytes | None:
    """The KML document of ``trip``'s places and route; ``None`` without any place with
    coordinates."""
    seen: list[tuple[datetime, Mapping[str, Any], ExtractedReservation]] = []
    for r in trip.reservations:
        seen += [(moment, place, r) for moment, place in places(r)]
    seen.sort(key=lambda s: s[0])
    route: list[tuple[float, float]] = []
    marks: dict[tuple[str, float, float], ET.Element] = {}
    for moment, place, r in seen:
        point = coordinates(place)
        if point is None:
            continue
        lat, lon = point
        if not route or route[-1] != (lat, lon):  # a stay's check-in and check-out: once
            route.append((lat, lon))
        name = _place_name(place)
        key = (name, round(lat, 5), round(lon, 5))
        if key in marks:
            continue
        mark = ET.Element("Placemark")
        ET.SubElement(mark, "name").text = name
        ET.SubElement(mark, "description").text = f"{_label(r)} · {_when(moment)}"
        ET.SubElement(ET.SubElement(mark, "Point"), "coordinates").text = f"{lon},{lat}"
        marks[key] = mark
    if not marks:
        return None
    root = ET.Element("kml", xmlns=KML)
    document = ET.SubElement(root, "Document")
    ET.SubElement(document, "name").text = trip.name
    document.extend(marks.values())
    if len(route) > 1:
        line = ET.SubElement(document, "Placemark")
        ET.SubElement(line, "name").text = trip.name
        ET.SubElement(ET.SubElement(line, "LineString"), "coordinates").text = " ".join(
            f"{lon},{lat}" for lat, lon in route
        )
    content: bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return content
