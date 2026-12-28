"""Transitous as an ``AddressFinder`` (S043c): MOTIS 2's ``geocode`` with
``type=ADDRESS`` (``https://api.transitous.org/api/v1/geocode``, answered on 2026-12-27).

An answer is named by its ``name`` ("10 Rue de Rivoli") and its town, the area MOTIS
marks ``default``. Only this module knows MOTIS's shapes.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from escale_core.home_place import FinderUnreachable, HomePlace
from escale_core.sources import user_agent
from escale_core.transitous import API, Fetch, _get

ANSWERS = 6
"""At most this many addresses offered: they fit a phone."""


def _town(answer: Mapping[str, Any]) -> str | None:
    areas = answer.get("areas")
    for area in areas if isinstance(areas, list) else ():
        if isinstance(area, Mapping) and area.get("default") and isinstance(area.get("name"), str):
            return str(area["name"])
    return None


def _place(answer: object) -> HomePlace | None:
    if not isinstance(answer, Mapping):
        return None
    name, lat, lon = answer.get("name"), answer.get("lat"), answer.get("lon")
    if not isinstance(name, str) or not name.strip():
        return None
    if not isinstance(lat, int | float) or not isinstance(lon, int | float):
        return None
    town = _town(answer)
    label = f"{name.strip()}, {town}" if town and town not in name else name.strip()
    return HomePlace(label, float(lat), float(lon))


@dataclass
class TransitousAddresses:
    """``fetch`` is for the tests."""

    fetch: Fetch = _get

    async def find(self, text: str) -> list[HomePlace]:
        url = API + "geocode?" + urlencode({"text": text, "type": "ADDRESS"})
        headers = {"User-Agent": user_agent(), "Accept": "application/json"}
        try:
            found = await asyncio.to_thread(self.fetch, url, headers)
        except (OSError, ValueError) as error:
            raise FinderUnreachable from error
        if not isinstance(found, list):
            raise FinderUnreachable
        places = [p for p in (_place(a) for a in found) if p is not None]
        return list(dict.fromkeys(places))[:ANSWERS]
