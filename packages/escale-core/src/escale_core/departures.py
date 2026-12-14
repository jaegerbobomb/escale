"""The next departures from a train's or bus's station (S086), behind a port.

As the journey planner (ADR-0014), nothing here knows a provider: a ``DepartureBoard``
answers a ``BoardQuery``; ``adapters.transitous_board`` is the one Escale uses. The board
is asked only while the user's source is on, the same question within a while gets the
same answer, and its questions count in the planner's budget (``Limited.take``): both
ask the same provider.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Protocol

from escale_core.connections import (
    _ENDS,
    Cached,
    Gated,
    JourneyPlanner,
    Limited,
    Mode,
    Place,
    PlannerBusy,
    PlannerError,
    PlannerOff,
    Reason,
    _place,
)
from escale_core.extraction import ExtractedReservation
from escale_core.importer import parse_datetime


@dataclass(frozen=True)
class Departure:
    line: str
    """As the operator shows it: "TGV INOUI 6613", "A"."""
    direction: str | None
    scheduled: datetime
    expected: datetime | None
    platform: str | None
    cancelled: bool = False


@dataclass(frozen=True)
class BoardQuery:
    station: Place
    after: datetime
    modes: frozenset[Mode]


class DepartureBoard(Protocol):
    async def departures(self, query: BoardQuery) -> list[Departure]:
        """The departures answering ``query``; raises a ``PlannerError`` when none came."""
        ...


@dataclass(frozen=True)
class Board:
    departures: tuple[Departure, ...] = ()
    reason: Reason | None = None
    """Why nothing was asked or answered; ``None`` with no departure: none was found."""


def board_query(r: ExtractedReservation, now: datetime) -> BoardQuery | None:
    """The question for ``r``'s departure station, from its booked time or from now if
    that is past; ``None`` for anything but a train or a bus, or one without a station."""
    ends = _ENDS.get(r.type)
    trip = r.raw.get("reservationFor")
    if ends is None or not isinstance(trip, Mapping):
        return None
    station = _place(trip.get(ends[0]))
    if station is None:
        return None
    booked: Any = trip.get("departureTime")
    leaves = parse_datetime(booked) if isinstance(booked, str) else None
    now = now.replace(second=0, microsecond=0)  # the same question within a minute
    after = max(leaves, now) if leaves is not None else now
    return BoardQuery(station, after, frozenset({ends[2]}))


async def board(
    r: ExtractedReservation, source: DepartureBoard, now: datetime, at_most: int = 12
) -> Board:
    """The next departures from ``r``'s station from the question's time, the earliest
    first."""
    query = board_query(r, now)
    if query is None:
        return Board(reason="not a train")
    try:
        found = await source.departures(query)
    except PlannerOff:
        return Board(reason="off")
    except PlannerBusy:
        return Board(reason="busy")
    except PlannerError:
        return Board(reason="offline")
    # a provider may answer from a little earlier; a late train still to leave stays
    kept = [d for d in found if (d.expected or d.scheduled) >= query.after]
    kept.sort(key=lambda d: d.scheduled)
    return Board(tuple(kept[:at_most]))


@dataclass
class GuardedBoard:
    """``inner`` as the app asks it: nothing while ``allowed()`` is false, a recent
    answer again, and each question counted in ``limit``."""

    inner: DepartureBoard
    allowed: Callable[[], bool]
    clock: Callable[[], datetime]
    limit: Limited
    keep: timedelta = timedelta(minutes=2)
    _answers: dict[BoardQuery, tuple[datetime, list[Departure]]] = field(default_factory=dict)

    async def departures(self, query: BoardQuery) -> list[Departure]:
        if not self.allowed():
            raise PlannerOff
        now = self.clock()
        kept = self._answers.get(query)
        if kept is not None and now - kept[0] < self.keep:
            return list(kept[1])
        self.limit.take()
        found = await self.inner.departures(query)
        self._answers = {q: a for q, a in self._answers.items() if now - a[0] < self.keep}
        self._answers[query] = (now, list(found))
        return found


def guarded_pair(
    planner: JourneyPlanner,
    departures: DepartureBoard,
    allowed: Callable[[], bool],
    clock: Callable[[], datetime],
) -> tuple[JourneyPlanner, DepartureBoard]:
    """The planner and the board of one provider, as ``connections.guarded`` makes the
    planner, sharing one budget of questions a minute."""
    limited = Limited(planner, clock)
    return Gated(Cached(limited, clock), allowed), GuardedBoard(departures, allowed, clock, limited)
