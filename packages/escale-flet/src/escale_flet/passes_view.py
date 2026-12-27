"""Passes & programs: the rail cards on this device, and one shown at a check (S055a)."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from datetime import datetime
from typing import Any

import flet as ft

from escale_core import i18n
from escale_core.i18n import N_, tr
from escale_core.passes import Pass, PassBook
from escale_flet.theme import clear_of_system_bars
from escale_flet.ticket_view import barcode_box

WIDTH = 480
EMPTY_TITLE = N_("No passes yet")
EMPTY_TEXT = N_(
    "Import a rail card or a wallet pass (PDF, .pkpass) to keep it here, with its barcode."
)


def day(moment: datetime) -> str:
    """``14 Mar 2027``."""
    return i18n.full_date(moment)


def validity(card: Pass, now: datetime) -> str | None:
    until = card.valid_until
    if until is None:
        return None
    return (
        tr("Expired on {day}").format(day=day(until))
        if card.expired(now)
        else tr("Valid until {day}").format(day=day(until))
    )


def facts(card: Pass, now: datetime) -> list[str]:
    """What the card says under its name: a wallet pass's description (S055c), the
    member, its number, its validity."""
    said = card.raw.get("description") if card.wallet is not None else None
    described = said if isinstance(said, str) and said.strip() else None
    return [f for f in (described, card.member, card.number, validity(card, now)) if f]


def pass_row(card: Pass, now: datetime, on_open: Callable[[Pass], Any]) -> ft.Control:
    expired = card.expired(now)
    return ft.Container(
        ft.ListTile(
            leading=ft.Icon(
                ft.Icons.WALLET if card.wallet is not None else ft.Icons.CARD_MEMBERSHIP
            ),
            title=ft.Text(card.name, weight=ft.FontWeight.W_600),
            subtitle=ft.Text(" · ".join(facts(card, now))),
            trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
            on_click=lambda _: on_open(card),
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=12,
        opacity=0.55 if expired else 1.0,
        data={"pass": card.id, "expired": expired},
    )


def pass_view(card: Pass, now: datetime) -> list[ft.Control]:
    """The card full width: its barcode on white, else its number large."""
    lines: list[ft.Control] = [
        ft.Text(card.name, theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
    ]
    lines += [ft.Text(f, opacity=0.7) for f in facts(card, now) if f != card.number]
    box = barcode_box(card.barcode, tr("Card barcode")) if card.barcode else None
    if box is not None:
        lines.append(box)
    if card.number:
        style = ft.TextThemeStyle.TITLE_MEDIUM if box else ft.TextThemeStyle.HEADLINE_MEDIUM
        lines.append(ft.Text(card.number, theme_style=style, selectable=True))
    if box is None and card.barcode:
        lines.append(ft.Text(tr("Escale cannot draw this card's code yet."), opacity=0.7))
    return lines


class PassesPage:
    """The list, then one card with "Remove this card…" and its confirmation."""

    def __init__(
        self,
        book: PassBook,
        clock: Callable[[], datetime],
        on_close: Callable[[Any], Any],
    ) -> None:
        self.book, self.clock, self.on_close = book, clock, on_close
        self.shown: Pass | None = None
        self.removing = False
        self.body = ft.Column(spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.back = ft.IconButton(
            ft.Icons.ARROW_BACK, tooltip=tr("Back"), on_click=self._on_back, data={"back": True}
        )

    def open(self, card: Pass | None) -> None:
        self.shown, self.removing = card, False
        self.render()

    def _on_back(self, _: Any) -> None:
        self.open(None)

    def _on_open(self, card: Pass) -> None:
        self.open(card)

    def _on_remove(self, _: Any) -> None:
        self.removing = True
        self.render()

    def _on_keep(self, _: Any) -> None:
        self.removing = False
        self.render()

    def _on_confirm_remove(self, _: Any) -> None:
        if self.shown is not None:
            self.book.remove(self.shown.id)
        self.open(None)

    def render(self) -> None:
        now = self.clock()
        self.back.visible = self.shown is not None
        if self.shown is None:
            cards = self.book.all(now)
            self.body.controls = [pass_row(c, now, self._on_open) for c in cards] or [
                ft.Text(tr(EMPTY_TITLE), theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                ft.Text(tr(EMPTY_TEXT), color=ft.Colors.ON_SURFACE_VARIANT),
            ]
        else:
            self.body.controls = [*pass_view(self.shown, now), self._remove_row()]
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            self.body.update()
            self.back.update()

    def _remove_row(self) -> ft.Control:
        if not self.removing:
            return ft.Row(
                [
                    ft.TextButton(
                        tr("Remove this card…"),
                        on_click=self._on_remove,
                        style=ft.ButtonStyle(color=ft.Colors.ERROR),
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            )
        return ft.Column(
            [
                ft.Text(tr("Remove this card from this device?"), text_align=ft.TextAlign.CENTER),
                ft.Row(
                    [
                        ft.TextButton(tr("Cancel"), on_click=self._on_keep),
                        ft.FilledButton(
                            tr("Remove"),
                            on_click=self._on_confirm_remove,
                            style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def dialog(
        self, on_dismiss: Callable[[Any], Any], sheet: bool = False, height: float = 560
    ) -> ft.AlertDialog | ft.BottomSheet:
        self.render()
        header = ft.Row(
            [
                ft.Container(self.back, width=40),
                ft.Text(
                    tr("Passes & programs"),
                    size=17,
                    weight=ft.FontWeight.W_700,
                    expand=True,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.IconButton(
                    ft.Icons.CLOSE,
                    tooltip=tr("Close"),
                    on_click=self.on_close,
                    data={"close": True},
                ),
            ]
        )
        page = ft.Column([self.body], scroll=ft.ScrollMode.AUTO, expand=True)
        data = {"passes": True}
        if sheet:
            return ft.BottomSheet(
                clear_of_system_bars(
                    ft.Container(
                        ft.Column([header, page], spacing=12),
                        padding=ft.Padding.only(left=16, right=16, bottom=16),
                        height=height,
                    )
                ),
                show_drag_handle=True,
                scrollable=True,
                on_dismiss=on_dismiss,
                data=data,
            )
        return ft.AlertDialog(
            modal=False,
            title=header,
            content=ft.Container(page, width=WIDTH, height=height),
            shape=ft.RoundedRectangleBorder(radius=14),
            on_dismiss=on_dismiss,
            data=data,
        )
