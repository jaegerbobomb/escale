"""Application entry point."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import flet as ft

from escale_core import i18n
from escale_core.account import Account
from escale_core.adapters.freedesktop_notifier import FreedesktopNotifier
from escale_core.adapters.kitinerary_cli import KitineraryCli
from escale_core.adapters.nextcloud_dav import CalDav, NextcloudDav
from escale_core.adapters.transitous_addresses import TransitousAddresses
from escale_core.adapters.transitous_board import TransitousBoard
from escale_core.adapters.transitous_planner import TransitousPlanner
from escale_core.barcodes import reader
from escale_core.departures import guarded_pair
from escale_core.documents import Documents
from escale_core.home_place import GatedFinder
from escale_core.importer import Importer
from escale_core.inbox import Inbox
from escale_core.notifications import Notifier
from escale_core.osm import OpenStreetMap
from escale_core.pass_changes import PassChanges
from escale_core.pass_updates import PassUpdates
from escale_core.passes import PassBook
from escale_core.passwords import PasswordStore
from escale_core.reminders import ReminderPlanner
from escale_core.settings import REMINDERS, NetworkSources, SettingsFile, default_config_dir
from escale_core.shared_place import GoogleLinks
from escale_core.sources import GOOGLE_LINKS, OSM_PLACES, PASS_UPDATES, TRANSIT_LIVE, WEATHER
from escale_core.sqlite_store import SqliteReservationStore, default_data_dir
from escale_core.store import identity
from escale_core.sync import Sync
from escale_core.transitous import Transitous
from escale_core.weather import MetNorway
from escale_flet import demo
from escale_flet.phone_passwords import SecurePasswords, SecureStorage
from escale_flet.shell import Shell

APP_ID = "io.github.jaegerbobomb.Escale"
"""The application ID: desktop entry, MIME declaration, future Flatpak (ADR-0010)."""
ASSETS_DIR = Path(__file__).parent / "assets"
SYNC_EVERY_S = 600
"""While the app is open, the calendar is synced this often (S008a)."""

log = logging.getLogger(__name__)

PHONES = (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
APP_STORAGE = "FLET_APP_STORAGE_DATA"
"""Set by Flet in a packaged app: on a phone, the app's private folder (S013)."""


def storage_dirs(page: ft.Page, env: Mapping[str, str] = os.environ) -> tuple[Path, Path]:
    """Where the data and the settings go: the XDG folders, except in the app built for a
    phone, which has no home folder of its own and keeps both in its private storage.
    Flet sets ``FLET_APP_STORAGE_DATA`` on Linux too, so the platform decides; a phone's
    browser on the web server (``page.web``) uses the server's folders."""
    phone = env.get(APP_STORAGE) if page.platform in PHONES and not page.web else None
    if phone:
        folder = Path(phone) / "escale"
        return folder, folder
    return default_data_dir(env), default_config_dir(env)


async def keep_in_sync(shell: Shell) -> None:
    """At start, then every ``SYNC_EVERY_S``; a failure waits for the next round."""
    while True:
        try:
            await shell.synchronise()
        except Exception:
            log.exception("calendar sync failed")
        await asyncio.sleep(SYNC_EVERY_S)


WATCH_EVERY_S = 5
"""How often the watched folder is looked at (S053)."""


async def keep_watching(shell: Shell) -> None:
    """The watched folder (S053): a look every ``WATCH_EVERY_S``; the shell does nothing
    while it is off, or on a phone."""
    while True:
        try:
            await shell.watch_folder()
        except Exception:
            log.exception("watched folder failed")
        await asyncio.sleep(WATCH_EVERY_S)


LIVE_EVERY_S = 120
"""How often the trains of the trip on screen are asked again, when due (S040b)."""


async def keep_live(shell: Shell) -> None:
    """Live data while the app runs (S040b): an ask every ``LIVE_EVERY_S`` when a train
    or bus leaves within the next hours or is under way; nothing in the background."""
    while True:
        await asyncio.sleep(LIVE_EVERY_S)
        try:
            if shell.live_due():
                await shell.load_live()
            if shell.passes_due():  # at most every 15 minutes (S045a)
                await shell.load_passes(shell.trip)
        except Exception:
            log.exception("live data failed")


def listen_for_shares(page: ft.Page, shell: Shell) -> object | None:
    """Escale as a share target on Android (S025b): each share, the one that opened the
    app included, goes to the shell. Elsewhere there is no share target."""
    if page.platform != ft.PagePlatform.ANDROID:
        return None
    from escale_flet.share import EscaleShare, SharedEvent, items_of

    def shared(e: SharedEvent) -> None:
        page.run_task(shell.receive_shared, items_of({"items": e.items}))

    service = EscaleShare(on_shared=shared)  # a Flet service: joins the current page
    shell.share_target = service  # kept, so that it lives as long as the app
    return service


def notifier_for(
    page: ft.Page, on_opened: Callable[[str], object] | None = None
) -> Notifier | None:
    """Who tells what a refresh found: Android's notifications on a phone (S041c), the
    desktop's on Linux (S041a); nothing elsewhere yet. ``on_opened``: a tapped
    notification's booking (S083)."""
    if page.platform == ft.PagePlatform.ANDROID and not page.web:
        from escale_flet.phone_notify import phone_notifier

        found: Notifier = phone_notifier(on_opened)  # a Flet service: joins the page
        return found
    if sys.platform == "linux" and page.platform not in PHONES:
        return FreedesktopNotifier()
    return None


def reminders_for(notifier: Notifier | None) -> ReminderPlanner | None:
    """The departure reminders (S041d): the phone's notifier plans them too."""
    from escale_flet.phone_notify import PhoneNotifier, phone_reminders

    if isinstance(notifier, PhoneNotifier):
        planner: ReminderPlanner = phone_reminders(notifier)
        return planner
    return None


def _secure_storage() -> SecureStorage:
    from flet_secure_storage import SecureStorage as FletSecureStorage

    storage: SecureStorage = FletSecureStorage()  # a Flet service: joins the current page
    return storage


def passwords_for(
    page: ft.Page, secure_storage: Callable[[], SecureStorage] = _secure_storage
) -> PasswordStore:
    """Where the app password goes: the system keyring, or on a phone the secure storage
    (S069), which Python's ``keyring`` cannot reach. A phone's browser on the web
    server uses the server's keyring."""
    if page.platform in PHONES and not page.web:
        return SecurePasswords(secure_storage())
    # here only: a phone's build has no keyring (S099, ADR-0018)
    from escale_core.adapters.system_keyring import SystemKeyring

    return SystemKeyring()


async def restore_account(page: ft.Page, account: Account) -> None:
    """The account saved on this device. On a phone the password is in the secure
    storage, a Flet service: it answers only once the page has carried it to the
    phone, so the page is sent first (S069)."""
    page.update()
    await account.restore()


def _codes(locales: Sequence[ft.Locale]) -> list[str]:
    return [
        f"{lo.language_code}_{lo.country_code}" if lo.country_code else lo.language_code
        for lo in locales
    ]


async def system_language(page: ft.Page, env: Mapping[str, str] = os.environ) -> str | None:
    """The first of the system's languages Escale speaks (S094c): Flet's device locales,
    else the environment's (``LANGUAGE``, ``LC_ALL``, ``LC_MESSAGES``, ``LANG``)."""
    with contextlib.suppress(Exception):  # an old client, a web page without the call
        info = await page.get_device_info()
        if info is not None and info.locales:
            return i18n.pick(_codes(info.locales))
    found = [env.get(name, "") for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")]
    return i18n.pick(code for value in found for code in value.split(":") if code)


async def main(page: ft.Page, opened: Path | None = None) -> None:
    """The app; ``opened`` is a file given on the command line ("Open with", S025a)."""
    if os.environ.get("ESCALE_LOCALES"):  # a catalogue folder of one's own (S094b)
        i18n.LOCALES = Path(os.environ["ESCALE_LOCALES"])
    forced = os.environ.get("ESCALE_LANGUAGE")  # a language forced (screenshots, tests)
    i18n.use(forced if forced is not None else await system_language(page))  # S094c
    if demo.enabled():
        await demo.run(page)
        return
    data_dir, config_dir = storage_dirs(page)
    store = SqliteReservationStore(data_dir)
    settings = SettingsFile(config_dir / "settings.json")
    account = Account(settings, passwords_for(page), NextcloudDav, caldav_for=CalDav)  # S095a
    await restore_account(page, account)
    passes = PassBook(data_dir)
    inbox = Inbox(data_dir / "inbox")  # S025c
    sync = Sync(
        store,
        account,
        lambda: settings.option(REMINDERS, True),
        passes,
        inbox,
        lambda r: settings.leave_home().get(identity(r)),  # S098
    )
    sources = NetworkSources(settings)
    importer = Importer(KitineraryCli(), store, passes)

    def tapped(key: str) -> None:
        page.run_task(shell.open_from_notification, key)

    # S042a, S086, ADR-0014: another provider is another adapter here
    planner, departures = guarded_pair(
        TransitousPlanner(),
        TransitousBoard(),
        allowed=lambda: sources.enabled(TRANSIT_LIVE),
        clock=lambda: datetime.now(UTC),
    )
    shell = Shell(
        importer=importer,
        account=account,
        sync=sync.run,
        documents=Documents(store, account),
        sources=sources,
        places=OpenStreetMap(allowed=lambda: sources.enabled(OSM_PLACES)),
        weather=MetNorway(allowed=lambda: sources.enabled(WEATHER)),
        live=Transitous(allowed=lambda: sources.enabled(TRANSIT_LIVE)),
        # S041a, S041c; S083: a tapped notification opens its booking's ticket
        notifier=(notifier := notifier_for(page, tapped)),
        reminders=reminders_for(notifier),  # S041d
        planner=planner,
        departures=departures,
        # S043c: the home place, found with Transitous while its source is on
        addresses=GatedFinder(TransitousAddresses(), lambda: sources.enabled(TRANSIT_LIVE)),
        google_links=GoogleLinks(allowed=lambda: sources.enabled(GOOGLE_LINKS)),
        options=settings,
        pass_updates=PassUpdates(store, importer, lambda: sources.enabled(PASS_UPDATES)),
        pass_changes=PassChanges(data_dir / "pass-changes.json", lambda: datetime.now(UTC)),
        inbox=inbox,
        barcodes=reader(),  # S026a: zxing-cpp on Linux; S026b: zbar on a phone
    )
    shell.mount(page)
    if forced is None:

        def language_changed(e: ft.LocaleChangeEvent) -> None:
            i18n.use(i18n.pick(_codes(e.locales)))
            shell.retranslate()

        page.on_locale_change = language_changed
    await shell.refresh()
    page.run_task(keep_in_sync, shell)
    page.run_task(keep_watching, shell)
    page.run_task(keep_live, shell)
    listen_for_shares(page, shell)
    if opened is not None:
        await shell.open_file(opened)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="escale")
    parser.add_argument("--web", action="store_true", help="serve the app over HTTP")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument(
        "file", nargs="?", type=Path, help="a ticket or an export to import (S025a)"
    )
    return parser.parse_args(argv)


def run(argv: list[str] | None = None) -> None:
    """Start the app: a desktop window by default, or a local web server with ``--web``;
    with a file, its import confirmation opens first."""
    args = parse_args(argv)
    opened: Path | None = args.file.resolve() if args.file else None

    async def start(page: ft.Page) -> None:
        await main(page, opened)

    ft.run(
        start,
        host=args.host if args.web else None,
        port=args.port,
        view=None if args.web else ft.AppView.FLET_APP,
        assets_dir=str(ASSETS_DIR),
        no_cdn=True,
    )
