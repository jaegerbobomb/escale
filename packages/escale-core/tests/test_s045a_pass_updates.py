"""S045a — newer versions of updatable passes, asked to their issuer (core)."""

from __future__ import annotations

import asyncio
import json
import os
import zipfile
from pathlib import Path
from typing import Any

import pytest

from escale_core import http
from escale_core.extraction import ExtractedReservation
from escale_core.importer import Importer
from escale_core.pass_updates import OFFLINE, OTHER_PASS, REFUSED, PassUpdates, request
from escale_core.sources import NETWORK_MODULES, PASS_UPDATES, SOURCES, SourceOff
from escale_core.store import InMemoryReservationStore

KIND, SERIAL = "pass.com.example.air", "AB123"
PASS_ID = f"pkpass://{KIND}/{SERIAL}"
SERVICE = "https://passes.example.com/api/"
TOKEN = "0123456789abcdef"


def boarding_pass(
    folder: Path, departure: str = "07:15", serial: str = SERIAL, **extra: Any
) -> Path:
    """An updatable ``.pkpass`` whose departure ``Extractor`` reads back."""
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": KIND,
        "serialNumber": serial,
        "webServiceURL": SERVICE,
        "authenticationToken": TOKEN,
        "boardingPass": {"auxiliaryFields": [{"key": "departure", "value": departure}]},
        **extra,
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "boarding.pkpass"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pass.json", json.dumps(content))
    return path


class Extractor:
    """A flight read out of the boarding pass above, as KItinerary would."""

    async def extract(self, path: Path) -> list[dict[str, Any]]:
        with zipfile.ZipFile(path) as z:
            found = json.loads(z.read("pass.json"))
        [field] = found["boardingPass"]["auxiliaryFields"]
        return [
            {
                "@type": "FlightReservation",
                "reservationNumber": "XYZ789",
                "underName": {"@type": "Person", "name": "Jane Doe"},
                "reservationFor": {
                    "@type": "Flight",
                    "flightNumber": "EA 12",
                    "departureTime": f"2027-03-12T{field['value']}:00+01:00",
                    "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                    "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
                },
            }
        ]


class Issuer:
    """The issuer's web service: answers each ask with the next canned answer."""

    def __init__(self, *answers: http.File | OSError) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[str, dict[str, str]]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> http.File:
        self.asked.append((url, headers))
        answer = self.answers.pop(0)
        if isinstance(answer, OSError):
            raise answer
        return answer


def answer(status: int, content: bytes = b"") -> http.File:
    return http.File(status, {}, content)


class World:
    def __init__(self, tmp: Path, *answers: http.File | OSError, on: bool = True) -> None:
        self.tmp = tmp
        self.store = InMemoryReservationStore()
        self.importer = Importer(Extractor(), self.store)
        self.issuer = Issuer(*answers)
        self.on = on
        self.updates = PassUpdates(self.store, self.importer, lambda: self.on, self.issuer)
        result = asyncio.run(self.importer.preview(boarding_pass(tmp / "v1")))
        asyncio.run(self.importer.confirm(result))

    def booking(self) -> ExtractedReservation:
        [r] = asyncio.run(self.store.reservations())
        return r

    def update(self) -> bool:
        return asyncio.run(self.updates.update([self.booking()]))


def departs(r: ExtractedReservation) -> Any:
    return r.raw["reservationFor"]["departureTime"]


def test_the_request_follows_apple_s_protocol(tmp_path: Path) -> None:
    path = boarding_pass(tmp_path)
    os.utime(path, (0, 1_800_000_000))
    asked = request(path)
    assert asked is not None
    url, headers = asked
    assert url == f"https://passes.example.com/api/v1/passes/{KIND}/{SERIAL}"
    assert headers["Authorization"] == f"ApplePass {TOKEN}"
    assert headers["If-Modified-Since"] == "Fri, 15 Jan 2027 08:00:00 GMT"
    assert headers["User-Agent"].startswith("Escale/")


def test_only_https_and_updatable_passes_are_asked(tmp_path: Path) -> None:
    assert request(boarding_pass(tmp_path / "a", webServiceURL="http://x.example/")) is None
    assert request(boarding_pass(tmp_path / "b", authenticationToken="")) is None


def test_nothing_is_sent_while_the_source_is_off(tmp_path: Path) -> None:
    world = World(tmp_path, on=False)
    with pytest.raises(SourceOff):
        world.update()
    assert world.issuer.asked == []


def test_a_newer_version_updates_the_booking(tmp_path: Path) -> None:
    newer = boarding_pass(tmp_path / "v2", departure="07:45").read_bytes()
    world = World(tmp_path, answer(200, newer))
    assert world.update()
    assert departs(world.booking()) == "2027-03-12T07:45:00+01:00"
    path = world.store.document_path(PASS_ID)
    assert path is not None and path.read_bytes() == newer
    assert world.updates.problems == {}


def test_not_modified_changes_nothing(tmp_path: Path) -> None:
    world = World(tmp_path, answer(304))
    before = world.booking()
    assert not world.update()
    assert world.booking() == before
    assert len(world.issuer.asked) == 1


@pytest.mark.parametrize(
    ("given", "problem"),
    [(answer(401), REFUSED), (OSError("down"), OFFLINE), (answer(500), "the issuer answered 500")],
)
def test_an_error_keeps_the_last_version_and_says_why(
    tmp_path: Path, given: http.File | OSError, problem: str
) -> None:
    world = World(tmp_path, given, answer(304))
    before = world.booking()
    assert not world.update()
    assert world.booking() == before
    assert world.updates.problems == {PASS_ID: problem}
    world.update()  # the next ask works
    assert world.updates.problems == {}


def test_another_pass_is_refused(tmp_path: Path) -> None:
    other = boarding_pass(tmp_path / "x", serial="ZZ999", departure="09:00").read_bytes()
    world = World(tmp_path, answer(200, other))
    before = world.booking()
    assert not world.update()
    assert world.booking() == before
    assert world.updates.problems == {PASS_ID: OTHER_PASS}


def test_a_pass_that_is_not_updatable_is_not_asked(tmp_path: Path) -> None:
    world = World(tmp_path)
    path = world.store.document_path(PASS_ID)
    assert path is not None
    path.write_bytes(boarding_pass(tmp_path / "plain", webServiceURL="").read_bytes())
    assert world.updates.updatable(world.booking()) is None
    assert not world.update()
    assert world.issuer.asked == []


def test_the_source_is_declared() -> None:
    [source] = [s for s in SOURCES if s.key == PASS_UPDATES]
    assert source.title == "Pass updates" and source.hosts == ()
    assert NETWORK_MODULES["pass_updates"] == PASS_UPDATES
