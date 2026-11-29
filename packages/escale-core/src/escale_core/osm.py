"""Completing a stay from OpenStreetMap (S023a).

Nominatim (nominatim.openstreetmap.org) is searched for lodgings with the stay's name in
its town, as KDE Itinerary does; the chosen candidate fills the stay's **empty** fields
only. Nominatim's usage policy: an identifying user agent, at most one request per
second, results cached. Nothing is sent while the source "Places from OpenStreetMap" is
off (``settings.NetworkSources``).
"""

from __future__ import annotations

import asyncio
import json
import time
import urllib.request
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, fields, replace
from importlib.metadata import PackageNotFoundError, version
from typing import Any
from urllib.parse import urlencode

from escale_core.extraction import ExtractedReservation
from escale_core.stays import edited, fields_of

OSM_PLACES = "osm_places"
"""The network source's key in the settings."""
NOMINATIM = "https://nominatim.openstreetmap.org/search"
ATTRIBUTION = "© OpenStreetMap contributors"
LODGINGS = {
    "hotel": "Hotel",
    "guest_house": "Guest house",
    "hostel": "Hostel",
    "motel": "Motel",
    "apartment": "Apartment",
    "chalet": "Chalet",
    "camp_site": "Camp site",
}
"""OpenStreetMap's ``tourism=*`` values for a place to stay, and how Escale names them."""

Fetch = Callable[[str, dict[str, str]], Any]
"""GETs a URL with headers and returns its JSON (blocking; run in a thread)."""


@dataclass(frozen=True)
class Candidate:
    """A lodging found in OpenStreetMap, as the stay editor's fields."""

    name: str
    kind: str
    street: str = ""
    postal_code: str = ""
    city: str = ""
    country: str = ""
    latitude: str = ""
    longitude: str = ""
    telephone: str = ""
    email: str = ""
    website: str = ""
    osm_url: str = ""


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _first(tags: Mapping[str, Any], *keys: str) -> str:
    return next((t for k in keys if (t := _text(tags.get(k)))), "")


def _candidate(found: Mapping[str, Any]) -> Candidate | None:
    kind = LODGINGS.get(_text(found.get("type")))
    name = _text(found.get("name"))
    if found.get("category") != "tourism" or kind is None or not name:
        return None
    a, tags = _m(found.get("address")), _m(found.get("extratags"))
    street = " ".join(p for p in (_text(a.get("house_number")), _text(a.get("road"))) if p)
    osm_type, osm_id = _text(found.get("osm_type")), found.get("osm_id")
    return Candidate(
        name=name,
        kind=kind,
        street=street,
        postal_code=_text(a.get("postcode")),
        city=_first(a, "city", "town", "village", "municipality"),
        country=_text(a.get("country_code")).upper(),
        latitude=_text(found.get("lat")),
        longitude=_text(found.get("lon")),
        telephone=_first(tags, "phone", "contact:phone"),
        email=_first(tags, "email", "contact:email"),
        website=_first(tags, "website", "contact:website", "url"),
        osm_url=(
            f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
            if osm_type in ("node", "way", "relation") and isinstance(osm_id, int)
            else ""
        ),
    )


def candidates(answer: object) -> list[Candidate]:
    """The places to stay in Nominatim's ``jsonv2`` answer, in its order."""
    items = answer if isinstance(answer, list) else []
    return [c for item in items if (c := _candidate(_m(item))) is not None]


def needs_completion(r: ExtractedReservation) -> bool:
    """A stay with a name and a town, but no street, coordinates or contact."""
    if r.type != "LodgingReservation":
        return False
    f = fields_of(r)
    if not f.name.strip() or not f.city.strip():
        return False
    contact = f.telephone or f.email or f.website
    return not (f.street and f.latitude and f.longitude and contact)


_FILLED = (
    "street",
    "postal_code",
    "city",
    "country",
    "latitude",
    "longitude",
    "telephone",
    "email",
    "website",
)


def completed(r: ExtractedReservation, c: Candidate) -> ExtractedReservation:
    """``r`` with the candidate's data in its empty fields; nothing else changes."""
    f = fields_of(r)
    names = {field.name for field in fields(f)}
    filled = {
        key: getattr(c, key)
        for key in _FILLED
        if key in names and not getattr(f, key).strip() and getattr(c, key)
    }
    new = edited(r, replace(f, **filled))
    place = new.raw.get("reservationFor")
    if c.osm_url and isinstance(place, dict) and not place.get("sameAs"):
        raw = {**new.raw, "reservationFor": {**place, "sameAs": c.osm_url}}
        new = replace(new, raw=raw)
    return new


def _user_agent() -> str:
    try:
        number = version("escale-core")
    except PackageNotFoundError:
        number = "dev"
    return f"Escale/{number} (+https://github.com/jaegerbobomb/escale)"


def _get(url: str, headers: dict[str, str]) -> Any:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=15) as answer:
        return json.loads(answer.read().decode())


class Nominatim:
    """OpenStreetMap's search, within its usage policy; ``fetch``, ``sleep`` and ``now``
    are for the tests."""

    def __init__(
        self,
        fetch: Fetch = _get,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        self._fetch, self._sleep, self._now = fetch, sleep, now
        self._last: float | None = None
        self._cache: dict[str, list[Candidate]] = {}
        self._lock = asyncio.Lock()

    async def search(self, name: str, town: str) -> list[Candidate]:
        """Places to stay called ``name`` in ``town``. Raises ``OSError`` when the
        service cannot be reached."""
        query = urlencode(
            {
                "q": f"{name}, {town}",
                "format": "jsonv2",
                "addressdetails": "1",
                "extratags": "1",
                "limit": "10",
            }
        )
        url = f"{NOMINATIM}?{query}"
        async with self._lock:
            if url in self._cache:
                return self._cache[url]
            if self._last is not None and (wait := 1.0 - (self._now() - self._last)) > 0:
                await self._sleep(wait)
            self._last = self._now()
            headers = {"User-Agent": _user_agent(), "Accept": "application/json"}
            try:
                answer = await asyncio.to_thread(self._fetch, url, headers)
            except ValueError as e:  # not JSON
                raise OSError(str(e)) from e
            found = candidates(answer)
            self._cache[url] = found
            return found
