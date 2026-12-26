"""S096 — a ticket the phone cannot read, read by the user's Nextcloud."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.adapters.kitinerary_cli import ExtractorNotFoundError
from escale_core.importer import Importer
from escale_core.inbox import Inbox
from escale_core.passes import PassBook
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.inbox_view import READ_WITH_NEXTCLOUD
from escale_flet.preferences import READER_HELP, READER_ROW
from escale_flet.share import SharedItem
from escale_flet.shell import READ_NOTHING, WELCOMED, Shell
from escale_flet.testing import FakePage, button, click, tagged, texts

scenarios("S096.feature")

TRAIN: dict[str, Any] = {
    "@type": "TrainReservation",
    "reservationNumber": "ESC-T1",
    "reservationFor": {
        "@type": "TrainTrip",
        "trainNumber": "TER 858099",
        "departureTime": "2027-03-04T08:12:00+01:00",
        "arrivalTime": "2027-03-04T09:40:00+01:00",
        "departureStation": {"@type": "TrainStation", "name": "Rennes"},
        "arrivalStation": {"@type": "TrainStation", "name": "Brest"},
    },
}


class World:
    def __init__(self, folder: Path, server: FakeNextcloud) -> None:
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        self.server = server
        self.page = FakePage(width=380, platform=ft.PagePlatform.ANDROID)
        store = InMemoryReservationStore()
        account = Account(settings, MemoryPasswords(lasting=True), lambda url, login, pw: server)
        asyncio.run(account.connect("cloud.example.org", "jane", "pw"))
        asyncio.run(account.choose(account.calendars[0]))
        no_extractor = FakeExtractor(ExtractorNotFoundError("kitinerary-extractor"))
        self.shell = Shell(
            importer=Importer(no_extractor, store, PassBook(folder / "passes")),
            store=store,
            clock=lambda: datetime.fromisoformat("2027-03-01T10:00:00+01:00"),
            options=settings,
            account=account,
            inbox=Inbox(folder / "inbox"),
        )
        self.shell.reader.waits = (0,)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        self.ticket = folder / "ticket.pdf"
        self.ticket.write_bytes(b"%PDF-1.7 a synthetic ticket")

    def share(self) -> None:
        item = SharedItem(str(self.ticket), "file", "application/pdf")
        asyncio.run(self.shell.receive_shared([item]))

    def read(self) -> None:
        click(button(self.page.dialog, READ_WITH_NEXTCLOUD))


@given(
    "a phone connected to a Nextcloud with that app's flow on `Escale/Reader`",
    target_fixture="world",
)
def with_the_app(tmp_path: Path) -> World:
    return World(tmp_path, FakeNextcloud(["Personal"], reads=lambda content: [TRAIN]))


@given("a Nextcloud without that app", target_fixture="world")
def without_the_app(tmp_path: Path) -> World:
    return World(tmp_path, FakeNextcloud(["Personal"]))


@when('the user imports a PDF ticket and chooses "Read with my Nextcloud"')
def imports_and_reads(world: World) -> None:
    world.share()
    world.read()


@when('the user chooses "Read with my Nextcloud"')
def reads(world: World) -> None:
    imports_and_reads(world)


@then("the train it holds is shown to be added, as an import from the device would")
def train_shown(world: World) -> None:
    shown = " ".join(texts(world.page.dialog))
    assert "Reservation found" in shown and "Rennes" in shown


@then("Escale says Nextcloud read nothing, and keeps the file for a manual entry")
def read_nothing(world: World) -> None:
    shown = texts(world.page.dialog)
    assert READ_NOTHING.format(name="ticket.pdf") in shown and "Add a booking" in shown
    assert world.shell.inbox is not None and [i.name for i in world.shell.inbox.items()] == [
        "ticket.pdf"
    ]


# --- around the scenarios ---


def test_confirming_takes_the_file_out_of_the_inbox(tmp_path: Path) -> None:
    world = World(tmp_path, FakeNextcloud(["Personal"], reads=lambda content: [TRAIN]))
    imports_and_reads(world)
    click(button(world.page.dialog, "Add to trip"))
    assert world.shell.inbox is not None and not world.shell.inbox.items()


def test_a_caldav_server_offers_no_reading(tmp_path: Path) -> None:
    world = World(tmp_path, FakeNextcloud(["Personal"], has_files=False))
    world.share()
    assert READ_WITH_NEXTCLOUD not in texts(world.page.dialog)


def test_the_preferences_link_to_the_help(tmp_path: Path) -> None:
    world = World(tmp_path, FakeNextcloud(["Personal"]))
    opened: list[str] = []

    async def launch(url: str) -> None:
        opened.append(url)

    world.shell.launch = launch
    asyncio.run(world.shell.open_preferences())
    click(tagged(world.page.dialog, "action", READER_ROW))
    assert opened == [READER_HELP]
