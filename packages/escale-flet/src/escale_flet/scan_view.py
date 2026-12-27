"""Scanning a ticket's barcode with the phone's camera (S026b, ADR-0013).

The camera is Flet's ``flet-camera`` extension (Android and iOS): a preview, then one
picture, read by the phone's decoder (zbar: QR and Code 128 codes). Frames are not
decoded live: each would be sent to Python. The camera plugin asks for the permission
itself when it starts; refused, or with no camera, starting fails and Escale offers to
pick a picture instead.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

import flet as ft

from escale_core.i18n import N_, tr
from escale_flet.import_sheet import _sheet

PREVIEW_HEIGHT = 320
"""The preview's height when the window's is not known."""
PHONE_CODES = N_(
    "On a phone Escale reads QR codes and Code 128; Aztec and PDF417 codes are "
    "read by Escale on Linux."
)


class CameraRefused(Exception):
    """The camera was refused, or the phone has none."""


def viewfinder() -> ft.Control:
    """Where the preview goes before the camera starts, and in the demo."""
    return ft.Container(
        ft.Icon(ft.Icons.QR_CODE_SCANNER, size=96, color=ft.Colors.WHITE_54),
        bgcolor=ft.Colors.BLACK,
        alignment=ft.Alignment.CENTER,
        expand=True,
    )


def scan_sheet(
    preview: ft.Control,
    on_take: Callable[[Any], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    window_height: float | None = None,
) -> ft.BottomSheet:
    """The camera's preview and "Take picture"; the sheet may grow past half the
    window's height, the preview taking about half of it."""
    sheet = _sheet(
        tr("Scan barcode"),
        [
            ft.Text(
                tr("Fill the frame with the ticket's code, then take the picture."),
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Container(
                preview,
                height=preview_height(window_height),
                border_radius=12,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                bgcolor=ft.Colors.BLACK,
                data={"camera_preview": True},
            ),
        ],
        [
            ft.TextButton(tr("Cancel"), on_click=on_cancel),
            ft.FilledButton(
                tr("Take picture"),
                icon=ft.Icons.PHOTO_CAMERA,
                on_click=on_take,
                data={"take": True},
            ),
        ],
    )
    sheet.scrollable = True
    return sheet


def preview_height(window_height: float | None) -> float:
    if not window_height:
        return PREVIEW_HEIGHT
    return max(200.0, window_height * 0.55)


def refused_sheet(
    on_pick: Callable[[Any], Awaitable[None]], on_close: Callable[[Any], Any]
) -> ft.BottomSheet:
    """The camera was refused: say why it is needed, and offer a picture instead."""
    return _sheet(
        tr("Camera needed"),
        [
            ft.Text(
                tr(
                    "Escale needs the camera to scan a barcode. Allow it in the phone's settings, "
                    "or pick a picture of the ticket instead."
                )
            )
        ],
        [
            ft.TextButton(tr("Close"), on_click=on_close),
            ft.FilledButton(tr("Pick a picture…"), on_click=on_pick, data={"pick_picture": True}),
        ],
    )


async def take_with_camera(page: ft.Page) -> bytes | None:
    """One picture from the back camera; ``None`` when the user cancels.

    Raises ``CameraRefused`` when the camera cannot start."""
    import flet_camera as fc

    camera = fc.Camera(expand=True)
    done: asyncio.Future[bytes | None] = asyncio.get_running_loop().create_future()
    open_ = True

    async def take(_: Any) -> None:
        try:
            picture: bytes = await camera.take_picture()
        except RuntimeError as error:
            if not done.done():
                done.set_exception(CameraRefused(str(error)))
            return
        if not done.done():
            done.set_result(picture)

    def cancel(_: Any) -> None:
        if not done.done():
            done.set_result(None)

    def dismissed(_: Any) -> None:
        nonlocal open_
        open_ = False
        cancel(None)

    sheet = scan_sheet(camera, take, cancel, getattr(page, "height", None))
    sheet.on_dismiss = dismissed
    page.show_dialog(sheet)
    try:
        try:
            cameras = await camera.get_available_cameras()
            back = next(
                (c for c in cameras if c.lens_direction == fc.CameraLensDirection.BACK),
                cameras[0] if cameras else None,
            )
            if back is None:
                raise CameraRefused(tr("No camera"))
            await camera.initialize(back, fc.ResolutionPreset.HIGH, enable_audio=False)
        except RuntimeError as error:
            raise CameraRefused(str(error)) from error
        return await done
    finally:
        if open_:
            page.pop_dialog()
