"""Alternative connections for a train or a bus (S042a), behind a port (ADR-0014).

Nothing here knows a provider. A ``JourneyPlanner`` answers a ``Query`` with
``Journey``s; ``adapters.transitous_planner`` is the one Escale uses today. What keeps
the providers' terms and the user's choice is composed around any of them:

- ``Gated`` asks nothing while the user's source is off (S039);
- ``Cached`` answers the same question again for a while;
- ``Limited`` refuses more than a few questions a minute, before asking;
- ``Fallback`` asks the next provider when one is down or busy.

``alternatives`` is the use case: the booking's question, the answer without cancelled
or earlier journeys, or why there is none.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Literal, Protocol

from escale_core.extraction import ExtractedReservation
from escale_core.geo import coordinates
from escale_core.importer import parse_datetime

Mode = Literal["train", "bus", "local"]
"""``local``: the town's transport, metro, tram, bus and local trains (S043d)."""
Reason = Literal["not a train", "off", "busy", "offline"]

_ENDS: dict[str, tuple[str, str, Mode]] = {
    "TrainReservation": ("departureStation", "arrivalStation", "train"),
    "BusReservation": ("departureBusStop", "arrivalBusStop", "bus"),
}
"""Booking type -> (departure key, arrival key, mode)."""


class PlannerError(Exception):
    """A planner gave no answer."""


class PlannerOff(PlannerError):
    """The user has not turned the provider's source on: nothing was asked."""


class PlannerBusy(PlannerError):
    """Too many questions in a short time, ours or the provider's count."""


class PlannerUnreachable(PlannerError):
    """No network, or an answer that could not be read."""


@dataclass(frozen=True)
class Place:
    """Where a journey starts or ends: a station's name, and its point when known."""

    name: str
    point: tuple[float, float] | None = None


@dataclass(frozen=True)
class Query:
    origin: Place
    destination: Place
    after: datetime
    """Journeys leaving from then on; arriving by then with ``arrive_by`` (S043d)."""
    modes: frozenset[Mode]
    arrive_by: bool = False


@dataclass(frozen=True)
class Stop:
    name: str
    at: datetime
    """When the vehicle leaves or arrives, real time when the provider has it."""


@dataclass(frozen=True)
class Ride:
    """One train or bus of a journey; with the ``local`` mode, a walk too (S043d)."""

    mode: Mode | Literal["walk", "other"]
    name: str
    """As the operator shows it, with its number: "TGV INOUI 6607"."""
    origin: Stop
    destination: Stop
    cancelled: bool = False
    kind: str = ""
    """For the town's transport (S043d): ``metro``, ``tram``, ``bus``, ``ferry`` or
    ``train``; empty otherwise."""


@dataclass(frozen=True)
class Journey:
    rides: tuple[Ride, ...]

    @property
    def departure(self) -> datetime:
        return self.rides[0].origin.at

    @property
    def arrival(self) -> datetime:
        return self.rides[-1].destination.at

    @property
    def duration(self) -> timedelta:
        return self.arrival - self.departure

    @property
    def changes(self) -> int:
        return len(self.rides) - 1

    @property
    def cancelled(self) -> bool:
        return any(r.cancelled for r in self.rides)


class JourneyPlanner(Protocol):
    async def plan(self, query: Query) -> list[Journey]:
        """The journeys answering ``query``; raises a ``PlannerError`` when none came."""
        ...


@dataclass(frozen=True)
class Alternatives:
    journeys: tuple[Journey, ...] = ()
    reason: Reason | None = None
    """Why nothing was asked or answered; ``None`` with no journey: none was found."""


def _place(station: object) -> Place | None:
    if not isinstance(station, Mapping):
        return None
    name = station.get("name")
    if not isinstance(name, str) or not name.strip():
        return None
    return Place(name.strip(), coordinates(station))


def query_for(r: ExtractedReservation, now: datetime) -> Query | None:
    """The question for ``r``'s journey, leaving from its booked time or from now if
    that is past; ``None`` for anything but a train or a bus, or one without places."""
    ends = _ENDS.get(r.type)
    trip = r.raw.get("reservationFor")
    if ends is None or not isinstance(trip, Mapping):
        return None
    origin, destination = _place(trip.get(ends[0])), _place(trip.get(ends[1]))
    if origin is None or destination is None:
        return None
    booked: Any = trip.get("departureTime")
    leaves = parse_datetime(booked) if isinstance(booked, str) else None
    now = now.replace(second=0, microsecond=0)  # the same question within a minute
    after = max(leaves, now) if leaves is not None else now
    return Query(origin, destination, after, frozenset({ends[2]}))


async def alternatives(
    r: ExtractedReservation, planner: JourneyPlanner, now: datetime, at_most: int = 8
) -> Alternatives:
    """Other ways to make ``r``'s journey: neither cancelled nor leaving before the
    question's time, the earliest first."""
    query = query_for(r, now)
    if query is None:
        return Alternatives(reason="not a train")
    try:
        found = await planner.plan(query)
    except PlannerOff:
        return Alternatives(reason="off")
    except PlannerBusy:
        return Alternatives(reason="busy")
    except PlannerError:
        return Alternatives(reason="offline")
    kept = sorted(
        (j for j in found if j.rides and not j.cancelled and j.departure >= query.after),
        key=lambda j: (j.departure, j.arrival),
    )
    return Alternatives(tuple(kept[:at_most]))


# --- composed around any provider ---


@dataclass
class Gated:
    """Asks ``inner`` only while ``allowed()``, the user's choice for its source."""

    inner: JourneyPlanner
    allowed: Callable[[], bool]

    async def plan(self, query: Query) -> list[Journey]:
        if not self.allowed():
            raise PlannerOff
        return await self.inner.plan(query)


@dataclass
class Cached:
    """The same question within ``keep`` gets the same answer, without asking again."""

    inner: JourneyPlanner
    clock: Callable[[], datetime]
    keep: timedelta = timedelta(minutes=2)
    _answers: dict[Query, tuple[datetime, list[Journey]]] = field(default_factory=dict)

    async def plan(self, query: Query) -> list[Journey]:
        now = self.clock()
        kept = self._answers.get(query)
        if kept is not None and now - kept[0] < self.keep:
            return list(kept[1])
        found = await self.inner.plan(query)
        self._answers = {q: a for q, a in self._answers.items() if now - a[0] < self.keep}
        self._answers[query] = (now, list(found))
        return found


@dataclass
class Limited:
    """At most ``at_most`` questions to ``inner`` per ``per``; more are refused
    (``PlannerBusy``) before anything is asked."""

    inner: JourneyPlanner
    clock: Callable[[], datetime]
    at_most: int = 6
    per: timedelta = timedelta(minutes=1)
    _asked: deque[datetime] = field(default_factory=deque)

    def take(self) -> None:
        """Count one question, or refuse it (``PlannerBusy``): the departures' board
        (S086) asks the same provider within the same budget."""
        now = self.clock()
        while self._asked and now - self._asked[0] >= self.per:
            self._asked.popleft()
        if len(self._asked) >= self.at_most:
            raise PlannerBusy
        self._asked.append(now)

    async def plan(self, query: Query) -> list[Journey]:
        self.take()
        return await self.inner.plan(query)


class Fallback:
    """The first provider that answers; the next is asked when one is off, busy or
    down. The last failure is raised when none answers."""

    def __init__(self, *planners: JourneyPlanner) -> None:
        self.planners: Sequence[JourneyPlanner] = planners

    async def plan(self, query: Query) -> list[Journey]:
        failure: PlannerError = PlannerUnreachable()
        for planner in self.planners:
            try:
                return await planner.plan(query)
            except PlannerError as error:
                failure = error
        raise failure


def guarded(
    planner: JourneyPlanner,
    allowed: Callable[[], bool],
    clock: Callable[[], datetime],
) -> JourneyPlanner:
    """``planner`` as the app asks it (ADR-0014): nothing while its source is off, a
    recent answer again from the cache, and few requests a minute. The cache is outside
    the limit, so an answer from it costs no request."""
    return Gated(Cached(Limited(planner, clock), clock), allowed)
