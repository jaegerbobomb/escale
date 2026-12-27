"""Connecting to the user's Nextcloud (S006a, ADR-0004).

The calendar holds the reservations (CalDAV), the files hold the documents (WebDAV,
under ``Escale/``). This module checks an account and prepares it; the adapters that
talk to a server are in ``escale_core.adapters`` (``nextcloud_dav``, and a fake).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol
from urllib.parse import quote

from escale_core.i18n import N_, tr

TRIPS = "Trips"
"""The calendar Escale creates when the user has none to give it."""
FOLDER = "Escale"
"""The folder of the user's files that holds the documents (SPEC § Documents)."""


@dataclass(frozen=True)
class Calendar:
    name: str
    url: str


class Problem(Enum):
    """Why a connection failed, in words the UI can say."""

    REFUSED = N_("The server refused the login or the app password.")
    UNREACHABLE = N_("The server cannot be reached.")
    NOT_NEXTCLOUD = N_("No Nextcloud or CalDAV calendar found at this address.")
    CHANGED = N_("The event was changed on the server meanwhile.")
    BUSY = N_("The server asks to try again later.")
    REFUSED_CHANGE = N_("The server refused a change.")

    def text(self) -> str:
        """In the user's language (S094b)."""
        return tr(self.value)


class NextcloudError(Exception):
    problem: Problem

    def __init__(self, detail: str = "") -> None:
        super().__init__(detail)
        self.detail = detail
        """What failed, for the sync status (S066): the request, the item, the status."""


class CredentialsRefused(NextcloudError):
    problem = Problem.REFUSED


class ServerUnreachable(NextcloudError):
    problem = Problem.UNREACHABLE


class NotNextcloud(NextcloudError):
    problem = Problem.NOT_NEXTCLOUD


class ServerBusy(NextcloudError):
    """``429``: the server limits how often it is asked (S008b)."""

    problem = Problem.BUSY


class ChangeRefused(NextcloudError):
    """A write the server answered with an error (``4xx``/``5xx`` other than those
    above): this item is not on the server; the others can still go (S008a)."""

    problem = Problem.REFUSED_CHANGE


class EventChanged(NextcloudError):
    """``412``: the event is not in the state Escale last saw (S008a, S008c)."""

    problem = Problem.CHANGED


class NextcloudServer(Protocol):
    """What Escale needs from a Nextcloud; adapters raise ``NextcloudError``."""

    async def calendars(self) -> list[Calendar]: ...

    async def create_calendar(self, name: str) -> Calendar: ...

    async def folder_exists(self, name: str) -> bool: ...

    async def create_folder(self, name: str) -> None: ...

    async def file_exists(self, path: str) -> bool:
        """Whether ``path``, relative to the user's files, is there (S009a)."""
        ...

    async def put_file(self, path: str, content: bytes, content_type: str) -> bool:
        """Create the file at ``path`` and the folders it needs; a file already there is
        left as it is (``False``): a document never changes (S009a)."""
        ...

    async def get_file(self, path: str) -> bytes | None:
        """The content of the file at ``path``, unchanged; ``None`` when it is not there
        (S009b)."""
        ...

    async def list_files(self, folder: str) -> list[str]:
        """The names of the files in ``folder``, not its subfolders; none when the
        folder is not there (S055b)."""
        ...

    async def replace_file(self, path: str, content: bytes, content_type: str) -> None:
        """Write the file at ``path``, over the one there if any, and the folders it
        needs (S055b: a card changes when it is renewed)."""
        ...

    async def delete_file(self, path: str) -> None:
        """Delete the file at ``path``; nothing when it is not there (S055b)."""
        ...

    async def put_event(self, href: str, ics: bytes, etag: str | None) -> str | None:
        """Write a calendar object: a new one when ``etag`` is ``None``, else the one
        with that ETag; ``EventChanged`` otherwise. Returns its new ETag, if given."""
        ...

    async def get_event(self, href: str) -> RemoteEvent | None:
        """The calendar object at ``href``; ``None`` when it is gone (S008c)."""
        ...

    async def delete_event(self, href: str, etag: str | None) -> None:
        """Delete the calendar object at ``href``, the one with that ETag
        (``EventChanged`` otherwise); one already gone is fine (S036d)."""
        ...

    async def changes(self, calendar: str, token: str | None) -> Changes:
        """What changed in ``calendar`` since ``token`` (RFC 6578 ``sync-collection``);
        everything, as a full listing, when there is no token or the server refused it."""
        ...


@dataclass(frozen=True)
class RemoteEvent:
    href: str
    """Absolute URL of the calendar object."""
    etag: str | None
    ics: bytes


@dataclass(frozen=True)
class Changes:
    token: str | None
    changed: tuple[RemoteEvent, ...] = ()
    removed: tuple[str, ...] = ()
    full: bool = False
    """``changed`` lists every event of the calendar: one not listed is gone."""


@dataclass(frozen=True)
class Connection:
    calendars: tuple[Calendar, ...]
    problem: Problem | None = None


def event_href(calendar: str, uid: str) -> str:
    """Where Escale puts a new event: ``<calendar>/<uid>.ics``."""
    return f"{calendar.rstrip('/')}/{quote(uid, safe='')}.ics"


def has_files(server: object) -> bool:
    """Whether the server keeps files (S095a): a Nextcloud does, a CalDAV server does not;
    without, ticket files, passes and the inbox stay on the device."""
    return getattr(server, "has_files", True) is not False


def endpoints(url: str, login: str) -> tuple[str, str]:
    """The DAV root and the user's files root, from what the user typed as the server."""
    base = url.strip().rstrip("/")
    if "://" not in base:
        base = "https://" + base
    base = base.removesuffix("/index.php").rstrip("/")
    dav = base + "/remote.php/dav"
    return dav, f"{dav}/files/{quote(login, safe='')}/"


async def connect(server: NextcloudServer) -> Connection:
    """Check the account, list its calendars, make sure the ``Escale`` folder exists."""
    try:
        calendars = await server.calendars()
        if has_files(server) and not await server.folder_exists(FOLDER):  # S095a
            await server.create_folder(FOLDER)
    except NextcloudError as e:
        return Connection((), e.problem)
    return Connection(tuple(calendars))


async def create_trips_calendar(server: NextcloudServer) -> Calendar:
    """The "Trips" calendar, created unless it is already there."""
    for calendar in await server.calendars():
        if calendar.name == TRIPS:
            return calendar
    return await server.create_calendar(TRIPS)
