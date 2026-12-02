"""A place shared from a maps app, read as a stay to add (S019, investigation #20).

What the apps share, from real samples:

- Google Maps on Android: only a short link, ``https://maps.app.goo.gl/<id>``. The
  name and address are in the URL it redirects to,
  ``https://www.google.com/maps/place/<Name>,+<address parts>/data=…``, with
  ``/@lat,lng`` only sometimes. Resolving the link is one request to Google, without
  following the redirect: a source of S039 ("Google Maps links"), off by default.
- CoMaps (and other apps): a ``geo:lat,lng`` URI, with the name as a label in
  ``?q=lat,lng(Name)`` (Android's convention). No network at all.
- Text with the name on its first line and the address on the next ones (the Google
  Maps website, other apps): read from the lines.

The result is an OpenStreetMap ``Candidate``: the stay editor's fields (S023a).
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import unquote_plus

from escale_core import http
from escale_core.osm import Candidate
from escale_core.sources import GOOGLE_LINKS, SourceOff, user_agent

_PLACE = re.compile(
    r"https?://(?:www\.)?google\.[a-z.]+/maps/place/([^/?#\s]+)(?:/@(-?\d+\.\d+),(-?\d+\.\d+))?"
)
_AT = re.compile(r"/@(-?\d+\.\d+),(-?\d+\.\d+)")
SHORT_LINKS = "https://maps.app.goo.gl/"
"""Where Google Maps's short links are: the only host this module asks."""
_SHORT = re.compile(
    re.escape(SHORT_LINKS).replace("https", "https?") + r"[A-Za-z0-9_-]+(?:\?[^\s]*)?"
)
_GEO = re.compile(r"geo:(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)(?:[^\s(]*\(([^)]*)\))?")
_POSTAL = re.compile(r"^(\d{4,6})\s+(.+)$")
_URL = re.compile(r"https?://\S+")


@dataclass(frozen=True)
class ShortLink:
    """A ``maps.app.goo.gl`` link: the place is in where it redirects to."""

    url: str


Parsed = Candidate | ShortLink | None


def _address(parts: list[str]) -> dict[str, str]:
    """Street, postal code, city and country from an address's comma-separated parts:
    ``102 Quai de Jemmapes, 75010 Paris, France``; ``Desert Lompoul, 10000``."""
    found = {"street": "", "postal_code": "", "city": "", "country": ""}
    parts = [p.strip() for p in parts if p.strip()]
    for i, part in enumerate(parts):
        postal = _POSTAL.match(part)
        if postal:  # "75010 Paris"
            found["postal_code"], found["city"] = postal[1], postal[2]
            found["street"] = ", ".join(parts[:i])
            found["country"] = ", ".join(parts[i + 1 :])
            return found
        if part.isdigit() and i:  # "Desert Lompoul, 10000"
            found["postal_code"], found["city"] = part, parts[i - 1]
            found["street"] = ", ".join(parts[: i - 1])
            found["country"] = ", ".join(parts[i + 1 :])
            return found
    if len(parts) >= 3:
        found["street"], found["city"], found["country"] = (
            ", ".join(parts[:-2]),
            parts[-2],
            parts[-1],
        )
    elif len(parts) == 2:
        found["street"], found["city"] = parts
    elif parts:
        found["city"] = parts[0]
    return found


def _candidate(name: str, address: dict[str, str], lat: str = "", lon: str = "") -> Candidate:
    return Candidate(
        name,
        "shared",
        street=address["street"],
        postal_code=address["postal_code"],
        city=address["city"],
        country=address["country"],
        latitude=lat,
        longitude=lon,
    )


def _from_place_url(match: re.Match[str], text: str) -> Candidate:
    words = unquote_plus(match[1]).split(",")
    name, rest = words[0].strip(), words[1:]
    at = (match[2], match[3]) if match[2] else None
    if at is None:
        found = _AT.search(text[match.end() :])
        at = (found[1], found[2]) if found else None
    lat, lon = at if at else ("", "")
    return _candidate(name, _address(rest), lat, lon)


def _from_lines(text: str) -> Candidate | None:
    """A name on the first line, the address on the next ones, links left out."""
    lines = [ln.strip() for ln in _URL.sub("", text).splitlines() if ln.strip()]
    if len(lines) < 2 or not any(ch.isdigit() for ch in " ".join(lines[1:])):
        return None
    parts = [p for line in lines[1:] for p in line.split(",")]
    return _candidate(lines[0], _address(parts))


def parse(text: str) -> Parsed:
    """The place a shared text names, a short link to resolve, or ``None``."""
    place = _PLACE.search(text)
    if place is not None:
        return _from_place_url(place, text)
    geo = _GEO.search(text)
    if geo is not None:
        name = (geo[3] or "").strip()
        return Candidate(name, "shared", latitude=geo[1], longitude=geo[2])
    lines = _from_lines(text)
    if lines is not None:
        return lines
    short = _SHORT.search(text)
    return ShortLink(short[0]) if short is not None else None


Locate = Callable[[str, dict[str, str]], str | None]


def _locate(url: str, headers: dict[str, str]) -> str | None:
    return http.location(url, headers)


class GoogleLinks:
    """Resolves a short link with one request, its redirect not followed."""

    def __init__(self, locate: Locate = _locate, allowed: Callable[[], bool] = lambda: False):
        self._locate, self._allowed = locate, allowed

    async def resolve(self, link: ShortLink) -> Candidate | None:
        """The place the link redirects to; ``None`` when it redirects elsewhere.
        Raises ``SourceOff`` before any request while the source is off, ``OSError``
        when Google cannot be reached."""
        if not self._allowed():
            raise SourceOff(GOOGLE_LINKS)
        target = await asyncio.to_thread(self._locate, link.url, {"User-Agent": user_agent()})
        place = _PLACE.search(target or "")
        return _from_place_url(place, target or "") if place is not None else None
