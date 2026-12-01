"""The airport table (S029b): IATA code -> name, country, coordinates, time zone.

Built by ``tools/airports_from_wikidata.py`` (airports from Wikidata, CC0; time zones
from timezone-boundary-builder, (c) OpenStreetMap contributors, ODbL) and read here,
on the device, without network.
"""

from __future__ import annotations

import csv
import functools
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from typing import Any


@dataclass(frozen=True)
class Airport:
    iata: str
    name: str
    country: str
    """ISO 3166-1 alpha-2; empty when unknown."""
    latitude: float
    longitude: float
    zone: str
    """IANA time zone, e.g. ``Europe/Paris``."""

    def jsonld(self) -> dict[str, Any]:
        """The airport as KItinerary writes one in a flight."""
        place: dict[str, Any] = {
            "@type": "Airport",
            "iataCode": self.iata,
            "name": self.name,
            "geo": {
                "@type": "GeoCoordinates",
                "latitude": self.latitude,
                "longitude": self.longitude,
            },
        }
        if self.country:
            place["address"] = {"@type": "PostalAddress", "addressCountry": self.country}
        return place


@functools.cache
def _table() -> Mapping[str, Airport]:
    text = resources.files("escale_core").joinpath("data/airports.csv").read_text()
    rows = csv.DictReader(line for line in text.splitlines() if not line.startswith("#"))
    return {
        row["iata"]: Airport(
            row["iata"],
            row["name"],
            row["country"],
            float(row["latitude"]),
            float(row["longitude"]),
            row["zone"],
        )
        for row in rows
    }


def airport(code: str) -> Airport | None:
    """The airport of an IATA code, any case; ``None`` when unknown."""
    return _table().get(code.strip().upper())
