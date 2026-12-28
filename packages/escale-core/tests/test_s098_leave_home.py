"""S098 — time to leave home: the phone's reminder and Escale's alarm in the calendar."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import icalendar

from escale_core.connections import Journey, Place, Ride, Stop
from escale_core.extraction import ExtractedReservation
from escale_core.ical_mapping import ALARM, new_entry, to_ics
from escale_core.importer import reservation_from_jsonld
from escale_core.reminders import reminders
from escale_core.settings import SettingsFile
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.store import InMemoryReservationStore, identity
from escale_core.transfers import End, LeaveHome, Transfer

TRAIN: dict[str, Any] = {
    "@type": "TrainReservation",
    "reservationNumber": "T1",
    "reservationFor": {
        "@type": "TrainTrip",
        "trainNumber": "TGV 6613",
        "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
        "departureTime": "2026-12-10T08:01:00+01:00",
        "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
        "arrivalTime": "2026-12-10T10:00:00+01:00",
    },
}


def _train() -> ExtractedReservation:
    r = reservation_from_jsonld(TRAIN, ())
    assert r is not None
    return r


R = _train()
NOW = datetime.fromisoformat("2026-12-10T03:00:00+01:00")


def at(hhmm: str) -> datetime:
    return datetime.fromisoformat(f"2026-12-10T{hhmm}:00+01:00")


LEAVE = LeaveHome(at("07:29"), "metro", "4", at("07:34"))


def test_a_way_from_home_gives_its_leaving_time() -> None:
    walk = Ride("walk", "", Stop("START", at("07:29")), Stop("Châtelet", at("07:34")))
    metro = Ride(
        "local", "4", Stop("Châtelet", at("07:34")), Stop("Nord", at("07:43")), kind="metro"
    )
    end = End("from_home", R, Place("Paris Gare de Lyon", (48.84, 2.37)), at("07:51"))
    assert Transfer(end, Journey((walk, metro))).leave_home() == LEAVE
    assert Transfer(end).leave_home() is None
    assert Transfer(End("home", R, end.station, at("10:00")), Journey((walk,))).leave_home() is None


def test_the_phone_is_told_to_leave_home_in_place_of_half_an_hour_before() -> None:
    found = reminders([R], NOW, key=lambda r: "k", leaving=lambda r: LEAVE)
    [reminder] = found
    assert reminder.at == at("07:24")
    assert reminder.title == "Leave home for TGV 6613"
    assert reminder.body == "Metro 4 at 07:34"
    assert reminder.key == "from_home:k"
    [usual] = reminders([R], NOW, key=lambda r: "k")
    assert usual.at == at("07:31")


def alarms(ics: bytes) -> list[timedelta]:
    event = next(iter(icalendar.Calendar.from_ical(ics).walk("VEVENT")))
    return [c.decoded("TRIGGER") for c in event.subcomponents if c.name == "VALARM" and ALARM in c]


def test_escale_s_alarm_moves_to_the_leaving_time() -> None:
    entry = new_entry([R], uid="u")
    assert alarms(to_ics([entry], True)) == [-timedelta(minutes=30)]
    assert alarms(to_ics([entry], True, leaving=lambda r: LEAVE)) == [-timedelta(minutes=32)]
    assert alarms(to_ics([entry], False, leaving=lambda r: LEAVE)) == []


def test_kept_on_the_device(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    assert settings.leave_home() == {}
    settings.save_leave_home({identity(R): LEAVE})
    assert SettingsFile(tmp_path / "settings.json").leave_home() == {identity(R): LEAVE}


def test_one_event_back_in_the_outbox(tmp_path: Path) -> None:
    for store in (InMemoryReservationStore(), SqliteReservationStore(tmp_path)):
        asyncio.run(store.add(None, [R]))
        asyncio.run(store.sent((R,), "u", "/cal/u.ics", "e1"))
        assert asyncio.run(store.unsent()) == ()
        asyncio.run(store.resend([R]))
        assert [o.reservation for o in asyncio.run(store.unsent())] == [R]
