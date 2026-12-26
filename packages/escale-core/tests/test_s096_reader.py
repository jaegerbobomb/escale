"""S096 — a ticket read by the Nextcloud app "Automated kitinerary parsing"."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.adapters.kitinerary_cli import ExtractorNotFoundError
from escale_core.importer import extract
from escale_core.nextcloud_reader import READER, NextcloudReader

TRAIN: dict[str, Any] = {
    "@context": "http://schema.org",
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


def ticket(tmp_path: Path) -> Path:
    path = tmp_path / "ticket.pdf"
    path.write_bytes(b"%PDF-1.4 a synthetic ticket")
    return path


def reader(server: FakeNextcloud | None) -> NextcloudReader:
    return NextcloudReader(lambda: server, waits=(0, 0))


def test_the_server_reads_the_ticket_and_keeps_nothing(tmp_path: Path) -> None:
    server = FakeNextcloud(["Personal"], reads=lambda content: [TRAIN, TRAIN])
    result = asyncio.run(extract(ticket(tmp_path), reader(server)))
    [train] = result.reservations
    assert train.raw["reservationFor"]["trainNumber"] == "TER 858099"
    assert result.source == tmp_path / "ticket.pdf"
    assert all(not events for events in server.events.values()), "its events are deleted"
    assert not [p for p in server.files if p.startswith(READER)], "and the file"
    assert any(p.startswith(READER) for p in server.written)


def test_a_server_without_the_app_reads_nothing(tmp_path: Path) -> None:
    server = FakeNextcloud(["Personal"])
    result = asyncio.run(extract(ticket(tmp_path), reader(server)))
    assert result.nothing_recognised
    assert not [p for p in server.files if p.startswith(READER)]


def test_other_events_are_left_alone(tmp_path: Path) -> None:
    server = FakeNextcloud(["Personal"], reads=lambda content: [TRAIN])
    asyncio.run(server.put_event(server.calendar_url("Personal") + "other.ics", b"x", None))
    asyncio.run(extract(ticket(tmp_path), reader(server)))
    assert list(server.events[server.calendar_url("Personal")]) == ["other"]


@pytest.mark.parametrize("server", [None, FakeNextcloud(["Personal"], has_files=False)])
def test_no_nextcloud_files_no_reader(tmp_path: Path, server: FakeNextcloud | None) -> None:
    with pytest.raises(ExtractorNotFoundError):
        asyncio.run(reader(server).extract(ticket(tmp_path)))
