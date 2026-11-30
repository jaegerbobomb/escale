"""S036a — a trip's name given by the user: kept per booking, synced as X-ESCALE-TRIP."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import Document, ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.store import InMemoryReservationStore, ReservationStore
from escale_core.sync import Sync
from escale_core.trips import group

scenarios("S036a.feature")


def stay(ref: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Hôtel",
                "address": {"@type": "PostalAddress", "addressLocality": "Lyon"},
            },
            "checkinTime": "2027-07-03T15:00:00+02:00",
            "checkoutTime": "2027-07-05T11:00:00+02:00",
        },
        (),
    )
    assert r is not None
    return r


async def trips_of(store: ReservationStore) -> list[str]:
    return [t.name for t in group(await store.reservations(), await store.trip_names())]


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


@given('a trip "Lyon"')
def lyon(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    asyncio.run(store.add(Document("d", "t.pdf", "application/pdf"), [stay("H1")]))
    assert asyncio.run(trips_of(store)) == ["Lyon"]


@when('the user renames "Lyon" to "Wedding"')
def rename(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    asyncio.run(store.name_trip(asyncio.run(store.reservations()), "Wedding"))


@then('the trip is called "Wedding"')
def called_wedding(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    assert asyncio.run(trips_of(store)) == ["Wedding"]


@given('a trip renamed "Wedding" on a device')
def renamed_on_a(world: dict[str, Any]) -> None:
    lyon(world)
    rename(world)
    _, sync = world["a"]
    asyncio.run(sync.run())


@when("another device syncs")
def b_syncs(world: dict[str, Any]) -> None:
    _, sync = world["b"]
    asyncio.run(sync.run())


@then('the trip is called "Wedding" there too')
def wedding_on_b(world: dict[str, Any]) -> None:
    store, _ = world["b"]
    assert asyncio.run(trips_of(store)) == ["Wedding"]


# --- details ---


@pytest.mark.parametrize("kind", ["memory", "sqlite"])
def test_the_name_is_kept_and_sent_again(tmp_path: Path, kind: str) -> None:
    store: ReservationStore = (
        SqliteReservationStore(tmp_path / "data")
        if kind == "sqlite"
        else InMemoryReservationStore()
    )
    asyncio.run(store.add(None, [stay("H1"), stay("H2")]))
    asyncio.run(store.sent([stay("H1")], "KIT-1", "https://x/1.ics", '"1"'))
    asyncio.run(store.name_trip([stay("H1")], "Wedding"))
    assert list(asyncio.run(store.trip_names()).values()) == ["Wedding"]
    [out] = [o for o in asyncio.run(store.unsent()) if o.reservation.reference == "H1"]
    assert out.trip == "Wedding"
    if kind == "sqlite":
        again = SqliteReservationStore(tmp_path / "data")
        assert list(asyncio.run(again.trip_names()).values()) == ["Wedding"]


def test_an_empty_name_gives_the_town_back() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [stay("H1")]))
    asyncio.run(store.name_trip([stay("H1")], "Wedding"))
    asyncio.run(store.name_trip([stay("H1")], "  "))
    assert asyncio.run(trips_of(store)) == ["Lyon"]


def test_a_version_4_database_gets_trip_names(tmp_path: Path) -> None:
    import sqlite3

    folder = tmp_path / "data"
    store = SqliteReservationStore(folder)
    asyncio.run(store.add(None, [stay("H1")]))
    store.close()
    db = sqlite3.connect(folder / "escale.sqlite")
    db.executescript(
        """
        ALTER TABLE reservations DROP COLUMN trip_name;
        UPDATE meta SET value = '4' WHERE key = 'schema_version';
        """
    )
    db.commit()
    db.close()
    again = SqliteReservationStore(folder)
    asyncio.run(again.name_trip([stay("H1")], "Wedding"))
    assert list(asyncio.run(again.trip_names()).values()) == ["Wedding"]
