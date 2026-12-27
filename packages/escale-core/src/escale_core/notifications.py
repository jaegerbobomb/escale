"""What is worth a notification when a refresh finds a change (S041a).

A refresh of the live data (S040b) or of an updatable pass (S045a) may find a change.
Those worth telling become one ``Notice`` per segment, its lines one per change:

- a delay of ``DELAY`` or more, or one that moved by as much since it was told;
- a departure platform other than the one known before (the last live data, else the
  booked one);
- a cancellation by the operator;
- a gate, terminal, seat, boarding or departure time moved by a newer pass.

Who shows it is a ``Notifier`` (the port); the desktop's notification service is one
adapter (``adapters.freedesktop_notifier``), Android's will be another (S041c).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Protocol

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.pass_changes import changes
from escale_core.transitous import Live

DELAY = timedelta(minutes=5)
"""The smallest delay told, and the smallest move of a delay told again."""


@dataclass(frozen=True)
class Notice:
    key: str
    """The segment it is about (its reference or headline)."""
    title: str
    lines: tuple[str, ...]


class Notifier(Protocol):
    async def notify(self, notice: Notice) -> None:
        """Show ``notice``; never raises: a notification that cannot be shown is lost."""
        ...


def _booked_platform(r: ExtractedReservation) -> str | None:
    trip = r.raw.get("reservationFor")
    found: Any = trip.get("departurePlatform") if isinstance(trip, Mapping) else None
    return found.strip() if isinstance(found, str) and found.strip() else None


def _minutes(delay: timedelta | None) -> int:
    return int(delay.total_seconds() // 60) if delay is not None else 0


def live_news(r: ExtractedReservation, before: Live | None, after: Live) -> tuple[str, ...]:
    """What ``after`` tells that ``before`` (the last live data, if any) did not."""
    if not after.tracked:
        return ()
    if after.cancelled:
        return () if before is not None and before.cancelled else (tr("Cancelled by the operator"),)
    lines: list[str] = []
    leaves = after.departure
    if leaves is not None and leaves.platform:
        known = (
            before.departure.platform
            if before is not None and before.departure is not None and before.departure.platform
            else _booked_platform(r)
        )
        if known is not None and known != leaves.platform:
            lines.append(tr("Platform now {platform}").format(platform=leaves.platform))
        elif known is None:  # S092: a platform where there was none
            lines.append(tr("Leaves from platform {platform}").format(platform=leaves.platform))
    if leaves is not None and leaves.expected is not None:
        late = _minutes(leaves.delay)
        told = _minutes(before.departure.delay) if before and before.departure else 0
        step = _minutes(DELAY)
        if late >= step and abs(late - told) >= step:
            lines.append(
                tr("{late} min late: leaves at {time}").format(
                    late=late, time=f"{leaves.expected:%H:%M}"
                )
            )
    return tuple(lines)


def pass_news(old: ExtractedReservation, new: ExtractedReservation) -> tuple[str, ...]:
    """``Gate now K40``: what a newer pass moved."""
    return tuple(
        tr("{label} now {value}").format(label=tr(c.label), value=c.new)
        for c in changes(old.raw, new.raw)
    )
