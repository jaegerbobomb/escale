"""The Inbox (S025c): files a phone cannot read, waiting for Escale on Linux.

A card at the top of the My trips page, shown only while the Inbox holds a file, opens a
sheet listing them. On a phone a file can be removed; on Linux it can also be imported.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable, Sequence
from typing import Any

import flet as ft

from escale_core.i18n import N_, tr
from escale_core.inbox import InboxItem
from escale_flet.import_sheet import _sheet
from escale_flet.timeline import CARD_RADIUS

WAITING = N_("Waiting for import on Linux")
FROM_PHONE = N_("Shared to Escale on a phone, to import")


def inbox_card(
    items: Sequence[InboxItem], phone: bool, on_open: Callable[[Any], Any]
) -> ft.Control:
    soft = ft.Colors.with_opacity(0.13, ft.Colors.SECONDARY)
    return ft.Container(
        ft.Row(
            [
                ft.Container(
                    ft.Icon(ft.Icons.INBOX_OUTLINED, size=18, color=ft.Colors.SECONDARY),
                    width=36,
                    height=36,
                    border_radius=10,
                    bgcolor=soft,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(
                    [
                        ft.Text(
                            tr("Inbox · {n}").format(n=len(items)),
                            size=16,
                            weight=ft.FontWeight.W_700,
                        ),
                        ft.Text(
                            tr(WAITING) if phone else tr(FROM_PHONE),
                            size=12.5,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=3,
                    expand=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
            spacing=12,
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=CARD_RADIUS,
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        on_click=on_open,
        ink=True,
        data={"inbox_card": True},
    )


def _status(item: InboxItem, phone: bool) -> str:
    if not phone:
        return tr("On your Nextcloud")
    return (
        tr(WAITING)
        if item.sent
        else tr("{waiting} · not on your Nextcloud yet").format(waiting=tr(WAITING))
    )


ASK = N_("Remove from this device and your Nextcloud?")


def _shown(holder: ft.Container, content: ft.Control) -> None:
    holder.content = content
    with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
        holder.update()


def _row(
    item: InboxItem,
    phone: bool,
    on_import: Callable[[str], Any] | None,
    on_remove: Callable[[str], Any],
    label: str = "Import",
) -> ft.Control:
    """A file; its bin asks in place, as removing a card does (S055a)."""
    name = item.name
    holder = ft.Container()
    asking = ft.Container(padding=ft.Padding.only(left=16, right=12, top=10, bottom=8))
    actions: list[ft.Control] = []
    if on_import is not None:
        actions.append(
            ft.TextButton(label, on_click=lambda _: on_import(name), data={"inbox_import": name})
        )
    actions.append(
        ft.IconButton(
            ft.Icons.DELETE_OUTLINE,
            tooltip=tr("Remove from the Inbox and your Nextcloud"),
            on_click=lambda _: _shown(holder, asking),
            data={"inbox_remove": name},
        )
    )
    tile = ft.ListTile(
        leading=ft.Icon(ft.Icons.DESCRIPTION_OUTLINED),
        title=ft.Text(name, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
        subtitle=ft.Text(_status(item, phone)),
        trailing=ft.Row(actions, spacing=0, tight=True),
        data={"inbox": name},
    )
    asking.content = ft.Column(
        [
            ft.Text(name, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ft.Text(tr(ASK), color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row(
                [
                    ft.TextButton(
                        tr("Cancel"),
                        on_click=lambda _: _shown(holder, tile),
                        data={"inbox_keep": name},
                    ),
                    ft.FilledButton(
                        tr("Remove"),
                        on_click=lambda _: on_remove(name),
                        style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                        data={"inbox_confirm_remove": name},
                    ),
                ],
                alignment=ft.MainAxisAlignment.END,
                wrap=True,
            ),
        ],
        spacing=4,
        tight=True,
    )
    holder.content = tile
    return holder


def inbox_sheet(
    items: Sequence[InboxItem],
    phone: bool,
    on_import: Callable[[str], Any] | None,
    on_remove: Callable[[str], Any],
    on_close: Callable[[Any], Any],
) -> ft.BottomSheet:
    """The Inbox's files; ``on_import``: on Linux, or on a phone whose Nextcloud reads
    them (S096, labelled "Read")."""
    rows: list[ft.Control] = []
    for item in items:
        if rows:
            rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
        rows.append(_row(item, phone, on_import, on_remove, tr("Read") if phone else tr("Import")))
    listed = ft.Container(
        ft.Column(rows, spacing=0, tight=True),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=12,
    )
    note = ft.Text(
        tr(
            "Escale reads tickets on Linux. These files wait here, and in Escale/inbox on "
            "your Nextcloud, until Escale on your computer imports them."
        )
        if phone
        else tr(
            "Files shared to Escale on a phone. An imported file leaves the Inbox; one "
            "Escale cannot read stays here and in Escale/inbox on your Nextcloud."
        ),
        color=ft.Colors.ON_SURFACE_VARIANT,
    )
    return _sheet(tr("Inbox"), [note, listed], [ft.TextButton(tr("Close"), on_click=on_close)])


READ_WITH_NEXTCLOUD = N_("Read with my Nextcloud")


def kept_sheet(
    connected: bool,
    on_close: Callable[[Any], Any],
    why: str | None = None,
    on_read: Callable[[Any], Any] | None = None,
) -> ft.BottomSheet:
    """A file the phone cannot read, kept in the Inbox (S025c); ``why`` replaces the
    first sentence (a barcode the phone cannot read, S026b); ``on_read``: the Nextcloud
    can read it now (S096)."""
    where = (
        tr(
            "It waits in the Inbox, on the My trips page, and goes to Escale/inbox on your "
            "Nextcloud: Escale on your computer imports it from there."
        )
        if connected
        else tr(
            "It waits in the Inbox, on the My trips page. Connect your Nextcloud so that "
            "Escale on your computer can import it."
        )
    )
    said = f"{why or tr('Escale reads tickets on Linux.')} {where}"
    if on_read is None:
        return _sheet(
            tr("Import on your computer"),
            [ft.Text(said)],
            [ft.FilledButton("OK", on_click=on_close)],
        )
    return _sheet(
        tr("Read this ticket"),
        [
            ft.Text(
                (f"{why} " if why else "")
                + tr(
                    "Escale cannot read tickets on a phone, but your Nextcloud can, once its "
                    "kitinerary app is set up. Otherwise the file waits in the Inbox, on the My "
                    "trips page, for Escale on your computer."
                )
            )
        ],
        [
            ft.TextButton(tr("Later"), on_click=on_close),
            ft.FilledButton(tr(READ_WITH_NEXTCLOUD), on_click=on_read, data={"read": True}),
        ],
    )
