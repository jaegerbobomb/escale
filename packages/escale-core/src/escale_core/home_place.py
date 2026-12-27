"""Where the traveller lives (S043c): an address found by name, kept on this device.

The search is a port, ``AddressFinder``, as journey planning is (ADR-0014): the first
provider is Transitous's ``geocode`` (``adapters.transitous_addresses``), asked only
while "Live trains from Transitous" is on (``GatedFinder``). The place is kept in the
device's settings only, never in the calendar nor on the Nextcloud: an address is
personal. S043b uses it for the way from home to the first train.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class HomePlace:
    name: str
    """As the user reads it: "10 Rue de Rivoli, Paris"."""
    lat: float
    lon: float

    def to_json(self) -> dict[str, Any]:
        return {"name": self.name, "lat": self.lat, "lon": self.lon}

    @classmethod
    def from_json(cls, data: object) -> HomePlace | None:
        if not isinstance(data, Mapping):
            return None
        name, lat, lon = data.get("name"), data.get("lat"), data.get("lon")
        if not isinstance(name, str) or not name:
            return None
        if not isinstance(lat, int | float) or not isinstance(lon, int | float):
            return None
        return cls(name, float(lat), float(lon))


class FinderOff(Exception):
    """The source is off: nothing was sent."""


class FinderUnreachable(Exception):
    """The provider did not answer, or not in a way Escale reads."""


class AddressFinder(Protocol):
    async def find(self, text: str) -> list[HomePlace]: ...


@dataclass
class GatedFinder:
    """Asks ``inner`` only while ``allowed()``, the user's choice for its source."""

    inner: AddressFinder
    allowed: Callable[[], bool]

    async def find(self, text: str) -> list[HomePlace]:
        if not self.allowed():
            raise FinderOff
        return await self.inner.find(text)
