"""Completing a stay from OpenStreetMap (S023a), finding places to stay nearby (S023b),
and finding an event's or a table's place, of any kind (S075a).

Nominatim (nominatim.openstreetmap.org) is searched for lodgings with the stay's name in
its town, as KDE Itinerary does; the chosen candidate fills the stay's **empty** fields
only. Nominatim's usage policy: an identifying user agent, at most one request per
second, results cached. Nothing is sent while the source "Places from OpenStreetMap" is
off (``settings.NetworkSources``): ``OpenStreetMap`` raises ``SourceOff`` first (S039).

Nearby: the place typed is located with Nominatim, then Overpass (overpass-api.de) lists
the lodgings within a radius around it, nearest first.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, fields, replace
from typing import Any, overload
from urllib.parse import urlencode

from escale_core import http
from escale_core.extraction import ExtractedReservation
from escale_core.geo import distance_m
from escale_core.i18n import N_, tr
from escale_core.maps import has_coordinates, place_of
from escale_core.sources import OSM_PLACES, SourceOff, user_agent
from escale_core.stays import StayFields, edited, fields_of
from escale_core.venue_edit import (
    EventFields,
    RestaurantFields,
    event_fields,
    restaurant_fields,
)
from escale_core.venue_edit import edited as venue_edited

NOMINATIM = "https://nominatim.openstreetmap.org/search"
ATTRIBUTION = "© OpenStreetMap contributors"
LODGINGS = {
    "hotel": N_("Hotel"),
    "guest_house": N_("Guest house"),
    "hostel": N_("Hostel"),
    "motel": N_("Motel"),
    "apartment": N_("Apartment"),
    "chalet": N_("Chalet"),
    "camp_site": N_("Camp site"),
}
"""OpenStreetMap's ``tourism=*`` values for a place to stay, and how Escale names them."""

OVERPASS = "https://overpass-api.de/api/interpreter"

Fetch = Callable[..., Any]
"""``fetch(url, headers, data=None)``: GETs a URL (POSTs ``data`` when given) and returns
its JSON; blocking, run in a thread."""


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
    stars: str = ""
    distance: float | None = None
    """Metres from the place searched around (S023b)."""


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _first(tags: Mapping[str, Any], *keys: str) -> str:
    return next((t for k in keys if (t := _text(tags.get(k)))), "")


def _kind(value: str) -> str:
    """``nature_reserve`` → ``Nature reserve``."""
    return value.replace("_", " ").strip().capitalize()


def _lodging(value: object) -> str | None:
    """How Escale names an OpenStreetMap place to stay, in the user's language."""
    found = LODGINGS.get(_text(value))
    return tr(found) if found is not None else None


def _candidate(found: Mapping[str, Any], any_kind: bool = False) -> Candidate | None:
    kind = _lodging(found.get("type"))
    name = _text(found.get("name"))
    if not name:
        return None
    if any_kind:
        kind = kind or _kind(_text(found.get("type"))) or tr("Place")
    elif found.get("category") != "tourism" or kind is None:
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


def places(answer: object) -> list[Candidate]:
    """The named places of any kind in Nominatim's ``jsonv2`` answer, in its order
    (S075a)."""
    items = answer if isinstance(answer, list) else []
    return [c for item in items if (c := _candidate(_m(item), any_kind=True)) is not None]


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


def _place_values(r: ExtractedReservation) -> EventFields | RestaurantFields | None:
    if r.type == "EventReservation":
        return event_fields(r)
    if r.type == "FoodEstablishmentReservation":
        return restaurant_fields(r)
    return None


def venue_query(r: ExtractedReservation) -> tuple[str, str] | None:
    """What to look for in OpenStreetMap for an event's venue or a table's restaurant:
    its name and its town (``""`` when unknown). ``None`` when it is neither, when the
    place has no name or when it already has coordinates (S075a)."""
    f = _place_values(r)
    if isinstance(f, EventFields):
        name, town, where = f.venue_name, f.venue_city, (f.venue_latitude, f.venue_longitude)
    elif isinstance(f, RestaurantFields):
        name, town, where = f.name, f.city, (f.latitude, f.longitude)
    else:
        return None
    if not name.strip() or all(w.strip() for w in where):
        return None
    return name.strip(), town.strip()


_VENUE = ("street", "postal_code", "city", "country", "latitude", "longitude")
"""What a candidate gives an event's venue: an event has no telephone, and its website
is the event's own."""


@overload
def with_place(f: EventFields, c: Candidate) -> EventFields: ...
@overload
def with_place(f: RestaurantFields, c: Candidate) -> RestaurantFields: ...
def with_place(f: EventFields | RestaurantFields, c: Candidate) -> EventFields | RestaurantFields:
    """The editor's fields with the candidate's data in the place's empty fields."""
    if isinstance(f, EventFields):
        pairs = [(f"venue_{k}", k) for k in _VENUE] + [("venue_name", "name")]
    else:
        pairs = [(k, k) for k in (*_FILLED, "name")]
    filled = {
        field: value
        for field, key in pairs
        if not getattr(f, field).strip() and (value := getattr(c, key))
    }
    return replace(f, **filled)


def located(r: ExtractedReservation, c: Candidate) -> ExtractedReservation:
    """An event or a table with the candidate in its place's empty fields, and the place
    linked to OpenStreetMap (``sameAs``); nothing else changes (S075a)."""
    f = _place_values(r)
    if f is None:
        return r
    new = venue_edited(r, with_place(f, c))
    if not c.osm_url:
        return new
    target = dict(_m(new.raw.get("reservationFor")))
    if isinstance(f, EventFields):
        venue = dict(_m(target.get("location")))
        if venue.get("sameAs"):
            return new
        target["location"] = {**venue, "sameAs": c.osm_url}
    elif target.get("sameAs"):
        return new
    else:
        target["sameAs"] = c.osm_url
    return replace(new, raw={**new.raw, "reservationFor": target})


def needs_coordinates(r: ExtractedReservation) -> bool:
    """An event, a table or a stay whose place has no coordinates: a shared place can
    give it some (S075b)."""
    place = place_of(r)
    return place is not None and not has_coordinates(place)


def placed(r: ExtractedReservation, c: Candidate) -> ExtractedReservation:
    """A booking given a shared place: its coordinates, and its name, address and
    contact where the booking has none (S075b)."""
    if r.type == "LodgingReservation":
        new = completed(r, c)
        f = fields_of(new)
        return edited(new, replace(f, name=c.name)) if not f.name.strip() and c.name else new
    return located(r, c)


def _get(url: str, headers: dict[str, str], data: bytes | None = None) -> Any:
    return http.get_json(url, headers, data)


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

    async def _ask(self, query: dict[str, str]) -> Any:
        url = f"{NOMINATIM}?{urlencode({**query, 'format': 'jsonv2'})}"
        async with self._lock:
            if url in self._cache:
                return self._cache[url]
            if self._last is not None and (wait := 1.0 - (self._now() - self._last)) > 0:
                await self._sleep(wait)
            self._last = self._now()
            headers = {"User-Agent": user_agent(), "Accept": "application/json"}
            try:
                answer = await asyncio.to_thread(self._fetch, url, headers)
            except ValueError as e:  # not JSON
                raise OSError(str(e)) from e
            self._cache[url] = answer
            return answer

    async def search(self, name: str, town: str) -> list[Candidate]:
        """Places to stay called ``name`` in ``town``. Raises ``OSError`` when the
        service cannot be reached."""
        answer = await self._ask(
            {"q": f"{name}, {town}", "addressdetails": "1", "extratags": "1", "limit": "10"}
        )
        return candidates(answer)

    async def find(self, name: str, town: str) -> list[Candidate]:
        """Places of any kind called ``name``, in ``town`` when given (S075a)."""
        q = f"{name}, {town}" if town.strip() else name
        answer = await self._ask({"q": q, "addressdetails": "1", "extratags": "1", "limit": "10"})
        return places(answer)

    async def locate(self, place: str) -> tuple[float, float] | None:
        """Where ``place`` (a town, a station, an address) is; ``None`` if unknown."""
        answer = await self._ask({"q": place, "limit": "1"})
        first = _m(answer[0]) if isinstance(answer, list) and answer else {}
        try:
            return float(first["lat"]), float(first["lon"])
        except (KeyError, TypeError, ValueError):
            return None


_distance = distance_m


def _element(item: Mapping[str, Any], lat: float, lon: float) -> Candidate | None:
    tags = _m(item.get("tags"))
    kind = _lodging(tags.get("tourism"))
    name = _text(tags.get("name"))
    where = item if "lat" in item else _m(item.get("center"))
    try:
        here = float(where["lat"]), float(where["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    if kind is None or not name:
        return None
    street = " ".join(
        p for p in (_text(tags.get("addr:housenumber")), _text(tags.get("addr:street"))) if p
    )
    osm_type, osm_id = _text(item.get("type")), item.get("id")
    return Candidate(
        name=name,
        kind=kind,
        street=street,
        postal_code=_text(tags.get("addr:postcode")),
        city=_text(tags.get("addr:city")),
        country=_text(tags.get("addr:country")).upper(),
        latitude=repr(here[0]),
        longitude=repr(here[1]),
        telephone=_first(tags, "phone", "contact:phone"),
        email=_first(tags, "email", "contact:email"),
        website=_first(tags, "website", "contact:website", "url"),
        osm_url=(
            f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
            if osm_type in ("node", "way", "relation") and isinstance(osm_id, int)
            else ""
        ),
        stars=_text(tags.get("stars")),
        distance=_distance(lat, lon, *here),
    )


def around(answer: object, lat: float, lon: float) -> list[Candidate]:
    """The places to stay in Overpass's JSON answer, nearest first."""
    items = _m(answer).get("elements")
    found = [
        c
        for item in (items if isinstance(items, list) else [])
        if (c := _element(_m(item), lat, lon)) is not None
    ]
    return sorted(found, key=lambda c: c.distance or 0.0)


def stay_fields(c: Candidate) -> StayFields:
    """A new stay's editor fields from a candidate; the dates are left empty."""
    return StayFields(
        name=c.name,
        street=c.street,
        postal_code=c.postal_code,
        city=c.city,
        country=c.country,
        latitude=c.latitude,
        longitude=c.longitude,
        telephone=c.telephone,
        email=c.email,
        website=c.website,
    )


class Overpass:
    """OpenStreetMap's query service (overpass-api.de)."""

    def __init__(self, fetch: Fetch = _get) -> None:
        self._fetch = fetch
        self._cache: dict[tuple[float, float, int], list[Candidate]] = {}

    async def around(self, lat: float, lon: float, radius: int) -> list[Candidate]:
        """Places to stay within ``radius`` metres, nearest first. Raises ``OSError``
        when the service cannot be reached."""
        key = (lat, lon, radius)
        if key in self._cache:
            return self._cache[key]
        kinds = "|".join(LODGINGS)
        query = (
            "[out:json][timeout:25];"
            f'nwr(around:{radius},{lat!r},{lon!r})[tourism~"^({kinds})$"][name];'
            "out center tags 50;"
        )
        headers = {"User-Agent": user_agent(), "Accept": "application/json"}
        data = urlencode({"data": query}).encode()
        try:
            answer = await asyncio.to_thread(self._fetch, OVERPASS, headers, data)
        except ValueError as e:  # not JSON
            raise OSError(str(e)) from e
        found = around(answer, lat, lon)
        self._cache[key] = found
        return found


class OpenStreetMap:
    """What Escale asks OpenStreetMap: a stay by name (Nominatim), or the places to stay
    around a place (Nominatim, then Overpass)."""

    def __init__(
        self,
        nominatim: Nominatim | None = None,
        overpass: Overpass | None = None,
        allowed: Callable[[], bool] = lambda: False,
    ):
        """``allowed``: whether the user turned the source on, asked before each search."""
        self.nominatim = nominatim or Nominatim()
        self.overpass = overpass or Overpass()
        self._allowed = allowed

    def _check(self) -> None:
        if not self._allowed():
            raise SourceOff(OSM_PLACES)

    async def search(self, name: str, town: str) -> list[Candidate]:
        self._check()
        return await self.nominatim.search(name, town)

    async def find(self, name: str, town: str) -> list[Candidate]:
        self._check()
        return await self.nominatim.find(name, town)

    async def nearby(self, place: str, radius: int) -> list[Candidate]:
        self._check()
        where = await self.nominatim.locate(place)
        if where is None:
            return []
        return await self.overpass.around(*where, radius)
