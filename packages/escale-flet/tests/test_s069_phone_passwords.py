"""S069 — on a phone, the app password is kept in the secure storage (flet-secure-storage,
backed by the Android Keystore), so that the account comes back after a restart."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.adapters.system_keyring import SystemKeyring
from escale_core.settings import SettingsFile
from escale_flet.app import passwords_for
from escale_flet.phone_passwords import SecurePasswords
from escale_flet.testing import FakePage

scenarios("S069.feature")


class FakeSecureStorage:
    """The part of ``flet_secure_storage.SecureStorage`` Escale uses."""

    def __init__(self, broken: bool = False) -> None:
        self.values: dict[str, str] = {}
        self.broken = broken

    async def set(self, key: str, value: Any) -> None:
        if self.broken:
            raise RuntimeError("no secure storage")
        self.values[key] = value

    async def get(self, key: str) -> str | None:
        if self.broken:
            raise RuntimeError("no secure storage")
        return self.values.get(key)

    async def remove(self, key: str) -> None:
        if self.broken:
            raise RuntimeError("no secure storage")
        self.values.pop(key, None)


class World:
    def __init__(self, folder: Path) -> None:
        self.settings = SettingsFile(folder / "settings.json")
        self.storage = FakeSecureStorage()  # survives the app: the phone's storage
        self.server = FakeNextcloud(["Personal"])

    def account(self) -> Account:
        return Account(self.settings, SecurePasswords(self.storage), lambda *_: self.server)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("an account connected on a phone")
def connected(world: World) -> None:
    account = world.account()
    assert asyncio.run(account.connect("cloud.example.org", "jane", "app-pw"))
    assert account.remembered
    world.first = account  # type: ignore[attr-defined]


@when("the app is closed and opened again")
def restarted(world: World) -> None:
    world.again = world.account()  # type: ignore[attr-defined]
    asyncio.run(world.again.restore())  # type: ignore[attr-defined]


@when("the user disconnects")
def disconnects(world: World) -> None:
    asyncio.run(world.first.disconnect())  # type: ignore[attr-defined]


@then("the account is connected without typing the app password")
def connected_again(world: World) -> None:
    assert world.again.connected  # type: ignore[attr-defined]


@then("the secure storage no longer holds the app password")
def forgotten(world: World) -> None:
    assert "app-pw" not in world.storage.values.values()


# --- details ---


def test_without_secure_storage_the_password_stays_in_memory() -> None:
    passwords = SecurePasswords(FakeSecureStorage(broken=True))
    assert asyncio.run(passwords.set("jane@x", "pw")) is False
    assert asyncio.run(passwords.get("jane@x")) == "pw"
    asyncio.run(passwords.delete("jane@x"))
    assert asyncio.run(passwords.get("jane@x")) is None


def test_the_key_names_the_account(tmp_path: Path) -> None:
    storage = FakeSecureStorage()
    asyncio.run(SecurePasswords(storage).set("jane@https://cloud/dav", "pw"))
    assert list(storage.values) == ["escale.app-password.jane@https://cloud/dav"]


def test_a_phone_uses_the_secure_storage_and_linux_the_keyring() -> None:
    made: list[str] = []

    def storage() -> Any:
        made.append("secure")
        return FakeSecureStorage()

    phone = cast(ft.Page, FakePage(platform=ft.PagePlatform.ANDROID))
    linux = cast(ft.Page, FakePage(platform=ft.PagePlatform.LINUX))
    assert isinstance(passwords_for(phone, storage), SecurePasswords)
    assert isinstance(passwords_for(linux, storage), SystemKeyring)
    web_phone = cast(ft.Page, FakePage(platform=ft.PagePlatform.ANDROID, web=True))
    assert isinstance(passwords_for(web_phone, storage), SystemKeyring)
    assert made == ["secure"]


def test_the_password_is_read_once_the_storage_reached_the_phone(tmp_path: Path) -> None:
    # a Flet service created before the page is sent answers nothing: the first APK
    # read no password at start and the account was not connected again (S069)
    from escale_flet.app import restore_account

    page = FakePage(platform=ft.PagePlatform.ANDROID)

    class NotSentYet(FakeSecureStorage):
        async def get(self, key: str) -> str | None:
            if page.updates == 0:
                raise TimeoutError("the service is not on the client yet")
            return await super().get(key)

    storage = NotSentYet()
    settings = SettingsFile(tmp_path / "settings.json")
    server = FakeNextcloud(["Personal"])
    first = Account(settings, SecurePasswords(storage), lambda *_: server)
    assert asyncio.run(first.connect("cloud.example.org", "jane", "app-pw"))
    again = Account(settings, SecurePasswords(storage), lambda *_: server)
    asyncio.run(restore_account(cast(ft.Page, page), again))
    assert again.connected
