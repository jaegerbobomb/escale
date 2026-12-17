"""S088 — any document added to a booking, beside its ticket."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.attach import attach
from escale_core.documents import folder
from escale_core.extraction import Document
from escale_core.ical_mapping import entries_in
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.sync import Sync
from escale_core.tickets import ticket_of
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, action, button, click, tagged

STARTS = datetime.fromisoformat("2026-12-20T20:00:00+01:00")
MAP = b"%PDF-1.7\nvenue map\n%%EOF\n"
TICKET_PDF = b"%PDF-1.7\nconcert ticket\n%%EOF\n"


def concert(subject_of: tuple[str, ...] = (), token: str | None = "qrCode:ESC-C1-JANE") -> Any:
    ticket: dict[str, Any] = {"@type": "Ticket"}
    if token is not None:
        ticket["ticketToken"] = token
    r = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationNumber": "ESC-C1",
            "reservedTicket": ticket,
            "reservationFor": {
                "@type": "Event",
                "name": "Concert",
                "startDate": STARTS.isoformat(),
                "location": {"@type": "Place", "name": "Salle Pleyel"},
            },
        },
        subject_of,
    )
    assert r is not None
    return r


class World:
    def __init__(self, folder_: Path) -> None:
        self.folder = folder_
        self.store = InMemoryReservationStore()
        self.page = FakePage(width=1000)
        self.opened: list[str] = []
        self.chosen: Path | None = None

    def start(self, *bookings: Any) -> None:
        asyncio.run(self.store.add(None, list(bookings)))

        async def launch(url: str) -> None:
            self.opened.append(url)

        async def choose() -> Path | None:
            return self.chosen

        self.shell = Shell(
            store=self.store,
            clock=lambda: STARTS - timedelta(days=2),
            launch=launch,
            choose_document=choose,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def add(self, name: str, content: bytes) -> None:
        self.chosen = self.folder / name
        self.chosen.write_bytes(content)
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "booking_menu")
        [item] = [i for i in menu.items if i.content.value == "Add Document…"]
        click(item)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S088.feature", "A map for a concert with its ticket")
def test_a_map_for_a_concert() -> None:
    pass


@scenario("S088.feature", "The document reaches Nextcloud")
def test_the_document_reaches_nextcloud() -> None:
    pass


@given("a concert whose booking has a ticket")
def a_concert(world: World) -> None:
    world.start(concert())


@when('the user adds "venue-map.pdf" to it')
def adds(world: World) -> None:
    world.add("venue-map.pdf", MAP)


@then("its detail offers venue-map.pdf, and Show Ticket shows the same ticket")
def offered(world: World) -> None:
    detail = world.shell.detail
    assert detail is not None
    assert detail.subject_of == (hashlib.sha256(MAP).hexdigest(),)
    assert ticket_of(detail).barcode == ticket_of(concert()).barcode
    click(action(world.shell.body, "venue-map.pdf"))
    [url] = world.opened
    assert Path(url.removeprefix("file://")).read_bytes() == MAP


@given("venue-map.pdf added to the concert")
def added(world: World, tmp_path: Path) -> None:
    server = FakeNextcloud(["Personal"], {"Escale"})
    account = Account(SettingsFile(tmp_path / "s.json"), MemoryPasswords(True), lambda *_: server)
    assert asyncio.run(account.connect("cloud.example.org", "jane", "pw"))
    asyncio.run(account.choose(account.calendars[0]))
    asyncio.run(world.store.add(None, [concert()]))
    asyncio.run(Sync(world.store, account).run())  # the concert alone in the calendar
    path = tmp_path / "venue-map.pdf"
    path.write_bytes(MAP)
    [booked] = asyncio.run(world.store.reservations())
    asyncio.run(attach(world.store, booked, path))
    world.server, world.account = server, account  # type: ignore[attr-defined]


@when("Escale syncs")
def syncs(world: World) -> None:
    asyncio.run(Sync(world.store, world.account).run())  # type: ignore[attr-defined]


@then("the file is in Escale's documents on Nextcloud, and the concert's booking points to it")
def on_nextcloud(world: World) -> None:
    server: FakeNextcloud = world.server  # type: ignore[attr-defined]
    digest = hashlib.sha256(MAP).hexdigest()
    assert server.files[f"{folder(digest)}/venue-map.pdf"] == MAP
    calendar = server.calendar_url("Personal")
    [booking] = [
        r
        for ics, _ in server.events[calendar].values()
        for e in entries_in(ics)
        for r in e.reservations
    ]
    assert booking.subject_of == (digest,)
    assert ticket_of(booking).barcode == ticket_of(concert()).barcode


# --- around the scenarios ---


def test_the_same_file_twice_is_added_once(tmp_path: Path) -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [concert()]))
    path = tmp_path / "venue-map.pdf"
    path.write_bytes(MAP)
    [r] = asyncio.run(store.reservations())
    once = asyncio.run(attach(store, r, path))
    assert asyncio.run(attach(store, once, path)) is once
    [kept] = asyncio.run(store.reservations())
    assert kept.subject_of == once.subject_of


def test_a_document_ticket_stays_the_first_document(world: World) -> None:
    """A concert whose ticket is its PDF, kept on the server only: Show Ticket still
    opens the ticket, not the map just added on this device."""
    ticket = Document(hashlib.sha256(TICKET_PDF).hexdigest(), "ticket.pdf", "application/pdf")
    world.start(concert((ticket.id,), token=None))
    world.add("venue-map.pdf", MAP)
    detail = world.shell.detail
    assert detail is not None
    assert detail.subject_of == (ticket.id, hashlib.sha256(MAP).hexdigest())
    asyncio.run(world.shell.show_ticket(detail))
    original = button(world.shell.body, "Open the original document")
    assert original.disabled  # the ticket's PDF is not here: not the map instead
    assert world.opened == []


def test_a_file_that_cannot_be_read_is_said(world: World) -> None:
    world.start(concert())
    world.chosen = world.folder / "gone.pdf"
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "booking_menu")
    [item] = [i for i in menu.items if i.content.value == "Add Document…"]
    click(item)
    assert world.shell.detail is not None and world.shell.detail.subject_of == ()
