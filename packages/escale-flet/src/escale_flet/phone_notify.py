"""Android notifications while Escale runs (S041c): Escale's ``escale-notify`` extension,
a Flet service whose Dart side wraps ``flutter_local_notifications`` (BSD-3-Clause).

``PhoneNotifier`` is the core's ``Notifier`` on a phone, as ``FreedesktopNotifier`` is
on Linux. Only a built APK has the Dart side (``src/flutter/flet_escale_notify``); on
Android 13 and later it asks for the notification permission the first time one is
shown. Refused, or failing, a notice is lost: the change stays shown in the app.

No ``from __future__ import annotations`` here, as in ``share.py``: Flet reads a
service's annotations at run time.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from flet.controls.base_control import control
from flet.controls.services.service import Service

from escale_core.notifications import Notice
from escale_core.reminders import Reminder

log = logging.getLogger(__name__)

ANSWER_WITHIN = 120.0
"""Seconds: the first notification waits for the user to answer Android's question."""


@control("EscaleNotify")
class EscaleNotify(Service):
    """The phone's notifications."""

    async def notify(self, id: int, title: str, body: str, group: str) -> bool:
        """Show one notification; whether it was shown."""
        shown = await self._invoke_method(
            "notify",
            {"id": id, "title": title, "body": body, "group": group},
            timeout=ANSWER_WITHIN,
        )
        return shown is True

    async def plan(self, reminders: list[dict[str, Any]]) -> bool:
        """Replace the planned reminders (S041d); whether they were planned."""
        planned = await self._invoke_method("plan", {"reminders": reminders}, timeout=ANSWER_WITHIN)
        return planned is True


class Shows(Protocol):
    async def notify(self, id: int, title: str, body: str, group: str) -> bool: ...


class Plans(Protocol):
    async def plan(self, reminders: list[dict[str, Any]]) -> bool: ...


@dataclass
class PhoneNotifier:
    """``service``: ``EscaleNotify``, or a stand-in in the tests."""

    service: Shows
    shown: int = 0
    refused: int = 0

    async def notify(self, notice: Notice) -> None:
        number = self.shown + self.refused + 1  # each notice its own notification
        try:
            done = await self.service.notify(
                number, notice.title, "\n".join(notice.lines), notice.key
            )
        except Exception as error:  # no Dart side, a timeout, the plugin failing
            log.warning("No notification: %s: %s", type(error).__name__, error)
            done = False
        if done:
            self.shown += 1
        else:
            self.refused += 1


@dataclass
class PhoneReminders:
    """The core's ``ReminderPlanner`` on a phone (S041d): the reminders go to Android,
    which shows them at their time, Escale running or not. The same list is not sent
    twice, and an empty one only to clear reminders planned before (so that a phone
    with nothing to remind is not asked for the permission)."""

    service: Plans
    planned: tuple[Reminder, ...] | None = None

    async def plan(self, reminders: Sequence[Reminder]) -> None:
        wanted = tuple(reminders)
        if wanted == self.planned or (not wanted and not self.planned):
            return
        items = [
            {"at": int(m.at.timestamp() * 1000), "title": m.title, "body": m.body} for m in wanted
        ]
        try:
            done = await self.service.plan(items)
        except Exception as error:  # no Dart side, a timeout, the plugin failing
            log.warning("No reminders planned: %s: %s", type(error).__name__, error)
            done = False
        self.planned = wanted if done else None


def phone_notifier() -> Any:
    """The phone's notifier; its service joins the current page."""
    return PhoneNotifier(EscaleNotify())


def phone_reminders(notifier: Any) -> Any:
    """The phone's reminder planner, on the notifier's own service."""
    return PhoneReminders(notifier.service)
