"""The Nextcloud adapter: CalDAV and WebDAV through the ``caldav`` library (S006a).

``caldav``'s client is synchronous; each call runs in a worker thread. Its errors are
turned into ``NextcloudError``s the service understands.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any, TypeVar
from urllib.parse import quote, unquote, urljoin
from xml.etree import ElementTree
from xml.sax.saxutils import escape

import niquests
from caldav.davclient import DAVClient
from caldav.lib import error as dav_error
from niquests import exceptions as http_error

from escale_core.nextcloud import (
    Calendar,
    ChangeRefused,
    Changes,
    CredentialsRefused,
    EventChanged,
    NextcloudError,
    NotNextcloud,
    RemoteEvent,
    ServerBusy,
    ServerUnreachable,
    endpoints,
)

T = TypeVar("T")
_SYNC_COLLECTION = """<?xml version="1.0" encoding="utf-8"?>
<d:sync-collection xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:sync-token>{token}</d:sync-token>
  <d:sync-level>1</d:sync-level>
  <d:prop><d:getetag/><c:calendar-data/></d:prop>
</d:sync-collection>"""
TIMEOUT_S = 20
_PROPFIND = b"""<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:"><d:prop><d:resourcetype/></d:prop></d:propfind>"""


class NextcloudDav:
    """One account on one server: ``url`` as the user typed it, a login, an app password."""

    has_files = True
    """A Nextcloud keeps the ticket files, passes and inbox too (S009, S055b, S025c)."""

    def __init__(self, url: str, login: str, password: str) -> None:
        self._dav, self._files = endpoints(url, login)
        self._login, self._password = login, password
        self._client = DAVClient(
            url=self._dav, username=login, password=password, timeout=TIMEOUT_S
        )

    async def _run(self, work: Callable[[], T]) -> T:
        try:
            return await asyncio.to_thread(work)
        except dav_error.AuthorizationError as e:
            raise CredentialsRefused from e
        except (http_error.ConnectionError, http_error.Timeout, OSError) as e:
            raise ServerUnreachable from e
        except dav_error.RateLimitError as e:
            raise ServerBusy from e
        except dav_error.DAVError as e:
            raise NotNextcloud(str(e)) from e
        except NextcloudError:
            raise

    async def calendars(self) -> list[Calendar]:
        def work() -> list[Calendar]:
            return [
                Calendar(c.get_display_name() or str(c.url), str(c.url))
                for c in self._client.principal().calendars()  # type: ignore[no-untyped-call]
            ]

        return await self._run(work)

    async def create_calendar(self, name: str) -> Calendar:
        def work() -> Calendar:
            created = self._client.principal().make_calendar(name=name)  # type: ignore[no-untyped-call]
            return Calendar(name, str(created.url))

        return await self._run(work)

    async def folder_exists(self, name: str) -> bool:
        def work() -> bool:
            response = self._client.propfind(self._folder(name), depth=0)
            if response.status == 401:
                raise dav_error.AuthorizationError(self._files)
            return bool(response.status == 207)

        return await self._run(work)

    async def create_folder(self, name: str) -> None:
        def work() -> None:
            self._client.mkcol(self._folder(name), "")

        await self._run(work)

    async def file_exists(self, path: str) -> bool:
        def work() -> bool:
            response = self._client.propfind(self._file(path), depth=0)
            if response.status == 401:
                raise dav_error.AuthorizationError(self._files)
            return bool(response.status == 207)

        return await self._run(work)

    async def put_file(self, path: str, content: bytes, content_type: str) -> bool:
        headers = {"Content-Type": content_type, "If-None-Match": "*"}

        def put() -> int:
            # not through caldav: it turns a plain body's line ends into CRLF, and it
            # decodes every body as UTF-8 to log it (caldav 3.7, even with debug logging
            # off), which fails on a real PDF's binary bytes (S013)
            response = niquests.put(
                self._file(path),
                data=content,
                headers=headers,
                auth=(self._login, self._password),
                timeout=TIMEOUT_S,
            )
            status = response.status_code or 0
            if status == 401:
                raise dav_error.AuthorizationError(path)
            if status == 429:
                raise dav_error.RateLimitError(path)
            return status

        def work() -> bool:
            status = put()
            # a folder on the way is missing: 409 Conflict, as RFC 4918 (9.7.1) says,
            # or 404, as some Nextcloud servers answer
            if status in (404, 409):
                self._make_folders(path)
                status = put()
            if status == 412:  # already there: a document never changes
                return False
            if status >= 400:
                raise ChangeRefused(f"PUT {path.rsplit('/', 1)[-1]}: {status}")
            return True

        return await self._run(work)

    async def get_file(self, path: str) -> bytes | None:
        def work() -> bytes | None:
            # not through caldav: its responses turn CRLF into LF, which breaks a PDF
            response = niquests.get(
                self._file(path), auth=(self._login, self._password), timeout=TIMEOUT_S
            )
            status = response.status_code or 0
            if status == 404:
                return None
            if status == 401:
                raise dav_error.AuthorizationError(path)
            if status == 429:
                raise dav_error.RateLimitError(path)
            if status >= 400 or status == 0:
                raise dav_error.NotFoundError(f"{status}")
            return bytes(response.content or b"")

        return await self._run(work)

    def _status(self, response: niquests.Response, what: str) -> int:
        status = response.status_code or 0
        if status == 401:
            raise dav_error.AuthorizationError(what)
        if status == 429:
            raise dav_error.RateLimitError(what)
        return status

    async def list_files(self, folder: str) -> list[str]:
        def work() -> list[str]:
            response = niquests.request(
                "PROPFIND",
                self._file(folder.rstrip("/")) + "/",
                data=_PROPFIND,
                headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
                auth=(self._login, self._password),
                timeout=TIMEOUT_S,
            )
            status = self._status(response, folder)
            if status == 404:
                return []
            if status != 207:
                raise dav_error.NotFoundError(f"PROPFIND {folder}: {status}")
            names: list[str] = []
            for item in ElementTree.fromstring(response.content or b"").iter("{DAV:}response"):
                href = item.findtext("{DAV:}href") or ""
                folder_type = item.find(".//{DAV:}resourcetype/{DAV:}collection")
                name = unquote(href.rstrip("/").rsplit("/", 1)[-1])
                if folder_type is None and name:
                    names.append(name)
            return sorted(names)

        return await self._run(work)

    async def replace_file(self, path: str, content: bytes, content_type: str) -> None:
        def put() -> int:
            response = niquests.put(
                self._file(path),
                data=content,
                headers={"Content-Type": content_type},
                auth=(self._login, self._password),
                timeout=TIMEOUT_S,
            )
            return self._status(response, path)

        def work() -> None:
            status = put()
            if status in (404, 409):  # a folder on the way is missing, as in put_file
                self._make_folders(path)
                status = put()
            if status >= 400 or status == 0:
                raise ChangeRefused(f"PUT {path.rsplit('/', 1)[-1]}: {status}")

        await self._run(work)

    async def delete_file(self, path: str) -> None:
        def work() -> None:
            response = niquests.delete(
                self._file(path), auth=(self._login, self._password), timeout=TIMEOUT_S
            )
            status = self._status(response, path)
            if status >= 400 and status != 404:
                raise ChangeRefused(f"DELETE {path.rsplit('/', 1)[-1]}: {status}")

        await self._run(work)

    def _make_folders(self, path: str) -> None:
        parts = path.split("/")[:-1]
        for n in range(1, len(parts) + 1):
            made = self._client.mkcol(self._file("/".join(parts[:n])) + "/", "")
            if made.status not in (201, 405):  # 405: already there
                folder = "/".join(parts[:n])
                raise ChangeRefused(f"MKCOL {folder}: {made.status} {made.reason}")

    async def put_event(self, href: str, ics: bytes, etag: str | None) -> str | None:
        headers = {"Content-Type": "text/calendar; charset=utf-8"}
        headers.update({"If-Match": etag} if etag else {"If-None-Match": "*"})

        def work() -> str | None:
            response = self._client.put(href, ics.decode(), headers)
            if response.status == 412:
                raise EventChanged
            if response.status == 401:
                raise dav_error.AuthorizationError(href)
            if response.status >= 400:
                name = href.rstrip("/").rsplit("/", 1)[-1]
                raise ChangeRefused(f"PUT {name}: {response.status} {response.reason}")
            tag = response.headers.get("ETag")
            return str(tag) if tag else None

        return await self._run(work)

    async def delete_event(self, href: str, etag: str | None) -> None:
        headers = {"If-Match": etag} if etag else {}

        def work() -> None:
            response = self._client.request(href, "DELETE", "", headers)
            if response.status == 412:
                # Nextcloud also answers 412 when the event is already gone: If-Match
                # fails on a missing resource (RFC 7232). Gone is what was asked.
                if self._client.request(href).status == 404:
                    return
                raise EventChanged
            if response.status == 401:
                raise dav_error.AuthorizationError(href)
            if response.status >= 400 and response.status != 404:  # 404: already gone
                name = href.rstrip("/").rsplit("/", 1)[-1]
                raise ChangeRefused(f"DELETE {name}: {response.status} {response.reason}")

        await self._run(work)

    async def get_event(self, href: str) -> RemoteEvent | None:
        def work() -> RemoteEvent | None:
            response = self._client.request(href)
            if response.status == 404:
                return None
            if response.status >= 400:
                raise dav_error.NotFoundError(f"{response.status} {response.reason}")
            tag = response.headers.get("ETag")
            body = response.raw
            return RemoteEvent(
                href,
                str(tag) if tag else None,
                body if isinstance(body, bytes) else str(body).encode(),
            )

        return await self._run(work)

    async def changes(self, calendar: str, token: str | None) -> Changes:
        def report(token: str | None) -> Any:
            body = _SYNC_COLLECTION.format(token=escape(token or ""))
            return self._client.request(
                calendar, "REPORT", body, {"Depth": "0", "Content-Type": "application/xml"}
            )

        def work() -> Changes:
            # A refused token (Nextcloud: 403, which caldav raises as an authorisation
            # error) means starting over with a full listing; refused credentials fail
            # that one too.
            try:
                response, full = report(token), token is None
            except dav_error.AuthorizationError:
                if token is None:
                    raise
                response, full = report(None), True
            if response.status in (400, 403, 409, 412) and token is not None:
                response, full = report(None), True
            if response.status == 401:
                raise dav_error.AuthorizationError(calendar)
            result = response.parse_sync_collection()
            changed = tuple(
                RemoteEvent(urljoin(calendar, c.href), c.etag, c.calendar_data.encode())
                for c in result.changed
                if c.calendar_data
            )
            removed = tuple(urljoin(calendar, href) for href in result.deleted)
            return Changes(result.sync_token, changed, removed, full)

        return await self._run(work)

    def _file(self, path: str) -> str:
        return self._files + quote(path)

    def _folder(self, name: str) -> str:
        return f"{self._files}{name}/"


class CalDav(NextcloudDav):
    """A CalDAV server that is not a Nextcloud (S095a): its calendars, and no files.

    Its DAV root is the address as typed, else ``/.well-known/caldav`` (RFC 6764)."""

    has_files = False

    def __init__(self, url: str, login: str, password: str) -> None:
        base = url.strip().rstrip("/")
        if "://" not in base:
            base = "https://" + base
        self._roots = [base + "/", urljoin(base + "/", "/.well-known/caldav")]
        self._dav, self._files = self._roots[0], ""
        self._login, self._password = login, password
        self._client = DAVClient(
            url=self._dav, username=login, password=password, timeout=TIMEOUT_S
        )

    async def calendars(self) -> list[Calendar]:
        try:
            return await super().calendars()
        except NotNextcloud:
            if self._dav == self._roots[-1]:
                raise
            self._dav = self._roots[-1]  # the well-known address
            self._client = DAVClient(
                url=self._dav, username=self._login, password=self._password, timeout=TIMEOUT_S
            )
            return await super().calendars()
