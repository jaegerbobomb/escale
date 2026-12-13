"""Transitous as a ``DepartureBoard`` (S086).

MOTIS 2's ``stoptimes`` (as S040a asks it, answered on 2026-12-02) at the stop nearest
the station's coordinates (``reverse-geocode``), else at the one found by its name
(``geocode``). Only this module knows MOTIS's shapes.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from escale_core.adapters.transitous_planner import _MODES, _utc
from escale_core.connections import PlannerBusy, PlannerUnreachable
from escale_core.departures import BoardQuery, Departure
from escale_core.importer import parse_datetime
from escale_core.sources import user_agent
from escale_core.transitous import API, RADIUS_M, Fetch, _get

DEPARTURES = 12
"""How many departures MOTIS is asked for."""


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _departure(found: Mapping[str, Any]) -> Departure | None:
    place = _m(found.get("place"))
    scheduled = parse_datetime(place.get("scheduledDeparture"))
    if scheduled is None:
        return None
    return Departure(
        line=_text(found.get("displayName")) or _text(found.get("tripShortName")) or "?",
        direction=_text(found.get("headsign")),
        scheduled=scheduled,
        expected=parse_datetime(place.get("departure")),
        platform=_text(place.get("track")),
        cancelled=any(
            bool(x)
            for x in (found.get("cancelled"), found.get("tripCancelled"), place.get("cancelled"))
        ),
    )


@dataclass
class TransitousBoard:
    """``fetch`` is for the tests."""

    fetch: Fetch = _get

    async def _ask(self, endpoint: str, **query: str) -> Any:
        url = API + endpoint + "?" + urlencode(query)
        headers = {"User-Agent": user_agent(), "Accept": "application/json"}
        return await asyncio.to_thread(self.fetch, url, headers)

    async def _stop_id(self, query: BoardQuery) -> str:
        point = query.station.point
        if point is not None:
            found = await self._ask(
                "reverse-geocode", place=f"{point[0]:.4f},{point[1]:.4f}", type="STOP"
            )
        else:
            found = await self._ask("geocode", text=query.station.name, type="STOP")
        first = _m(found[0]) if isinstance(found, list) and found else {}
        stop_id = first.get("id")
        if not isinstance(stop_id, str):
            raise ValueError(f"{query.station.name} is not known")
        return stop_id

    async def departures(self, query: BoardQuery) -> list[Departure]:
        try:
            found = await self._ask(
                "stoptimes",
                stopId=await self._stop_id(query),
                time=_utc(query.after),
                n=str(DEPARTURES),
                radius=str(RADIUS_M),
                mode=",".join(_MODES[m] for m in sorted(query.modes)),
            )
        except OSError as error:
            if "429" in str(error):
                raise PlannerBusy from error
            raise PlannerUnreachable from error
        except ValueError as error:
            raise PlannerUnreachable from error
        rows = _m(found).get("stopTimes")
        listed = [_departure(_m(s)) for s in rows] if isinstance(rows, list) else []
        return [d for d in listed if d is not None]
