"""S036d — a trip deleted here, and from the calendar at the next sync."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.nextcloud import Problem
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.store import InMemoryReservationStore, ReservationStore
from escale_core.sync import Sync
from escale_core.trip_changes import delete_trip
from escale_core.trips import group

scenarios("S036d.feature")


def stay(ref: str, start: str, end: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {ref}",
                "address": {"@type": "PostalAddress", "addressLocality": "Lyon"},
            },
            "checkinTime": f"2027-07-{start}T15:00:00+02:00",
            "checkoutTime": f"2027-07-{end}T11:00:00+02:00",
        },
        (),
    )
    assert r is not None
    return r


H1, H2 = stay("H1", "03", "05"), stay("H2", "05", "07")


def refs(store: ReservationStore) -> list[str]:
    return sorted(r.reference or "" for r in asyncio.run(store.reservations()))


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    server = FakeNextcloud(["Personal"])

    def device(name: str) -> tuple[InMemoryReservationStore, Sync]:
        account = Account(
            SettingsFile(tmp_path / f"{name}.json"), MemoryPasswords(True), lambda *_: server
        )
        assert asyncio.run(account.connect("cloud.example.org", "jane", "pw"))
        asyncio.run(account.choose(account.calendars[0]))
        store = InMemoryReservationStore()
        return store, Sync(store, account)

    return {"server": server, "a": device("a"), "b": device("b")}


def events(world: dict[str, Any]) -> int:
    server: FakeNextcloud = world["server"]
    return sum(len(e) for e in server.events.values())


@given("a trip with two bookings")
def two_bookings(world: dict[str, Any]) -> None:
    store, sync = world["a"]
    asyncio.run(store.add(None, [H1, H2]))
    asyncio.run(sync.run())
    asyncio.run(world["b"][1].run())
    assert refs(world["b"][0]) == ["H1", "H2"] and events(world) == 2


@when("the user deletes the trip and confirms")
def delete(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    [trip] = group(asyncio.run(store.reservations()))
    asyncio.run(delete_trip(store, trip))


@then("the trip and its bookings are gone, on every device after sync")
def gone(world: dict[str, Any]) -> None:
    store, sync = world["a"]
    assert refs(store) == []
    report = asyncio.run(sync.run())
    assert report.problem is None and events(world) == 0
    assert asyncio.run(store.doomed_events()) == {}
    asyncio.run(world["b"][1].run())
    assert refs(world["b"][0]) == []


# --- details ---


def test_a_trip_changed_elsewhere_comes_back(world: dict[str, Any]) -> None:
    two_bookings(world)
    delete(world)
    world["server"].touch_all()  # edited on another device before this one synced
    store, sync = world["a"]
    asyncio.run(sync.run())
    assert refs(store) == ["H1", "H2"] and events(world) == 2
    assert asyncio.run(store.doomed_events()) == {}


def test_a_refused_delete_waits_for_the_next_sync(world: dict[str, Any]) -> None:
    two_bookings(world)
    delete(world)
    world["server"].refused.add("KIT-")
    store, sync = world["a"]
    report = asyncio.run(sync.run())
    assert report.problem is Problem.REFUSED_CHANGE and "DELETE" in (report.detail or "")
    assert len(asyncio.run(store.doomed_events())) == 2
    world["server"].refused.clear()
    asyncio.run(sync.run())
    assert events(world) == 0 and asyncio.run(store.doomed_events()) == {}


def test_a_booking_never_synced_leaves_nothing_to_delete() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [H1]))
    asyncio.run(store.delete([H1]))
    assert asyncio.run(store.reservations()) == () and asyncio.run(store.doomed_events()) == {}


@pytest.mark.parametrize("kind", ["memory", "sqlite"])
def test_an_event_keeping_other_bookings_is_written_again(tmp_path: Path, kind: str) -> None:
    store: ReservationStore = (
        SqliteReservationStore(tmp_path / "data")
        if kind == "sqlite"
        else InMemoryReservationStore()
    )
    asyncio.run(store.received("KIT-1", "https://x/KIT-1.ics", '"1"', [H1, H2]))
    asyncio.run(store.delete([H1]))
    assert asyncio.run(store.doomed_events()) == {}
    [out] = asyncio.run(store.unsent())
    assert out.uid == "KIT-1" and [r.reference for r in out.batch] == ["H2"]
    asyncio.run(store.delete([H2]))
    assert asyncio.run(store.doomed_events()) == {"https://x/KIT-1.ics": '"1"'}
    asyncio.run(store.event_deleted("https://x/KIT-1.ics"))
    assert asyncio.run(store.doomed_events()) == {}
    if kind == "sqlite":
        assert SqliteReservationStore(tmp_path / "data")  # the table exists on reopening
