"""What a newer version of a booking's pass changed, until the user has seen it (S045b).

When a newer pass updates a booking (S045a fetching it, or the user importing it,
S076a), the fields that moved (gate, terminal, seat, boarding and departure times) are
kept with their old value, the issuer's name and the time of the update. They are kept
on this device only, in a small JSON file, until the user opens the booking's detail.
A booking is named by its reference (``key``), which a newer pass does not change.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from escale_core.extraction import ExtractedReservation
from escale_core.importer import parse_datetime
from escale_core.pkpass import read_pass

FIELDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Gate", ("reservationFor", "departureGate")),
    ("Terminal", ("reservationFor", "departureTerminal")),
    ("Seat", ("reservedTicket", "ticketedSeat", "seatNumber")),
    ("Boarding", ("reservationFor", "boardingTime")),
    ("Departure", ("reservationFor", "departureTime")),
)
"""What a newer pass may move, by the label it is shown under, and where it is."""
_TIMES = {"Boarding", "Departure"}


@dataclass(frozen=True)
class Changed:
    label: str
    old: str
    new: str

    def text(self) -> str:
        """``Gate K32 → K40``."""
        return f"{self.label} {self.old} → {self.new}"


@dataclass(frozen=True)
class PassChange:
    changes: tuple[Changed, ...]
    issuer: str | None
    at: datetime


def _value(raw: Mapping[str, Any], path: tuple[str, ...], label: str) -> str | None:
    found: Any = raw
    for key in path:
        found = found.get(key) if isinstance(found, Mapping) else None
    if isinstance(found, (int, float)) and not isinstance(found, bool):
        found = str(found)
    if not isinstance(found, str) or not found.strip():
        return None
    if label in _TIMES:
        moment = parse_datetime(found)
        return f"{moment:%H:%M}" if moment is not None else found.strip()
    return found.strip()


def changes(old: Mapping[str, Any], new: Mapping[str, Any]) -> tuple[Changed, ...]:
    """The fields of ``FIELDS`` whose value moved from ``old`` to ``new``; a value that
    appears or goes is not a move."""
    found = []
    for label, path in FIELDS:
        before, after = _value(old, path, label), _value(new, path, label)
        if before is not None and after is not None and before != after:
            found.append(Changed(label, before, after))
    return tuple(found)


def key(r: ExtractedReservation) -> str:
    return r.reference or f"{r.type}|{r.departure.time if r.departure else ''}"


class PassChanges:
    """The changes not seen yet, by booking; kept in ``path`` (``None``: in memory)."""

    def __init__(self, path: Path | None, clock: Callable[[], datetime]) -> None:
        self._path = path
        self._clock = clock
        self._found: dict[str, PassChange] = self._read()

    def _read(self) -> dict[str, PassChange]:
        if self._path is None or not self._path.is_file():
            return {}
        try:
            saved = json.loads(self._path.read_text())
            return {
                k: PassChange(
                    tuple(Changed(*c) for c in v["changes"]),
                    v.get("issuer"),
                    datetime.fromisoformat(v["at"]),
                )
                for k, v in saved.items()
            }
        except (OSError, ValueError, KeyError, TypeError):
            return {}

    def _write(self) -> None:
        if self._path is None:
            return
        saved = {
            k: {
                "changes": [[c.label, c.old, c.new] for c in v.changes],
                "issuer": v.issuer,
                "at": v.at.isoformat(),
            }
            for k, v in self._found.items()
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        part = self._path.with_suffix(".part")
        part.write_text(json.dumps(saved))
        part.replace(self._path)

    def renewed(
        self, old: ExtractedReservation, new: ExtractedReservation, source: Path | None
    ) -> None:
        """``old`` became ``new`` with a newer pass (``source``: its file). Changes not
        seen yet are kept with their first old value: K32 → K40 → K45 shows K32 → K45."""
        moved = {c.label: c for c in changes(old.raw, new.raw)}
        if not moved:
            return
        before = self._found.pop(key(old), None)
        if before is not None:
            for c in before.changes:
                now = moved.get(c.label)
                if now is not None:
                    moved[c.label] = Changed(c.label, c.old, now.new)
                elif _value(new.raw, dict(FIELDS)[c.label], c.label) != c.old:
                    moved[c.label] = c
        kept = tuple(c for c in moved.values() if c.old != c.new)
        found = read_pass(source) if source is not None else None
        issuer = found.get("organizationName") if found is not None else None
        if kept:
            issuer = issuer.strip() if isinstance(issuer, str) and issuer.strip() else None
            self._found[key(new)] = PassChange(kept, issuer, self._clock())
        self._write()

    def of(self, r: ExtractedReservation) -> PassChange | None:
        return self._found.get(key(r))

    def all(self) -> Mapping[str, PassChange]:
        return dict(self._found)

    def seen(self, r: ExtractedReservation) -> None:
        """The user opened the booking's detail: its changes are no longer marked."""
        if self._found.pop(key(r), None) is not None:
            self._write()
