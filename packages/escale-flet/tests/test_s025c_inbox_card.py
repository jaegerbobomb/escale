"""S025c — the Inbox: a ticket shared on a phone waits there, and in the Nextcloud's
``Escale/inbox/``, until Escale on Linux imports it."""

from __future__ import annotations

import asyncio
import json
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
from escale_core.inbox import FOLDER, Inbox
from escale_core.passes import PassBook
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.sync import Sync
from escale_flet.share import SharedItem
from escale_flet.shell import WELCOMED, Shell, Tab
from escale_flet.testing import FakePage, click, tagged, texts, walk

DATA = Path(__file__).parents[2] / "escale-core" / "tests" / "data"
TRAIN_JSONLD: list[dict[str, Any]] = json.loads(
    (DATA / "train-booking.extracted.json").read_text(encoding="utf-8")
)
PDF = b"%PDF-1.7 ticket"

scenarios("S025c.feature")


class Device:
    def __init__(
        self,
        folder: Path,
        platform: ft.PagePlatform,
        extractor: FakeExtractor,
        server: FakeNextcloud | None = None,
    ) -> None:
        folder.mkdir(exist_ok=True)
        self.folder, self.server = folder, server
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        self.store = InMemoryReservationStore()
        self.inbox = Inbox(folder / "inbox")
        account = sync = None
        if server is not None:
            account = Account(settings, MemoryPasswords(), lambda *_: server)
            asyncio.run(account.connect("cloud.test", "jane", "pw"))
            asyncio.run(account.choose(account.calendars[0]))
            sync = Sync(self.store, account, inbox=self.inbox).run
        self.page = FakePage(width=380 if platform == ft.PagePlatform.ANDROID else 1000)
        self.page.platform = platform
        self.shell = Shell(
            importer=Importer(extractor, self.store, PassBook(folder)),
            store=self.store,
            clock=lambda: datetime.fromisoformat("2026-12-07T10:00:00+01:00"),
            options=settings,
            account=account,
            sync=sync,
            inbox=self.inbox,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def share(self, path: Path) -> None:
        asyncio.run(self.shell.receive_shared([SharedItem(str(path), "file", "application/pdf")]))

    def open_inbox(self) -> list[str]:
        """The Trips page's Inbox card, opened: the sheet's text."""
        self.shell.select(Tab.TRIPS)
        click(tagged(self.shell.body, "inbox_card"))
        return texts(self.page.dialog)

    def button(self, key: str, name: str) -> Any:
        return tagged(self.page.dialog, key, name)


def phone(folder: Path, server: FakeNextcloud | None = None) -> Device:
    no_extractor = FakeExtractor(ExtractorNotFoundError("kitinerary-extractor"))
    return Device(folder / "phone", ft.PagePlatform.ANDROID, no_extractor, server)


def computer(folder: Path, server: FakeNextcloud, extractor: FakeExtractor) -> Device:
    return Device(folder / "computer", ft.PagePlatform.LINUX, extractor, server)


def a_pdf(folder: Path) -> Path:
    path = folder / "ticket.pdf"
    path.write_bytes(PDF)
    return path


# --- Share a ticket on Android ---


@given("a ticket PDF in a mail app on Android", target_fixture="world")
def pdf_on_android(tmp_path: Path) -> dict[str, Any]:
    return {"device": phone(tmp_path), "file": a_pdf(tmp_path)}


@when("the user shares it to Escale")
def shares(world: dict[str, Any]) -> None:
    world["device"].share(world["file"])


@then('the file is listed in the Inbox as "waiting for import on Linux"')
def listed_waiting(world: dict[str, Any]) -> None:
    device: Device = world["device"]
    assert "Inbox" in " ".join(texts(device.page.dialog))  # the sheet says where it went
    shown = " ".join(device.open_inbox())
    assert "ticket.pdf" in shown and "waiting for import on linux" in shown.lower()


# --- The file reaches the Nextcloud ---


@given("a ticket PDF shared to Escale on Android, with a Nextcloud account", target_fixture="world")
def shared_with_account(tmp_path: Path) -> dict[str, Any]:
    server = FakeNextcloud(["Trips"])
    device = phone(tmp_path, server)
    server.reachable = False  # shared offline: kept, sent at the next sync
    device.share(a_pdf(tmp_path))
    server.reachable = True
    return {"device": device, "server": server}


@when("Escale syncs")
def syncs(world: dict[str, Any]) -> None:
    asyncio.run(world["device"].shell.synchronise())


@then('the file is in the Nextcloud\'s "Escale/inbox" folder')
def on_the_nextcloud(world: dict[str, Any]) -> None:
    assert world["server"].files[f"{FOLDER}/ticket.pdf"] == PDF


# --- Imported on Linux ---


@given("a ticket PDF in the Nextcloud's inbox, and Escale on Linux", target_fixture="world")
def inbox_on_linux(tmp_path: Path) -> dict[str, Any]:
    server = FakeNextcloud(["Trips"])
    server.files[f"{FOLDER}/ticket.pdf"] = PDF
    device = computer(tmp_path, server, FakeExtractor(TRAIN_JSONLD))
    asyncio.run(device.shell.synchronise())
    return {"device": device, "server": server}


@given(
    "a file in the Nextcloud's inbox that the extractor cannot read, and Escale on Linux",
    target_fixture="world",
)
def unreadable_on_linux(tmp_path: Path) -> dict[str, Any]:
    server = FakeNextcloud(["Trips"])
    server.files[f"{FOLDER}/receipt.pdf"] = PDF
    device = computer(tmp_path, server, FakeExtractor([]))
    asyncio.run(device.shell.synchronise())
    return {"device": device, "server": server, "name": "receipt.pdf"}


@when("the user imports it from the Inbox and confirms")
def imports_and_confirms(world: dict[str, Any]) -> None:
    device: Device = world["device"]
    device.open_inbox()
    click(device.button("inbox_import", "ticket.pdf"))
    shown = texts(device.page.dialog)
    assert "Reservation found" in shown
    add = next(c for c in walk(device.page.dialog) if getattr(c, "content", None) == "Add to trip")
    click(add)


@when("the user imports it from the Inbox")
def imports(world: dict[str, Any]) -> None:
    device: Device = world["device"]
    device.open_inbox()
    click(device.button("inbox_import", world["name"]))


@then("the booking is saved")
def saved(world: dict[str, Any]) -> None:
    assert asyncio.run(world["device"].store.reservations())


@then("the file is no longer in the Nextcloud's inbox")
def gone_from_server(world: dict[str, Any]) -> None:
    assert f"{FOLDER}/ticket.pdf" not in world["server"].files
    assert world["device"].inbox.items() == []


@then("the file is still in the Inbox")
def still_there(world: dict[str, Any]) -> None:
    device: Device = world["device"]
    assert "Nothing recognised" in texts(device.page.dialog)
    assert [i.name for i in device.inbox.items()] == ["receipt.pdf"]
    assert f"{FOLDER}/receipt.pdf" in world["server"].files


# --- Gone from the phone once imported ---


@given("a ticket PDF sent from the phone's Inbox to the Nextcloud", target_fixture="world")
def sent_from_phone(tmp_path: Path) -> dict[str, Any]:
    server = FakeNextcloud(["Trips"])
    device = phone(tmp_path, server)
    device.share(a_pdf(tmp_path))
    assert f"{FOLDER}/ticket.pdf" in server.files
    return {"device": device, "server": server}


@when("it is deleted from the Nextcloud's inbox, and the phone syncs")
def deleted_elsewhere(world: dict[str, Any]) -> None:
    del world["server"].files[f"{FOLDER}/ticket.pdf"]
    asyncio.run(world["device"].shell.synchronise())


@then("the phone's Inbox is empty")
def phone_empty(world: dict[str, Any]) -> None:
    device: Device = world["device"]
    assert device.inbox.items() == []
    device.shell.select(Tab.TRIPS)
    assert not [
        c for c in walk(device.shell.body) if isinstance(c.data, dict) and "inbox_card" in c.data
    ]


# --- Removing asks first ---


@given("a file in the phone's Inbox, sent to the Nextcloud", target_fixture="world")
def in_the_phone_inbox(tmp_path: Path) -> dict[str, Any]:
    server = FakeNextcloud(["Trips"])
    device = phone(tmp_path, server)
    device.share(a_pdf(tmp_path))
    assert f"{FOLDER}/ticket.pdf" in server.files
    return {"device": device, "server": server}


@when('the user taps its bin, then "Remove"')
def bin_then_remove(world: dict[str, Any]) -> None:
    device: Device = world["device"]
    device.open_inbox()
    click(device.button("inbox_remove", "ticket.pdf"))
    click(device.button("inbox_confirm_remove", "ticket.pdf"))


@then("the file is gone from the Inbox and from the Nextcloud")
def gone_everywhere(world: dict[str, Any]) -> None:
    assert world["device"].inbox.items() == []
    assert f"{FOLDER}/ticket.pdf" not in world["server"].files


# --- beyond the scenarios ---


def test_the_bin_asks_before_removing(tmp_path: Path) -> None:
    server = FakeNextcloud(["Trips"])
    device = phone(tmp_path, server)
    device.share(a_pdf(tmp_path))
    device.open_inbox()
    click(device.button("inbox_remove", "ticket.pdf"))
    shown = texts(device.page.dialog)
    assert "Remove from this device and your Nextcloud?" in shown
    assert [i.name for i in device.inbox.items()] == ["ticket.pdf"]  # nothing gone yet
    click(device.button("inbox_keep", "ticket.pdf"))
    assert "Remove from this device and your Nextcloud?" not in texts(device.page.dialog)
    assert device.button("inbox_remove", "ticket.pdf") is not None
    assert f"{FOLDER}/ticket.pdf" in server.files


def test_no_card_while_the_inbox_is_empty(tmp_path: Path) -> None:
    device = phone(tmp_path)
    device.shell.select(Tab.TRIPS)
    assert not [
        c for c in walk(device.shell.body) if isinstance(c.data, dict) and "inbox_card" in c.data
    ]


def test_a_file_chosen_on_the_phone_goes_to_the_inbox(tmp_path: Path) -> None:
    device = phone(tmp_path)
    pdf = a_pdf(tmp_path)

    async def choose() -> Path:
        return pdf

    device.shell.choose_file = choose
    asyncio.run(device.shell.start_import())
    assert [i.name for i in device.inbox.items()] == ["ticket.pdf"]
