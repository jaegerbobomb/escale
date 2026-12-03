"""S025b — the share target is created on Android only, and hands its items over."""

from __future__ import annotations

from typing import Any

import flet as ft

from escale_flet.app import listen_for_shares
from escale_flet.share import SharedItem


class Page:
    def __init__(self, platform: ft.PagePlatform) -> None:
        self.platform = platform
        self.tasks: list[tuple[Any, tuple[Any, ...]]] = []

    def run_task(self, handler: Any, *args: Any) -> None:
        self.tasks.append((handler, args))


class Shell:
    share_target: object | None = None

    async def receive_shared(self, items: list[SharedItem]) -> None: ...


def test_no_share_target_on_linux() -> None:
    assert listen_for_shares(Page(ft.PagePlatform.LINUX), Shell()) is None  # type: ignore[arg-type]


def test_flet_resolves_the_shared_event_type() -> None:
    # A share on a phone crashed with "[resolve error] on_shared: tuple index out of
    # range": Flet reads the handler's annotation to build the event, and a postponed
    # (string) annotation is not one it can read.
    from flet.controls.control_event import get_event_field_type

    from escale_flet.share import EscaleShare, SharedEvent

    assert get_event_field_type(EscaleShare(), "on_shared") is SharedEvent
