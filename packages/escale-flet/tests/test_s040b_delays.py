"""S040b — delays, platforms and cancellations from Transitous on the timeline."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import flet as ft
from pytest_bdd import given, scenarios, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.transitous import Live, Stop
from escale_core.trips import Trip, group
from escale_flet.testing import walk
from escale_flet.timeline import segment_ref, trip_view

scenarios("S040b.feature")

LEAVES = datetime.fromisoformat("2026-12-02T10:12:00+01:00")
ARRIVES = datetime.fromisoformat("2026-12-02T12:10:00+01:00")


def train() -> Trip:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6613",
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "departurePlatform": "4",
                "departureTime": LEAVES.isoformat(),
                "arrivalTime": ARRIVES.isoformat(),
            },
        },
        (),
    )
    assert r is not None
    [trip] = group([r])
    return trip


def view(trip: Trip, live: Live) -> ft.Control:
    ref = segment_ref(trip.reservations[0])
    return trip_view(trip, LEAVES - timedelta(hours=1), live={ref: live})


def tagged(control: ft.Control, key: str) -> list[Any]:
    return [c for c in walk(control) if isinstance(c.data, dict) and key in c.data]


@given("a tracked train due at 10:12", target_fixture="world")
def due() -> dict[str, Any]:
    return {"trip": train()}


@given("a tracked train", target_fixture="world")
def tracked() -> dict[str, Any]:
    return {"trip": train()}


@given("a tracked train booked from platform 4", target_fixture="world")
def platform_4() -> dict[str, Any]:
    return {"trip": train()}


@when("Transitous reports +15 min")
def late(world: dict[str, Any]) -> None:
    later = LEAVES + timedelta(minutes=15)
    world["view"] = view(world["trip"], Live(True, departure=Stop(LEAVES, later, "4")))


@when("the train is reported cancelled")
def cancelled(world: dict[str, Any]) -> None:
    world["view"] = view(world["trip"], Live(True, cancelled=True))


@when("Transitous gives platform 7")
def moved(world: dict[str, Any]) -> None:
    world["view"] = view(world["trip"], Live(True, departure=Stop(LEAVES, LEAVES, "7")))


@then("the card shows 10:12 struck through and 10:27")
def struck(world: dict[str, Any]) -> None:
    [scheduled] = tagged(world["view"], "scheduled")
    [expected] = tagged(world["view"], "expected")
    assert scheduled.value == "10:12"
    assert scheduled.style.decoration == ft.TextDecoration.LINE_THROUGH
    assert expected.value == "10:27" and expected.color == ft.Colors.ERROR


@then("the card switches to the disruption density, saying the operator cancelled it")
def disruption(world: dict[str, Any]) -> None:
    [card] = tagged(world["view"], "density")
    assert card.data["density"] == "disruption"
    texts = [c.value for c in walk(world["view"]) if isinstance(c, ft.Text)]
    assert "CANCELLED" in texts
    assert "Cancelled by the operator (Transitous)" in texts


@then("the card shows platform 7 as changed")
def platform(world: dict[str, Any]) -> None:
    [changed] = tagged(world["view"], "platform_changed")
    assert changed.data["platform_changed"] == "7"


# --- details ---


def test_on_time_shows_one_time() -> None:
    shown = view(train(), Live(True, departure=Stop(LEAVES, LEAVES, "4")))
    assert tagged(shown, "scheduled") == [] and tagged(shown, "platform_changed") == []


def test_without_live_data_nothing_changes() -> None:
    shown = trip_view(train(), LEAVES - timedelta(hours=1))
    assert tagged(shown, "expected") == []


def test_a_delay_at_arrival_too() -> None:
    later = ARRIVES + timedelta(minutes=20)
    shown = view(train(), Live(True, arrival=Stop(ARRIVES, later, None)))
    [expected] = tagged(shown, "expected")
    assert expected.value == "12:30"


def test_the_shell_shows_a_delay_on_the_current_trip(tmp_path: Any) -> None:
    """Through the shell: the live source on, Transitous says +15 min."""
    import asyncio
    from typing import cast

    from escale_core.settings import NetworkSources, SettingsFile
    from escale_core.sources import TRANSIT_LIVE
    from escale_core.store import InMemoryReservationStore
    from escale_flet.shell import WELCOMED, Shell
    from escale_flet.testing import FakePage

    class Late:
        async def live(self, r: Any) -> Live:
            return Live(True, departure=Stop(LEAVES, LEAVES + timedelta(minutes=15), "4"))

    settings = SettingsFile(tmp_path / "s.json")
    settings.save_option(WELCOMED, True)
    sources = NetworkSources(settings)
    sources.set(TRANSIT_LIVE, True)
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, list(train().reservations)))
    now = LEAVES - timedelta(hours=1)
    shell = Shell(store=store, clock=lambda: now, sources=sources, options=settings, live=Late())
    shell.mount(cast(ft.Page, FakePage(width=1000)))
    asyncio.run(shell.refresh())
    [expected] = tagged(shell.body, "expected")
    assert expected.value == "10:27"
    assert shell.live_due()  # leaves within the next hours: asked again periodically


def test_the_next_band_counts_down_to_the_expected_departure() -> None:
    later = LEAVES + timedelta(minutes=15)
    shown = view(train(), Live(True, departure=Stop(LEAVES, later, "4")))
    texts = [c.value for c in walk(shown) if isinstance(c, ft.Text)]
    assert "NEXT · leaves in 1 h 15" in texts  # not 1 h 00: the booked time


def test_a_late_train_is_followed_until_it_really_arrives(tmp_path: Any) -> None:
    """Fix (S038): "not over yet" counts from the expected arrival, not the booked one.
    50 min late, the train was dropped 30 min after its booked arrival, 20 min before
    it really arrived: its delay was no longer shown."""
    import asyncio
    from typing import cast

    from escale_core.settings import NetworkSources, SettingsFile
    from escale_core.sources import TRANSIT_LIVE
    from escale_core.store import InMemoryReservationStore
    from escale_flet.shell import WELCOMED, Shell
    from escale_flet.testing import FakePage

    late = timedelta(minutes=50)

    class Late:
        asked = 0

        async def live(self, r: Any) -> Live:
            Late.asked += 1
            return Live(
                True,
                departure=Stop(LEAVES, LEAVES + late, "4"),
                arrival=Stop(ARRIVES, ARRIVES + late, None),
            )

    settings = SettingsFile(tmp_path / "s.json")
    settings.save_option(WELCOMED, True)
    sources = NetworkSources(settings)
    sources.set(TRANSIT_LIVE, True)
    store = InMemoryReservationStore()
    back = reservation_from_jsonld(  # the trip goes on: it is still the current one
        {
            "@type": "TrainReservation",
            "reservationNumber": "T2",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6620",
                "departureStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "arrivalStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "departureTime": (LEAVES + timedelta(days=1)).isoformat(),
                "arrivalTime": (ARRIVES + timedelta(days=1)).isoformat(),
            },
        },
        (),
    )
    assert back is not None
    asyncio.run(store.add(None, [*train().reservations, back]))
    now = [ARRIVES - timedelta(minutes=30)]
    shell = Shell(store=store, clock=lambda: now[0], sources=sources, options=settings, live=Late())
    shell.mount(cast(ft.Page, FakePage(width=1000)))
    asyncio.run(shell.refresh())
    assert Late.asked == 2  # both trains
    now[0] = ARRIVES + timedelta(minutes=40)  # booked arrival + 40 min, 10 min before it
    asyncio.run(shell.refresh())
    assert Late.asked == 4  # still asked: it has not arrived
    [expected] = [e for e in tagged(shell.body, "expected") if e.value == "13:00"]
    assert expected is not None
