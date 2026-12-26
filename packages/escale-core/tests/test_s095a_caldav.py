"""S095a — connect to a CalDAV server that is not a Nextcloud."""

from __future__ import annotations

import asyncio
from pathlib import Path

from pytest_bdd import given, scenario, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.documents import upload
from escale_core.extraction import Document
from escale_core.nextcloud import Problem, connect, has_files
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile


def caldav(calendars: list[str] | None = None) -> FakeNextcloud:
    """A CalDAV server: calendars, no files (its file operations would fail the test)."""
    return FakeNextcloud(calendars or ["Personal"], has_files=False)


KEYRING = MemoryPasswords(lasting=True)


def account(tmp_path: Path, nextcloud: FakeNextcloud, other: FakeNextcloud) -> Account:
    settings = SettingsFile(tmp_path / "settings.json")
    return Account(
        settings,
        KEYRING,
        lambda url, login, password: nextcloud,
        caldav_for=lambda url, login, password: other,
    )


@scenario("S095a.feature", "A Radicale calendar")
def test_a_radicale_calendar() -> None:
    pass


@scenario("S095a.feature", "Nextcloud as before")
def test_nextcloud_as_before() -> None:
    pass


@given("a CalDAV server that is not a Nextcloud", target_fixture="world")
def radicale(tmp_path: Path) -> dict[str, object]:
    other = caldav()
    return {"account": account(tmp_path, FakeNextcloud(nextcloud=False), other), "server": other}


@given("a Nextcloud server", target_fixture="world")
def nextcloud(tmp_path: Path) -> dict[str, object]:
    server = FakeNextcloud(["Personal"])
    return {"account": account(tmp_path, server, caldav()), "server": server}


@when("the user connects to it and picks a calendar")
@when("the user connects to it")
def connects(world: dict[str, object]) -> None:
    acc = world["account"]
    assert isinstance(acc, Account)
    assert asyncio.run(acc.connect("https://dav.example.org", "jane", "secret"))
    asyncio.run(acc.choose(acc.calendars[0]))


@then("their trips are written to its calendar, and no files are asked of it")
def calendar_only(world: dict[str, object]) -> None:
    acc, server = world["account"], world["server"]
    assert isinstance(acc, Account) and isinstance(server, FakeNextcloud)
    assert acc.server is server and acc.saved.kind == "caldav"
    assert acc.target() is not None and not has_files(server)
    assert server.folders == set()


@then("both the calendar and the Escale folder are used, as today")
def both(world: dict[str, object]) -> None:
    acc, server = world["account"], world["server"]
    assert isinstance(acc, Account) and isinstance(server, FakeNextcloud)
    assert acc.server is server and acc.saved.kind == "nextcloud"
    assert "Escale" in server.folders


# --- around the scenarios ---


def test_connecting_asks_no_folder_of_a_caldav_server() -> None:
    found = asyncio.run(connect(caldav()))
    assert found.problem is None and [c.name for c in found.calendars] == ["Personal"]


def test_neither_nextcloud_nor_caldav_says_so(tmp_path: Path) -> None:
    acc = account(tmp_path, FakeNextcloud(nextcloud=False), FakeNextcloud(nextcloud=False))
    assert not asyncio.run(acc.connect("https://example.org", "jane", "secret"))
    assert acc.problem is Problem.NOT_NEXTCLOUD


def test_a_caldav_account_comes_back_as_caldav(tmp_path: Path) -> None:
    other = caldav()
    first = account(tmp_path, FakeNextcloud(nextcloud=False), other)
    assert asyncio.run(first.connect("https://dav.example.org", "jane", "secret"))
    again = account(tmp_path, FakeNextcloud(nextcloud=False), other)
    asyncio.run(again.restore())
    assert again.server is other


def test_no_document_is_uploaded_without_files() -> None:
    document = Document("d1", "ticket.pdf", "application/pdf")
    assert asyncio.run(upload(caldav(), document, b"%PDF")) is False
