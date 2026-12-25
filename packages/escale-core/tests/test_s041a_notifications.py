"""S041a — what a refresh tells, and the desktop notification it becomes.

The freedesktop adapter is tested on a real D-Bus: a private ``dbus-daemon`` and a
stand-in notification service that keeps what it was asked.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import threading
from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any

import pytest

from escale_core.adapters.freedesktop_notifier import APP_ID, FreedesktopNotifier
from escale_core.importer import reservation_from_jsonld
from escale_core.notifications import Notice, live_news, pass_news
from escale_core.transitous import Live, Stop

LEAVES = datetime.fromisoformat("2026-12-10T10:12:00+01:00")


def train(platform: str | None = "7") -> Any:
    trip: dict[str, Any] = {
        "@type": "TrainTrip",
        "trainNumber": "TGV 6613",
        "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
        "departureTime": LEAVES.isoformat(),
        "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
    }
    if platform:
        trip["departurePlatform"] = platform
    r = reservation_from_jsonld({"@type": "TrainReservation", "reservationFor": trip}, ())
    assert r is not None
    return r


def live(late: int = 0, platform: str | None = "7", cancelled: bool = False) -> Live:
    expected = LEAVES + timedelta(minutes=late)
    return Live(True, departure=Stop(LEAVES, expected, platform), cancelled=cancelled)


# --- what is worth telling ---


def test_a_platform_other_than_the_booked_one() -> None:
    assert live_news(train("7"), None, live(platform="9")) == ("Platform now 9",)


def test_a_platform_other_than_the_last_one_told() -> None:
    assert live_news(train("7"), live(platform="9"), live(platform="11")) == ("Platform now 11",)
    assert live_news(train("7"), live(platform="9"), live(platform="9")) == ()


def test_a_platform_where_there_was_none_is_told() -> None:
    """S092 (was "no change" in S041a): the maintainer asked to be told when it appears."""
    assert live_news(train(None), None, live(platform="9")) == ("Leaves from platform 9",)


def test_a_delay_of_five_minutes_or_more() -> None:
    assert live_news(train(), None, live(late=4)) == ()
    assert live_news(train(), None, live(late=15)) == ("15 min late: leaves at 10:27",)


def test_a_delay_is_told_again_when_it_moves_by_five_minutes() -> None:
    assert live_news(train(), live(late=15), live(late=18)) == ()
    assert live_news(train(), live(late=15), live(late=20)) == ("20 min late: leaves at 10:32",)


def test_a_cancellation_is_told_once() -> None:
    assert live_news(train(), live(), live(cancelled=True)) == ("Cancelled by the operator",)
    assert live_news(train(), live(cancelled=True), live(cancelled=True)) == ()


def test_nothing_from_a_train_not_tracked() -> None:
    assert live_news(train(), None, Live(False, "not covered")) == ()


def test_what_a_newer_pass_moved() -> None:
    def flight(gate: str, boarding: str) -> Any:
        r = reservation_from_jsonld(
            {
                "@type": "FlightReservation",
                "reservationNumber": "XYZ",
                "reservationFor": {
                    "@type": "Flight",
                    "departureGate": gate,
                    "boardingTime": boarding,
                    "departureTime": "2026-12-10T11:00:00+01:00",
                },
            },
            (),
        )
        assert r is not None
        return r

    old = flight("K32", "2026-12-10T10:20:00+01:00")
    new = flight("K40", "2026-12-10T10:30:00+01:00")
    assert pass_news(old, new) == ("Gate now K40", "Boarding now 10:30")


# --- the desktop's notification service ---


class Service:
    """Answers ``Notify`` on its own connection, as a notification daemon would."""

    def __init__(self, address: str) -> None:
        from jeepney.bus_messages import message_bus
        from jeepney.io.blocking import open_dbus_connection

        self.connection = open_dbus_connection(bus=address)
        self.connection.send_and_get_reply(message_bus.RequestName("org.freedesktop.Notifications"))
        self.asked: list[tuple[Any, ...]] = []
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self) -> None:
        from jeepney import MessageType, new_method_return

        while True:
            message = self.connection.receive()
            header = message.header
            if header.message_type == MessageType.method_call:
                self.asked.append(tuple(message.body))
                self.connection.send(new_method_return(message, "u", (7,)))
                return


@pytest.fixture
def bus() -> Iterator[str]:
    daemon = shutil.which("dbus-daemon")
    if daemon is None:
        if os.environ.get("ESCALE_REQUIRE_DBUS"):
            pytest.fail("dbus-daemon is missing")
        pytest.skip("needs dbus-daemon")
    process = subprocess.Popen(
        [daemon, "--session", "--nofork", "--print-address=1"],
        stdout=subprocess.PIPE,
        text=True,
    )
    assert process.stdout is not None
    address = process.stdout.readline().strip()
    try:
        yield address
    finally:
        process.terminate()
        process.wait(timeout=5)


def test_a_notice_becomes_a_desktop_notification(bus: str) -> None:
    service = Service(bus)
    notice = Notice("T1", "TGV 6613 · Paris → Lyon", ("Platform now 9", "15 min late"))
    asyncio.run(FreedesktopNotifier(bus=bus).notify(notice))
    service.thread.join(timeout=5)
    [(app, replaces, icon, summary, body, actions, hints, timeout)] = service.asked
    assert (app, replaces, icon) == ("Escale", 0, APP_ID)
    assert summary == "TGV 6613 · Paris → Lyon"
    assert body == "Platform now 9\n15 min late"
    assert actions == [] and timeout == -1
    assert hints == {"desktop-entry": ("s", APP_ID)}


def test_no_service_loses_the_notice_quietly(bus: str) -> None:
    notifier = FreedesktopNotifier(bus=bus, timeout=0.5)
    asyncio.run(notifier.notify(Notice("T1", "TGV 6613", ("Platform now 9",))))  # no raise


def test_no_bus_at_all_loses_the_notice_quietly() -> None:
    notifier = FreedesktopNotifier(bus="unix:path=/nonexistent/escale-bus", timeout=0.5)
    asyncio.run(notifier.notify(Notice("T1", "TGV 6613", ("Platform now 9",))))
