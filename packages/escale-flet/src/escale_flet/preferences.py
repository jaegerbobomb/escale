"""Preferences (S006b), as libadwaita's AdwPreferencesDialog (ADR-0008).

One page for now, the Nextcloud account: a form (server, login, app password,
"Connect") until the server accepts it, then the account and its calendars to choose
from. Changes apply at once, there is no Save; the header holds the title and a close
button. Under 450 px it is a bottom sheet, as the stay editor.
"""

from __future__ import annotations

import contextlib
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

import flet as ft

from escale_core.account import Account
from escale_core.countries import countries, country_name, device_country
from escale_core.home_place import AddressFinder, FinderOff, FinderUnreachable, HomePlace
from escale_core.i18n import N_, tr
from escale_core.settings import (
    DEPARTURE_REMINDERS,
    REMINDERS,
    TICKET_NOTICES,
    NetworkSources,
    SettingsFile,
)
from escale_core.sources import SOURCES, TRANSIT_LIVE
from escale_core.watched import WatchedFolder
from escale_flet.stay_view import facts, primary
from escale_flet.theme import clear_of_system_bars
from escale_flet.timeline import day_label

_TRANSIT_TITLE = next(s.title for s in SOURCES if s.key == TRANSIT_LIVE)
"""The switch the home place needs (S043c)."""

WIDTH = 560
_FIELDS = (
    ("url", N_("Server address"), "cloud.example.org"),
    ("login", N_("Login"), ""),
    ("password", N_("App password"), ""),
)
_HELP = N_(
    "Your trips are saved to a calendar on your server, so you find them on all "
    "your devices. With Nextcloud, your tickets and passes are saved too. On "
    "Nextcloud, use an app password (Settings › Security)."  # noqa: RUF001
)
STAYS_HERE = N_(
    "Only your trips are synced. Your tickets, passes and shared files stay on "
    "this device: syncing them needs Nextcloud."
)
"""Said under a CalDAV account (S095b)."""
READER_ROW = N_("Read tickets with your Nextcloud…")
READER_HELP = (
    "https://github.com/jaegerbobomb/escale/blob/main/docs/how-to/read-tickets-with-nextcloud.md"
)
"""How to set up the Nextcloud app that reads tickets for a phone (S096)."""

SCROLL_KEYS = False
"""Whether the groups carry a ``ScrollKey``, for the demo's screenshots to scroll to
them. Not in the app: Flet gives such a control a new ``GlobalKey`` at each build, so a
phone's keyboard, which rebuilds the page, built the fields anew and they lost it
(tried 2026-12-29)."""


def sources_group(sources: NetworkSources, notes: Mapping[str, str] | None = None) -> ft.Control:
    """The "Online services" group: a switch per source, with what it sends (S039);
    in Preferences and on the welcome page (S059). ``notes``: how a source last went,
    by key (S051: the weather)."""
    rows: list[ft.Control] = []
    for source in SOURCES:
        key = source.key
        switch = ft.Switch(value=sources.enabled(key), data=key)
        switch.on_change = lambda _, s=switch, k=key: sources.set(k, bool(s.value))
        found = (notes or {}).get(key) if sources.enabled(key) else None
        sends = tr(source.sends)
        subtitle = f"{sends}\n{found}" if found else sends
        row = _switch_row(tr(source.title), subtitle, switch)
        row.data = {"source": key}
        rows.append(row)
    note = tr(
        "Each one is off until you turn it on; Escale sends nothing to a service that is off."
    )
    return _group(tr("Online services"), facts(rows), note)


@dataclass(frozen=True)
class SyncOutcome:
    """How the last sync run ended (S066)."""

    at: datetime
    problem: str | None = None
    """Why it failed: the server's problem, or an unexpected error's type and message."""


def sync_status(outcome: SyncOutcome | None, now: datetime) -> str:
    """ "Last synced today at 14:05", "Sync failed today at 14:05: …" (S066)."""
    if outcome is None:
        return tr("Not synced yet")
    at = outcome.at.astimezone(now.tzinfo)
    day = (
        "today" if at.date() == now.date() else tr("on {day_label}").format(day_label=day_label(at))
    )
    when = tr("{day} at {at}").format(day=day, at=f"{at:%H:%M}")
    if outcome.problem is None:
        return tr("Last synced {when}").format(when=when)
    return tr("Sync failed {when}: {problem}").format(when=when, problem=outcome.problem)


def _switch_row(title: str, subtitle: str, switch: ft.Switch) -> ft.Control:
    """libadwaita's AdwSwitchRow: a title, a dim subtitle, the switch at the end."""
    return ft.Container(
        ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(title, size=14),
                        ft.Text(subtitle, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                    spacing=2,
                    tight=True,
                    expand=True,
                ),
                switch,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
    )


def _group(title: str, boxed: ft.Control, note: str | None = None) -> ft.Control:
    """libadwaita's AdwPreferencesGroup: a heading, a description, a boxed list."""
    head: list[ft.Control] = [
        ft.Text(title, size=13, weight=ft.FontWeight.W_700, color=ft.Colors.ON_SURFACE_VARIANT)
    ]
    if note:
        head.append(ft.Text(note, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT))
    return ft.Column(
        [*head, boxed],
        spacing=6,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )


def _row(label: str, on_click: Callable[[Any], Any], color: str | None = None) -> ft.Control:
    return ft.Container(
        ft.Text(label, size=14, color=color),
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        on_click=on_click,
        data={"action": label},
    )


class Preferences:
    """The dialog's state, kept across a rebuild when the window crosses 450 px."""

    def __init__(
        self,
        account: Account,
        on_close: Callable[[Any], Any],
        on_calendar: Callable[[], Awaitable[object]] | None = None,
        sources: NetworkSources | None = None,
        options: SettingsFile | None = None,
        on_reminders: Callable[[], Awaitable[object]] | None = None,
        last_sync: Callable[[], SyncOutcome | None] | None = None,
        clock: Callable[[], datetime] | None = None,
        pick_folder: Callable[[], Awaitable[str | None]] | None = None,
        source_notes: Callable[[], Mapping[str, str]] | None = None,
        on_departure_reminders: Callable[[], Awaitable[object]] | None = None,
        launch: Callable[[str], Awaitable[None]] | None = None,
        addresses: AddressFinder | None = None,
    ) -> None:
        self.account = account
        self.addresses = addresses
        """Finds the home place by its address (S043c); no Home place row without it."""
        self.home_answers: list[HomePlace] = []
        self.home_problem: str | None = None
        self.launch = launch
        """Opens a web page: the help to read tickets with Nextcloud (S096)."""
        self.on_departure_reminders = on_departure_reminders
        """On a phone only (S041d): run when its switch changes, to plan them again."""
        self.source_notes = source_notes
        """How the online services last went, by source (S051)."""
        self.pick_folder = pick_folder
        """The system's folder chooser; the watched folder (S053) is shown with it only,
        that is not on a phone."""
        self.last_sync = last_sync
        """How the last sync ended (S066); no status line without it."""
        self.clock = clock or (lambda: datetime.now().astimezone())
        self.sources = sources
        self.options = options
        """The device's options (S065); no switch shown without it."""
        self.on_reminders = on_reminders
        """Run when the reminders switch changes: every event is written again."""
        """The online services' switches (S023a); none shown without it."""
        self.on_close = on_close
        self.on_calendar = on_calendar
        """Run once a calendar is chosen or created: the sync (S008a)."""
        self.draft: dict[str, str] = {}
        self.busy = False
        self.body = ft.Column(spacing=22, tight=True)

    def dialog(
        self, on_dismiss: Callable[[Any], Any], sheet: bool = False, height: float = 560
    ) -> ft.AlertDialog | ft.BottomSheet:
        self.render()
        header = ft.Row(
            [
                ft.Container(width=40),
                ft.Text(
                    tr("Preferences"),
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
        data = {"preferences": True}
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

    def render(self) -> None:
        page = self._account() if self.account.connected else self._form()
        self.body.controls = [
            *page,
            *self._home(),
            *self._reminders(),
            *self._sources(),
            *self._watched(),
        ]
        with contextlib.suppress(RuntimeError, AssertionError):  # not on a page yet
            self.body.update()

    def _act(self, work: Callable[[], Awaitable[Any]]) -> Callable[[Any], Awaitable[None]]:
        async def run(_: Any) -> None:
            if self.busy:
                return
            self.busy = True
            self.render()
            try:
                await work()
            finally:
                self.busy = False
                self.render()

        return run

    async def load(self) -> None:
        """Fetch the calendars of an account restored from the keyring."""
        await self._act(self.account.load_calendars)(None)

    # --- network sources (S023a, S039) ---

    def _sources(self) -> list[ft.Control]:
        if self.sources is None:
            return []
        notes = self.source_notes() if self.source_notes is not None else None
        return [sources_group(self.sources, notes)]

    # --- watched folder (S053) ---

    def _watched(self) -> list[ft.Control]:
        options, pick = self.options, self.pick_folder
        if options is None or pick is None:
            return []
        saved = options.watched()
        switch = ft.Switch(value=saved.on, data="watched")

        def turn(_: Any) -> None:
            now = self.clock().timestamp()
            options.save_watched(WatchedFolder.turned(options.watched(), bool(switch.value), now))

        switch.on_change = turn

        async def choose(_: Any) -> None:
            chosen = await pick()
            if chosen:
                options.save_watched(replace(options.watched(), folder=chosen))
                self.render()

        folder = ft.Container(
            ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(tr("Folder"), size=14),
                            ft.Text(saved.folder, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                        spacing=2,
                        tight=True,
                        expand=True,
                    ),
                    ft.TextButton(tr("Choose…"), on_click=choose, data={"choose_folder": True}),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        )
        row = _switch_row(
            tr("Offer tickets saved in a folder"),
            tr(
                "A ticket, pass or e-mail saved there is offered for import; nothing is "
                "imported without you."
            ),
            switch,
        )
        return [_group(tr("Watched folder"), facts([row, folder]))]

    # --- home country (S087) ---

    def _home(self) -> list[ft.Control]:
        options = self.options
        if options is None:
            return []
        chosen = options.home_country()
        guessed = device_country()
        value = chosen or (guessed.code if guessed is not None else None)

        def choose(e: Any) -> None:
            if e.control.value:
                options.save_home_country(str(e.control.value))

        menu = ft.Dropdown(
            value=value,
            options=[ft.DropdownOption(key=c.code, text=country_name(c.code)) for c in countries()],
            label=tr("Home country"),
            hint_text=tr("Not set"),
            enable_filter=True,
            editable=True,
            menu_height=320,
            expand=True,
            on_select=choose,
            data={"home_country": True},
        )
        note = tr(
            "The first border of a trip that starts abroad, and the plugs your chargers "
            "need, are told from here."
        )
        rows: list[ft.Control] = [ft.Container(ft.Row([menu]), padding=12)]
        if self.addresses is not None:
            rows.append(self._home_place(options))
        boxed = facts(rows)
        group = _group(tr("Home"), boxed, note)
        if SCROLL_KEYS:
            group.key = ft.ScrollKey("home")  # type: ignore[call-arg]  # stubs disagree
        return [group]

    def _home_place(self, options: SettingsFile) -> ft.Control:
        """The home place (S043c): what is set and "Remove"; else an address to search,
        with Transitous's answers to pick from; or why it cannot be searched."""
        kept = options.home_place()
        title = ft.Text(tr("Home place"), size=14)
        if kept is not None:

            def remove(_: Any) -> None:
                options.save_home_place(None)
                self.render()

            content: ft.Control = ft.Row(
                [
                    ft.Icon(ft.Icons.HOME_OUTLINED, size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Column(
                        [title, ft.Text(kept.name, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT)],
                        spacing=2,
                        tight=True,
                        expand=True,
                    ),
                    ft.TextButton(tr("Remove"), on_click=remove, data={"home_place_remove": True}),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        elif self.sources is not None and not self.sources.enabled(TRANSIT_LIVE):
            content = ft.Column(
                [
                    title,
                    ft.Text(
                        tr(
                            "Found with Transitous: turn on “{source}” under Online services "
                            "to search for an address."
                        ).format(source=tr(_TRANSIT_TITLE)),
                        size=12.5,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
                spacing=2,
                tight=True,
            )
        else:
            content = self._home_search(options, title)
        return ft.Container(
            content,
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            data={"home_place": True},
        )

    def _home_search(self, options: SettingsFile, title: ft.Text) -> ft.Control:
        finder = self.addresses
        field = ft.TextField(
            value=self.draft.get("home_place", ""),
            hint_text=tr("An address, e.g. 10 rue de Rivoli, Paris"),
            border=ft.NoInputBorder(),
            dense=True,
            expand=True,
            data={"home_place_field": True},
        )

        async def search(_: Any) -> None:
            text = (field.value or "").strip()
            self.draft["home_place"] = text
            if not text or finder is None:
                return
            try:
                self.home_answers = await finder.find(text)
                self.home_problem = None if self.home_answers else tr("No address found.")
            except FinderOff:
                self.home_answers, self.home_problem = [], None
            except FinderUnreachable:
                self.home_answers = []
                self.home_problem = tr("Transitous does not answer; try again later.")
            self.render()

        def picker(place: HomePlace) -> Callable[[Any], None]:
            def pick(_: Any) -> None:
                options.save_home_place(place)
                self.home_answers, self.home_problem = [], None
                self.draft.pop("home_place", None)
                self.render()

            return pick

        field.on_submit = search
        controls: list[ft.Control] = [
            title,
            ft.Row(
                [
                    field,
                    ft.IconButton(
                        ft.Icons.SEARCH,
                        tooltip=tr("Search"),
                        on_click=search,
                        data={"home_search": True},
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ]
        controls += [
            ft.Container(
                ft.Row(
                    [
                        ft.Icon(
                            ft.Icons.PLACE_OUTLINED, size=18, color=ft.Colors.ON_SURFACE_VARIANT
                        ),
                        ft.Text(place.name, size=14, expand=True),
                    ]
                ),
                padding=ft.Padding.symmetric(vertical=8),
                on_click=picker(place),
                ink=True,
                data={"home_answer": n},
            )
            for n, place in enumerate(self.home_answers)
        ]
        if self.home_problem:
            controls.append(ft.Text(self.home_problem, size=12.5, color=ft.Colors.ERROR))
        return ft.Column(controls, spacing=2, tight=True)

    # --- reminders (S065) ---

    def _reminders(self) -> list[ft.Control]:
        options = self.options
        if options is None:
            return []
        switch = ft.Switch(value=options.option(REMINDERS, True), data=REMINDERS)

        async def flip(_: Any) -> None:
            options.save_option(REMINDERS, bool(switch.value))
            if self.on_reminders is not None:
                await self.on_reminders()

        switch.on_change = flip
        row = _switch_row(
            tr("Reminders in the calendar"),
            tr("30 minutes before a departure, an hour before an event or a table."),
            switch,
        )
        rows = [row]
        note = tr(
            "Your calendar reminds you on every device, without Escale running. Changing "
            "this writes every trip to the calendar again at the next sync."
        )
        on_phone = self.on_departure_reminders
        if on_phone is not None:  # S041d
            departures = ft.Switch(
                value=options.option(DEPARTURE_REMINDERS, True), data=DEPARTURE_REMINDERS
            )

            async def flip_departures(_: Any) -> None:
                options.save_option(DEPARTURE_REMINDERS, bool(departures.value))
                await on_phone()

            departures.on_change = flip_departures
            rows.append(
                _switch_row(
                    tr("Departure reminders on this phone"),
                    tr(
                        "A notification before each train, bus, ferry or flight, even with Escale "
                        "closed."
                    ),
                    departures,
                )
            )
            tickets = ft.Switch(value=options.option(TICKET_NOTICES, True), data=TICKET_NOTICES)

            async def flip_tickets(_: Any) -> None:  # S083
                options.save_option(TICKET_NOTICES, bool(tickets.value))
                await on_phone()

            tickets.on_change = flip_tickets
            rows.append(
                _switch_row(
                    tr("The ticket in a notification during a trip"),
                    tr(
                        "From shortly before a train, a flight or an event until it ends; "
                        "a tap opens the ticket."
                    ),
                    tickets,
                )
            )
        group = _group(tr("Reminders"), facts(rows), note)
        if SCROLL_KEYS:
            group.key = ft.ScrollKey("reminders")  # type: ignore[call-arg]  # stubs disagree
        return [group]

    # --- not connected ---

    def _form(self) -> list[ft.Control]:
        ready = all(self.draft.get(name, "").strip() for name, _, _ in _FIELDS)
        connect = primary(tr("Connecting…") if self.busy else tr("Connect"), self._connect)
        connect.disabled = self.busy or not ready
        entries: list[ft.Control] = []
        for name, label, hint in _FIELDS:
            field = ft.TextField(
                label=tr(label),
                value=self.draft.get(name, ""),
                hint_text=hint or None,
                password=name == "password",
                can_reveal_password=name == "password",
                autocorrect=False,
                border=ft.NoInputBorder(),
                on_submit=self._connect,
                data={"field": name},
            )
            field.on_change = self._typed(name, field, connect)
            entries.append(
                ft.Container(field, padding=ft.Padding.symmetric(horizontal=16, vertical=2))
            )
        shown: list[ft.Control] = [_group(tr("Sync account"), facts(entries), tr(_HELP))]
        if self.account.problem is not None:
            shown.append(ft.Text(self.account.problem.text(), size=13, color=ft.Colors.ERROR))
        shown.append(ft.Row([connect], alignment=ft.MainAxisAlignment.CENTER))
        return shown

    def _typed(self, name: str, field: ft.TextField, connect: ft.Control) -> Callable[[Any], None]:
        def keep(_: Any) -> None:
            self.draft[name] = field.value or ""
            connect.disabled = self.busy or not all(
                self.draft.get(n, "").strip() for n, _, _ in _FIELDS
            )
            with contextlib.suppress(RuntimeError, AssertionError):
                connect.update()

        return keep

    async def _connect(self, _: Any) -> None:
        url, login, password = (self.draft.get(n, "") for n, _, _ in _FIELDS)
        if not (url.strip() and login.strip() and password) or self.busy:
            return

        async def work() -> None:
            if await self.account.connect(url, login, password):
                self.draft.clear()

        await self._act(work)(None)
        # the same account again keeps its calendar (S013): sync it now
        if self.on_calendar is not None and self.account.target() is not None:
            await self.on_calendar()

    # --- connected ---

    async def _create_trips(self) -> None:
        await self.account.create_trips()
        if self.on_calendar is not None and self.account.target() is not None:
            await self.on_calendar()

    def _account(self) -> list[ft.Control]:
        a = self.account
        who = ft.Container(
            ft.Row(
                [
                    ft.Icon(ft.Icons.CLOUD_DONE_OUTLINED, size=18, color=ft.Colors.PRIMARY),
                    ft.Column(
                        [
                            ft.Text(
                                tr("Connected as {login}").format(login=a.saved.login), size=14
                            ),
                            ft.Text(a.host, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                        spacing=2,
                        tight=True,
                        expand=True,
                    ),
                ],
                spacing=12,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        )
        notes = (
            []
            if a.remembered
            else [
                tr(
                    "No system keyring: Escale will forget the app password when it quits, and it "
                    "will be asked again."
                )
            ]
        )
        caldav = a.saved.kind == "caldav"
        if caldav:  # S095b: what a CalDAV server does not keep
            notes.append(tr(STAYS_HERE))
        note = " ".join(notes) or None
        rows: list[ft.Control] = [who]
        if not caldav and self.launch is not None:  # S096
            launch = self.launch

            async def help_page(_: Any) -> None:
                await launch(READER_HELP)

            rows.append(_row(tr(READER_ROW), help_page))
        rows.append(_row(tr("Disconnect"), self._act(a.disconnect), ft.Colors.ERROR))
        account = _group(tr("CalDAV calendar") if caldav else tr("Nextcloud"), facts(rows), note)
        choices: list[ft.Control] = [
            ft.Container(
                ft.Radio(value=c.url, label=c.name),
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            )
            for c in a.calendars
        ]
        if self.busy and not a.calendars:
            choices.append(
                ft.Container(
                    ft.Text(tr("Loading the calendars…"), size=14),
                    padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                )
            )
        if a.can_create_trips and not self.busy:
            choices.append(_row(tr("Create a Trips calendar"), self._act(self._create_trips)))

        async def choose(e: Any) -> None:
            picked = [c for c in a.calendars if c.url == calendars.value]
            if picked:
                await a.choose(picked[0])
                if self.on_calendar is not None:
                    await self.on_calendar()

        calendars = ft.RadioGroup(
            facts(choices),
            value=a.saved.calendar or None,
            on_change=choose,
            data={"calendars": True},
        )
        shown = [
            account,
            _group(tr("Calendar"), calendars, tr("Escale keeps your trips in this calendar.")),
        ]
        if self.last_sync is not None and a.saved.calendar:
            outcome = self.last_sync()
            failed = outcome is not None and outcome.problem is not None
            shown.append(
                ft.Text(
                    sync_status(outcome, self.clock()),
                    size=12.5,
                    color=ft.Colors.ERROR if failed else ft.Colors.ON_SURFACE_VARIANT,
                    selectable=True,  # an error can be copied into a bug report
                    data={"sync_status": True},
                )
            )
        if a.problem is not None:
            shown.append(ft.Text(a.problem.text(), size=13, color=ft.Colors.ERROR))
        return shown
