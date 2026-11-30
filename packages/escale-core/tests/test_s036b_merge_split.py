"""S036b — trips merged or split by hand: a trip id per booking, synced in
X-ESCALE-TRIP, followed by the grouping before its own rules."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import icalendar
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import ExtractedReservation
from escale_core.ical_mapping import entries_in, new_entry, to_ics
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.store import InMemoryReservationStore, ReservationStore
from escale_core.sync import Sync
from escale_core.trip_changes import merge_trips, split_trip
from escale_core.trips import Trip, group

scenarios("S036b.feature")


def train(ref: str, day: str, origin: str, to: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": {"@type": "TrainStation", "name": origin},
                "arrivalStation": {"@type": "TrainStation", "name": to},
                "departureTime": f"2027-07-{day}T08:00:00+02:00",
                "arrivalTime": f"2027-07-{day}T10:00:00+02:00",
            },
        },
        (),
    )
    assert r is not None
    return r


def stay(ref: str, town: str, start: str, end: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {ref}",
                "address": {"@type": "PostalAddress", "addressLocality": town},
            },
            "checkinTime": f"2027-07-{start}T15:00:00+02:00",
            "checkoutTime": f"2027-07-{end}T11:00:00+02:00",
        },
        (),
    )
    assert r is not None
    return r


OUT = train("OUT", "03", "Paris", "Lyon")
BACK = train("BACK", "17", "Lyon", "Paris")


async def trips_of(store: ReservationStore) -> list[Trip]:
    return group(await store.reservations(), await store.trip_names(), await store.trip_ids())


def refs(trips: list[Trip]) -> list[list[str]]:
    return [[r.reference or "" for r in t.reservations] for t in trips]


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

    return {"a": device("a"), "b": device("b")}


@given("a trip with an outbound and a return two weeks later")
def outbound_and_return(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    asyncio.run(store.add(None, [OUT, BACK]))
    assert refs(asyncio.run(trips_of(store))) == [["OUT", "BACK"]]


@when("the user splits before the return")
def split(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    [trip] = asyncio.run(trips_of(store))
    asyncio.run(split_trip(store, trip, BACK))


@then("there are two trips, and a new import does not merge them back")
def two_trips(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    assert refs(asyncio.run(trips_of(store))) == [["OUT"], ["BACK"]]
    asyncio.run(store.add(None, [stay("H1", "Lyon", "03", "05")]))
    assert refs(asyncio.run(trips_of(store))) == [["OUT", "H1"], ["BACK"]]


@given("two trips a week apart")
def a_week_apart(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    asyncio.run(store.add(None, [stay("L1", "Lyon", "03", "05"), stay("A1", "Annecy", "12", "14")]))
    assert refs(asyncio.run(trips_of(store))) == [["L1"], ["A1"]]


@when("the user merges the first with the next")
def merge(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    first, second = asyncio.run(trips_of(store))
    asyncio.run(merge_trips(store, first, second))


@then("there is one trip")
def one_trip(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    assert refs(asyncio.run(trips_of(store))) == [["L1", "A1"]]


@given("two trips merged on a device")
def merged_on_a(world: dict[str, Any]) -> None:
    a_week_apart(world)
    merge(world)
    _, sync = world["a"]
    asyncio.run(sync.run())


@when("another device syncs")
def b_syncs(world: dict[str, Any]) -> None:
    _, sync = world["b"]
    asyncio.run(sync.run())


@then("it shows one trip too")
def one_trip_on_b(world: dict[str, Any]) -> None:
    store, _ = world["b"]
    assert refs(asyncio.run(trips_of(store))) == [["L1", "A1"]]


# --- details ---


def test_a_booking_added_later_joins_the_merged_trip() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [stay("L1", "Lyon", "03", "05"), stay("A1", "Annecy", "12", "14")]))
    first, second = asyncio.run(trips_of(store))
    asyncio.run(merge_trips(store, first, second))
    asyncio.run(store.add(None, [stay("A2", "Annecy", "14", "16")]))
    assert refs(asyncio.run(trips_of(store))) == [["L1", "A1", "A2"]]


def test_names_follow_a_merge_and_a_split() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [stay("L1", "Lyon", "03", "05"), stay("A1", "Annecy", "12", "14")]))
    first, second = asyncio.run(trips_of(store))
    asyncio.run(store.name_trip(second.reservations, "Alps"))
    first, second = asyncio.run(trips_of(store))
    asyncio.run(merge_trips(store, first, second))
    [merged] = asyncio.run(trips_of(store))
    assert merged.name == "Alps"
    asyncio.run(split_trip(store, merged, merged.reservations[1]))
    assert [t.name for t in asyncio.run(trips_of(store))] == ["Alps", "Annecy"]


def test_a_trip_is_not_split_before_its_first_booking() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [OUT, BACK]))
    [trip] = asyncio.run(trips_of(store))
    with pytest.raises(ValueError):
        asyncio.run(split_trip(store, trip, OUT))


@pytest.mark.parametrize("kind", ["memory", "sqlite"])
def test_the_trip_id_is_kept_and_sent_again(tmp_path: Path, kind: str) -> None:
    store: ReservationStore = (
        SqliteReservationStore(tmp_path / "data")
        if kind == "sqlite"
        else InMemoryReservationStore()
    )
    asyncio.run(store.add(None, [OUT, BACK]))
    asyncio.run(store.sent([OUT], "KIT-1", "https://x/1.ics", '"1"'))
    asyncio.run(store.pin_trip([OUT], "t-1"))
    assert list(asyncio.run(store.trip_ids()).values()) == ["t-1"]
    [out] = [o for o in asyncio.run(store.unsent()) if o.reservation.reference == "OUT"]
    assert out.trip_id == "t-1"
    asyncio.run(store.received("KIT-2", "https://x/2.ics", '"2"', [BACK], trip_id="t-2"))
    assert sorted(asyncio.run(store.trip_ids()).values()) == ["t-1", "t-2"]
    if kind == "sqlite":
        again = SqliteReservationStore(tmp_path / "data")
        assert sorted(asyncio.run(again.trip_ids()).values()) == ["t-1", "t-2"]


def test_the_trip_id_travels_in_x_escale_trip() -> None:
    ics = to_ics([new_entry([OUT], uid="KIT-1", trip="Wedding", trip_id="t-1")])
    event = icalendar.Calendar.from_ical(ics).walk("VEVENT")[0]
    assert str(event["X-ESCALE-TRIP"]) == "Wedding"
    assert event["X-ESCALE-TRIP"].params["X-ESCALE-ID"] == "t-1"
    [entry] = entries_in(ics)
    assert (entry.trip, entry.trip_id) == ("Wedding", "t-1")
    [unnamed] = entries_in(to_ics([new_entry([OUT], uid="KIT-2", trip_id="t-2")]))
    assert (unnamed.trip, unnamed.trip_id) == (None, "t-2")


def test_a_version_5_database_gets_trip_ids(tmp_path: Path) -> None:
    import sqlite3

    folder = tmp_path / "data"
    store = SqliteReservationStore(folder)
    asyncio.run(store.add(None, [OUT]))
    store.close()
    db = sqlite3.connect(folder / "escale.sqlite")
    db.executescript(
        """
        ALTER TABLE reservations DROP COLUMN trip_id;
        UPDATE meta SET value = '5' WHERE key = 'schema_version';
        """
    )
    db.commit()
    db.close()
    again = SqliteReservationStore(folder)
    asyncio.run(again.pin_trip([OUT], "t-1"))
    assert list(asyncio.run(again.trip_ids()).values()) == ["t-1"]
