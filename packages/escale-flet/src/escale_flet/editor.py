"""Action dialogs that edit a booking (S017b, S029a), as GNOME action dialogs (S061,
ADR-0008).

The fields of KDE Itinerary's editor for that kind of booking, as entry rows in boxed
lists, one list per section. The header holds "Cancel", the heading and "Save"
(suggested), insensitive with the reasons below the form while the fields are not
valid. Return saves, Esc cancels. Under 450 px it is a bottom sheet, closed by Cancel or
by swiping it down, as libadwaita's AdwDialog in its automatic presentation mode.

A date or time field (hint ``DATE`` or ``TIME``) ends with a button that opens a date or
a 24-hour time picker; typing still works. A country field shows the country's name in
the user's language and suggests countries as it is typed; the booking keeps the ISO
code (S097).
"""

from __future__ import annotations

import contextlib
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from datetime import datetime, time
from typing import Any, cast

import flet as ft

from escale_core.airports import airport
from escale_core.countries import country_code, country_matches, country_name
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_, tr
from escale_core.travellers import complete, suggest
from escale_flet.theme import clear_of_system_bars

Groups = Sequence[tuple[str, Sequence[tuple[str, str, str]]]]
"""Sections: title, then (field, label, hint) rows."""
WIDTH = 560
DATE = N_("YYYY-MM-DD")
TIME = N_("HH:MM")
"""Hints of the fields that get a date or a time picker."""
AIRPORT = N_("IATA code, e.g. CDG")
"""Hint of an airport's field: the airport's name is shown under it (S029b)."""


def airport_helper(code: str) -> str | None:
    """Under an airport's field: the airport the code names, or that it names none."""
    if not code.strip():
        return None
    found = airport(code)
    return found.name if found is not None else tr("Unknown airport code")


@dataclass(frozen=True)
class EditorKind[F]:
    """What an editor edits: its heading, its sections, and the core's functions."""

    title: str
    groups: Groups
    read: Callable[[ExtractedReservation], F]
    problems: Callable[[F, ExtractedReservation], list[str]]


@dataclass(frozen=True)
class Offer:
    """One of the choices a look-up lists under its field (S091): picking it puts
    ``values`` in the editor."""

    title: str
    subtitle: str
    values: Mapping[str, str]


@dataclass(frozen=True)
class Finder[F]:
    """A field's "Find in OpenStreetMap" button (S075a): ``look_up`` gets the fields as
    typed and a function that puts found ones in the editor; the offers it returns, if
    any, are listed under the field, headed ``offers_title`` (S091)."""

    field: str
    look_up: Callable[[F, Callable[[F], None]], Awaitable[Sequence[Offer] | None]]
    icon: ft.IconData = ft.Icons.TRAVEL_EXPLORE
    tooltip: str = N_("Find in OpenStreetMap…")
    """A train's number has "Look Up" (S091) instead."""
    offers_title: str = ""


TRAVELLERS_HELP = N_("Several travellers? Separate their names with commas.")
"""Under the travellers' field: ``editing.names`` splits it at commas (S005 will give
each traveller a booking of their own)."""


def _with_helper(field: ft.TextField, check: Callable[[Any], None]) -> Callable[[Any], None]:
    def changed(e: Any) -> None:
        field.helper = airport_helper(field.value or "")
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            field.update()
        check(e)

    return changed


def _entry_row(field: ft.TextField) -> ft.Control:
    return ft.Container(field, padding=ft.Padding.symmetric(horizontal=16, vertical=2))


def picker_button(
    name: str,
    hint: str,
    field: ft.TextField,
    check: Callable[[], None],
    show: Callable[[ft.DialogControl], None],
) -> ft.IconButton:
    def filled() -> None:
        check()
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page
            field.update()

    return ft.IconButton(
        ft.Icons.CALENDAR_MONTH_OUTLINED if hint == DATE else ft.Icons.SCHEDULE,
        tooltip=tr("Choose a date") if hint == DATE else tr("Choose a time"),
        on_click=lambda _: show(_picker(hint, field, filled)),
        data={"picker": name},
    )


def _parsed(value: str, form: str) -> datetime | None:
    try:
        return datetime.strptime(value.strip(), form)
    except ValueError:
        return None


def _picker(
    hint: str, field: ft.TextField, filled: Callable[[], None]
) -> ft.DatePicker | ft.TimePicker:
    """The picker for a date or time field, on its value; a pick fills it in."""
    if hint == DATE:
        day = ft.DatePicker(
            value=_parsed(field.value or "", "%Y-%m-%d"),
            first_date=datetime(1900, 1, 1),
            last_date=datetime(2100, 12, 31),
        )

        def picked_day(_: Any) -> None:
            picked = day.value
            if isinstance(picked, datetime) and picked.tzinfo is not None:
                picked = picked.astimezone()  # Flutter sends the day's local midnight in UTC
            if picked is not None:
                field.value = f"{picked:%Y-%m-%d}"
                filled()

        day.on_change = picked_day
        return day
    start = _parsed(field.value or "", "%H:%M")
    clock = ft.TimePicker(
        value=start.time() if start else time(12, 0),
        hour_format=ft.TimePickerHourFormat.H24,
    )

    def picked_time(_: Any) -> None:
        if clock.value is not None:
            field.value = f"{clock.value:%H:%M}"
            filled()

    clock.on_change = picked_time
    return clock


def _suggestions(
    field: ft.TextField, known: Sequence[str], check: Callable[[Any], None]
) -> ft.Control:
    """The known travellers matching what is typed, as chips; a click completes the name
    (S073). Refreshed as the field changes."""
    row = ft.Row(spacing=6, run_spacing=6, wrap=True)
    box = ft.Container(row, padding=ft.Padding.only(left=16, right=16, bottom=10))

    def refresh() -> None:
        found = suggest(field.value or "", known)
        row.controls = [_suggestion(n) for n in found]
        box.visible = bool(found)
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            box.update()

    def _suggestion(name: str) -> ft.Control:
        def take(_: Any) -> None:
            field.value = complete(field.value or "", name)
            refresh()
            check(None)
            with contextlib.suppress(RuntimeError, AssertionError):
                field.update()

        return ft.Container(
            ft.Row(
                [
                    ft.Icon(ft.Icons.PERSON_ADD_ALT_1_OUTLINED, size=15),
                    ft.Text(name, size=13, weight=ft.FontWeight.W_600),
                ],
                spacing=5,
                tight=True,
            ),
            bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.ON_SURFACE),
            padding=ft.Padding.symmetric(horizontal=10, vertical=5),
            border_radius=14,
            on_click=take,
            ink=True,
            data={"suggest": name},
        )

    previous = field.on_change

    def changed(e: Any) -> None:
        if previous is not None:
            cast(Any, previous)(e)
        refresh()

    field.on_change = changed
    refresh()
    return box


def _is_country(name: str) -> bool:
    """A country's field: ``country``, ``departure_country``, ``venue_country``…"""
    return name.endswith("country")


def _country_suggestions(field: ft.TextField, check: Callable[[Any], None]) -> ft.Control:
    """The countries whose name starts with what is typed, as chips; a click puts the
    name in the field (S097). Refreshed as the field changes."""
    row = ft.Row(spacing=6, run_spacing=6, wrap=True)
    box = ft.Container(row, padding=ft.Padding.only(left=16, right=16, bottom=10))

    def refresh() -> None:
        found = country_matches(field.value or "")
        row.controls = [_suggestion(code, name) for code, name in found]
        box.visible = bool(found)
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            box.update()

    def _suggestion(code: str, name: str) -> ft.Control:
        def take(_: Any) -> None:
            field.value = name
            if field.on_change is not None:  # the suggestions, the check, S102's line
                cast(Any, field.on_change)(None)
            else:
                refresh()
                check(None)
            with contextlib.suppress(RuntimeError, AssertionError):
                field.update()

        return ft.Container(
            ft.Text(name, size=13, weight=ft.FontWeight.W_600),
            bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.ON_SURFACE),
            padding=ft.Padding.symmetric(horizontal=10, vertical=5),
            border_radius=14,
            on_click=take,
            ink=True,
            data={"country": code},
        )

    previous = field.on_change

    def changed(e: Any) -> None:
        if previous is not None:
            cast(Any, previous)(e)
        refresh()

    field.on_change = changed
    refresh()
    return box


UNKNOWN_COUNTRY = N_("Not a country Escale knows: kept as typed")
# TRANSLATORS: under a country's field, the country Escale will keep, "Germany"
KNOWN_COUNTRY = N_("Recognised: {country}")


def country_helper(text: str) -> tuple[str | None, str | None]:
    """Under a country's field (S102): ``(helper, error)``. A known country, by its code
    or a name in any language Escale knows (S097), shows its name in the user's
    language; anything else says it is kept as typed. Nothing for an empty
    field, a name begun, nor while it starts countries' names (the suggestions')."""
    typed = text.strip()
    if not typed or _begun(typed):
        return None, None
    code = country_code(typed)
    if code is None:  # nothing yet while countries' names start with it ("Sén")
        return None, None if country_matches(typed) else tr(UNKNOWN_COUNTRY)
    return tr(KNOWN_COUNTRY).format(country=country_name(code)), None


def _with_country_helper(field: ft.TextField) -> None:
    """``field`` says, as it changes, which country it will keep (S102)."""
    previous = field.on_change

    def show() -> None:
        field.helper, field.error = country_helper(field.value or "")

    def changed(e: Any) -> None:
        show()
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            field.update()
        if previous is not None:
            cast(Any, previous)(e)

    field.on_change = changed
    show()


def _begun(text: str) -> bool:
    """Two letters not in capitals: a country's name begun ("Se"), not a code (Sweden's)."""
    typed = text.strip()
    return len(typed) == 2 and not typed.isupper()


def _shown(name: str, value: str) -> str:
    """A field's text: a country's code as its name (S097), anything else as it is."""
    return country_name(value) if _is_country(name) and value and not _begun(value) else value


def _kept(name: str, text: str) -> str:
    """What a field keeps: a country's name, in the user's language or English, as its
    code (S097), and a code in capitals; anything else, and a name Escale does not know,
    as typed."""
    if not _is_country(name) or not text.strip():
        return text
    typed = text.strip()
    return typed if _begun(typed) else country_code(typed) or typed


def _offers[F](
    title: str,
    current: Callable[[], F],
    fill: Callable[[F], None],
    shown: list[Sequence[Offer]],
) -> tuple[ft.Control, Callable[[Sequence[Offer]], None]]:
    """The look-up's offers under its field, hidden until there are some; picking one
    fills its values and hides them (S091). ``shown[0]`` follows what is listed."""
    rows = ft.Column(spacing=0, tight=True)
    box = ft.Container(
        ft.Column(
            [
                ft.Text(title, size=13, weight=ft.FontWeight.W_700, color=ft.Colors.PRIMARY),
                rows,
            ],
            spacing=4,
            tight=True,
        ),
        padding=ft.Padding.only(left=16, right=8, bottom=8),
        visible=False,
        data={"offers": True},
    )

    def refresh() -> None:
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            box.update()

    def show(found: Sequence[Offer]) -> None:
        shown[0] = tuple(found)
        rows.controls = [_offer(o) for o in found]
        box.visible = bool(found)
        refresh()

    def _offer(o: Offer) -> ft.Control:
        def take(_: Any) -> None:
            fill(replace(current(), **o.values))  # type: ignore[type-var]
            show(())

        return ft.ListTile(
            title=ft.Text(o.title),
            subtitle=ft.Text(o.subtitle) if o.subtitle else None,
            trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
            dense=True,
            content_padding=ft.Padding.symmetric(horizontal=8),
            on_click=take,
            data={"stop": o.title},
        )

    return box, show


def action_editor[F](
    kind: EditorKind[F],
    r: ExtractedReservation,
    on_save: Callable[[F], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    on_dismiss: Callable[[Any], Any],
    sheet: bool = False,
    height: float = 640,
    initial: F | None = None,
    show: Callable[[ft.DialogControl], None] | None = None,
    note: str | None = None,
    known_travellers: Sequence[str] = (),
    find: Finder[F] | None = None,
    extra: Sequence[ft.Control] = (),
    offered: Sequence[Offer] = (),
) -> ft.AlertDialog | ft.BottomSheet:
    """A floating dialog, or a bottom sheet on a phone (``sheet``), as libadwaita's
    AdwDialog presents itself. ``data["values"]`` gives the fields as typed so far;
    ``show`` puts a date or time picker above it (no picker buttons without it);
    ``note`` is a line above the form (the file a new booking keeps, S064); ``find``
    puts "Find in OpenStreetMap" at the end of a field (S075a); ``extra`` goes above the
    form, under the note (a new booking's barcode, S026b); ``offered``: the look-up's
    offers shown before the editor was rebuilt for another width (S091);
    ``data["offered"]`` gives those shown now."""
    inputs: dict[str, ft.TextField] = {}
    shown: list[Sequence[Offer]] = [()]
    save = ft.FilledButton(tr("Save"))
    errors = ft.Column(spacing=2, tight=True)

    def current() -> F:
        typed = {name: _kept(name, field.value or "") for name, field in inputs.items()}
        return replace(kind.read(r), **typed)  # type: ignore[type-var]

    def check(_: Any = None) -> None:
        found = kind.problems(current(), r)
        save.disabled = bool(found)
        errors.controls = [ft.Text(p, size=13, color=ft.Colors.ERROR) for p in found]
        try:
            save.update()
            errors.update()
        except (RuntimeError, AssertionError):
            pass  # not on a page yet

    async def do_save(_: Any) -> None:
        if not kind.problems(current(), r):
            await on_save(current())

    save.on_click = do_save

    def fill(found: F) -> None:
        for name, field in inputs.items():
            field.value = _shown(name, getattr(found, name))
            with contextlib.suppress(RuntimeError, AssertionError):  # not on a page
                field.update()
        check()

    values = initial if initial is not None else kind.read(r)
    names = {f.name for f in fields(values)}  # type: ignore[arg-type]
    assert names == {n for _, g in kind.groups for n, _, _ in g}
    groups: list[ft.Control] = []
    for title, group in kind.groups:
        rows: list[ft.Control] = []
        for name, label, hint in group:
            field = ft.TextField(
                label=tr(label),
                value=_shown(name, getattr(values, name)),
                hint_text=tr(hint) if hint else None,
                border=ft.NoInputBorder(),
                on_change=check,
                on_submit=do_save,
                data={"field": name},
                key=f"field-{name}",  # to scroll to it
            )
            suggestions: ft.Control | None = None
            if hint == AIRPORT:  # S029b
                field.capitalization = ft.TextCapitalization.CHARACTERS
                field.helper = airport_helper(field.value or "")
                field.on_change = _with_helper(field, check)
            if name == "under_name":  # several travellers in one field, split at commas
                field.helper = tr(TRAVELLERS_HELP)
                suggestions = _suggestions(field, known_travellers, check)
            if _is_country(name):  # S097, S102
                _with_country_helper(field)
                suggestions = _country_suggestions(field, check)
            inputs[name] = field
            if show is not None and hint in (DATE, TIME):
                field.suffix_icon = picker_button(name, hint, field, check, show)
            offers: ft.Control | None = None
            if find is not None and name == find.field:
                offers, show_offers = _offers(find.offers_title, current, fill, shown)
                show_offers(offered)

                async def look_up(_: Any, show: Any = show_offers) -> None:
                    show(await find.look_up(current(), fill) or ())

                field.suffix_icon = ft.IconButton(
                    find.icon,
                    tooltip=find.tooltip,
                    on_click=look_up,
                    data={"find": name},
                )
            if rows:
                rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
            rows.append(_entry_row(field))
            if suggestions is not None:
                rows.append(suggestions)
            if offers is not None:
                rows.append(offers)
        groups.append(
            ft.Column(
                [
                    ft.Text(
                        tr(title),
                        size=13,
                        weight=ft.FontWeight.W_700,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Container(
                        ft.Column(
                            rows,
                            spacing=0,
                            tight=True,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                        ),
                        bgcolor=ft.Colors.SURFACE_CONTAINER,
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        border_radius=12,
                    ),
                ],
                spacing=6,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        )
    check()
    header = ft.Row(
        [
            ft.TextButton(tr("Cancel"), on_click=on_cancel),
            ft.Text(
                tr(kind.title),
                size=17,
                weight=ft.FontWeight.W_700,
                expand=True,
                text_align=ft.TextAlign.CENTER,
            ),
            save,
        ],
    )
    above: list[ft.Control] = []
    if note:
        above.append(
            ft.Row(
                [
                    ft.Icon(ft.Icons.ATTACH_FILE, size=16, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Text(note, size=13, color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                ],
                spacing=6,
            )
        )
    above.extend(extra)
    form = ft.Column([*above, *groups, errors], spacing=18, scroll=ft.ScrollMode.AUTO, expand=True)
    data = {"editor": r.reference, "values": current, "offered": lambda: shown[0]}
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column([header, form], spacing=12),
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
        content=ft.Container(form, width=WIDTH, height=height),
        shape=ft.RoundedRectangleBorder(radius=14),
        on_dismiss=on_dismiss,
        data=data,
    )
