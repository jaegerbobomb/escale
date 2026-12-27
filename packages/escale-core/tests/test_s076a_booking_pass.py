"""S076a — a booking's pass kept by its type and serial, as KDE Itinerary keeps it."""

from __future__ import annotations

import asyncio
import io
import json
import zipfile
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.documents import Documents, download, upload
from escale_core.extraction import Document, ExtractedReservation
from escale_core.importer import Importer, merged
from escale_core.itinerary_file import export
from escale_core.passwords import MemoryPasswords
from escale_core.pkpass import pass_document_id, pass_named, updatable
from escale_core.settings import SettingsFile
from escale_core.sqlite_store import SqliteReservationStore
from escale_core.store import InMemoryReservationStore, ReservationStore
from escale_core.sync import Sync

scenarios("S076a.feature")

KIND, SERIAL = "pass.com.example.air", "AB123"
PASS_ID = f"pkpass://{KIND}/{SERIAL}"


def boarding_pass(
    folder: Path, gate: str, departure: str = "07:15", name: str = "boarding.pkpass", **extra: Any
) -> Path:
    """A ``.pkpass`` whose gate and departure the extractor below reads back."""
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": KIND,
        "serialNumber": SERIAL,
        "organizationName": "Example Air",
        "description": "Boarding pass",
        "boardingPass": {
            "transitType": "PKTransitTypeAir",
            "auxiliaryFields": [
                {"key": "gate", "label": "Gate", "value": gate},
                {"key": "departure", "label": "Departs", "value": departure},
            ],
        },
        **extra,
    }
    path = folder / name
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:  # a fixed date: the same pass, the same bytes
        z.writestr(zipfile.ZipInfo("pass.json", (2027, 1, 1, 0, 0, 0)), json.dumps(content))
    return path


class PassExtractor:
    """Reads a flight out of the boarding pass above, as KItinerary would."""

    async def extract(self, path: Path) -> list[dict[str, Any]]:
        with zipfile.ZipFile(path) as z:
            found = json.loads(z.read("pass.json"))
        fields = {f["key"]: f["value"] for f in found["boardingPass"]["auxiliaryFields"]}
        return [
            {
                "@type": "FlightReservation",
                "reservationNumber": "XYZ789",
                "underName": {"@type": "Person", "name": "Jane Doe"},
                "reservationFor": {
                    "@type": "Flight",
                    "flightNumber": "EA 12",
                    "departureGate": fields["gate"],
                    "departureTime": f"2027-03-12T{fields['departure']}:00+01:00",
                    "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                    "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
                },
            }
        ]


def imported(importer: Importer, path: Path) -> None:
    result = asyncio.run(importer.preview(path))
    asyncio.run(importer.confirm(result))


def gate(r: ExtractedReservation) -> Any:
    return r.raw["reservationFor"]["departureGate"]


# --- unit ---


def test_a_pass_id_names_its_type_and_serial() -> None:
    assert pass_document_id(KIND, SERIAL) == PASS_ID
    assert pass_named(PASS_ID) == (KIND, SERIAL)
    assert pass_named("0" * 64) is None
    assert pass_named("pkpass://../x") is None
    assert pass_named("pkpass://a/../b") is None
    assert pass_named("pkpass://a/b/c") is None


def test_an_updatable_pass_has_a_web_service_and_a_token(tmp_path: Path) -> None:
    assert not updatable(boarding_pass(tmp_path, "K32"))
    live = boarding_pass(
        tmp_path,
        "K32",
        name="live.pkpass",
        webServiceURL="https://passes.example.com/",
        authenticationToken="0123456789abcdef",
    )
    assert updatable(live)


def test_the_booking_names_its_pass_as_kitinerary_does(tmp_path: Path) -> None:
    store = InMemoryReservationStore()
    imported(Importer(PassExtractor(), store), boarding_pass(tmp_path, "K32"))
    [r] = asyncio.run(store.reservations())
    assert r.subject_of == (PASS_ID,)
    assert r.raw["pkpassPassTypeIdentifier"] == KIND
    assert r.raw["pkpassSerialNumber"] == SERIAL
    [document] = asyncio.run(store.documents())
    assert document == Document(PASS_ID, "boarding.pkpass", "application/vnd.apple.pkpass")


def test_a_user_edit_survives_a_newer_pass(tmp_path: Path) -> None:
    store = SqliteReservationStore(tmp_path / "data")
    importer = Importer(PassExtractor(), store)
    imported(importer, boarding_pass(tmp_path / "v1", "K32"))
    [r] = asyncio.run(store.reservations())
    raw = json.loads(json.dumps(dict(r.raw)))
    raw["reservationFor"]["flightNumber"] = "EA 12 (codeshare AF 1234)"  # the user's edit
    edited = type(r)(**{**r.__dict__, "raw": raw})
    asyncio.run(store.replace(r, edited))
    imported(importer, boarding_pass(tmp_path / "v2", "K40", departure="07:45"))
    [after] = asyncio.run(store.reservations())
    assert gate(after) == "K40"
    assert after.raw["reservationFor"]["departureTime"] == "2027-03-12T07:45:00+01:00"
    assert after.raw["reservationFor"]["flightNumber"] == "EA 12 (codeshare AF 1234)"


def test_the_same_version_again_changes_nothing(tmp_path: Path) -> None:
    store = SqliteReservationStore(tmp_path / "data")
    importer = Importer(PassExtractor(), store)
    imported(importer, boarding_pass(tmp_path / "v1", "K32"))
    asyncio.run(store.document_sent(PASS_ID))
    before = asyncio.run(store.reservations())
    imported(importer, boarding_pass(tmp_path / "again", "K32"))
    assert asyncio.run(store.reservations()) == before
    assert asyncio.run(store.unsent_documents()) == ()


@pytest.mark.parametrize("kind", ["sqlite", "memory"])
def test_a_newer_version_goes_to_the_server_again(tmp_path: Path, kind: str) -> None:
    store: ReservationStore = (
        SqliteReservationStore(tmp_path / "data")
        if kind == "sqlite"
        else InMemoryReservationStore()
    )
    importer = Importer(PassExtractor(), store)
    imported(importer, boarding_pass(tmp_path / "v1", "K32"))
    asyncio.run(store.document_sent(PASS_ID))
    newer = boarding_pass(tmp_path / "v2", "K40")
    imported(importer, newer)
    [(document, path)] = asyncio.run(store.unsent_documents())
    assert document.id == PASS_ID and path.read_bytes() == newer.read_bytes()


def test_the_merge_keeps_the_users_changes_and_takes_the_rest() -> None:
    base = {"a": 1, "b": {"c": 2, "d": 3}, "gone": 1, "mine": 1}
    ours = {"a": 9, "b": {"c": 2, "d": 3}, "gone": 1, "mine": 1, "added": 1}
    theirs = {"a": 2, "b": {"c": 4, "d": 3}, "mine": 1, "new": 1}
    assert merged(base, ours, theirs) == {
        "a": 9,
        "b": {"c": 4, "d": 3},
        "mine": 1,
        "added": 1,
        "new": 1,
    }


def test_the_server_copy_is_replaced_and_checked(tmp_path: Path) -> None:
    server = FakeNextcloud(["Personal"], {"Escale"})
    document = Document(PASS_ID, "boarding.pkpass", "application/vnd.apple.pkpass")
    old = boarding_pass(tmp_path / "v1", "K32").read_bytes()
    new = boarding_pass(tmp_path / "v2", "K40").read_bytes()
    assert asyncio.run(upload(server, document, old))
    assert asyncio.run(upload(server, document, new))
    assert server.files[f"Escale/passes/{KIND}/{SERIAL}.pkpass"] == new
    found = asyncio.run(download(server, PASS_ID))
    assert found is not None and found[1] == new
    other = boarding_pass(tmp_path / "x", "K1").read_bytes().replace(b"AB123", b"ZZ999")
    server.files[f"Escale/passes/{KIND}/{SERIAL}.pkpass"] = other
    assert asyncio.run(download(server, PASS_ID)) is None  # not the pass its id names


def test_an_export_leaves_the_pass_out_of_the_documents(tmp_path: Path) -> None:
    store = SqliteReservationStore(tmp_path / "data")
    imported(Importer(PassExtractor(), store), boarding_pass(tmp_path, "K32"))
    out = asyncio.run(export(store, asyncio.run(store.reservations())))
    with zipfile.ZipFile(io.BytesIO(out)) as z:
        assert not any(n.startswith("documents/pkpass") for n in z.namelist())


# --- BDD ---


class World:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.server = FakeNextcloud(["Personal"], {"Escale"})
        self.stores: list[ReservationStore] = []
        self.syncs: list[Sync] = []
        self.documents: list[Documents] = []

    def device(self) -> int:
        n = len(self.stores)
        account = Account(
            SettingsFile(self.tmp / f"settings-{n}.json"),
            MemoryPasswords(True),
            lambda *_: self.server,
        )
        assert asyncio.run(account.connect("cloud.example.org", "jane", "pw"))
        asyncio.run(account.choose(account.calendars[0]))
        store = SqliteReservationStore(self.tmp / f"device-{n}")
        self.stores.append(store)
        self.syncs.append(Sync(store, account))
        self.documents.append(Documents(store, account))
        return n

    @property
    def data(self) -> Path:
        return self.tmp / "device-0"

    @property
    def importer(self) -> Importer:
        return Importer(PassExtractor(), self.stores[0])


@pytest.fixture
def world(tmp_path: Path) -> World:
    w = World(tmp_path)
    w.device()
    return w


@given(parsers.parse("a boarding pass `.pkpass` of type `{kind}` and serial `{serial}`"))
def a_pass(world: World, kind: str, serial: str) -> None:
    assert (kind, serial) == (KIND, SERIAL)


@when("the user imports it")
def imports_it(world: World) -> None:
    imported(world.importer, boarding_pass(world.tmp / "in", "K32"))


@then(parsers.parse("the flight's booking names the pass `{name}`"))
def names_the_pass(world: World, name: str) -> None:
    [r] = asyncio.run(world.stores[0].reservations())
    assert r.subject_of == (name,)


@then(parsers.parse("the file is kept as `{where}`"))
def kept_as(world: World, where: str) -> None:
    assert (world.data / where).is_file()
    assert not (world.data / "documents").exists()


@given(parsers.parse('the boarding pass `{serial}` is imported, with gate "{value}"'))
def imported_with_gate(world: World, serial: str, value: str) -> None:
    imported(world.importer, boarding_pass(world.tmp / "v1", value))


@when(parsers.parse('the user imports a newer `{serial}` with gate "{value}"'))
def imports_newer(world: World, serial: str, value: str) -> None:
    imported(world.importer, boarding_pass(world.tmp / "v2", value))


@then("there is still one flight booking")
def one_booking(world: World) -> None:
    assert len(asyncio.run(world.stores[0].reservations())) == 1


@then(parsers.parse('its pass shows gate "{value}"'))
def pass_shows(world: World, value: str) -> None:
    [r] = asyncio.run(world.stores[0].reservations())
    assert gate(r) == value
    path = world.stores[0].document_path(PASS_ID)
    assert path is not None
    with zipfile.ZipFile(path) as z:
        assert value in z.read("pass.json").decode()


@given("a boarding pass imported on this device, with Nextcloud connected")
def imported_and_connected(world: World) -> None:
    imported(world.importer, boarding_pass(world.tmp / "in", "K32"))
    asyncio.run(world.syncs[0].run())


@when("another device syncs")
def other_syncs(world: World) -> None:
    world.device()
    asyncio.run(world.syncs[1].run())


@then(parsers.parse("it opens the pass from `{where}`"))
def opens_from(world: World, where: str) -> None:
    assert where in world.server.files
    [r] = asyncio.run(world.stores[1].reservations())
    path = asyncio.run(world.documents[1].local(r.subject_of[0]))
    assert path is not None and path.read_bytes() == world.server.files[where]
    assert path == world.tmp / "device-1" / "passes" / KIND / f"{SERIAL}.pkpass"
