"""Opening a place in the user's map app (S022).

Escale builds the links and hands them to the system; it makes no network call itself.
A ``geo:`` URI (RFC 5870, with Android's ``q=`` query) lets the system pick a map app
(CoMaps, OsmAnd, Google Maps, GNOME Maps…); the OpenStreetMap website is the fallback
when nothing takes ``geo:``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, quote_plus

from escale_core.countries import country_name

OSM = "https://www.openstreetmap.org"


@dataclass(frozen=True)
class MapLinks:
    geo: str
    """``geo:48.8721,2.3651?q=48.8721,2.3651(H%C3%B4tel%20du%20Nord)``."""
    web: str
    """The same place on openstreetmap.org."""


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _named(country: object) -> str | None:
    """A country code as its name (S077)."""
    text = _text(country)
    return country_name(text) if text else None


def place_address(place: object) -> str | None:
    """``1 Test Street, WC1V 7BD London, England, GB``: street to country, what is known."""
    a = _m(_m(place).get("address"))
    country = a.get("addressCountry")
    town = " ".join(t for t in (_text(a.get("postalCode")), _text(a.get("addressLocality"))) if t)
    parts = [
        _text(a.get("streetAddress")),
        town or None,
        _text(a.get("addressRegion")),
        _text(_m(country).get("name")) if isinstance(country, Mapping) else _named(country),
    ]
    return ", ".join(p for p in parts if p) or None


def _coordinates(place: object) -> tuple[str, str] | None:
    geo = _m(_m(place).get("geo"))
    try:
        lat, lon = float(geo["latitude"]), float(geo["longitude"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return repr(lat), repr(lon)


def has_coordinates(place: object) -> bool:
    """Whether a schema.org place has valid coordinates."""
    return _coordinates(place) is not None


def map_links(place: object) -> MapLinks | None:
    """Where a schema.org place is: by its coordinates, else by its address; ``None``
    when it has neither."""
    found = _coordinates(place)
    if found is not None:
        lat, lon = found
        name = _text(_m(place).get("name"))
        label = f"({quote(name, safe='')})" if name else ""
        return MapLinks(
            geo=f"geo:{lat},{lon}?q={lat},{lon}{label}",
            web=f"{OSM}/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}",
        )
    address = place_address(place)
    if address is None:
        return None
    return MapLinks(
        geo=f"geo:0,0?q={quote(address, safe='')}",
        web=f"{OSM}/search?query={quote_plus(address)}",
    )


def place_of(r: object) -> Mapping[str, Any] | None:
    """The place a booking is at: an event's venue (``location``), a stay's lodging or a
    table's restaurant (``reservationFor``); ``None`` for anything else (S075a)."""
    kind = getattr(r, "type", None)
    target = _m(_m(getattr(r, "raw", None)).get("reservationFor"))
    if kind == "EventReservation":
        venue = target.get("location")
        return venue if isinstance(venue, Mapping) else None
    if kind in ("LodgingReservation", "FoodEstablishmentReservation"):
        return target or None
    return None


_STARTS = {
    "TrainReservation": "departureStation",
    "BusReservation": "departureBusStop",
    "BoatReservation": "departureBoatTerminal",
    "FlightReservation": "departureAirport",
}
"""Where each kind of journey starts (S043a)."""


def departure_place(r: object) -> Mapping[str, Any] | None:
    """The station, stop, terminal or airport a journey leaves from (S043a); ``None``
    for anything else."""
    key = _STARTS.get(getattr(r, "type", ""))
    if key is None:
        return None
    place = _m(_m(_m(getattr(r, "raw", None)).get("reservationFor")).get(key))
    return place or None


def directions(place: object) -> MapLinks | None:
    """The way to a place (S043a): the ``geo:`` link a routing app picks up, and
    openstreetmap.org's directions to it, the start left to the user; by its address
    only the place itself, on openstreetmap.org."""
    found = map_links(place)
    coordinates = _coordinates(place)
    if found is None or coordinates is None:
        return found
    lat, lon = coordinates
    return MapLinks(found.geo, f"{OSM}/directions?route=%3B{lat}%2C{lon}")
