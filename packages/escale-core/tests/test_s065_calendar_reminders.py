"""S065 — reminders in the calendar events Escale writes: a display alarm before a
departure or an event, the user's own alarms kept, none when the preference is off."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from pathlib import Path
from typing import Any

import icalendar
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import Document, ExtractedReservation
from escale_core.ical_mapping import ALARM, new_entry, to_ics, user_alarms
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import REMINDERS, SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.sync import Sync

scenarios("S065.feature")

TRAIN: dict[str, Any] = {
    "@type": "TrainReservation",
    "reservationNumber": "T1",
    "reservationFor": {
        "@type": "TrainTrip",
        "trainNumber": "IC 9014",
        "departureStation": {"@type": "TrainStation", "name": "Paris Nord"},
        "departureTime": "2026-07-08T08:01:00+02:00",
        "arrivalStation": {"@type": "TrainStation", "name": "London St Pancras"},
        "arrivalTime": "2026-07-08T09:30:00+01:00",
    },
}
DOC = Document("d", "t.pdf", "application/pdf")


def train() -> ExtractedReservation:
    r = reservation_from_jsonld(TRAIN, ("d",))
    assert r is not None
    return r


def alarms(ics: bytes) -> list[icalendar.Component]:
    [event] = icalendar.Calendar.from_ical(ics).walk("VEVENT")
    return [c for c in event.subcomponents if c.name == "VALARM"]


class World:
    def __init__(self, folder: Path) -> None:
        self.settings = SettingsFile(folder / "settings.json")
        self.server = FakeNextcloud(["Personal"])
        self.store = InMemoryReservationStore()
        self.account = Account(self.settings, MemoryPasswords(True), lambda *_: self.server)
        assert asyncio.run(self.account.connect("cloud.example.org", "jane", "pw"))
        asyncio.run(self.account.choose(self.account.calendars[0]))

    def sync(self) -> None:
        reminders = lambda: self.settings.option(REMINDERS, True)  # noqa: E731
        asyncio.run(Sync(self.store, self.account, reminders).run())

    def events(self) -> dict[str, tuple[bytes, str]]:
        return self.server.events[self.server.calendar_url("Personal")]

    def ics(self) -> bytes:
        [(ics, _)] = self.events().values()
        return ics


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("a train leaving at 08:01")
def a_train(world: World) -> None:
    asyncio.run(world.store.add(DOC, [train()]))


@given("an event with an alarm the user added in their calendar app")
def with_user_alarm(world: World) -> None:
    a_train(world)
    world.sync()
    [(name, (ics, etag))] = world.events().items()
    calendar = icalendar.Calendar.from_ical(ics)
    [event] = calendar.walk("VEVENT")
    mine = icalendar.Alarm()
    mine.add("ACTION", "AUDIO")
    mine.add("TRIGGER", timedelta(hours=-2))
    event.add_component(mine)
    href = world.server.calendar_url("Personal") + name + ".ics"
    asyncio.run(world.server.put_event(href, calendar.to_ical(), etag))  # the user's app
    world.sync()  # the device receives the user's version
    # then a change on the device sends the event again
    [old] = asyncio.run(world.store.reservations())
    raw = {**old.raw, "reservationNumber": "T1-B"}
    new = reservation_from_jsonld(raw, old.subject_of)
    assert new is not None
    asyncio.run(world.store.replace(old, new))


@given('the preference "Reminders in the calendar" is off')
def off(world: World) -> None:
    world.settings.save_option(REMINDERS, False)


@when("it is written to the calendar")
def written(world: World) -> None:
    world.sync()


@when("Escale writes the event again")
def written_again(world: World) -> None:
    world.sync()
    [(ics, _)] = world.events().values()
    assert b"T1-B" in ics  # the device's version was written


@when("a train is written to the calendar")
def train_written(world: World) -> None:
    a_train(world)
    world.sync()


@then("the event has a display alarm 30 minutes before the start")
def thirty_minutes(world: World) -> None:
    [alarm] = alarms(world.ics())
    assert alarm.get("ACTION") == "DISPLAY"
    assert alarm.decoded("TRIGGER") == timedelta(minutes=-30)
    assert str(alarm.get(ALARM)) == "1"


@then("the user's alarm is still there, and Escale's is there once")
def both(world: World) -> None:
    found = alarms(world.ics())
    assert sorted(str(a.get("ACTION")) for a in found) == ["AUDIO", "DISPLAY"]
    assert sum(1 for a in found if a.get(ALARM) is not None) == 1


@then("the event has no alarm from Escale")
def none_from_escale(world: World) -> None:
    assert [a for a in alarms(world.ics()) if a.get(ALARM) is not None] == []


# --- details ---


def test_offsets_by_kind() -> None:
    event = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationFor": {
                "@type": "Event",
                "name": "Gig",
                "startDate": "2026-07-09T20:00:00+01:00",
            },
        },
        (),
    )
    stay = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "checkinTime": "2026-07-08T15:00:00+01:00",
            "checkoutTime": "2026-07-10T11:00:00+01:00",
            "reservationFor": {"@type": "LodgingBusiness", "name": "H"},
        },
        (),
    )
    assert event is not None and stay is not None
    [alarm] = alarms(to_ics([new_entry([event])]))
    assert alarm.decoded("TRIGGER") == timedelta(hours=-1)
    assert alarms(to_ics([new_entry([stay])])) == []


def test_only_the_user_s_alarms_are_kept() -> None:
    ics = to_ics([new_entry([train()])])
    assert user_alarms(ics) == []  # Escale's own is not "the user's"


@pytest.mark.parametrize("store_kind", ["memory", "sqlite"])
def test_turning_reminders_off_rewrites_every_event(tmp_path: Path, store_kind: str) -> None:
    from escale_core.sqlite_store import SqliteReservationStore

    world = World(tmp_path)
    if store_kind == "sqlite":
        world.store = SqliteReservationStore(tmp_path / "data")  # type: ignore[assignment]
    a_train(world)
    world.sync()
    assert [a for a in alarms(world.ics()) if a.get(ALARM) is not None]
    world.settings.save_option(REMINDERS, False)
    asyncio.run(world.store.resend_all())
    world.sync()
    assert [a for a in alarms(world.ics()) if a.get(ALARM) is not None] == []
