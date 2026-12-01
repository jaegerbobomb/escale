"""The travellers already on Escale's bookings (S073): suggested when a booking is typed
by hand, and compared without regard to case ("jane doe" is "Jane Doe")."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from escale_core.extraction import ExtractedReservation

LIMIT = 5
"""How many names are suggested at once."""


def _people(r: ExtractedReservation) -> list[str]:
    under: Any = r.raw.get("underName")
    found = under if isinstance(under, list) else [under]
    return [
        p["name"].strip()
        for p in found
        if isinstance(p, Mapping) and isinstance(p.get("name"), str) and p["name"].strip()
    ]


def same_people(names: Iterable[str]) -> list[str]:
    """``names`` without blanks and without repeats, case aside; the first spelling stays."""
    kept: dict[str, str] = {}
    for name in names:
        name = name.strip()
        if name:
            kept.setdefault(name.casefold(), name)
    return list(kept.values())


def known_travellers(reservations: Iterable[ExtractedReservation]) -> list[str]:
    """Everyone on ``reservations``, the most frequent first, each under the spelling
    found most often."""
    people = Counter[str]()
    spellings: dict[str, Counter[str]] = {}
    order: dict[str, int] = {}
    for r in reservations:
        for name in _people(r):
            key = name.casefold()
            people[key] += 1
            spellings.setdefault(key, Counter())[name] += 1
            order.setdefault(key, len(order))
    ranked = sorted(people, key=lambda k: (-people[k], order[k]))
    return [spellings[k].most_common(1)[0][0] for k in ranked]


def _typed(text: str) -> tuple[list[str], str]:
    """The names already in the field, and the one being typed after the last comma."""
    *done, fragment = text.split(",")
    return [n.strip() for n in done if n.strip()], fragment.strip()


def suggest(text: str, known: Sequence[str], limit: int = LIMIT) -> list[str]:
    """The known names starting (any of their words) with what is being typed, without
    those already in the field; case aside."""
    done, fragment = _typed(text)
    taken = {n.casefold() for n in done}
    wanted = fragment.casefold()
    found = [
        name
        for name in known
        if name.casefold() not in taken
        and (
            not wanted
            or name.casefold().startswith(wanted)
            or any(word.startswith(wanted) for word in name.casefold().split())
        )
    ]
    return found[:limit]


def complete(text: str, name: str) -> str:
    """``text`` with ``name`` in place of the name being typed, ready for the next one."""
    done, _ = _typed(text)
    return ", ".join([*done, name]) + ", "
