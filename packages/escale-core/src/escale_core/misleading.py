"""Airports and ports far from the city their name suggests (S084).

The places KDE Itinerary warns about (``src/app/scamwarningmanager.cpp``, read on
2026-12-11), with its criteria: marketed with a large city's name, 50 km or more from
it, poorly connected to it, served mostly by low-cost carriers. The distance is
computed from the place's coordinates (the booking's, else the airport table's) to the
city's centre, rounded to 5 km; it is not copied from anywhere.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from escale_core.airports import airport
from escale_core.geo import coordinates, distance_m
from escale_core.i18n import tr

CITIES: dict[str, tuple[str, float, float]] = {
    "Paris": ("Paris", 48.8566, 2.3522),
    "Brussels": ("Brussels", 50.8467, 4.3525),
    "Frankfurt": ("Frankfurt", 50.1109, 8.6821),
    "Düsseldorf": ("Düsseldorf", 51.2277, 6.7735),
    "Tangier": ("Tangier", 35.7595, -5.8340),
}
"""The cities suggested, by name: their centre (approximately, from their Wikipedia
articles' coordinates)."""
AIRPORTS = {"BVA": "Paris", "CRL": "Brussels", "HHN": "Frankfurt", "NRN": "Düsseldorf"}
PORTS: dict[str, tuple[str, float, float]] = {"tanger med": ("Tangier", 35.8907, -5.5011)}
"""A port by the start of its name (case-insensitive): the city, and the port's own
position when the booking gives none."""


@dataclass(frozen=True)
class Misleading:
    key: str
    """``BVA``, ``Tanger Med``: what an "ignore" is kept under."""
    place: str
    city: str
    km: int

    def text(self) -> str:
        return tr(
            "{place} is about {km} km from {city} as the crow flies. Plan the way there."
        ).format(place=self.place, km=self.km, city=self.city)

    def short(self) -> str:
        """On the timeline's card."""
        return tr("{place}: about {km} km from {city}").format(
            place=self.key, km=self.km, city=self.city
        )


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _km(lat: float, lon: float, city: str) -> int:
    _, clat, clon = CITIES[city]
    return int(round(distance_m(lat, lon, clat, clon) / 5000) * 5)


def misleading(place: object) -> Misleading | None:
    """The warning for an airport or a port of the list; ``None`` for any other place."""
    found = _m(place)
    code = found.get("iataCode")
    name = found.get("name")
    if isinstance(code, str) and code.upper() in AIRPORTS:
        city = AIRPORTS[code.upper()]
        point = coordinates(found)
        known = airport(code.upper())
        if point is None and known is not None:
            point = (known.latitude, known.longitude)
        if point is None:
            return None
        label = known.name if known is not None else (name if isinstance(name, str) else code)
        return Misleading(code.upper(), f"{label} ({code.upper()})", city, _km(*point, city))
    if isinstance(name, str):
        for start, (city, lat, lon) in PORTS.items():
            if name.strip().casefold().startswith(start):
                point = coordinates(found) or (lat, lon)
                return Misleading(name.strip(), name.strip(), city, _km(*point, city))
    return None


_ENDS = {
    "FlightReservation": ("departureAirport", "arrivalAirport"),
    "BoatReservation": ("departureBoatTerminal", "arrivalBoatTerminal"),
}


def warnings_of(r: object) -> list[Misleading]:
    """A flight's or a ferry's warnings, departure first."""
    ends = _ENDS.get(getattr(r, "type", ""), ())
    trip = _m(_m(getattr(r, "raw", None)).get("reservationFor"))
    found = [misleading(trip.get(end)) for end in ends]
    return [w for w in found if w is not None]


def always(warning: Misleading) -> str:
    """How "Ignore Always" is kept: the place, wherever it comes."""
    return f"always:{warning.key}"


def for_trip(warning: Misleading, bookings: Iterable[str]) -> frozenset[str]:
    """How "Ignore for This Trip" is kept: the place, with every booking of the trip, so
    that the trip still knows it when a booking is added or the trip is split."""
    return frozenset(f"trip:{b}:{warning.key}" for b in bookings)


def shown(warning: Misleading, bookings: Iterable[str], ignored: frozenset[str]) -> bool:
    """Whether a warning is still shown in a trip of ``bookings`` (identities)."""
    return always(warning) not in ignored and not (for_trip(warning, bookings) & ignored)
