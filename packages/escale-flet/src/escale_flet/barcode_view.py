"""The codes found in a picture or a PDF, to choose the ticket's one (S026a)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from typing import Any

import flet as ft

from escale_core.barcodes import Found
from escale_core.i18n import N_, ngettext, tr
from escale_flet.import_sheet import _sheet

KIND = {
    "qr": N_("QR code"),
    "aztec": N_("Aztec code"),
    "pdf417": N_("PDF417 code"),
    "code128": N_("Code 128"),
    "datamatrix": N_("Data Matrix code"),
}


def _content(found: Found) -> str:
    if found.text is None:
        return tr("Binary content, {n} bytes").format(n=len(found.data))
    return found.text if len(found.text) <= 48 else found.text[:47] + "…"


def barcodes_sheet(
    found: Sequence[Found],
    on_pick: Callable[[Found], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
) -> ft.BottomSheet:
    """Several codes in one file: the user picks the ticket's."""

    def picked(f: Found) -> Callable[[Any], Awaitable[None]]:
        async def pick(_: Any) -> None:
            await on_pick(f)

        return pick

    rows: list[ft.Control] = [
        ft.ListTile(
            leading=ft.Icon(ft.Icons.QR_CODE_2),
            title=ft.Text(tr(KIND[f.kind])),
            subtitle=ft.Text(_content(f), max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            on_click=picked(f),
            data={"barcode": i},
        )
        for i, f in enumerate(found)
    ]
    return _sheet(
        ngettext("{n} barcode found", "{n} barcodes found", len(found)).format(n=len(found)),
        [
            ft.Text(tr("Choose the ticket's code."), color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Container(
                ft.Column(rows, spacing=0, tight=True),
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=12,
            ),
        ],
        [ft.TextButton(tr("Cancel"), on_click=on_cancel)],
    )
