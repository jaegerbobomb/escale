"""Places from OpenStreetMap as action dialogs (ADR-0008), bottom sheets under 450 px:
the candidates for a stay (S023a), and the places to stay near a place (S023b). Each
shows OpenStreetMap's attribution."""

from __future__ import annotations

import contextlib
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

import flet as ft

from escale_core.countries import country_name
from escale_core.i18n import N_, tr
from escale_core.osm import ATTRIBUTION, Candidate
from escale_flet.editor import WIDTH
from escale_flet.theme import clear_of_system_bars

TITLE = "OpenStreetMap"


def _where(c: Candidate) -> str:
    """Its kind, then where: street, town and country, as the search may be worldwide
    (S075a)."""
    where = ", ".join(p for p in (c.street, c.city, country_name(c.country)) if p)
    return " · ".join(p for p in (c.kind, where) if p)


def candidates_dialog(
    found: Sequence[Candidate],
    looked_for: str,
    on_pick: Callable[[Candidate], Any],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> ft.AlertDialog | ft.BottomSheet:
    """``on_pick`` gets the chosen candidate; ``looked_for`` says what was searched."""
    rows: list[ft.Control] = []
    for index, c in enumerate(found):
        if rows:
            rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))

        async def pick(_: Any, c: Candidate = c) -> None:
            await on_pick(c)

        rows.append(
            ft.ListTile(
                title=ft.Text(c.name),
                subtitle=ft.Text(_where(c)),
                trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                on_click=pick,
                data={"candidate": index},
            )
        )
    body: list[ft.Control] = (
        [
            ft.Container(
                ft.Column(rows, spacing=0, tight=True),
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=12,
            )
        ]
        if found
        else [
            ft.Text(
                tr("Nothing found in OpenStreetMap for {looked_for}.").format(looked_for=looked_for)
            )
        ]
    )
    body.append(ft.Text(ATTRIBUTION, size=12, color=ft.Colors.ON_SURFACE_VARIANT))
    header = ft.Row(
        [
            ft.TextButton(tr("Cancel"), on_click=on_cancel),
            ft.Text(
                TITLE,
                size=17,
                weight=ft.FontWeight.W_700,
                expand=True,
                text_align=ft.TextAlign.CENTER,
            ),
            ft.Container(width=64),  # balances "Cancel": the heading stays centred
        ]
    )
    content = ft.Column(body, spacing=10, tight=True)
    data = {"osm_candidates": True}
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column([header, content], spacing=12, tight=True, scroll=ft.ScrollMode.AUTO),
                    padding=ft.Padding.only(left=16, right=16, bottom=16),
                )
            ),
            show_drag_handle=True,
            data=data,
        )
    return ft.AlertDialog(
        modal=False,
        title=header,
        content=ft.Container(content, width=WIDTH),
        shape=ft.RoundedRectangleBorder(radius=14),
        scrollable=True,
        data=data,
    )


# --- places to stay nearby (S023b) ---

NEARBY_TITLE = N_("Stays Nearby")
LARGEST = 16_000
"""The widest search, in metres."""
UNREACHABLE = N_("OpenStreetMap could not be reached.")


def distance(metres: float | None) -> str:
    """``350 m``, ``1.2 km``."""
    if metres is None:
        return ""
    return (
        f"{round(metres / 10) * 10:.0f} m"
        if metres < 1000
        else tr("{value} km").format(value=f"{metres / 1000:.1f}")
    )


class NearbySearch:
    """The search's state, kept when the window crosses 450 px: what to search around,
    the radius, and what was found."""

    def __init__(
        self,
        near: str,
        search: Callable[[str, int], Awaitable[list[Candidate]]],
        on_pick: Callable[[Candidate], Any],
        on_by_hand: Callable[[Any], Any],
        on_cancel: Callable[[Any], Any],
    ) -> None:
        self.near, self.radius = near, 2000
        self.found: list[Candidate] | None = None
        self.problem: str | None = None
        self.busy = False
        self._search, self._on_pick = search, on_pick
        self._on_by_hand, self._on_cancel = on_by_hand, on_cancel
        self.body = ft.Column(
            spacing=10, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH
        )

    async def search(self, _: Any = None, radius: int = 2000) -> None:
        if self.busy or not self.near.strip():
            return
        self.busy, self.radius, self.problem = True, radius, None
        self.render()
        try:
            self.found = await self._search(self.near.strip(), radius)
        except OSError:
            self.found, self.problem = None, tr(UNREACHABLE)
        finally:
            self.busy = False
            self.render()

    async def wider(self, _: Any) -> None:
        await self.search(radius=min(self.radius * 2, LARGEST))

    def _typed(self, e: Any) -> None:
        field = getattr(e, "control", None) or self._field
        self.near = field.value or ""

    def _rows(self, found: list[Candidate]) -> ft.Control:
        rows: list[ft.Control] = []
        for index, c in enumerate(found):
            if rows:
                rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))

            async def pick(_: Any, c: Candidate = c) -> None:
                await self._on_pick(c)

            facts = [c.kind, f"★{c.stars}" if c.stars else "", distance(c.distance)]
            rows.append(
                ft.ListTile(
                    title=ft.Text(c.name),
                    subtitle=ft.Text(" · ".join(f for f in facts if f)),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=pick,
                    data={"candidate": index},
                )
            )
        return ft.Container(
            ft.Column(rows, spacing=0, tight=True),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=12,
        )

    def render(self) -> None:
        self._field = ft.TextField(
            label=tr("Near"),
            value=self.near,
            hint_text=tr("A town, a station, an address"),
            border=ft.NoInputBorder(),
            on_change=self._typed,
            on_submit=self.search,
            data={"field": "near"},
        )
        search = ft.FilledButton(
            tr("Searching…") if self.busy else tr("Search"), on_click=self.search
        )
        search.disabled = self.busy
        shown: list[ft.Control] = [
            ft.Container(
                ft.Container(self._field, padding=ft.Padding.symmetric(horizontal=16, vertical=2)),
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=12,
            ),
            ft.Row([search], alignment=ft.MainAxisAlignment.END),
        ]
        if self.problem:
            shown.append(ft.Text(self.problem, size=13, color=ft.Colors.ERROR))
        if self.found is not None:
            km = tr("{value} km").format(value=f"{self.radius / 1000:g}")
            if self.found:
                shown.append(self._rows(self.found))
            else:
                shown.append(ft.Text(tr("No place to stay found within {km}.").format(km=km)))
            if self.radius < LARGEST:
                wider = tr("{value} km").format(value=f"{min(self.radius * 2, LARGEST) / 1000:g}")
                shown.append(
                    ft.TextButton(
                        tr("Search wider ({wider})").format(wider=wider), on_click=self.wider
                    )
                )
            shown.append(ft.Text(ATTRIBUTION, size=12, color=ft.Colors.ON_SURFACE_VARIANT))
        shown.append(ft.TextButton(tr("Enter by hand"), on_click=self._on_by_hand))
        self.body.controls = shown
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            self.body.update()

    def dialog(self, sheet: bool = False) -> ft.AlertDialog | ft.BottomSheet:
        self.render()
        header = ft.Row(
            [
                ft.TextButton(tr("Cancel"), on_click=self._on_cancel),
                ft.Text(
                    tr(NEARBY_TITLE),
                    size=17,
                    weight=ft.FontWeight.W_700,
                    expand=True,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(width=64),  # balances "Cancel": the heading stays centred
            ]
        )
        data = {"osm_nearby": True}
        if sheet:
            return ft.BottomSheet(
                clear_of_system_bars(
                    ft.Container(
                        ft.Column(
                            [header, self.body], spacing=12, tight=True, scroll=ft.ScrollMode.AUTO
                        ),
                        padding=ft.Padding.only(left=16, right=16, bottom=16),
                    )
                ),
                show_drag_handle=True,
                scrollable=True,
                data=data,
            )
        return ft.AlertDialog(
            modal=False,
            title=header,
            content=ft.Container(self.body, width=WIDTH),
            shape=ft.RoundedRectangleBorder(radius=14),
            scrollable=True,
            data=data,
        )
