"""Shares from other apps on Android (S025b, ADR-0009): Escale's ``escale-share``
extension, a Flet service whose Dart side wraps ``receive_sharing_intent``.

Only a built APK has the Dart side (``src/flutter/flet_escale_share``, packaged with
this distribution so that ``flet build`` finds it); elsewhere the service is never
created.

No ``from __future__ import annotations`` here: Flet reads ``on_shared``'s annotation
at run time to build the event, and cannot read a postponed (string) one.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import flet as ft
from flet.controls.base_control import control
from flet.controls.services.service import Service


@dataclass(frozen=True)
class SharedItem:
    """One thing shared: a file's path, or the text or link itself."""

    path: str
    type: str
    """``text``, ``url``, ``file``, ``image`` or ``video``, as the plugin names them."""
    mime_type: str | None

    @property
    def is_text(self) -> bool:
        return self.type in ("text", "url")


def items_of(payload: Mapping[str, Any]) -> list[SharedItem]:
    """The items of the Dart side's ``shared`` event; anything malformed left out."""
    found: list[SharedItem] = []
    for item in payload.get("items") or ():
        if isinstance(item, Mapping) and isinstance(item.get("path"), str):
            mime = item.get("mime_type")
            found.append(
                SharedItem(
                    item["path"], str(item.get("type")), mime if isinstance(mime, str) else None
                )
            )
    return found


@dataclass
class SharedEvent(ft.Event["EscaleShare"]):
    """Something was shared to Escale."""

    items: list[dict[str, Any]] = field(default_factory=list)


@control("EscaleShare")
class EscaleShare(Service):
    """The share target; ``on_shared`` gets each share, the one that opened the app
    included."""

    on_shared: ft.EventHandler[SharedEvent] | None = None
