"""S072 — a stay is its check-in card and a check-out element; NEXT moves through the
stay's days."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.trips import group
from escale_flet.testing import texts, walk
from escale_flet.timeline import elements, trip_view

scenarios("S072.feature")


def booking(element: dict[str, Any]) -> Any:
    r = reservation_from_jsonld(element, ())
    assert r is not None
    return r


STAY = booking(
    {
        "@type": "LodgingReservation",
        "reservationNumber": "H1",
        "reservationFor": {
            "@type": "LodgingBusiness",
            "name": "Hôtel du Nord",
            "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
        },
        "checkinTime": "2026-12-10T15:00:00+01:00",
        "checkoutTime": "2026-12-17T11:00:00+01:00",
    }
)
MUSEUM = booking(
    {
        "@type": "EventReservation",
        "reservationNumber": "E1",
        "reservationFor": {
            "@type": "Event",
            "name": "Musée d'Orsay",
            "startDate": "2026-12-12T10:00:00+01:00",
        },
    }
)


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


@given("a stay from 10 to 17 December and a museum visit on 12 December")
def stay(world: dict[str, Any]) -> None:
    [world["trip"]] = group([STAY, MUSEUM])


@when(parsers.parse("it is {day:d} December at {hour:d}:00"))
def at(world: dict[str, Any], day: int, hour: int) -> None:
    now = datetime.fromisoformat(f"2026-12-{day:02d}T{hour:02d}:00:00+01:00")
    world["view"] = trip_view(world["trip"], now)


def cards(world: dict[str, Any]) -> list[Any]:
    return [c for c in walk(world["view"]) if isinstance(c.data, dict) and "segment" in c.data]


def next_card(world: dict[str, Any]) -> Any:
    [found] = [c for c in cards(world) if c.data["next"]]
    return found


def band(world: dict[str, Any]) -> str:
    return next(t for t in texts(next_card(world)) if t.startswith("NEXT"))


@then("the museum visit is next")
def museum_next(world: dict[str, Any]) -> None:
    assert next_card(world).data["segment"] == "E1"


@then("the timeline shows the stay, the museum visit, then the check-out")
def order(world: dict[str, Any]) -> None:
    assert [c.data["segment"] for c in cards(world)] == ["H1", "E1", "H1#checkout"]


@then(parsers.parse('the stay is next and its band says "{text}"'))
def stay_next(world: dict[str, Any], text: str) -> None:
    assert next_card(world).data["segment"] == "H1"
    assert band(world) == f"NEXT · {text}"


@then(parsers.parse('the check-out is next and its band says "{text}"'))
def checkout_next(world: dict[str, Any], text: str) -> None:
    assert next_card(world).data["segment"] == "H1#checkout"
    assert band(world) == f"NEXT · {text}"
    assert "Check-out · Hôtel du Nord" in texts(next_card(world))


# --- details ---


def test_during_the_stay_its_card_stays_detailed() -> None:
    [trip] = group([STAY, MUSEUM])
    view = trip_view(trip, datetime.fromisoformat("2026-12-12T09:00:00+01:00"))
    [card] = [c for c in walk(view) if isinstance(c.data, dict) and c.data.get("segment") == "H1"]
    assert card.data["density"] == "detailed"


def test_a_stay_with_one_time_stays_one_element() -> None:
    only = booking(
        {
            "@type": "LodgingReservation",
            "reservationNumber": "H2",
            "reservationFor": {"@type": "LodgingBusiness", "name": "Gîte"},
            "checkinTime": "2026-12-10T15:00:00+01:00",
        }
    )
    [trip] = group([only])
    assert elements(trip) == [(only, None)]
