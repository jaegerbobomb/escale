"""The weather of a trip's places (S051), from MET Norway's Locationforecast 2.0.

A source of S039, off until the user turns it on (ADR-0011). Only a place's coordinates
are sent, with 4 decimals, and Escale's ``User-Agent``. As MET Norway's terms ask: an
answer is kept for an hour, or until its ``Expires`` when later, then checked again with
``If-Modified-Since`` (a 304 keeps it); a 203 (product deprecated) is logged.
The forecast covers about nine days: a day out of it has no weather.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlencode

from escale_core import http
from escale_core.clocks import places
from escale_core.extraction import ExtractedReservation
from escale_core.geo import coordinates
from escale_core.importer import parse_datetime
from escale_core.sources import WEATHER, SourceOff, user_agent

log = logging.getLogger(__name__)
LOCATIONFORECAST = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
KEEP_S = 3600
"""How long an answer is kept before the place is asked again."""
AHEAD = timedelta(days=9)
"""How far ahead a forecast is asked for; the service gives about that."""

Fetch = Callable[[str, dict[str, str]], Any]


@dataclass(frozen=True)
class Hour:
    at: datetime
    temperature: float
    symbol: str | None
    """MET Norway's symbol code, e.g. ``clearsky_day``, ``lightrain``."""


@dataclass(frozen=True)
class DayWeather:
    low: float
    high: float
    symbol: str | None
    """The weather around the booking's time."""

    @property
    def text(self) -> str:
        low, high = round(self.low), round(self.high)
        return f"{low} °C" if low == high else f"{low}–{high} °C"


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def hours(answer: object) -> list[Hour]:
    """The hours of a Locationforecast answer; whatever is not understood is skipped."""
    found: list[Hour] = []
    series = _m(_m(answer).get("properties")).get("timeseries")
    for entry in series if isinstance(series, list) else []:
        at = parse_datetime(_m(entry).get("time"))
        data = _m(_m(entry).get("data"))
        temperature = _m(_m(data.get("instant")).get("details")).get("air_temperature")
        if at is None or not isinstance(temperature, int | float):
            continue
        symbol = None
        for span in ("next_1_hours", "next_6_hours", "next_12_hours"):
            code = _m(_m(data.get(span)).get("summary")).get("symbol_code")
            if isinstance(code, str):
                symbol = code
                break
        found.append(Hour(at, float(temperature), symbol))
    return found


def day_weather(
    found: Sequence[Hour], day: date, zone: tzinfo | None, around: datetime | None
) -> DayWeather | None:
    """``day``'s lowest and highest temperature, in ``zone``, and the weather of the hour
    nearest ``around`` (else midday); ``None`` when the forecast does not reach it."""
    that_day = [h for h in found if h.at.astimezone(zone).date() == day]
    if not that_day:
        return None
    temperatures = [h.temperature for h in that_day]
    target = around or datetime.combine(day, datetime.min.time().replace(hour=12), zone)
    nearest = min(that_day, key=lambda h: abs((h.at - target).total_seconds()))
    return DayWeather(min(temperatures), max(temperatures), nearest.symbol)


def _get(url: str, headers: dict[str, str]) -> http.Answer:
    return http.get(url, headers)


def _lasts(stamp: Mapping[str, str]) -> float:
    """How long an answer stays fresh by its ``Expires`` and ``Date`` headers; 0 when
    they are missing or unreadable."""
    try:
        expires = parsedate_to_datetime(stamp["Expires"])
        sent = parsedate_to_datetime(stamp["Date"])
    except (KeyError, TypeError, ValueError, IndexError):
        return 0.0
    return max((expires - sent).total_seconds(), 0.0)


class MetNorway:
    """MET Norway's forecasts; ``fetch`` and ``now`` are for the tests."""

    def __init__(
        self,
        fetch: Fetch = _get,
        allowed: Callable[[], bool] = lambda: False,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        self._fetch, self._allowed, self._now = fetch, allowed, now
        self._kept: dict[str, tuple[float, list[Hour]]] = {}
        """URL -> (until when, by ``now``, the forecast)."""
        self._modified: dict[str, str] = {}
        """URL -> the ``Last-Modified`` of its answer, to send as ``If-Modified-Since``."""

    async def forecast(self, lat: float, lon: float) -> list[Hour]:
        if not self._allowed():
            raise SourceOff(WEATHER)
        query = urlencode({"lat": f"{lat:.4f}", "lon": f"{lon:.4f}"})
        url = f"{LOCATIONFORECAST}?{query}"
        kept = self._kept.get(url)
        if kept is not None and self._now() < kept[0]:
            return kept[1]
        headers = {"User-Agent": user_agent(), "Accept": "application/json"}
        if kept is not None and url in self._modified:
            headers["If-Modified-Since"] = self._modified[url]
        try:
            answer = await asyncio.to_thread(self._fetch, url, headers)
        except ValueError as e:  # not JSON
            raise OSError(str(e)) from e
        if not isinstance(answer, http.Answer):  # a test's plain JSON
            answer = http.Answer(200, {}, answer)
        if answer.status == 304 and kept is not None:
            found = kept[1]
        else:
            if answer.status == 203:
                log.warning("MET Norway: Locationforecast is deprecated (203); update Escale")
            found = hours(answer.json)
            if "Last-Modified" in answer.headers:
                self._modified[url] = answer.headers["Last-Modified"]
        self._kept[url] = (self._now() + max(KEEP_S, _lasts(answer.headers)), found)
        return found


def _where(r: ExtractedReservation) -> tuple[datetime, float, float] | None:
    """Where the traveller will be for a booking, with coordinates: a journey's arrival,
    else the booking's first place (a stay, a venue, a car's pick-up)."""
    found = places(r)
    candidates = found[-1:] if r.departure is not None or r.arrival is not None else found[:1]
    for moment, place in candidates:
        point = coordinates(place)
        if point is not None:
            return moment, point[0], point[1]
    return None


def weather_places(
    reservations: Sequence[ExtractedReservation], now: datetime
) -> list[tuple[ExtractedReservation, datetime, float, float]]:
    """The bookings a forecast is asked for: a place with coordinates, on a day within
    the forecast's range."""
    found: list[tuple[ExtractedReservation, datetime, float, float]] = []
    for r in reservations:
        where = _where(r)
        if where is not None and now - timedelta(days=1) <= where[0] <= now + AHEAD:
            found.append((r, *where))
    return found


async def trip_weather(
    reservations: Sequence[ExtractedReservation], met: MetNorway, now: datetime
) -> list[tuple[ExtractedReservation, DayWeather]]:
    """The weather of each booking whose place has coordinates and whose day is within
    the forecast; nothing when the source is off."""
    found: list[tuple[ExtractedReservation, DayWeather]] = []
    for r, moment, lat, lon in weather_places(reservations, now):
        try:
            forecast = await met.forecast(lat, lon)
        except SourceOff:
            return []
        weather = day_weather(forecast, moment.date(), moment.tzinfo, moment)
        if weather is not None:
            found.append((r, weather))
    return found
