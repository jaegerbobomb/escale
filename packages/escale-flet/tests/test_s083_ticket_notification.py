"""S083 — the ticket in a lasting notification, and a tap that opens it.

Android shows the notices at their time: here a stand-in for the Dart side keeps what it
was asked to plan, and a tap is the ``opened`` event the Dart side sends.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.settings import TICKET_NOTICES, SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.phone_notify import OpenedEvent, PhoneReminders, phone_notifier, ticket_id
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, texts

NOW = datetime.fromisoformat("2026-12-10T08:00:00+01:00")
DART = Path(__file__).parents[1] / "src/flutter/flet_escale_notify/lib/src/notify.dart"


class Android:
    def __init__(self) -> None:
        self.tickets: list[dict[str, Any]] = []

    async def plan(
        self, reminders: list[dict[str, Any]], tickets: list[dict[str, Any]] | None = None
    ) -> bool:
        self.tickets = tickets or []
        return True

    def shown(self) -> list[tuple[str, str, str]]:
        def hm(ms: int) -> str:
            return datetime.fromtimestamp(ms / 1000, UTC).astimezone(NOW.tzinfo).strftime("%H:%M")

        return [(hm(t["start"]), hm(t["end"]), t["title"]) for t in self.tickets]


def train() -> dict[str, Any]:
    return {
        "@type": "TrainReservation",
        "reservationNumber": "T1",
        "reservedTicket": {"@type": "Ticket", "ticketToken": "qrCode:ESCALE-DEMO"},
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 6613",
            "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
            "departureTime": "2026-12-10T10:12:00+01:00",
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "arrivalTime": "2026-12-10T12:10:00+01:00",
        },
    }


def visit() -> dict[str, Any]:
    return {
        "@type": "EventReservation",
        "reservationNumber": "E1",
        "reservedTicket": {"@type": "Ticket", "ticketToken": "qrCode:ESCALE-MUSEUM"},
        "reservationFor": {
            "@type": "Event",
            "name": "Musée des Confluences",
            "startDate": "2026-12-10T15:00:00+01:00",
        },
    }


class World:
    def __init__(self, tmp: Path) -> None:
        self.settings = SettingsFile(tmp / "settings.json")
        self.settings.save_option(WELCOMED, True)
        self.store = InMemoryReservationStore()
        self.android = Android()
        self.page = FakePage(width=400, platform=ft.PagePlatform.ANDROID)

    def keep(self, raw: dict[str, Any]) -> None:
        r = reservation_from_jsonld(raw, ())
        assert r is not None
        asyncio.run(self.store.add(None, [r]))

    def start(self) -> None:
        self.shell = Shell(
            store=self.store,
            clock=lambda: NOW,
            options=self.settings,
            reminders=PhoneReminders(self.android),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S083.feature", "The ticket at hand")
def test_the_ticket_at_hand() -> None:
    pass


@scenario("S083.feature", "Straight to the ticket")
def test_straight_to_the_ticket() -> None:
    pass


@scenario("S083.feature", "An outing")
def test_an_outing() -> None:
    pass


@given("a train at 10:12 with a ticket barcode, Escale closed")
def a_train(world: World) -> None:
    world.keep(train())
    world.start()  # opened once, which planned it


@when("it is 09:42")
def at_0942(world: World) -> None:
    """Android shows what was planned at its time: what was planned is checked."""


@then('the phone shows "TGV 6613" with "Show Ticket" until the train arrives')
def shown(world: World) -> None:
    assert world.android.shown() == [("09:42", "12:10", "TGV 6613")]
    assert world.android.tickets[0]["id"] == ticket_id(world.android.tickets[0]["key"])
    dart = DART.read_text()
    assert '"Show Ticket"' in dart and "ongoing: true" in dart and "timeoutAfter" in dart


@given("that notification")
def that_notification(world: World) -> None:
    a_train(world)


@when('the user taps "Show Ticket"')
def taps(world: World) -> None:
    key = world.android.tickets[0]["key"]
    asyncio.run(world.shell.open_from_notification(key))  # as the opened event does


@then("Escale opens on the train's ticket")
def ticket_open(world: World) -> None:
    assert world.shell.ticket is not None
    assert world.shell.ticket.reference == "T1"


@given("a museum visit at 15:00 with its ticket")
def a_visit(world: World) -> None:
    world.keep(visit())
    world.start()


@when("it is 14:00")
def at_1400(world: World) -> None:
    """As above: what was planned is checked."""


@then('the phone shows the visit with "Show Ticket"')
def visit_shown(world: World) -> None:
    assert world.android.shown() == [("14:00", "18:00", "Musée des Confluences")]


# --- around the scenarios ---


def test_a_tap_that_launched_escale_waits_for_the_trips(world: World) -> None:
    world.keep(train())
    world.shell = Shell(store=world.store, clock=lambda: NOW, options=world.settings)
    world.shell.mount(cast(ft.Page, world.page))
    asyncio.run(world.shell.open_from_notification("T1"))  # before the first refresh
    assert world.shell.ticket is None
    asyncio.run(world.shell.refresh())
    assert world.shell.ticket is not None and world.shell.ticket.reference == "T1"


def test_a_booking_gone_is_said(world: World) -> None:
    world.keep(train())
    world.start()
    asyncio.run(world.shell.open_from_notification("gone"))
    assert world.shell.ticket is None
    assert "This booking is no longer in Escale." in texts(world.page.dialog)


def test_off_in_preferences_plans_none(world: World) -> None:
    world.keep(train())
    world.start()
    world.settings.save_option(TICKET_NOTICES, False)
    asyncio.run(world.shell.plan_reminders())
    assert world.android.tickets == []


def test_the_dart_tap_reaches_the_shell() -> None:
    tapped: list[str] = []
    notifier = phone_notifier(tapped.append)
    handler = notifier.service.on_opened
    handler(OpenedEvent(name="opened", control=notifier.service, key="T1"))
    assert tapped == ["T1"]
