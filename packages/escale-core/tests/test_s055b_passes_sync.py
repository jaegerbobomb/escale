"""S055b — rail cards on Nextcloud: ``Escale/programs/<id>.json``, both ways."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.nextcloud import ServerUnreachable
from escale_core.pass_sync import FOLDER, PassSync
from escale_core.passes import PassBook, pass_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.sync import Sync


def card(number: str = "29090100112345678", until: str = "2027-03-14") -> dict[str, Any]:
    return {
        "@type": "ProgramMembership",
        "programName": "Carte Avantage Jeune",
        "membershipNumber": number,
        "validUntil": f"{until}T23:59:59+01:00",
    }


def device(folder: Path) -> PassBook:
    folder.mkdir()
    return PassBook(folder)


def run(book: PassBook, server: FakeNextcloud) -> int:
    return asyncio.run(PassSync(book).run(server))


def test_a_card_goes_to_the_server(tmp_path: Path) -> None:
    server, computer = FakeNextcloud(), device(tmp_path / "computer")
    added = computer.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    assert run(computer, server) == 1
    stored = server.files[f"{FOLDER}/{added.id}.json"]
    assert json.loads(stored) == card()


def test_a_card_added_on_the_computer_reaches_the_phone(tmp_path: Path) -> None:
    server = FakeNextcloud()
    computer, phone = device(tmp_path / "computer"), device(tmp_path / "phone")
    added = computer.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    run(computer, server)
    run(phone, server)
    [got] = phone.all()
    assert got.id == added.id and got.raw == added.raw


def test_a_card_removed_on_one_device_goes_everywhere(tmp_path: Path) -> None:
    server = FakeNextcloud()
    computer, phone = device(tmp_path / "computer"), device(tmp_path / "phone")
    added = computer.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    run(computer, server)
    run(phone, server)
    phone.remove(added.id)
    run(phone, server)
    assert f"{FOLDER}/{added.id}.json" not in server.files
    run(computer, server)
    assert computer.all() == []


def test_a_renewal_replaces_the_server_s_copy(tmp_path: Path) -> None:
    server = FakeNextcloud()
    computer, phone = device(tmp_path / "computer"), device(tmp_path / "phone")
    computer.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    run(computer, server)
    run(phone, server)
    computer.add(pass_from_jsonld(card(until="2028-03-14")))  # type: ignore[arg-type]
    run(computer, server)
    run(phone, server)
    [got] = phone.all()
    assert got.valid_until is not None and got.valid_until.year == 2028


def test_the_server_wins_a_conflict(tmp_path: Path) -> None:
    server = FakeNextcloud()
    computer, phone = device(tmp_path / "computer"), device(tmp_path / "phone")
    computer.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    run(computer, server)
    run(phone, server)
    computer.add(pass_from_jsonld(card(until="2028-03-14")))  # type: ignore[arg-type]
    phone.add(pass_from_jsonld(card(until="2029-03-14")))  # type: ignore[arg-type]
    run(computer, server)  # first to reach the server
    run(phone, server)
    [got] = phone.all()
    assert got.valid_until is not None and got.valid_until.year == 2028


def test_nothing_to_do_twice(tmp_path: Path) -> None:
    server, computer = FakeNextcloud(), device(tmp_path / "computer")
    computer.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    run(computer, server)
    written = list(server.written)
    assert run(computer, server) == 0
    assert server.written == written


def test_a_broken_file_on_the_server_is_left_alone(tmp_path: Path) -> None:
    server, phone = FakeNextcloud(), device(tmp_path / "phone")
    server.files[f"{FOLDER}/broken.json"] = b"{"
    server.files[f"{FOLDER}/notes.txt"] = b"hello"
    assert run(phone, server) == 0
    assert phone.all() == []
    assert f"{FOLDER}/broken.json" in server.files


def test_offline_the_cards_wait(tmp_path: Path) -> None:
    server, computer = FakeNextcloud(reachable=False), device(tmp_path / "computer")
    computer.add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    with pytest.raises(ServerUnreachable):  # the sync run reports it
        run(computer, server)
    assert len(computer.all()) == 1
    server.reachable = True
    assert run(computer, server) == 1


# --- the story's scenarios, through a whole sync run ---

scenarios("S055b.feature")


class Devices:
    def __init__(self, folder: Path) -> None:
        self.server = FakeNextcloud(["Trips"])
        self.books: dict[str, PassBook] = {}
        self.syncs: dict[str, Sync] = {}
        for name in ("computer", "phone"):
            account = Account(
                SettingsFile(folder / f"{name}.json"), MemoryPasswords(), lambda *_: self.server
            )
            asyncio.run(account.connect("cloud.test", "jane", "pw"))
            asyncio.run(account.choose(account.calendars[0]))
            self.books[name] = device(folder / name)
            self.syncs[name] = Sync(InMemoryReservationStore(), account, passes=self.books[name])

    def sync(self, name: str) -> None:
        report = asyncio.run(self.syncs[name].run())
        assert report.problem is None


@given("a rail card imported on the computer and synced", target_fixture="devices")
def on_the_computer(tmp_path: Path) -> Devices:
    devices = Devices(tmp_path)
    devices.books["computer"].add(pass_from_jsonld(card()))  # type: ignore[arg-type]
    devices.sync("computer")
    return devices


@given("a card on both devices", target_fixture="devices")
def on_both(tmp_path: Path) -> Devices:
    devices = on_the_computer(tmp_path)
    devices.sync("phone")
    assert len(devices.books["phone"].all()) == 1
    return devices


@when("the phone syncs")
def phone_syncs(devices: Devices) -> None:
    devices.sync("phone")


@when("it is removed on one and both sync")
def removed(devices: Devices) -> None:
    [found] = devices.books["phone"].all()
    devices.books["phone"].remove(found.id)
    devices.sync("phone")
    devices.sync("computer")


@then("the card is in its Passes & programs")
def on_the_phone(devices: Devices) -> None:
    [found] = devices.books["phone"].all()
    assert found.name == "Carte Avantage Jeune"


@then("it is gone from the other and from the server")
def gone(devices: Devices) -> None:
    assert devices.books["computer"].all() == []
    assert not [p for p in devices.server.files if p.startswith(FOLDER)]
