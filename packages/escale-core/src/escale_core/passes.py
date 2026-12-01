"""Rail cards and other program memberships, kept on the device (S055a).

A card is schema.org ``ProgramMembership`` as KItinerary writes it (``programName``,
``membershipNumber``, ``member``, ``validFrom``, ``validUntil``, ``token``), kept whole
in its own JSON file, ``programs/<id>.json`` under the data folder, as KDE Itinerary keeps
each one in a file of its own (``custom/org.kde.itinerary/programs/<id>`` in its export).
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from escale_core.tickets import Barcode, parse_token

TYPE = "ProgramMembership"
_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
"""What an id may be: it names a file."""


def _date(value: object) -> datetime | None:
    from escale_core.importer import parse_datetime  # the importer imports this module

    return parse_datetime(value)


def _text(value: object) -> str | None:
    return value.strip() or None if isinstance(value, str) else None


@dataclass(frozen=True)
class Pass:
    id: str
    raw: Mapping[str, Any]
    """The JSON-LD, unchanged."""

    @property
    def name(self) -> str:
        return _text(self.raw.get("programName")) or "Card"

    @property
    def number(self) -> str | None:
        return _text(self.raw.get("membershipNumber"))

    @property
    def member(self) -> str | None:
        person = self.raw.get("member")
        return _text(person.get("name")) if isinstance(person, Mapping) else None

    @property
    def valid_from(self) -> datetime | None:
        return _date(self.raw.get("validFrom"))

    @property
    def valid_until(self) -> datetime | None:
        return _date(self.raw.get("validUntil"))

    @property
    def barcode(self) -> Barcode | None:
        token = self.raw.get("token")
        return parse_token(token) if isinstance(token, str) else None

    def expired(self, now: datetime) -> bool:
        until = self.valid_until
        return until is not None and until < now

    def same_card(self, other: Pass) -> bool:
        """The same program and number: a renewal replaces the old card."""
        return (
            self.number is not None
            and self.name.casefold() == other.name.casefold()
            and self.number == other.number
        )


def pass_from_jsonld(element: Mapping[str, Any], id: str | None = None) -> Pass | None:
    """A card from a JSON-LD element; ``None`` if it is not one, or names nothing."""
    if element.get("@type") != TYPE:
        return None
    if not any(_text(element.get(k)) for k in ("programName", "membershipNumber", "token")):
        return None
    chosen = id if id is not None and _ID.match(id) else str(uuid.uuid4())
    return Pass(chosen, dict(element))


class PassBook:
    """The cards on this device: one JSON file each, in ``<data_dir>/programs``."""

    def __init__(self, data_dir: Path) -> None:
        self._folder = data_dir / "programs"

    def _path(self, pass_id: str) -> Path:
        return self._folder / f"{pass_id}.json"

    def all(self, now: datetime | None = None) -> list[Pass]:
        """Valid cards first (all when ``now`` is not given), then by name."""
        found: list[Pass] = []
        for path in sorted(self._folder.glob("*.json")) if self._folder.is_dir() else ():
            try:
                element = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            card = pass_from_jsonld(element, path.stem) if isinstance(element, dict) else None
            if card is not None and card.id == path.stem:
                found.append(card)
        return sorted(
            found, key=lambda p: (now is not None and p.expired(now), p.name.casefold(), p.id)
        )

    def add(self, card: Pass) -> Pass:
        """Keep ``card``; the same card already here keeps its id and is replaced."""
        kept = next((p for p in self.all() if p.id == card.id or p.same_card(card)), None)
        if kept is not None:
            card = Pass(kept.id, card.raw)
        self.write(card)
        return card

    def remove(self, pass_id: str) -> None:
        self._path(pass_id).unlink(missing_ok=True)

    def write(self, card: Pass) -> None:
        """Keep ``card`` under its own id, as it is: a copy from the server (S055b)."""
        self._folder.mkdir(parents=True, exist_ok=True)
        path = self._path(card.id)
        partial = path.with_suffix(".part")
        partial.write_text(json.dumps(dict(card.raw), indent=2, ensure_ascii=False))
        partial.replace(path)

    @property
    def _state(self) -> Path:
        return self._folder.parent / "programs-synced.json"

    def synced(self) -> dict[str, str]:
        """Id -> fingerprint of each card as it was on the server after the last sync
        run (S055b); empty before the first one."""
        try:
            found = json.loads(self._state.read_text())
        except (OSError, ValueError):
            return {}
        if not isinstance(found, dict):
            return {}
        return {k: v for k, v in found.items() if isinstance(k, str) and isinstance(v, str)}

    def save_synced(self, state: Mapping[str, str]) -> None:
        self._state.parent.mkdir(parents=True, exist_ok=True)
        partial = self._state.with_suffix(".part")
        partial.write_text(json.dumps(dict(state), indent=2, sort_keys=True))
        partial.replace(self._state)
