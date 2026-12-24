"""S041c — Android notifications while Escale runs, through the ``escale-notify``
extension. The Dart side only exists in a built APK: here ``EscaleNotify`` is a
stand-in that answers whether the notification was shown."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.adapters.freedesktop_notifier import FreedesktopNotifier
from escale_core.importer import reservation_from_jsonld
from escale_core.notifications import Notice
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_core.transitous import Live, Stop
from escale_flet.app import notifier_for
from escale_flet.phone_notify import EscaleNotify, PhoneNotifier
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, texts

LEAVES = datetime.fromisoformat("2026-12-10T10:12:00+01:00")


class Android:
    """What the Dart side does: shows the notification, unless the user refused."""

    def __init__(self, allowed: bool = True, fails: bool = False) -> None:
        self.allowed, self.fails = allowed, fails
        self.shown: list[tuple[int, str, str, str]] = []

    async def notify(self, id: int, title: str, body: str, group: str) -> bool:
        if self.fails:
            raise TimeoutError("no answer from the Dart side")
        if self.allowed:
            self.shown.append((id, title, body, group))
        return self.allowed


class Transitous:
    def __init__(self) -> None:
        self.platform = "7"

    async def live(self, r: Any) -> Live:
        return Live(True, departure=Stop(LEAVES, LEAVES, self.platform))


class World:
    def __init__(self, tmp: Path) -> None:
        settings = SettingsFile(tmp / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, True)
        store = InMemoryReservationStore()
        r = reservation_from_jsonld(
            {
                "@type": "TrainReservation",
                "reservationNumber": "T1",
                "reservationFor": {
                    "@type": "TrainTrip",
                    "trainNumber": "TGV 6613",
                    "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                    "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                    "departurePlatform": "7",
                    "departureTime": LEAVES.isoformat(),
                    "arrivalTime": (LEAVES + timedelta(hours=2)).isoformat(),
                },
            },
            (),
        )
        assert r is not None
        asyncio.run(store.add(None, [r]))
        self.android = Android()
        self.notifier = PhoneNotifier(self.android)
        self.transitous = Transitous()
        self.page = FakePage(width=400, platform=ft.PagePlatform.ANDROID)
        self.shell = Shell(
            store=store,
            clock=lambda: LEAVES - timedelta(hours=1),
            sources=sources,
            options=settings,
            live=self.transitous,
            notifier=self.notifier,
        )

    def start(self) -> None:
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        asyncio.run(self.shell.load_live())


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S041c.feature", "Platform change on the phone")
def test_platform_change_on_the_phone() -> None:
    pass


@scenario("S041c.feature", "Permission refused")
def test_permission_refused() -> None:
    pass


@given("a tracked train on platform 7, Escale open on Android")
def on_android(world: World) -> None:
    world.start()
    assert world.android.shown == []


@given("the user refused notifications to Escale")
def refused(world: World) -> None:
    world.android.allowed = False
    world.start()


@when("a refresh finds platform 9")
@when("a refresh finds a change")
def platform_9(world: World) -> None:
    world.transitous.platform = "9"
    asyncio.run(world.shell.load_live())  # raises nothing, refused or not


@then('an Android notification says "Platform now 9"')
def shown(world: World) -> None:
    [(_, title, body, group)] = world.android.shown
    assert body == "Platform now 9"
    assert title == "TGV 6613 · Paris Gare de Lyon → Lyon Part-Dieu"
    assert group == "T1"  # grouped by segment


@then("the change is shown in the app only, without an error")
def in_the_app(world: World) -> None:
    assert world.android.shown == [] and world.notifier.refused == 1
    # S092: platform 9 is written into the booking, so the card shows it as booked
    assert "Platform 9" in texts(world.shell.body)
    assert world.page.dialog is None  # no error said


# --- around the scenarios ---


def test_a_failing_dart_side_loses_the_notice_quietly() -> None:
    notifier = PhoneNotifier(Android(fails=True))
    asyncio.run(notifier.notify(Notice("T1", "TGV 6613", ("Platform now 9",))))
    assert notifier.refused == 1


def test_each_notice_is_a_notification_of_its_own() -> None:
    android = Android()
    notifier = PhoneNotifier(android)
    for line in ("Platform now 9", "15 min late: leaves at 10:27"):
        asyncio.run(notifier.notify(Notice("T1", "TGV 6613", (line,))))
    assert [n[0] for n in android.shown] == [1, 2]


class Page:
    def __init__(self, platform: ft.PagePlatform, web: bool = False) -> None:
        self.platform, self.web = platform, web


def test_the_device_picks_its_notifier(monkeypatch: pytest.MonkeyPatch) -> None:
    import escale_flet.phone_notify as phone

    monkeypatch.setattr(phone, "EscaleNotify", lambda **_: Android())  # no page to join
    on_phone = notifier_for(cast(ft.Page, Page(ft.PagePlatform.ANDROID)))
    assert isinstance(on_phone, PhoneNotifier)
    monkeypatch.setattr("escale_flet.app.sys.platform", "linux")
    assert isinstance(notifier_for(cast(ft.Page, Page(ft.PagePlatform.LINUX))), FreedesktopNotifier)
    assert notifier_for(cast(ft.Page, Page(ft.PagePlatform.ANDROID, web=True))) is None
    monkeypatch.setattr("escale_flet.app.sys.platform", "win32")
    assert notifier_for(cast(ft.Page, Page(ft.PagePlatform.WINDOWS))) is None


def test_the_service_is_the_extensions() -> None:
    """The control's type is what the Dart side's ``Extension`` creates a service for."""
    assert EscaleNotify.__name__ == "EscaleNotify"
    dart = (
        Path(__file__).parents[1] / "src/flutter/flet_escale_notify/lib/src/extension.dart"
    ).read_text()
    assert 'case "EscaleNotify":' in dart
