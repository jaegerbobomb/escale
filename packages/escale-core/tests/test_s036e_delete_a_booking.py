"""S036e — one booking deleted, the rest of its trip kept, on every device."""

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
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.sync import Sync
from escale_core.trip_changes import delete_booking

scenarios("S036e.feature")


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


def refs(store: InMemoryReservationStore) -> list[str]:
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


@given("a trip with two bookings, synced on two devices")
def synced(world: dict[str, Any]) -> None:
    store, sync = world["a"]
    asyncio.run(store.add(None, [H1, H2]))
    asyncio.run(sync.run())
    asyncio.run(world["b"][1].run())
    assert refs(world["b"][0]) == ["H1", "H2"]


@when("the user deletes one booking and confirms")
def delete(world: dict[str, Any]) -> None:
    store, _ = world["a"]
    asyncio.run(delete_booking(store, H1))


@then("the trip keeps the other booking, on both devices after sync")
def kept(world: dict[str, Any]) -> None:
    store, sync = world["a"]
    assert refs(store) == ["H2"]
    assert asyncio.run(sync.run()).problem is None
    asyncio.run(world["b"][1].run())
    assert refs(world["b"][0]) == ["H2"]
    server: FakeNextcloud = world["server"]
    assert sum(len(e) for e in server.events.values()) == 1
