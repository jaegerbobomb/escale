"""A place shared from a maps app (S019): paste it, then see what Escale understood.

Paste window, as "Rename this trip" (S036a): one multi-line entry. Then the import
sheet's look (S004): the place as a card, "Add as a stay", or why nothing was found.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from typing import Any

import flet as ft

from escale_core import i18n
from escale_core.countries import country_name
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_, tr
from escale_core.osm import Candidate
from escale_core.trips import span
from escale_flet.import_sheet import _row, _sheet, headline
from escale_flet.theme import clear_of_system_bars

HINT = N_("A Google Maps link, a CoMaps place, or a name and an address")
NOTHING = N_("Escale recognised no place in what was pasted.")
LINKS_OFF = N_(
    "This is a Google Maps short link: the place is only in the page it leads "
    "to. Turn on “Google Maps links” in Preferences to let Escale ask Google "
    "once, or share the place's name and address as text instead."
)
OFFLINE = N_("Google could not be reached to read the link. Try again with network.")


def paste_dialog(
    on_continue: Callable[[str], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> tuple[ft.AlertDialog | ft.BottomSheet, ft.TextField]:
    field = ft.TextField(
        label=tr("Shared place or link"),
        hint_text=tr(HINT),
        multiline=True,
        min_lines=3,
        max_lines=6,
        autofocus=True,
        data={"field": "shared_place"},
    )

    async def go(_: Any) -> None:
        await on_continue(field.value or "")

    cancel = ft.TextButton(tr("Cancel"), on_click=on_cancel)
    ok = ft.FilledButton(tr("Continue"), on_click=go)
    title = ft.Text(tr("Paste"), size=17, weight=ft.FontWeight.W_700)
    data = {"shared_place": True}
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column(
                        [
                            ft.Row(
                                [cancel, title, ok], alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                            ),
                            field,
                        ],
                        spacing=16,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=ft.Padding.only(left=16, right=16, bottom=16),
                )
            ),
            show_drag_handle=True,
            data=data,
        ), field
    return ft.AlertDialog(
        modal=False,
        title=title,
        content=ft.Container(field, width=420),
        actions=[cancel, ok],
        shape=ft.RoundedRectangleBorder(radius=14),
        data=data,
    ), field


def _address(c: Candidate) -> str:
    town = " ".join(p for p in (c.postal_code, c.city) if p)
    return ", ".join(p for p in (c.street, town, country_name(c.country)) if p)  # S077


def place_sheet(
    found: Candidate | None,
    on_stay: Callable[[Any], Any],
    on_manual: Callable[[Any], Any],
    on_cancel: Callable[[Any], Any],
    why: str = tr(NOTHING),
    on_booking: Callable[[Any], Any] | None = None,
) -> ft.BottomSheet:
    """What was understood, to add as a stay, or to give a booking (``on_booking``,
    S075b); else ``why`` and "Add a booking"."""
    cancel = ft.TextButton(tr("Cancel"), on_click=on_cancel)
    if found is None:
        return _sheet(
            tr("No place recognised"),
            [ft.Text(why)],
            [cancel, ft.FilledButton(tr("Add a booking"), on_click=on_manual)],
        )
    lines: list[ft.Control] = [
        ft.Text(found.name or tr("Unnamed place"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Divider(height=8),
    ]
    if _address(found):
        lines.append(_row(tr("Address"), _address(found)))
    if found.latitude and found.longitude:
        lines.append(_row(tr("Coordinates"), f"{found.latitude}, {found.longitude}"))
    card = ft.Container(
        ft.Column(lines, spacing=6),
        padding=16,
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=12,
        data={"shared_found": found.name},
    )
    note = ft.Text(
        tr("Check before adding: the dates are yours to set."), color=ft.Colors.ON_SURFACE_VARIANT
    )
    actions: list[ft.Control] = [cancel]
    if on_booking is not None:
        actions.append(
            ft.OutlinedButton(
                tr(USE_FOR_A_BOOKING), on_click=on_booking, data={"action_button": "booking"}
            )
        )
    actions.append(ft.FilledButton(tr("Add as a stay"), on_click=on_stay))
    return _sheet(tr("Place found"), [note, card], actions)


USE_FOR_A_BOOKING = N_("Use for a booking…")
KINDS = {
    "EventReservation": N_("Event"),
    "FoodEstablishmentReservation": N_("Restaurant"),
    "LodgingReservation": N_("Stay"),
}


def _when(r: ExtractedReservation) -> str:
    found = span(r)
    return f"{i18n.day(found[0])} · {found[0]:%H:%M}" if found is not None else ""


def bookings_sheet(
    bookings: Sequence[ExtractedReservation],
    on_pick: Callable[[ExtractedReservation], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
) -> ft.BottomSheet:
    """The bookings a shared place can be given to, to pick one (S075b)."""
    rows: list[ft.Control] = []
    for index, r in enumerate(bookings):
        if rows:
            rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))

        async def pick(_: Any, r: ExtractedReservation = r) -> None:
            await on_pick(r)

        rows.append(
            ft.ListTile(
                title=ft.Text(headline(r)),
                subtitle=ft.Text(" · ".join(p for p in (tr(KINDS.get(r.type, "")), _when(r)) if p)),
                trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                on_click=pick,
                data={"place_for": index},
            )
        )
    listed = ft.Container(
        ft.Column(rows, spacing=0, tight=True),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=12,
    )
    note = ft.Text(
        tr("The booking gets the place's coordinates, and its name and address where it has none."),
        color=ft.Colors.ON_SURFACE_VARIANT,
    )
    return _sheet(
        tr("Use for a booking"), [note, listed], [ft.TextButton(tr("Cancel"), on_click=on_cancel)]
    )
