"""Crossing a border during a trip (S049a): what changes in the country entered.

KDE Itinerary shows a card when the trip enters another country: its currency, its plug
types, the side traffic drives on, only where they differ from the country left. The
facts come from a local table built from Wikidata (``data/countries.csv``, CC0, by
``tools/countries_from_wikidata.py``); nothing is fetched at run time.
"""

from __future__ import annotations

import contextlib
import csv
import functools
import locale
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from importlib import resources

from escale_core.clocks import country_of, places
from escale_core.extraction import ExtractedReservation
from escale_core.rates import Rates, rate_line


@dataclass(frozen=True)
class Country:
    code: str
    """ISO 3166-1 alpha-2."""
    name: str
    currency: str
    """ISO 4217; empty when unknown."""
    drives_on: str
    """``left``, ``right``, or empty when unknown."""
    plugs: str
    """IEC plug letters, e.g. ``CE``; empty when unknown."""


@dataclass(frozen=True)
class BorderCrossing:
    at: datetime
    """When the trip enters the country: the time of its first place there."""
    country: Country
    facts: tuple[str, ...]
    """What differs from the country left, one line each."""

    @property
    def title(self) -> str:
        return f"Entering {self.country.name}"


@functools.cache
def _table() -> Mapping[str, Country]:
    text = resources.files("escale_core").joinpath("data/countries.csv").read_text()
    rows = csv.DictReader(line for line in text.splitlines() if not line.startswith("#"))
    return {
        row["country"]: Country(
            row["country"], row["name"], row["currency"], row["drives_on"], row["plugs"]
        )
        for row in rows
    }


@functools.cache
def _by_name() -> Mapping[str, Country]:
    return {c.name.casefold(): c for c in _table().values()}


def country(code_or_name: str) -> Country | None:
    """The country of an ISO code (any case) or of its English name."""
    key = code_or_name.strip()
    return _table().get(key.upper()) or _by_name().get(key.casefold())


def countries() -> list[Country]:
    """Every country of the table, by name."""
    return sorted(_table().values(), key=lambda c: c.name.casefold())


def from_locale(name: str | None) -> Country | None:
    """The country of a locale such as ``fr_FR.UTF-8`` or ``en-GB`` (S087): the device's
    region, as a first guess of the home country; ``None`` without a region."""
    if not name:
        return None
    language = name.split(".", 1)[0].split("@", 1)[0].replace("-", "_")
    parts = language.split("_")
    region = parts[-1] if len(parts) > 1 else ""
    return _table().get(region.upper()) if len(region) == 2 else None


def device_country() -> Country | None:
    """The device's region (S087), from ``LANG`` (or ``LC_ALL``), else Python's locale."""
    for name in ("LC_ALL", "LANG"):
        found = from_locale(os.environ.get(name))
        if found is not None:
            return found
    with contextlib.suppress(ValueError):
        return from_locale(locale.getlocale()[0])
    return None


def country_name(value: str) -> str:
    """How an address shows its country (S077): the English name of an ISO code, else
    ``value`` as it is (a name already, or a code the table does not know)."""
    found = _table().get(value.strip().upper()) if len(value.strip()) == 2 else None
    return found.name if found is not None else value.strip()


def _letters(plugs: str) -> str:
    letters = list(plugs)
    return letters[0] if len(letters) == 1 else ", ".join(letters[:-1]) + " and " + letters[-1]


FITS: Mapping[str, str] = {
    "A": "AB",
    "C": "CEFJKL",
    "E": "EF",
    "F": "EF",
}
"""Plug -> the sockets it fits, where that is more than its own type: a Europlug fits
most of Europe's sockets; French and German plugs are mostly the CEE 7/7 hybrid."""


def _fits(plug: str, sockets: str) -> bool:
    return any(s in sockets for s in FITS.get(plug, plug))


def _facts(
    left: Country, entered: Country, rates: Rates, chargers: Country | None = None
) -> tuple[str, ...]:
    """What differs from ``left``; the plugs, from ``chargers``' when the home country is
    known (S087): the traveller's chargers come from home, not from the last country."""
    facts: list[str] = []
    if entered.currency and left.currency and entered.currency != left.currency:
        rate = rate_line(rates, left.currency, entered.currency)  # S049b
        facts.append(f"Currency: {entered.currency}" + (f" · {rate}" if rate else ""))
    plugs = (chargers or left).plugs
    unfit = "".join(p for p in plugs if not _fits(p, entered.plugs))
    if entered.plugs and unfit:
        kind = "type" if len(entered.plugs) == 1 else "types"
        need = "needs" if len(unfit) == 1 else "need"
        facts.append(
            f"Plugs: {kind} {_letters(entered.plugs)}; {_letters(unfit)} {need} an adapter"
        )
    if entered.drives_on and left.drives_on and entered.drives_on != left.drives_on:
        facts.append(f"Traffic drives on the {entered.drives_on}")
    return tuple(facts)


def border_crossings(
    reservations: Sequence[ExtractedReservation],
    rates: Rates | None = None,
    home: Country | None = None,
) -> list[BorderCrossing]:
    """The borders a trip crosses, in time order, with what changes; a crossing where
    nothing in the table differs is left out. ``rates``: the shipped ones by default.
    ``home`` (S087): a trip that starts abroad enters its first country from home, and
    every card's plugs are compared with home's, the traveller's chargers."""
    rates = rates or Rates.shipped()
    seen: list[tuple[datetime, Country]] = []
    for r in reservations:
        for moment, place in places(r):
            name = country_of(place)
            found = country(name) if name else None
            if found is not None:
                seen.append((moment, found))
    seen.sort(key=lambda m: m[0])
    crossings: list[BorderCrossing] = []
    here: Country | None = home
    for moment, found in seen:
        if here is not None and found.code != here.code:
            facts = _facts(here, found, rates, home)
            if facts:
                crossings.append(BorderCrossing(moment, found, facts))
        here = found
    return crossings
