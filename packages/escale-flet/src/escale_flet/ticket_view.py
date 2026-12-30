"""A ticket full screen, with its barcode, readable offline (S015, mockup step 3)."""

from __future__ import annotations

import base64
import contextlib
from collections.abc import Callable, Sequence
from typing import Any

import flet as ft

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.tickets import Barcode, ticket_of
from escale_flet.barcode import png
from escale_flet.import_sheet import format_when, headline, route, travellers

Action = Callable[[Any], Any]
MAX_WIDTH = 520


def _seat(r: ExtractedReservation) -> str | None:
    ticket = r.raw.get("reservedTicket")
    seat = ticket.get("ticketedSeat") if isinstance(ticket, dict) else None
    if not isinstance(seat, dict):
        return None
    coach, number = seat.get("seatSection"), seat.get("seatNumber")
    parts = [
        tr("Coach {coach}").format(coach=coach) if isinstance(coach, str) else None,
        tr("Seat {number}").format(number=number) if isinstance(number, str) else None,
    ]
    return " · ".join(p for p in parts if p) or None


def barcode_box(code: Barcode, label: str) -> ft.Control | None:
    """The code on white, sharp, as a scanner wants it; ``None`` if it cannot be drawn."""
    image = png(code)
    if image is None:
        return None
    return ft.Container(
        ft.Image(
            src=base64.b64encode(image).decode(),
            fit=ft.BoxFit.CONTAIN,
            filter_quality=ft.FilterQuality.NONE,
            semantics_label=label,
        ),
        bgcolor=ft.Colors.WHITE,
        padding=16,
        border_radius=12,
        data={"barcode": code},
    )


def ticket_view(r: ExtractedReservation, open_document: Action | None) -> ft.Control:
    """The ticket: what it is for, the barcode on white, its number; else the document."""
    ticket = ticket_of(r)
    when = r.departure.time if r.departure and r.departure.time else None
    facts = [format_when(when) if when else None, _seat(r)]
    lines: list[ft.Control] = [ft.Text(headline(r), theme_style=ft.TextThemeStyle.HEADLINE_SMALL)]
    where = route(r)
    if where:
        lines.append(ft.Text(where, theme_style=ft.TextThemeStyle.TITLE_MEDIUM))
    lines.append(ft.Text(" · ".join(f for f in facts if f), opacity=0.7))
    names = travellers(r)
    if names:
        lines.append(ft.Text(", ".join(names), opacity=0.7))
    box = barcode_box(ticket.barcode, tr("Ticket barcode")) if ticket.barcode else None
    if box is not None:
        lines.append(box)
        if ticket.number:
            lines.append(
                ft.Text(ticket.number, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, selectable=True)
            )
        lines.append(
            ft.Text(tr("Shown from the copy on this device: no network needed."), opacity=0.7)
        )
    else:
        reason = (
            tr("Escale cannot draw this ticket's code yet.")
            if ticket.barcode
            else tr("This booking has no barcode.")
        )
        lines += [
            ft.Text(reason),
            ft.FilledButton(
                tr("Open the original document"),
                icon=ft.Icons.DESCRIPTION_OUTLINED,
                on_click=open_document,
                disabled=open_document is None,
            ),
        ]
    return ft.Column(
        lines,
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )


def _dots(count: int, index: int) -> ft.Row:
    return ft.Row(
        [
            ft.Container(
                width=8,
                height=8,
                border_radius=4,
                bgcolor=ft.Colors.PRIMARY
                if n == index
                else ft.Colors.with_opacity(0.25, ft.Colors.ON_SURFACE),
                data={"dot": n == index},
            )
            for n in range(count)
        ],
        spacing=6,
        alignment=ft.MainAxisAlignment.CENTER,
        data={"ticket_dots": True},
    )


def _position(tickets: Sequence[ExtractedReservation], index: int) -> str:
    names = ", ".join(travellers(tickets[index]))
    where = tr("{n} of {count}").format(n=index + 1, count=len(tickets))
    return f"{where} · {names}" if names else where


def ticket_carousel(
    tickets: Sequence[ExtractedReservation],
    index: int,
    open_document: Callable[[ExtractedReservation], Action | None],
    on_change: Callable[[int], None],
    arrows: bool = True,
) -> ft.Control:
    """The travellers' tickets of one booking side by side (S104): a swipe, or the
    arrows on a computer, goes to the next or the previous; "2 of 3 · Alex Martin" and
    dots say which one is shown."""
    position = ft.Text(
        _position(tickets, index),
        theme_style=ft.TextThemeStyle.TITLE_SMALL,
        text_align=ft.TextAlign.CENTER,
        data={"ticket_position": True},
    )
    dots = _dots(len(tickets), index)
    pages = ft.PageView(
        [ticket_view(t, open_document(t)) for t in tickets],
        selected_index=index,
        expand=True,
        data={"ticket_pages": True},
    )

    def changed(_: Any) -> None:
        shown = pages.selected_index or 0
        position.value = _position(tickets, shown)
        dots.controls = _dots(len(tickets), shown).controls
        on_change(shown)
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            position.update()
            dots.update()

    pages.on_change = changed

    async def previous(_: Any) -> None:
        await pages.previous_page()

    async def following(_: Any) -> None:
        await pages.next_page()

    row: list[ft.Control] = [dots]
    if arrows:
        row = [
            ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip=tr("Previous ticket"), on_click=previous),
            dots,
            ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip=tr("Next ticket"), on_click=following),
        ]
    return ft.Column(
        [
            position,
            pages,
            ft.Row(row, alignment=ft.MainAxisAlignment.CENTER, spacing=12),
        ],
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True,
        data={"ticket_carousel": True},
    )
