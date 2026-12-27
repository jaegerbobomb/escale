"""The import confirmation sheet (S004, mockup "Import PDF & offline ticket", step 2).

Nothing is saved until the user presses "Add to trip"; a file with nothing recognised
offers "Add a booking" instead.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import datetime
from typing import Any

import flet as ft

from escale_core import i18n
from escale_core.extraction import ExtractedReservation, ExtractionResult
from escale_core.i18n import N_, ngettext, tr
from escale_core.importer import Change, Imported
from escale_core.passes import Pass
from escale_core.trips import Destination
from escale_flet.theme import clear_of_system_bars

Action = Callable[[ft.Event[Any] | None], Awaitable[None] | None]

MAX_WIDTH = 640

_KIND = {
    "TrainReservation": N_("Train"),
    "BusReservation": N_("Bus"),
    "FlightReservation": N_("Flight"),
    "BoatReservation": N_("Boat"),
    "LodgingReservation": N_("Stay"),
    "EventReservation": N_("Event"),
    "FoodEstablishmentReservation": N_("Restaurant"),
    "RentalCarReservation": N_("Car rental"),
    "TaxiReservation": N_("Taxi"),
}


def format_when(moment: datetime) -> str:
    """``Sun 14 Mar 2027 · 08:04``, in the time zone of the place (as printed on tickets)."""
    return f"{i18n.long_day(moment)} · {moment:%H:%M}"


def headline(reservation: ExtractedReservation) -> str:
    """Train or flight number when known, else the kind of reservation."""
    trip = reservation.raw.get("reservationFor")
    if isinstance(trip, Mapping):
        if isinstance(trip.get("trainNumber"), str):
            return str(trip["trainNumber"])
        if isinstance(trip.get("busNumber"), str):
            return str(trip["busNumber"])
        number = trip.get("flightNumber")
        airline = trip.get("airline")
        if isinstance(number, str):
            code = airline.get("iataCode") if isinstance(airline, Mapping) else None
            return f"{code} {number}" if isinstance(code, str) else number
        name = trip.get("name")
        if isinstance(name, str):
            return name
    return tr(_KIND.get(reservation.type, reservation.type.removesuffix("Reservation")))


def route(reservation: ExtractedReservation) -> str | None:
    dep, arr = reservation.departure, reservation.arrival
    names = [stop.name or stop.code for stop in (dep, arr) if stop is not None]
    return " → ".join(n for n in names if n) or None


def travellers(reservation: ExtractedReservation) -> list[str]:
    under = reservation.raw.get("underName")
    people = under if isinstance(under, list) else [under]
    return [p["name"] for p in people if isinstance(p, Mapping) and isinstance(p.get("name"), str)]


def _row(label: str, value: str) -> ft.Control:
    return ft.Row(
        [
            ft.Text(label, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(value, text_align=ft.TextAlign.RIGHT, expand=True),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )


def _destination(where: Destination | None) -> str:
    if where is not None and where.name is not None:
        return where.name
    return tr("New outing") if where is not None and where.kind == "outing" else tr("New trip")


_KNOWN: dict[Change, str] = {
    "same": N_("Nothing new"),
    "ticket": N_("Gets its ticket"),
    "updated": N_("Updated"),
}
"""What a file does to a booking Escale already has (S079)."""


def imported_text(done: Imported) -> str | None:
    """The toast once an import is confirmed (S079); ``None`` when no booking came."""
    said: list[str] = []
    if done.added:
        said.append(ngettext("{n} booking added", "{n} bookings added", done.added))
    if done.updated:
        said.append(
            ngettext("{n} updated", "{n} updated", done.updated)
            if done.added
            else ngettext("{n} booking updated", "{n} bookings updated", done.updated)
        )
    if done.removed and not said:
        said.append(tr("Nothing new: already in Escale"))
    if done.removed:
        said.append(ngettext("{n} duplicate removed", "{n} duplicates removed", done.removed))
    counts = [n for n in (done.added, done.updated) if n] or ([0] if done.removed else [])
    counts += [done.removed] if done.removed else []
    if said:
        parts = [text.format(n=n) for text, n in zip(said, counts, strict=True)]
        return tr("{parts}.").format(parts=", ".join(parts))
    return tr("Nothing new: already in Escale.") if done.same else None


def _card(
    reservation: ExtractedReservation,
    trip: Destination | None = None,
    change: Change = "new",
) -> ft.Control:
    lines: list[ft.Control] = [
        ft.Text(headline(reservation), theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
    ]
    where = route(reservation)
    if where:
        lines.append(ft.Text(where))
    lines.append(ft.Divider(height=8))
    when = reservation.departure.time if reservation.departure else None
    if when is not None:
        lines.append(_row(tr("Date"), format_when(when)))
    names = travellers(reservation)
    if names:
        lines.append(_row(tr("Travellers"), ", ".join(names)))
    lines.append(_row(tr("Add to"), _destination(trip)))
    if change in _KNOWN:
        lines.append(_row(tr("In Escale"), tr(_KNOWN[change])))
    # a card that stands out from the sheet in dark as in light (Adwaita's .card)
    return ft.Container(
        ft.Column(lines, spacing=6),
        padding=16,
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=12,
        data={"found": reservation.reference},
    )


def _actions(buttons: list[ft.Control], narrow: bool) -> ft.Control:
    """A row at the end; under 450 px a column of full-width buttons, the main action
    (the last one) on top and "Cancel" at the bottom (S075b)."""
    if narrow:
        return ft.Column(
            list(reversed(buttons)),
            spacing=8,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
    return ft.Row(buttons, alignment=ft.MainAxisAlignment.END, wrap=True, run_spacing=8)


def fit_sheet(sheet: ft.DialogControl, narrow: bool) -> None:
    """Lay an import sheet's actions out for the window's width (``narrow``: under
    450 px). Any other dialog is left as it is."""
    holder = sheet.data.get("sheet_actions") if isinstance(sheet.data, dict) else None
    if isinstance(holder, ft.Container):
        holder.content = _actions(holder.data["buttons"], narrow)


def _sheet(title: str, body: list[ft.Control], actions: list[ft.Control]) -> ft.BottomSheet:
    """``actions`` from the least to the most important: "Cancel" first."""
    holder = ft.Container(
        _actions(actions, narrow=False), data={"sheet_actions": True, "buttons": actions}
    )
    return ft.BottomSheet(
        clear_of_system_bars(
            ft.Container(
                ft.Column(
                    [
                        ft.Column(
                            [ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_LARGE), *body],
                            spacing=12,
                            tight=True,
                            # a long export scrolls instead of being cut (S028), above
                            # actions that stay in view (S075b)
                            scroll=ft.ScrollMode.AUTO,
                            expand=True,
                            expand_loose=True,
                            data={"sheet_body": True},
                        ),
                        holder,  # laid out for the width by fit_sheet
                    ],
                    spacing=12,
                    tight=True,
                ),
                padding=24,
            )
        ),
        show_drag_handle=True,
        size_constraints=ft.BoxConstraints(max_width=MAX_WIDTH),
        data={"sheet_actions": holder},
    )


def _manual_entry_button(on_manual: Action | None) -> ft.Control:
    if on_manual is None:
        return ft.FilledButton(tr("Add a booking"), disabled=True)
    return ft.FilledButton(tr("Add a booking"), on_click=on_manual)  # S018


def confirmation_sheet(
    result: ExtractionResult,
    on_confirm: Action,
    on_cancel: Action,
    on_manual: Action | None = None,
    trips: Sequence[Destination] = (),
    changes: Sequence[Change] = (),
) -> ft.BottomSheet:
    """What the import found, to confirm or cancel; or why nothing can be added.
    ``trips``: for each reservation, the trip or outing it joins, or a new one;
    ``changes``: what confirming does to each (S079)."""
    name = result.document.name if result.document else tr("the file")
    cancel = ft.TextButton(tr("Cancel"), on_click=on_cancel)
    if result.error is not None:
        return _sheet(
            tr("Cannot read the file"),
            [ft.Text(result.error)],
            [cancel, _manual_entry_button(on_manual)],
        )
    if result.nothing_recognised:
        return _sheet(
            tr("Nothing recognised"),
            [ft.Text(tr("Escale found no reservation in {name}.").format(name=name))],
            [cancel, _manual_entry_button(on_manual)],
        )
    count = len(result.reservations)
    cards = len(result.passes)
    notes = [tr("Check before adding: nothing is saved automatically.")]
    if result.documents:  # a KDE Itinerary export (S028)
        n = len(result.documents)
        notes.append(ngettext("With {n} document.", "With {n} documents.", n).format(n=n))
    if result.not_imported:
        notes.append(tr("Not imported: {join}.").format(join=", ".join(result.not_imported)))
    if count:
        title = ngettext("Reservation found", "{n} reservations found", count).format(n=count)
    else:  # only rail cards (S055a)
        title = ngettext("Card found", "{n} cards found", cards).format(n=cards)
    return _sheet(
        title,
        [
            *(ft.Text(n, color=ft.Colors.ON_SURFACE_VARIANT) for n in notes),
            *(
                _card(
                    r,
                    trips[i] if i < len(trips) else None,
                    changes[i] if i < len(changes) else "new",
                )
                for i, r in enumerate(result.reservations)
            ),
            *(_pass_card(p) for p in result.passes),
        ],
        [cancel, ft.FilledButton(_add_label(count, trips, changes), on_click=on_confirm)],
    )


def _add_label(count: int, trips: Sequence[Destination], changes: Sequence[Change] = ()) -> str:
    """The main action: "Add to outing" when every booking goes to an outing (#136);
    "Update" when nothing is new but something changes (S079)."""
    if not count:
        return tr("Add")
    if len(changes) == count and "new" not in changes and set(changes) != {"same"}:
        return tr("Update")
    outings = len(trips) == count and all(t.kind == "outing" for t in trips)
    return tr("Add to outing") if outings else tr("Add to trip")


def _pass_card(card: Pass) -> ft.Control:
    """A rail card the file holds, kept in Passes & programs on "Add" (S055a)."""
    lines: list[ft.Control] = [
        ft.Text(card.name, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Divider(height=8),
    ]
    said = card.raw.get("description") if card.wallet is not None else None
    if isinstance(said, str) and said.strip():  # a wallet pass (S055c)
        lines.append(_row(tr("Pass"), said.strip()))
    if card.member:
        lines.append(_row(tr("Member"), card.member))
    if card.number:
        lines.append(_row(tr("Number"), card.number))
    if card.valid_until is not None:
        until = card.valid_until
        lines.append(_row(tr("Valid until"), i18n.full_date(until)))
    lines.append(_row(tr("Add to"), tr("Passes & programs")))
    return ft.Container(
        ft.Column(lines, spacing=6),
        padding=16,
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=12,
        data={"found_pass": card.id},
    )


def phone_sheet(on_close: Action) -> ft.BottomSheet:
    """Import on Android or iOS: extraction runs on Linux only (ADR-0003)."""
    return _sheet(
        tr("Import on your computer"),
        [
            ft.Text(
                tr(
                    "Escale reads tickets on Linux. Import the file there: the reservation reaches "
                    "this device through the sync. A KDE Itinerary export (.itinerary) can be "
                    "imported here."
                )
            )
        ],
        [ft.FilledButton("OK", on_click=on_close)],
    )
