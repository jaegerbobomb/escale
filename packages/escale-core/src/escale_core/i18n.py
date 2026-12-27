"""Dates as the user's language writes them (S094a, ADR-0017).

Every date the user reads is written here, with Babel's CLDR data (BSD-3-Clause): the
names of days and months, their order and abbreviations. British English for now; S094c
chooses the system's language. Times stay ``13:00`` (24-hour, as English and French
write them); the texts around the dates come with S094b.

A date with its year and a range are put together here rather than taken whole from
CLDR, whose British forms differ slightly ("Wed, 8 Jul 2026", "8 – 10 Jul 2026") from
what Escale showed before; English and French read the same either way.
"""

from __future__ import annotations

from datetime import date, datetime

from babel.dates import format_skeleton

LANGUAGE = "en_GB"
"""The language dates are written in, until S094c reads the system's."""


def _skeleton(pattern: str, moment: date, language: str | None) -> str:
    return format_skeleton(pattern, moment, locale=language or LANGUAGE)


def day(moment: date, language: str | None = None) -> str:
    """``Wed 8 Jul``; ``mer. 8 juil.`` in French."""
    return _skeleton("MMMEd", moment, language)


def long_day(moment: date, language: str | None = None) -> str:
    """``Wed 8 Jul 2026``."""
    return f"{day(moment, language)} {moment.year}"


def day_long_month(moment: date, language: str | None = None) -> str:
    """``Wed 8 July``: a stay's arrival and departure."""
    return _skeleton("MMMMEd", moment, language)


def day_month(moment: date, language: str | None = None) -> str:
    """``8 Jul``."""
    return _skeleton("MMMd", moment, language)


def full_date(moment: date, language: str | None = None) -> str:
    """``8 Jul 2026``."""
    return _skeleton("yMMMd", moment, language)


def date_range(start: date, end: date, language: str | None = None) -> str:
    """``8–10 Jul 2026``, ``30 Jun – 2 Jul 2026``, ``8 Jul 2026``."""
    first = start.date() if isinstance(start, datetime) else start
    last = end.date() if isinstance(end, datetime) else end
    if first == last:
        return full_date(start, language)
    if (first.month, first.year) == (last.month, last.year):
        return f"{first.day}–{full_date(end, language)}"
    return f"{day_month(start, language)} – {full_date(end, language)}"
