"""Travel statistics (S037): per year, computed locally from the bookings.

Modelled on KDE Itinerary's statistics page (``src/app/statisticsmodel.cpp``): trips,
distance and CO₂ by mode, nights in a stay, countries. Distances are as the crow flies
between a journey's departure and arrival places; CO₂ is that distance times an average
emission per passenger-kilometre.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from escale_core.countries import country_code
from escale_core.extraction import ExtractedReservation
from escale_core.geo import coordinates, distance_m
from escale_core.importer import parse_datetime
from escale_core.stays import cancelled
from escale_core.trips import Trip, span

EMISSIONS: Mapping[str, int] = {"flight": 285, "train": 14, "bus": 68, "car": 158, "boat": 113}
"""Grams of CO₂ per passenger-kilometre: KDE Itinerary's ``emissionPerKm``, which its
source says come from Wikipedia's "Environmental impact of transport"."""

MODES: Mapping[str, tuple[str, str, str]] = {
    "FlightReservation": ("flight", "departureAirport", "arrivalAirport"),
    "TrainReservation": ("train", "departureStation", "arrivalStation"),
    "BusReservation": ("bus", "departureBusStop", "arrivalBusStop"),
    "BoatReservation": ("boat", "departureBoatTerminal", "arrivalBoatTerminal"),
    "RentalCarReservation": ("car", "pickupLocation", "dropoffLocation"),
}
"""Booking type -> mode, and where its two ends are."""

ORDER = ("flight", "train", "bus", "boat", "car")


@dataclass(frozen=True)
class ModeStats:
    mode: str
    journeys: int
    km: float
    co2_kg: float
    unknown: int
    """Journeys whose places have no coordinates: counted, with no distance."""


@dataclass(frozen=True)
class Summary:
    year: int | None
    """``None``: every year."""
    trips: int
    km: float
    co2_kg: float
    nights: int
    countries: tuple[str, ...]
    modes: tuple[ModeStats, ...]
    """The modes travelled by, in a fixed order (flight, train, bus, ferry, car)."""

    @property
    def unknown(self) -> int:
        return sum(m.unknown for m in self.modes)


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _ends(r: ExtractedReservation) -> tuple[str, Mapping[str, Any], Mapping[str, Any]] | None:
    found = MODES.get(r.type)
    if found is None:
        return None
    mode, start, end = found
    holder = r.raw if r.type == "RentalCarReservation" else _m(r.raw.get("reservationFor"))
    return mode, _m(holder.get(start)), _m(holder.get(end))


def _country(place: Mapping[str, Any]) -> str | None:
    country = _m(place.get("address")).get("addressCountry")
    if isinstance(country, Mapping):  # schema.org allows a Country object
        country = country.get("identifier") or country.get("name")
    if not isinstance(country, str) or not country.strip():
        return None
    return country_code(country) or country.strip().upper()  # "Sénégal", "Senegal": SN


def _year(r: ExtractedReservation) -> int | None:
    found = span(r)
    return found[0].year if found else None


def _nights(r: ExtractedReservation) -> int:
    start = parse_datetime(r.raw.get("checkinTime"))
    end = parse_datetime(r.raw.get("checkoutTime"))
    return max((end.date() - start.date()).days, 0) if start and end else 0


def years(trips: Iterable[Trip]) -> list[int]:
    """The years with a trip, most recent first."""
    return sorted({t.start.year for t in trips}, reverse=True)


def summary(trips: Sequence[Trip], year: int | None) -> Summary:
    """The statistics of ``year`` (``None``: every year)."""
    counted = [
        r
        for trip in trips
        for r in trip.reservations
        if not cancelled(r) and (year is None or _year(r) == year)
    ]
    journeys: dict[str, list[float | None]] = {}
    countries: set[str] = set()
    nights = 0
    for r in counted:
        ends = _ends(r)
        if ends is not None:
            mode, start, end = ends
            a, b = coordinates(start), coordinates(end)
            km = distance_m(*a, *b) / 1000 if a and b else None
            journeys.setdefault(mode, []).append(km)
            countries.update(c for c in (_country(start), _country(end)) if c)
        elif r.type == "LodgingReservation":
            nights += _nights(r)
            country = _country(_m(r.raw.get("reservationFor")))
            if country:
                countries.add(country)
    modes = tuple(
        ModeStats(
            mode,
            len(journeys[mode]),
            km := sum(k for k in journeys[mode] if k is not None),
            km * EMISSIONS[mode] / 1000,
            sum(1 for k in journeys[mode] if k is None),
        )
        for mode in ORDER
        if mode in journeys
    )
    travelled = sum(
        1
        for t in trips
        if (year is None or t.start.year == year)
        and any(_ends(r) is not None and not cancelled(r) for r in t.reservations)
    )
    return Summary(
        year,
        travelled,
        sum(m.km for m in modes),
        sum(m.co2_kg for m in modes),
        nights,
        tuple(sorted(countries)),
        modes,
    )
