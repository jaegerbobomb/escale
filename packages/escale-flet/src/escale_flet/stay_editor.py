"""The stay editor (S017b): KDE Itinerary's ``HotelEditor`` fields, in an action dialog."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import flet as ft

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_
from escale_core.stays import StayFields, fields_of, problems
from escale_flet.editor import DATE, TIME, EditorKind, action_editor

OnSave = Callable[[StayFields], Awaitable[None]]

_GROUPS: tuple[tuple[str, tuple[tuple[str, str, str], ...]], ...] = (
    (N_("Hotel"), (("name", N_("Name"), ""),)),
    (
        N_("Address"),
        (
            ("street", N_("Street"), ""),
            ("postal_code", N_("Postal code"), ""),
            ("city", N_("City"), ""),
            ("region", N_("Region"), ""),
            ("country", N_("Country"), ""),
            ("latitude", N_("Latitude"), "51.5174"),
            ("longitude", N_("Longitude"), "-0.1137"),
        ),
    ),
    (
        N_("Stay"),
        (
            ("check_in_date", N_("Check-in date"), DATE),
            ("check_in_time", N_("Check-in time"), TIME),
            ("check_out_date", N_("Check-out date"), DATE),
            ("check_out_time", N_("Check-out time"), TIME),
            ("description", N_("Room"), ""),
        ),
    ),
    (
        N_("Contact"),
        (
            ("telephone", N_("Telephone"), ""),
            ("email", N_("E-mail"), ""),
            ("website", N_("Website"), "https://"),
        ),
    ),
    (
        N_("Booking"),
        (
            ("reference", N_("Booking reference"), ""),
            ("under_name", N_("Travellers"), N_("Ada Lovelace, Alan Turing")),
        ),
    ),
)

STAY = EditorKind(N_("Edit Stay"), _GROUPS, fields_of, problems)


def stay_editor(
    r: ExtractedReservation,
    on_save: OnSave,
    on_cancel: Callable[[Any], Any],
    on_dismiss: Callable[[Any], Any],
    sheet: bool = False,
    height: float = 640,
    initial: StayFields | None = None,
) -> ft.AlertDialog | ft.BottomSheet:
    return action_editor(STAY, r, on_save, on_cancel, on_dismiss, sheet, height, initial)
