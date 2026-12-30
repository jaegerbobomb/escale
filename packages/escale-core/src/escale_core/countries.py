"""Crossing a border during a trip (S049a): what changes in the country entered.

KDE Itinerary shows a card when the trip enters another country: its currency, its plug
types, the side traffic drives on, only where they differ from the country left. The
facts come from a local table built from Wikidata (``data/countries.csv``, CC0, by
``tools/countries_from_wikidata.py``); nothing is fetched at run time.

Countries are kept as ISO codes and shown by their names in the user's language (S097):
CLDR's, through Babel, except in English, which keeps the table's (CLDR's British
names read "St Lucia", "Hong Kong SAR China"). French puts a preposition before them
("au Sénégal"), from a table of Escale's own, CLDR having none.
"""

from __future__ import annotations

import contextlib
import csv
import functools
import locale
import os
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from importlib import resources

from babel import Locale, UnknownLocaleError

from escale_core import i18n
from escale_core.clocks import country_of, places
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import ngettext, tr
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
        return entering(self.country.code)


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
    """The country of an ISO code (any case) or of its name, in English or in the user's
    language."""
    key = code_or_name.strip()
    found = _table().get(key.upper()) or _by_name().get(key.casefold())
    code = country_code(key) if found is None else None  # in the user's language (S097)
    return _table().get(code) if code else found


def countries() -> list[Country]:
    """Every country of the table, by its name in the user's language (S097)."""
    return sorted(_table().values(), key=lambda c: _fold(country_name(c.code)))


def _fold(text: str) -> str:
    """``text`` to compare: no accents, no case, a plain apostrophe."""
    plain = unicodedata.normalize("NFKD", text.replace("\u2019", "'"))
    return "".join(ch for ch in plain if not unicodedata.combining(ch)).casefold().strip()


@functools.cache
def _names(language: str) -> Mapping[str, str]:
    """Code -> the country's name in ``language``: the table's in English, else CLDR's."""
    table = _table()
    if language.split("_")[0] == "en":
        return {code: c.name for code, c in table.items()}
    cldr = Locale.parse(language).territories
    return {code: cldr.get(code, c.name) for code, c in table.items()}


BOOKING_LANGUAGES = (
    *("fr", "de", "es", "it", "nl", "pt", "ca", "pl", "cs", "sk", "hu", "ro", "hr", "sl"),
    *("sv", "da", "nb", "fi", "el", "tr", "bg"),
)
"""Languages a booking may name its countries in, besides English and the user's: the
sellers' (stations, airlines, hotels). Their names are known whatever language Escale
speaks (2026-12-29: "Sénégal", "Senegal" and "SN" were three countries)."""


@functools.cache
def _codes(language: str) -> Mapping[str, str]:
    """A folded name -> its code: in English, in ``language``, then in the languages of
    ``BOOKING_LANGUAGES``, a name already taken keeping its first country."""
    found = {_fold(c.name): code for code, c in _table().items()}
    found.update({_fold(name): code for code, name in _names(language).items()})
    for other in BOOKING_LANGUAGES:
        try:
            names = _names(other)
        except UnknownLocaleError:  # a language Babel lacks: only fewer names known
            continue
        for code, name in names.items():
            found.setdefault(_fold(name), code)
    return found


def country_code(text: str) -> str | None:
    """The ISO code of a code (any case) or of a country's name, in the user's language,
    in English or in a language of ``BOOKING_LANGUAGES``, accents or not (S097);
    ``None`` for anything else."""
    key = text.strip()
    if len(key) == 2 and key.upper() in _table():
        return key.upper()
    return _codes(i18n.LANGUAGE).get(_fold(key)) if key else None


def country_matches(typed: str, limit: int = 6) -> list[tuple[str, str]]:
    """The countries whose name, in the user's language, starts with ``typed`` or has a
    word that does (S097): ``(code, name)``, names starting with it first. Nothing when
    ``typed`` is empty or already a country's whole name."""
    key = _fold(typed)
    names = _names(i18n.LANGUAGE)
    if not key or any(_fold(name) == key for name in names.values()):
        return []
    starts: list[tuple[str, str]] = []
    words: list[tuple[str, str]] = []
    for code, name in sorted(names.items(), key=lambda item: _fold(item[1])):
        folded = _fold(name)
        if folded.startswith(key):
            starts.append((code, name))
        elif any(w.startswith(key) for w in folded.replace("-", " ").split()):
            words.append((code, name))
    return [*starts, *words][:limit]


@functools.cache
def _prepositions(language: str) -> Mapping[str, str]:
    """Code -> the preposition before the country's name, for a language that has a
    table (``data/<language>_country_prepositions.csv``); empty for the others."""
    file = resources.files("escale_core").joinpath(f"data/{language}_country_prepositions.csv")
    if not file.is_file():
        return {}
    text = file.read_text()
    rows = csv.DictReader(line for line in text.splitlines() if not line.startswith("#"))
    return {row["country"]: row["preposition"] for row in rows}


def _in_country(code: str) -> str | None:
    """ "au Sénégal", "à l'île de Man": the country after its preposition, in a language
    that puts one there and has a table of them; ``None`` otherwise."""
    preposition = _prepositions(i18n.LANGUAGE.split("_")[0]).get(code)
    if preposition is None:
        return None
    name = country_name(code)
    if name.startswith("Île"):  # "aux îles Cook": lower case after a preposition
        name = "î" + name[1:]
    gap = "" if preposition.endswith("\u2019") else " "
    return f"{preposition}{gap}{name}"


def entering(code: str) -> str:
    """The title of a border's card: "Entering Senegal", "Entrée au Sénégal" (S097)."""
    phrase = _in_country(code)
    if phrase is not None:
        # TRANSLATORS: {in_country} is the country after its preposition, "au Sénégal";
        # only for a language with a table of them (data/<language>_country_prepositions.csv)
        return tr("Entering {in_country}").format(in_country=phrase)
    return tr("Entering {country}").format(country=country_name(code))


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
    """How Escale shows a country (S077, S097): the name of an ISO code in the user's
    language, else ``value`` as it is (a name already, or a code the table does not
    know)."""
    code = value.strip().upper()
    found = _names(i18n.LANGUAGE).get(code) if len(code) == 2 else None
    return found if found is not None else value.strip()


def _letters(plugs: str) -> str:
    letters = list(plugs)
    if len(letters) == 1:
        return letters[0]
    return tr("{some} and {last}").format(some=", ".join(letters[:-1]), last=letters[-1])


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
        currency = tr("Currency: {currency}").format(currency=entered.currency)
        facts.append(currency + (f" · {rate}" if rate else ""))
    plugs = (chargers or left).plugs
    unfit = "".join(p for p in plugs if not _fits(p, entered.plugs))
    if entered.plugs and unfit:
        kind = ngettext("Plugs: type {types}", "Plugs: types {types}", len(entered.plugs))
        need = ngettext("{unfit} needs an adapter", "{unfit} need an adapter", len(unfit))
        facts.append(
            kind.format(types=_letters(entered.plugs)) + "; " + need.format(unfit=_letters(unfit))
        )
    if entered.drives_on and left.drives_on and entered.drives_on != left.drives_on:
        facts.append(
            tr("Traffic drives on the left")
            if entered.drives_on == "left"
            else tr("Traffic drives on the right")
        )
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
