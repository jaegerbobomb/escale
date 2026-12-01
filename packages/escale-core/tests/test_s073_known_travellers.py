"""S073 — the travellers already on Escale's bookings, suggested and compared without
regard to case."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.editing import put_names
from escale_core.importer import reservation_from_jsonld
from escale_core.travellers import complete, known_travellers, same_people, suggest

scenarios("S073.feature")


def booking(ref: str, *people: str) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationNumber": ref,
            "underName": [{"@type": "Person", "name": p} for p in people],
            "reservationFor": {"@type": "Event", "name": ref, "startDate": "2026-12-12"},
        },
        (),
    )
    assert r is not None
    return r


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


@given('bookings for "Jane Doe" and "Alex Martin"')
def bookings(world: dict[str, Any]) -> None:
    world["known"] = known_travellers([booking("A", "Jane Doe"), booking("B", "Alex Martin")])


@when('"ja" is typed in the Travellers field of a new booking')
def typed(world: dict[str, Any]) -> None:
    world["shown"] = suggest("ja", world["known"])


@then('"Jane Doe" is suggested and "Alex Martin" is not')
def suggested(world: dict[str, Any]) -> None:
    assert world["shown"] == ["Jane Doe"]


@given('the Travellers field holds "Alex Martin, ja"')
def holds(world: dict[str, Any]) -> None:
    world["text"] = "Alex Martin, ja"


@when('the suggestion "Jane Doe" is clicked')
def clicked(world: dict[str, Any]) -> None:
    world["text"] = complete(world["text"], "Jane Doe")


@then('the field holds "Alex Martin, Jane Doe, "')
def completed(world: dict[str, Any]) -> None:
    assert world["text"] == "Alex Martin, Jane Doe, "


@given('"Jane Doe, jane doe" typed in the Travellers field')
def twice(world: dict[str, Any]) -> None:
    world["text"] = "Jane Doe, jane doe"


@when("the booking is saved")
def saved(world: dict[str, Any]) -> None:
    raw: dict[str, Any] = {}
    put_names(raw, world["text"])
    world["raw"] = raw


@then('it has one traveller, "Jane Doe"')
def one(world: dict[str, Any]) -> None:
    assert world["raw"]["underName"] == {"@type": "Person", "name": "Jane Doe"}


# --- details ---


def test_the_most_frequent_first_and_its_spelling() -> None:
    found = known_travellers(
        [
            booking("A", "Alex Martin"),
            booking("B", "jane doe", "Alex Martin"),
            booking("C", "Jane Doe"),
            booking("D", "Jane Doe"),
        ]
    )
    assert found == ["Jane Doe", "Alex Martin"]


def test_any_word_matches_and_the_typed_ones_are_left_out() -> None:
    known = ["Jane Doe", "Alex Martin", "Martine Dupont"]
    assert suggest("mart", known) == ["Alex Martin", "Martine Dupont"]
    assert suggest("Alex Martin, MART", known) == ["Martine Dupont"]
    assert suggest("", known, limit=2) == ["Jane Doe", "Alex Martin"]
    assert suggest("Jane Doe, ", known) == ["Alex Martin", "Martine Dupont"]


def test_completing_an_empty_field() -> None:
    assert complete("", "Jane Doe") == "Jane Doe, "


def test_the_same_people_whatever_the_case() -> None:
    assert same_people(["Jane Doe", "JANE DOE", " Alex "]) == ["Jane Doe", "Alex"]
