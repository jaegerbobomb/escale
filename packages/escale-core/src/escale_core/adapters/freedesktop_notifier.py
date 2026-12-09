"""Desktop notifications on Linux (S041a): the freedesktop notification service.

``org.freedesktop.Notifications.Notify`` on the session D-Bus, which GNOME Shell, KDE
Plasma and most notification daemons answer, called through ``jeepney`` (MIT, pure
Python, already there on Linux as ``keyring``'s). ``desktop-entry`` names the app, so
the desktop shows its icon and lets the user silence it in its own settings.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from escale_core.notifications import Notice

log = logging.getLogger(__name__)

APP_ID = "io.github.jaegerbobomb.Escale"
"""ADR-0010; also the desktop entry's name."""
_SERVICE = "org.freedesktop.Notifications"
_PATH = "/org/freedesktop/Notifications"


@dataclass
class FreedesktopNotifier:
    """``bus``: the session bus, or a D-Bus address (the tests' own bus)."""

    bus: str = "SESSION"
    timeout: float = 2.0

    def _send(self, notice: Notice) -> int:
        from jeepney import DBusAddress, new_method_call
        from jeepney.io.blocking import open_dbus_connection

        address = DBusAddress(_PATH, bus_name=_SERVICE, interface=_SERVICE)
        call = new_method_call(
            address,
            "Notify",
            "susssasa{sv}i",
            (
                "Escale",
                0,  # a new notification, not one replaced
                APP_ID,
                notice.title,
                "\n".join(notice.lines),
                [],
                {"desktop-entry": ("s", APP_ID)},
                -1,  # the server's own timeout
            ),
        )
        with open_dbus_connection(bus=self.bus, auth_timeout=self.timeout) as connection:
            reply = connection.send_and_get_reply(call, timeout=self.timeout)
        number: int = reply.body[0]
        return number

    async def notify(self, notice: Notice) -> None:
        try:
            await asyncio.to_thread(self._send, notice)
        except Exception as error:  # no session bus, no service, an error reply
            log.warning("No desktop notification: %s: %s", type(error).__name__, error)
