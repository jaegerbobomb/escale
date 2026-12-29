"""Adaptive shell: three top-level views, tabs placed for the window width (ADR-0007).

At 550 logical px and above the tabs are a view switcher in the header; below, they
move to a bottom navigation bar. The shell reacts to resizing without a restart and
keeps the selected tab across layouts.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import mimetypes
import tempfile
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from datetime import UTC, date, datetime, timedelta
from enum import Enum, StrEnum
from pathlib import Path
from typing import Any, Literal, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import flet as ft

from escale_core import flight_edit, i18n, stays, transit_edit, venue_edit
from escale_core.account import Account
from escale_core.adapters.kitinerary_cli import KitineraryCli
from escale_core.attach import attach
from escale_core.barcodes import BarcodeReader, Found, UnreadableFile, token, with_token
from escale_core.batches import batch_of
from escale_core.connections import Journey, JourneyPlanner, alternatives, query_for
from escale_core.countries import Country, country, device_country
from escale_core.departures import DepartureBoard, board, board_query
from escale_core.documents import Documents
from escale_core.editing import coordinates as editing_coordinates
from escale_core.extraction import ExtractedReservation, ExtractionResult
from escale_core.flight_edit import new_flight
from escale_core.flights import follow_link
from escale_core.home_place import AddressFinder, HomePlace
from escale_core.i18n import N_, ngettext, tr
from escale_core.importer import Importer, compare, counterpart, extract, reservation_from_jsonld
from escale_core.inbox import Inbox
from escale_core.itinerary_file import export as export_itinerary
from escale_core.kml import MIME_TYPE as KML_TYPE
from escale_core.kml import trip_kml
from escale_core.maps import departure_place, directions, map_links, place_of
from escale_core.misleading import always, for_trip, shown, warnings_of
from escale_core.nextcloud import NextcloudServer, Problem, has_files
from escale_core.nextcloud_reader import NextcloudReader
from escale_core.notifications import Notice, Notifier, live_news, pass_news
from escale_core.osm import (
    Candidate,
    completed,
    located,
    needs_completion,
    needs_coordinates,
    placed,
    stay_fields,
    venue_query,
    with_place,
)
from escale_core.outings import create_outing, create_trip
from escale_core.pass_changes import Changed, PassChange, PassChanges
from escale_core.pass_changes import key as pass_key
from escale_core.pass_updates import PassUpdates
from escale_core.reminders import ReminderPlanner
from escale_core.reminders import reminders as departure_reminders
from escale_core.replacement import replace_with, replaced
from escale_core.settings import (
    DEPARTURE_REMINDERS,
    TICKET_NOTICES,
    NetworkSources,
    SettingsFile,
)
from escale_core.shared_place import GoogleLinks, ShortLink
from escale_core.shared_place import parse as parse_shared
from escale_core.sources import GOOGLE_LINKS, OSM_PLACES, TRANSIT_LIVE, WEATHER, SourceOff
from escale_core.statistics import summary, years
from escale_core.stays import cancelled, new_stay
from escale_core.store import InMemoryReservationStore, ReservationStore, identity
from escale_core.ticket_notices import ticket_notices
from escale_core.tickets import parse_token, ticket_of
from escale_core.transfers import Transfer, between_ends, home_ends, transfer
from escale_core.transit_edit import new_boat, new_bus, new_train
from escale_core.transitous import (
    Call,
    Live,
    from_kept,
    kept,
    timetable_differs,
    trackable,
    with_platforms,
    with_times,
    with_timetable,
)
from escale_core.travellers import known_travellers
from escale_core.trip_changes import (
    delete_booking,
    delete_trip,
    merge_trips,
    move_booking,
    split_trip,
)
from escale_core.trips import (
    Trip,
    TripFilter,
    active_trip,
    browse,
    day_only,
    destinations,
    group,
    span,
    undated,
)
from escale_core.venue_edit import new_event, new_restaurant
from escale_core.watched import FolderWatch
from escale_core.weather import DayWeather, MetNorway, trip_weather, weather_places
from escale_flet.about import about_dialog
from escale_flet.barcode_view import KIND, barcodes_sheet
from escale_flet.connections_view import connections_sheet, journeys_body, zones
from escale_flet.departures_view import departures_body, departures_sheet
from escale_flet.detail_view import detail_view
from escale_flet.editor import EditorKind, Finder, Offer, action_editor
from escale_flet.flight_editor import flight_kind
from escale_flet.import_sheet import (
    confirmation_sheet,
    fit_sheet,
    headline,
    imported_text,
    phone_sheet,
    travellers,
)
from escale_flet.inbox_view import inbox_card, inbox_sheet, kept_sheet
from escale_flet.manual_entry import kind_chooser
from escale_flet.outing_dialog import outing_dialog, trip_dialog
from escale_flet.outing_view import outing_header
from escale_flet.passes_view import PassesPage
from escale_flet.place_search import NearbySearch, candidates_dialog
from escale_flet.preferences import Preferences, SyncOutcome
from escale_flet.rename_trip import rename_dialog
from escale_flet.scan_view import PHONE_CODES, CameraRefused, refused_sheet, take_with_camera
from escale_flet.share import SharedItem
from escale_flet.shared_view import LINKS_OFF, bookings_sheet, paste_dialog, place_sheet
from escale_flet.shared_view import NOTHING as SHARED_NOTHING
from escale_flet.shared_view import OFFLINE as SHARED_OFFLINE
from escale_flet.statistics_view import statistics_page, year_choice
from escale_flet.stay_editor import STAY
from escale_flet.theme import DARK_THEME, FONTS, LIGHT_THEME, clear_of_system_bars, menu_label
from escale_flet.ticket_view import MAX_WIDTH as TICKET_WIDTH
from escale_flet.ticket_view import ticket_view
from escale_flet.timeline import (
    MAX_WIDTH,
    has_ticket,
    jump_entries,
    jump_panel,
    next_segment,
    segment_ref,
    trip_view,
)
from escale_flet.transit_editor import KINDS as TRANSIT
from escale_flet.transport_view import LIVE, PASS_FOLLOWED, Warned
from escale_flet.trip_move import move_dialog
from escale_flet.trip_split import split_dialog
from escale_flet.trips_view import search_field, trips_bar, trips_page, trips_sections
from escale_flet.undated_view import TITLE as UNDATED
from escale_flet.undated_view import undated_card, undated_page
from escale_flet.venue_editor import KINDS as VENUES
from escale_flet.welcome import welcome_page

log = logging.getLogger(__name__)

NARROW_BELOW = 550
"""Window width (logical px) under which the tabs move to a bottom bar (ADR-0007)."""


COMPACT_BELOW = 400
SHEET_BELOW = 450
"""Under this width the editor is a bottom sheet, as libadwaita's AdwDialog in auto mode."""
"""Window width under which the jump index is a bottom sheet and a detail a pushed page."""


def segment_ref_title(reservation: ExtractedReservation) -> str:
    from escale_flet.timeline import _title

    return _title(reservation)


class Tab(StrEnum):
    CURRENT = "current"
    TRIPS = "trips"
    STATISTICS = "statistics"


class LiveSource(Protocol):
    """What the timeline asks of Transitous (S040a): a booking's live data."""

    async def live(self, r: ExtractedReservation) -> Live: ...


PASSES_EVERY = timedelta(minutes=15)
"""The passes of the current trip are asked for newer versions at most this often (S045a)."""
POLL_AHEAD = timedelta(hours=3)
"""A train is asked about every ``app.LIVE_EVERY_S`` from this long before it leaves."""
LIVE_AFTER = timedelta(minutes=30)
PAST_ITS_DATE = N_("Over: Transitous is no longer asked")
"""A train or bus whose date is past, with nothing kept of it (S093)."""
"""A train is still asked about this long after it was due to arrive (S038)."""
NOT_TRACKED = {
    "flight": N_("Not tracked: flights are not followed yet"),
    "off": N_("Not tracked: live trains are off in Preferences"),
    "not covered": N_("Not tracked: Transitous does not know this train"),
    "offline": N_("Not tracked: no network at the last refresh"),
    "no time": N_("Not tracked: no departure time"),
}
"""Why a segment is not followed live, by ``Live.reason`` (S038, ADR-0005)."""
STOPS_SAID = {
    "off": N_("Live trains are off in Preferences: Transitous gives the stops"),
    "asking": N_("Asking Transitous…"),
    "not covered": N_("Transitous does not know this train"),
    "offline": N_("No network: the stops come from Transitous"),
    "none": N_("No stop between departure and arrival"),
    "no time": N_("No departure time: Transitous cannot find the train"),
}
"""What a train's or bus's **Stops** says when it lists none (S085)."""

WELCOMED = "welcomed"
"""The device option set once the welcome page was answered (S059)."""


class Layout(Enum):
    WIDE = "wide"
    NARROW = "narrow"


@dataclass(frozen=True)
class TabSpec:
    tab: Tab
    label: str
    icon: ft.IconData
    selected_icon: ft.IconData
    empty_title: str
    empty_text: str


TABS: tuple[TabSpec, ...] = (
    TabSpec(
        Tab.CURRENT,
        N_("Current"),
        ft.Icons.LUGGAGE_OUTLINED,
        ft.Icons.LUGGAGE,
        N_("No current trip"),
        N_("Import a ticket to start one."),
    ),
    TabSpec(
        Tab.TRIPS,
        N_("My trips"),
        ft.Icons.MAP_OUTLINED,
        ft.Icons.MAP,
        N_("No trips yet"),
        N_("Your past and upcoming trips will be listed here."),
    ),
    TabSpec(
        Tab.STATISTICS,
        N_("Statistics"),
        ft.Icons.INSIGHTS_OUTLINED,
        ft.Icons.INSIGHTS,
        N_("No statistics yet"),
        N_("Distances, countries and nights away, once you have travelled."),
    ),
)

Writer = Callable[[ExtractedReservation, Any], ExtractedReservation]
"""Writes an editor's fields into a booking (S017b, S029a)."""

_FIRST_DATES = ("check_in_date", "departure_date", "start_date", "pickup_date")
"""The date a new booking's editor starts on, by kind (S067)."""

READ_NOTHING = N_(
    "Your Nextcloud found no booking in {name}. Its kitinerary app may not be "
    "set up: see Preferences › Nextcloud. The file stays in the Inbox, so you "  # noqa: RUF001
    "can add the booking by hand."
)
"""Said when the Nextcloud found no booking in a file (S096)."""

PHONE_READS = (".itinerary", ".pkpass")
"""What a phone reads without the extractor (S028, S055c, S025b)."""

IMPORT_ENTRY = N_("Import a file…")
SHARED_ENTRY = N_("Scan or paste…")
"""Paste a shared place (S019); scanning a barcode comes with S026."""
MANUAL_ENTRY = N_("Add a booking…")
TRIP_ENTRY = N_("New trip…")
OUTING_ENTRY = N_("New outing…")
AddContext = Literal["trip", "current", "browse"]
ADD_MENUS: dict[AddContext, tuple[str, ...]] = {
    "trip": (IMPORT_ENTRY, SHARED_ENTRY, MANUAL_ENTRY),
    "current": (IMPORT_ENTRY, SHARED_ENTRY, TRIP_ENTRY, MANUAL_ENTRY),
    "browse": (IMPORT_ENTRY, TRIP_ENTRY, OUTING_ENTRY),
}
"""The "Add" menu by page (S074): a trip on screen, Current with no trip, the rest."""

"""libadwaita's standard control radius, used by the "Add" split button."""

IMPORT_EXTENSIONS = ["pdf", "pkpass", "ics", "itinerary", "html", "eml", "png", "jpg", "jpeg"]
"""What kitinerary-extractor reads (ADR-0003)."""

PHONES = {ft.PagePlatform.ANDROID, ft.PagePlatform.IOS, ft.PagePlatform.ANDROID_TV}

FileChooser = Callable[[], Awaitable[Path | None]]
FileSaver = Callable[[str, bytes], Awaitable[bool]]
"""Saves bytes under a name the user may change; ``False`` when cancelled (S052)."""
Sharer = Callable[[str], Awaitable[str | None]]
"""Shares a text; returns a message to confirm it (``None``: the system showed its own)."""


def toast(text: str, window: float | None = None, duration: int = 4000) -> ft.SnackBar:
    """A short notice floating at the bottom, as libadwaita's AdwToast (ADR-0008)."""
    return ft.SnackBar(
        ft.Text(text),
        behavior=ft.SnackBarBehavior.FLOATING,
        shape=ft.RoundedRectangleBorder(radius=22),
        width=min(460, (window or 460) - 24),
        duration=duration,
    )


def changed_elsewhere(titles: Sequence[str]) -> str:
    """The toast after a run where the server's version won over a local change (S008c)."""
    if len(titles) == 1:
        return tr("{title} was changed on another device; that version is kept.").format(
            title=titles[0]
        )
    return ngettext(
        "{n} reservation was changed on another device; that version is kept.",
        "{n} reservations were changed on another device; those versions are kept.",
        len(titles),
    ).format(n=len(titles))


OSM_UNREACHABLE = N_("OpenStreetMap could not be reached.")
"""The toast when Nominatim does not answer (S023a)."""


class Places(Protocol):
    """OpenStreetMap's search for places to stay (``escale_core.osm.OpenStreetMap``)."""

    async def search(self, name: str, town: str) -> list[Candidate]: ...

    async def nearby(self, place: str, radius: int) -> list[Candidate]: ...

    async def find(self, name: str, town: str) -> list[Candidate]:
        """Places of any kind (S075a)."""
        ...


NOT_ON_DEVICE = N_(
    "This document is not on this device yet. It downloads when the server can be reached."
)
"""The toast when a document cannot be downloaded now (S009b)."""


_MIME_TYPES = {
    ".eml": "message/rfc822",
    ".pkpass": "application/vnd.apple.pkpass",
    ".pdf": "application/pdf",
}


def mime_type_of(path: Path) -> str:
    """The type the receiving app is told, from the file's extension."""
    found = _MIME_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0]
    return found or "application/octet-stream"


def shares_with_sheet(platform: ft.PagePlatform | None) -> bool:
    """Phones have a share sheet; elsewhere Escale copies the text instead (S016)."""
    return platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)


def _editor_height(window: object, sheet: bool) -> float:
    """Most of the window for a bottom sheet; at most 640 px for a floating dialog."""
    if not isinstance(window, int | float) or not window:
        return 640
    return window * 0.9 if sheet else min(640, window * 0.8)


def layout_for(width: float | None) -> Layout:
    """Layout for a window ``width``; an unknown width is treated as wide."""
    if width is not None and width < NARROW_BELOW:
        return Layout.NARROW
    return Layout.WIDE


def tab_for_route(route: str | None) -> Tab:
    """Tab named by a route such as ``/trips``; anything else opens "Current"."""
    name = (route or "").strip("/").split("/")[0]
    return Tab(name) if name in {tab.value for tab in Tab} else Tab.CURRENT


def _spec(tab: Tab) -> TabSpec:
    return next(spec for spec in TABS if spec.tab == tab)


def _empty_view(spec: TabSpec) -> ft.Control:
    """A placeholder in the style of libadwaita's status page."""
    return ft.Column(
        [
            ft.Icon(spec.icon, size=72, opacity=0.4),
            ft.Text(tr(spec.empty_title), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Text(tr(spec.empty_text), opacity=0.7, text_align=ft.TextAlign.CENTER),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=12,
        tight=True,
    )


def _add_menu_items(
    entries: Sequence[str], actions: Mapping[str, Callable[[Any], Any]]
) -> list[ft.PopupMenuItem]:
    return [ft.PopupMenuItem(content=menu_label(tr(e)), on_click=actions[e]) for e in entries]


def _not_now(r: ExtractedReservation) -> str:
    """How "Not Now" on the timetable's times is kept (S090), in the ignored warnings."""
    return f"timetable:{identity(r)}"


LOOK_UP_OFF = N_("Live trains are off in Preferences: nothing was asked.")
"""What "Look Up" says while the source is off (S091)."""


def _local(moment: Any, zone: str | None) -> Any:
    if moment is None:
        return None
    try:
        return moment.astimezone(ZoneInfo(zone)) if zone else moment
    except (ValueError, ZoneInfoNotFoundError):
        return moment


def _departure_fields(stop: Any) -> dict[str, str]:
    at = _local(stop.scheduled, stop.zone)
    found = {"departure_time": f"{at:%H:%M}" if at else ""}
    if stop.platform:
        found["departure_platform"] = stop.platform
    return found


def _arrival_fields(call: Any, lat: float | None, lon: float | None) -> dict[str, str]:
    at = _local(call.at.scheduled, call.zone)
    found = {
        "arrival_name": call.name,
        "arrival_date": f"{at:%Y-%m-%d}" if at else "",
        "arrival_time": f"{at:%H:%M}" if at else "",
        "arrival_platform": call.at.platform or "",
    }
    if lat is not None and lon is not None:
        found |= {"arrival_latitude": f"{lat:.6f}", "arrival_longitude": f"{lon:.6f}"}
    return found


def _arrival_offer(call: Any, lat: float | None, lon: float | None) -> Offer:
    """A stop after the looked-up departure, to get off at (S091)."""
    at = _local(call.at.scheduled, call.zone)
    when = [f"{at:%H:%M}"] if at else []
    if call.at.platform:
        when.append(tr("Platform {platform}").format(platform=call.at.platform))
    return Offer(call.name, " · ".join(when), _arrival_fields(call, lat, lon))


def _empty_filled(typed: Any, found: dict[str, str]) -> Any:
    """``typed`` with ``found`` in the fields left empty: nothing typed is overwritten."""
    names = {f.name for f in fields(typed)}
    return replace(
        typed,
        **{k: v for k, v in found.items() if k in names and v and not getattr(typed, k).strip()},
    )


def _seat_of(r: ExtractedReservation) -> str | None:
    """A booking's seat number, if its ticket says (S005a)."""
    ticket = r.raw.get("reservedTicket")
    seat = ticket.get("ticketedSeat") if isinstance(ticket, Mapping) else None
    number = seat.get("seatNumber") if isinstance(seat, Mapping) else None
    return number if isinstance(number, str) and number else None


_OWN = ("underName", "reservedTicket", "reservationNumber", "ticketToken", "@id")
"""A traveller's own fields in a batch (S005b); the rest is the trip they share."""


def _shared(
    old: Mapping[str, Any], new: Mapping[str, Any], other: Mapping[str, Any]
) -> dict[str, Any]:
    """``other``'s JSON-LD with what was edited in ``old`` (now ``new``) and is shared by
    the batch: everything but each traveller's own fields (S005b)."""
    found = dict(other)
    for key in set(old) | set(new):
        if key in _OWN or old.get(key) == new.get(key):
            continue
        if key in new:
            found[key] = new[key]
        else:
            found.pop(key, None)
    return found


class Shell:
    """The window's top-level structure; ``mount`` attaches it to a Flet page."""

    def __init__(
        self,
        importer: Importer | None = None,
        choose_file: FileChooser | None = None,
        choose_document: FileChooser | None = None,
        store: ReservationStore | None = None,
        clock: Callable[[], datetime] | None = None,
        share: Sharer | None = None,
        launch: Callable[[str], Awaitable[None]] | None = None,
        account: Account | None = None,
        can_launch: Callable[[str], Awaitable[bool]] | None = None,
        sync: Callable[[], Awaitable[object]] | None = None,
        documents: Documents | None = None,
        sources: NetworkSources | None = None,
        places: Places | None = None,
        options: SettingsFile | None = None,
        weather: MetNorway | None = None,
        save_file: FileSaver | None = None,
        live: LiveSource | None = None,
        google_links: GoogleLinks | None = None,
        pass_updates: PassUpdates | None = None,
        pass_changes: PassChanges | None = None,
        inbox: Inbox | None = None,
        barcodes: BarcodeReader | None = None,
        scan: Callable[[], Awaitable[bytes | None]] | None = None,
        planner: JourneyPlanner | None = None,
        departures: DepartureBoard | None = None,
        notifier: Notifier | None = None,
        reminders: ReminderPlanner | None = None,
        addresses: AddressFinder | None = None,
    ) -> None:
        if importer is None:
            importer = Importer(KitineraryCli(), store or InMemoryReservationStore())
        self.importer = importer
        self.account = account
        self.reader = NextcloudReader(self._reading_server)  # S096
        self.sync = sync
        """Sends local changes to the calendar (S008a); run after each of them."""
        self.documents = documents
        """Downloads the documents this device lacks (S009b)."""
        self.preferences: Preferences | None = None
        self.passes_page: PassesPage | None = None
        """Passes & programs, while open (S055a)."""
        self._added_from: Trip | None = None
        """The trip on screen when a booking is being added (S067)."""
        self._about: ft.DialogControl | None = None
        self._renaming: ft.DialogControl | None = None
        self._rename_field: ft.TextField | None = None
        self._splitting: ft.DialogControl | None = None
        self._moving: ft.DialogControl | None = None
        self._planning: tuple[ft.DialogControl, ft.TextField, ft.TextField] | None = None
        self._trip_planning: (
            tuple[ft.DialogControl, ft.TextField, ft.TextField, ft.TextField] | None
        ) = None
        self.last_sync: SyncOutcome | None = None
        """How the last sync run ended (S066)."""
        self.store: ReservationStore = store or importer.store
        self.barcodes = barcodes
        """Reads a ticket's code from a picture or a PDF (S026a); on a phone, from a
        picture, QR and Code 128 codes only (S026b)."""
        self.scan: Callable[[], Awaitable[bytes | None]] = scan or self._camera
        """One picture from the phone's camera, ``None`` if cancelled (S026b)."""
        self.adding_token: str | None = None
        """The barcode of the booking being added, kept when it is saved (S026b)."""
        self.clock: Callable[[], datetime] = clock or (lambda: datetime.now().astimezone())
        self.trip: Trip | None = None
        """The active trip, shown in "Current"."""
        self.trips: list[Trip] = []
        self.browsed: Trip | None = None
        """The trip opened from "My trips", as a pushed page (S035, ADR-0007)."""
        self.undated: tuple[ExtractedReservation, ...] = ()
        """The bookings with no date at all, in no trip (S080)."""
        self.undated_open = False
        """Their list, opened from "My trips" as a pushed page (S080)."""
        self.trip_kind: TripFilter = "all"
        self.stats_year: int | bool | None = False
        """The year the Statistics tab shows (S037); ``None``: all years; ``False``: not
        chosen yet (this year if it has trips, else the most recent)."""
        self.trip_query = ""
        self._trip_search = search_field(self._on_trip_query)
        self._trip_sections = ft.Container(expand=True)
        self.ticket: ExtractedReservation | None = None
        self.detail: ExtractedReservation | None = None
        self.editing = False
        self._editor: ft.AlertDialog | ft.BottomSheet | None = None
        self._import_sheet: ft.BottomSheet | None = None  # the last one shown (S075b)
        self._picker: ft.DialogControl | None = None
        self.adding: ExtractedReservation | None = None
        """A booking added by hand (S018), while its editor is open."""
        self.attachment: ExtractionResult | None = None
        """The import that found nothing, whose file a booking added by hand keeps (S064)."""
        self._chooser: ft.DialogControl | None = None
        self._candidates: (
            tuple[list[Candidate], str, Callable[[Candidate], Awaitable[None]]] | None
        ) = None
        """OpenStreetMap's candidates for a stay, while shown (S023a)."""
        self._candidates_dialog: ft.DialogControl | None = None
        self._nearby: NearbySearch | None = None
        """The search for places to stay nearby, while shown (S023b)."""
        self._nearby_dialog: ft.DialogControl | None = None
        """The kinds of booking to add by hand, while shown."""
        """A date or time picker opened from the editor, above it."""
        self.highlight: str | None = None
        self.scroll_target: str | None = None
        self.width: float | None = None
        self._timeline: ft.Column | None = None
        self.choose_file: FileChooser = choose_file or self._pick_file
        self.choose_document: FileChooser = choose_document or self._pick_any_file
        """Any file, to add to a booking (S088)."""
        self.document_names: dict[str, str] = {}
        self.save_file: FileSaver = save_file or self._save_file
        self.share: Sharer = share or self._share_text
        self.launch: Callable[[str], Awaitable[None]] = launch or self._launch_url
        self.share_file: Callable[[Path, str], Awaitable[None]] = self._share_file
        """On a phone, a document goes through the share sheet, "Open with" (S009b)."""
        self.can_launch: Callable[[str], Awaitable[bool]] = can_launch or self._can_launch_url
        self.sources = sources
        """The online services the user allowed (S023a)."""
        self.places = places
        self.options = options
        self.ignored: frozenset[str] = options.ignored() if options is not None else frozenset()
        """The warnings the user chose to ignore (S084), kept on the device."""
        self._watch: FolderWatch | None = None
        self.weather = weather
        """MET Norway's forecasts (S051); asked only while its source is on."""
        self.live = live
        """Transitous's live data (S040a); asked only while its source is on."""
        self.google_links = google_links
        """Reads where a Google Maps short link leads (S019), while its source is on."""
        self._pasting: ft.DialogControl | None = None
        self.share_target: object | None = None
        """Android's share target (S025b), when the app runs as an APK."""
        self._live: dict[str, Live] = {}
        saved = options.real_times() if options is not None else {}
        self._kept: dict[str, Live] = {
            ref: got for ref, data in saved.items() if (got := from_kept(data)) is not None
        }
        """The last live data of trains and buses, kept on the device (S093)."""
        self.pass_updates = pass_updates
        """Newer versions of updatable passes (S045a); asked only while its source is on.
        On a phone, a newer pass is kept as it is and its moved fields told (S078)."""
        if pass_updates is not None:
            pass_updates.keeps = self._phone
            pass_updates.on_kept = self._kept_pass
        self._kept_passes: list[tuple[str, tuple[Changed, ...], str | None]] = []
        self._passes_asked: datetime | None = None
        self.inbox = inbox
        """Files this phone cannot read, waiting for Escale on Linux (S025c)."""
        self.pass_changes = pass_changes
        """What newer passes moved, until the booking's detail is opened (S045b)."""
        self.planner = planner
        self.addresses = addresses
        self._transfers: list[Transfer] = []
        """The ways from and to home of the trip on screen (S043d)."""
        self._transfers_asked: tuple[object, ...] | None = None
        """Finds the home place by its address (S043c), in Preferences."""
        self.departures = departures
        """The next departures from a station (S086), within the planner's budget."""
        """Other connections for a train or a bus (S042a, ADR-0014), already gated by
        its source, cached and limited (``connections.guarded``)."""
        self.notifier = notifier
        """Tells what a refresh found: the desktop's notifications on Linux (S041a),
        Android's on a phone (S041c)."""
        self.reminders = reminders
        """Plans the departure reminders (S041d) and the tickets' notices (S083) on a
        phone."""
        self._opening: str | None = None
        """A tapped notification's booking, until the trips are read (S083)."""
        self._renewals: list[tuple[ExtractedReservation, ExtractedReservation]] | None = None
        """The bookings a pass refresh renewed, while it runs (S041a)."""
        importer.on_renewed = self._renewed
        self._change_seen: tuple[str, PassChange] | None = None
        """The changes of the detail on screen, shown while it is open (S045b)."""
        """The live data of the segments on screen, by segment (S038)."""
        self._weather: dict[str, DayWeather] = {}
        self.weather_note: str | None = None
        """How the last forecasts went, shown under the source in Preferences (S051)."""
        """The day's forecast of the trips on screen, by segment."""
        """The watched folder's looks (S053), once started."""
        """The device's options, such as calendar reminders (S065)."""
        """OpenStreetMap's search, used only while its source is on (S023a)."""
        self.selected = Tab.CURRENT
        self.layout = Layout.WIDE
        self._page: ft.Page | None = None

        self.switcher = ft.SegmentedButton(
            segments=[
                ft.Segment(
                    value=spec.tab.value, label=ft.Text(tr(spec.label)), icon=ft.Icon(spec.icon)
                )
                for spec in TABS
            ],
            selected={self.selected.value},
            allow_empty_selection=False,
            allow_multiple_selection=False,
            show_selected_icon=False,
            # room for longer labels than English's ("Mes voyages", "Statistiques", S094c)
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=10)),
            on_change=self._on_switcher_change,
        )
        self.bottom_bar = ft.NavigationBar(
            destinations=[
                ft.NavigationBarDestination(
                    icon=spec.icon, selected_icon=spec.selected_icon, label=tr(spec.label)
                )
                for spec in TABS
            ],
            selected_index=0,
            on_change=self._on_bottom_bar_change,
        )
        # libadwaita's AdwSplitButton in a header bar: flat, no suggested style (ADR-0008);
        # the main action (import) and its menu, a thin separator between.
        self._add_menu = ft.PopupMenuButton(
            icon=ft.Icons.ARROW_DROP_DOWN,
            tooltip=tr("Add…"),
            items=self._add_items(),
            data={"add_menu": True},
        )
        self.add_button = ft.Row(
            [
                ft.TextButton(
                    tr("Add"),
                    icon=ft.Icons.ADD,
                    tooltip=tr("Import a file"),
                    on_click=self._on_import,
                    style=ft.ButtonStyle(color=ft.Colors.ON_SURFACE),
                ),
                ft.Container(
                    width=1, height=20, bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.ON_SURFACE)
                ),
                self._add_menu,
            ],
            spacing=0,
            tight=True,
        )
        self.add_menu_compact = ft.PopupMenuButton(
            icon=ft.Icons.ADD,
            tooltip=tr("Add…"),
            items=self._add_items(),
            data={"add_menu": True},
        )
        self.appbar = ft.AppBar(center_title=True, actions_padding=ft.Padding.only(right=8))
        self.body = ft.Container(
            content=_empty_view(_spec(self.selected)),
            expand=True,
            alignment=ft.Alignment.CENTER,
            padding=ft.Padding.all(24),
        )

    # --- attaching to a page ---

    def mount(self, page: ft.Page) -> None:
        page.title = "Escale"
        page.fonts = FONTS
        page.theme = LIGHT_THEME
        page.dark_theme = DARK_THEME
        page.theme_mode = ft.ThemeMode.SYSTEM
        page.padding = 0
        page.appbar = self.appbar
        page.on_resize = self._on_resize
        self._page = page
        self.selected = tab_for_route(page.route)
        self.layout = layout_for(page.width)
        self.width = page.width
        self._apply()
        if page.views:  # Android's back goes back in the app first (S071)
            root = page.views[0]
            root.can_pop = False
            root.on_confirm_pop = self._on_system_back
        page.add(clear_of_system_bars(self.body, expand=True))

    # --- state changes ---

    def resize(self, width: float | None) -> None:
        was_compact, was_sheet, was_columns = self._compact(), self._sheet(), self._columns()
        self.width = width
        layout = layout_for(width)
        changed = layout != self.layout or self._compact() != was_compact
        listing = self.selected == Tab.TRIPS and self.browsed is None
        changed = changed or (listing and self._columns() != was_columns)
        if changed:
            self.layout = layout
            self._apply()
        if self.preferences is not None and self._sheet() != was_sheet:
            if self._page is not None:
                self._page.pop_dialog()  # the same preferences, rebuilt for the new width
            self._show_preferences()
        elif (
            self.editing
            and self._editor is not None
            and self._candidates is None  # rebuilt once they close (S075a)
            and self._sheet() != was_sheet
        ):
            self._fit_editor()
        elif self._renaming is not None and self._sheet() != was_sheet:
            typed = self._rename_field.value if self._rename_field is not None else None
            self._close_rename(None)  # the same window, as the other presentation
            self._on_rename(None, typed)
        elif self._planning is not None and self._sheet() != was_sheet:
            _, name, day = self._planning
            planned = (name.value or "", day.value or "")
            self._close_outing(None)  # the same window, as the other presentation
            self._on_new_outing(None, planned)
        elif self._trip_planning is not None and self._sheet() != was_sheet:
            _, *fields = self._trip_planning
            trip_name, first, last = (f.value or "" for f in fields)
            self._close_trip(None)  # the same window, as the other presentation
            self._on_new_trip(None, (trip_name, first, last))
        elif self._moving is not None and self._sheet() != was_sheet:
            self._close_move(None)  # the same window, as the other presentation
            self._on_move(None)
        elif self._splitting is not None and self._sheet() != was_sheet:
            self._close_split(None)  # the same window, as the other presentation
            self._on_split(None)
        elif self._about is not None and self._sheet() != was_sheet:
            self._close_about(None)  # the same window, as the other presentation
            self.open_about()
        elif self._chooser is not None and self._sheet() != was_sheet:
            self._close_chooser(None)  # the same kinds, as the other presentation
            self.add_manually()
        elif self._candidates is not None and self._sheet() != was_sheet:
            kept = self._candidates
            self._close_candidates(fit=False)  # the same candidates, the other presentation
            self._candidates = kept
            self._show_candidates()
        elif self._nearby is not None and self._sheet() != was_sheet:
            search = self._nearby
            self._close_nearby()  # the same search, as the other presentation
            self._nearby = search
            self._show_nearby()
        elif changed:
            self._update()
        shown = self._import_sheet
        if shown is not None and shown.open and self._sheet() != was_sheet:
            fit_sheet(shown, self._sheet())  # its actions, stacked or in a row (S075b)
            self._update()

    def _sheet(self) -> bool:
        """Under 450 px the editor is a bottom sheet (libadwaita's AdwDialog, ADR-0008)."""
        return self.width is not None and self.width < SHEET_BELOW

    def _compact(self) -> bool:
        """Under 400 px: the index is a bottom sheet, the detail a pushed page (ADR-0007)."""
        return self.width is not None and self.width < COMPACT_BELOW

    # --- jump index and segment detail (S011) ---

    async def jump(self, ref: str) -> None:
        """Scroll the timeline to a segment and highlight it, without changing the view."""
        self.highlight = ref
        self._apply()
        self._update()
        await self._scroll_to(ref)

    async def _scroll_to(self, ref: str) -> None:
        self.scroll_target = ref
        if isinstance(self._page, ft.Page) and self._timeline is not None:
            await self._timeline.scroll_to(scroll_key=ref, duration=300)

    def _see(self, r: ExtractedReservation) -> None:
        """What a newer pass changed in ``r``: shown in its detail, no longer on its card
        (S045b)."""
        if self.pass_changes is None:
            return
        found = self.pass_changes.of(r)
        if found is not None:
            self._change_seen = (pass_key(r), found)
            self.pass_changes.seen(r)

    def _seen_change(self, r: ExtractedReservation) -> PassChange | None:
        kept = self._change_seen
        return kept[1] if kept is not None and kept[0] == pass_key(r) else None

    def home(self) -> Country | None:
        """The home country (S087): the one chosen in Preferences, else the device's
        region; ``None`` when neither is known."""
        chosen = self.options.home_country() if self.options is not None else None
        return country(chosen) if chosen else device_country()

    def _trip_bookings(self, r: ExtractedReservation) -> list[str]:
        trip = self._shown()
        return [identity(b) for b in (trip.reservations if trip is not None else (r,))]

    def warnings(self, r: ExtractedReservation) -> list[Warned]:
        """An airport or a port far from the city its name suggests (S084), unless the
        user chose to ignore it, for this trip or always."""
        bookings = self._trip_bookings(r)
        found = [
            Warned(w.text(), self._ignore(for_trip(w, bookings)), self._ignore({always(w)}))
            for w in warnings_of(r)
            if shown(w, bookings, self.ignored)
        ]
        times = self._timetable(r)
        if times is not None:  # S090: the booking's times are not the timetable's
            said = " → ".join(f"{t:%H:%M}" for t in times if t)
            text = tr("The timetable says {times}").format(times=said)
            labels = (tr("Use These Times"), tr("Not Now"))
            found.append(
                Warned(
                    text, self._use_timetable(r), self._ignore({_not_now(r)}), labels, "timetable"
                )
            )
        return found

    def _timetable(self, r: ExtractedReservation) -> tuple[Any, Any] | None:
        """The timetable's departure and arrival, when the booking's differ (S090) and the
        user did not say "Not Now"."""
        found = self._live.get(segment_ref(r)) if self._live_on() else None
        if found is None or _not_now(r) in self.ignored:
            return None
        return timetable_differs(r, found)

    def _use_timetable(self, r: ExtractedReservation) -> Callable[[Any], Awaitable[None]]:
        async def use(_: Any) -> None:
            found = self._live.get(segment_ref(r))
            if found is None:
                return
            raw = with_timetable(r, found)
            new = reservation_from_jsonld(raw, r.subject_of) if raw else None
            if new is not None:
                self._live[segment_ref(new)] = found
                await self._fill_times([(r, new)])
                if self._page is not None:
                    self._page.show_dialog(toast(tr("Times updated."), self.width))

        return use

    def _warning(self, trip: Trip) -> Callable[[ExtractedReservation], str | None]:
        bookings = [identity(b) for b in trip.reservations]

        def of(r: ExtractedReservation) -> str | None:
            found = [w.short() for w in warnings_of(r) if shown(w, bookings, self.ignored)]
            times = self._timetable(r)
            if times is not None:  # S090: the time that is not the timetable's
                leaves, arrives = times
                booked = r.departure.time if r.departure else None
                if leaves is not None and booked is not None and leaves != booked:
                    found.append(tr("Timetable: {leaves}").format(leaves=f"{leaves:%H:%M}"))
                elif arrives is not None:
                    found.append(
                        tr("Timetable: arrives {arrives}").format(arrives=f"{arrives:%H:%M}")
                    )
            return " · ".join(found) or None

        return of

    def _ignore(self, keys: Iterable[str]) -> Callable[[Any], None]:
        def ignore(_: Any) -> None:
            self.ignored = self.ignored | frozenset(keys)
            if self.options is not None:
                self.options.save_ignored(self.ignored)
            self._apply()
            self._update()

        return ignore

    def open_detail(self, reservation: ExtractedReservation) -> None:
        self.detail = reservation
        self.highlight = segment_ref(reservation)
        self._see(reservation)
        self._apply()
        self._update()
        asked = segment_ref(reservation) in self._live or self._past_its_date(reservation)
        if self._live_on() and trackable(reservation) and not asked and self._page is not None:
            self._page.run_task(self._ask_live, reservation)  # S085: once, for its stops

    async def _ask_live(self, r: ExtractedReservation) -> None:
        if self.live is None or segment_ref(r) in self._live:
            return
        found = await self.live.live(r)
        self._live = {**self._live, segment_ref(r): found}
        self._keep({segment_ref(r): found})
        new = self._timed(r, found)
        if new is not None:  # S089: the times it lacked, also once its day is over
            self._live[segment_ref(new)] = found
            await self._fill_times([(r, new)])
            return
        self._apply()
        self._update()

    @staticmethod
    def _timed(r: ExtractedReservation, found: Live) -> ExtractedReservation | None:
        """``r`` with what Transitous knows that it does not: the times it lacked
        (S089), the platforms (S092); ``None`` when there is nothing to write."""
        raw: dict[str, Any] | None = None
        if day_only(r) is not None:
            raw = with_times(r, found)
        current = reservation_from_jsonld(raw, r.subject_of) if raw else r
        if current is None:
            return None
        raw = with_platforms(current, found) or raw
        return reservation_from_jsonld(raw, r.subject_of) if raw else None

    async def _fill_times(
        self, timed: list[tuple[ExtractedReservation, ExtractedReservation]]
    ) -> None:
        """Store the bookings given their times (S089), and show them; the detail open
        on one of them stays open on it."""
        for old, new in timed:
            await self.store.replace(old, new)
            if self.detail == old:
                self.detail = new
                self.highlight = segment_ref(new)
        self._regroup(await self._grouped())
        self._apply()
        self._update()
        await self._synced()

    def stops(self, r: ExtractedReservation) -> Sequence[Call] | str | None:
        """A train's or bus's stops between departure and arrival, from Transitous
        (S085), or what to say instead; ``None`` for what Transitous does not follow."""
        if not trackable(r):
            return None
        if not self._live_on():
            return tr(STOPS_SAID["off"])
        found = self._live.get(segment_ref(r))
        if found is None:
            return tr(STOPS_SAID["asking"])
        if not found.tracked:
            return tr(STOPS_SAID.get(found.reason or "", STOPS_SAID["not covered"]))
        return found.stops or tr(STOPS_SAID["none"])

    @staticmethod
    def _editor_for(r: ExtractedReservation) -> tuple[EditorKind[Any], Writer] | None:
        """The editor of a booking and what writes its fields back, if it has one."""
        if r.type == "LodgingReservation":  # S017b
            return STAY, stays.edited
        if r.type == "FlightReservation":  # S029a
            return flight_kind(r), flight_edit.edited
        if r.type in TRANSIT:  # S012, S030
            return TRANSIT[r.type], transit_edit.edited
        if r.type in VENUES:  # S031a
            return VENUES[r.type], venue_edit.edited
        return None

    def edit(self, values: Any = None, offered: Sequence[Offer] = ()) -> None:
        """The detail's editor, as an action dialog (S061); ``values``: what was typed
        before the window crossed 450 px."""
        target = self.adding or self.detail
        found = self._editor_for(target) if target is not None else None
        if found is None or target is None or self._page is None:
            return
        kind = found[0]
        if self.adding is not None:
            kind = replace(kind, title=kind.title.replace("Edit", "New", 1))
            day = self._trip_day()
            if values is None and day is not None:
                blank = kind.read(target)
                names = {f.name for f in fields(blank)}
                first = next((n for n in _FIRST_DATES if n in names), None)
                if first is not None:
                    values = replace(blank, **{first: day})
        self.editing = True
        height = getattr(self._page, "height", None)
        self._editor = action_editor(
            kind,
            target,
            self.save_edit,
            self._on_cancel_edit,
            self._on_editor_dismissed,
            sheet=self._sheet(),
            height=_editor_height(height, self._sheet()),
            initial=values,
            show=self._show_picker,
            note=self._attached(),
            known_travellers=known_travellers(r for t in self.trips for r in t.reservations),
            find=self._venue_finder(target) or self._number_finder(target),
            extra=self._ticket_row(target) if self.adding is not None else (),
            offered=offered,
        )
        self._page.show_dialog(self._editor)
        self._update()

    def _show_picker(self, picker: ft.DialogControl) -> None:
        if self._page is not None:
            self._picker = picker
            fill: Any = getattr(picker, "on_change", None)

            def picked(e: Any) -> None:  # OK: Flutter sends no dismissal then
                if fill is not None:
                    fill(e)
                self._on_picker_closed(e)

            picker.on_change = picked  # type: ignore[attr-defined]
            picker.on_dismiss = self._on_picker_closed
            self._page.show_dialog(picker)

    def _on_picker_closed(self, _: Any) -> None:
        self._picker = None
        self._fit_editor()

    def _fit_editor(self) -> None:
        """Rebuild the editor as a dialog or a bottom sheet if the width asks for the
        other one; not while a picker is open above it, as Flutter would leave the
        picker on screen; nor while OpenStreetMap's places are above it, which ``pop_dialog``
        would close instead."""
        editor = self._editor
        if not self.editing or editor is None or self._picker is not None:
            return
        if self._candidates is not None:  # OpenStreetMap's places above it (S075a)
            return
        if isinstance(editor, ft.BottomSheet) != self._sheet():
            values = editor.data["values"]()  # keep what was typed
            offered = editor.data.get("offered", tuple)()  # S091: the looked-up stops
            self._close_editor()
            self.edit(values, offered)

    def _close_editor(self) -> None:
        if self.editing and self._page is not None:
            self.editing = False
            self._page.pop_dialog()

    def cancel_edit(self) -> None:
        self._close_editor()
        self.adding = self.attachment = None
        self._update()

    def _on_editor_dismissed(self, e: Any) -> None:
        # Esc or a click outside: the dialog is already gone. Not an editor replaced by
        # one of the other presentation, whose dismissal arrives after the new one opened.
        if getattr(e, "control", self._editor) is self._editor:
            self.editing = False
            self.adding = self.attachment = None

    # --- adding by hand (S018) ---

    def add_manually(self) -> None:
        """The kinds of booking to add by hand."""
        if self._page is not None:
            chooser = kind_chooser(self._on_manual_kind, self._cancel_chooser, sheet=self._sheet())
            chooser.on_dismiss = self._on_chooser_dismissed
            self._chooser = chooser
            self._page.show_dialog(chooser)

    def _close_chooser(self, _: Any) -> None:
        if self._chooser is not None and self._page is not None:
            self._chooser = None
            self._page.pop_dialog()

    def _cancel_chooser(self, e: Any) -> None:
        self._close_chooser(e)
        self.attachment = None

    def _on_chooser_dismissed(self, e: Any) -> None:
        if getattr(e, "control", self._chooser) is self._chooser:
            self._chooser = None
            self.attachment = None

    def _on_add_manually(self, _: Any) -> None:
        self.attachment = None  # from the menu: no file to keep
        self.add_manually()

    def _attached(self) -> str | None:
        found = self.attachment
        if self.adding is None or found is None or found.document is None:
            return None
        return tr("Attached: {name}").format(name=found.document.name)

    def _on_manual_kind(self, key: str) -> None:
        self._close_chooser(None)
        if key == "stay" and self._osm_on():
            self._open_nearby()
            return
        blank = {
            "stay": new_stay,
            "train": new_train,
            "bus": new_bus,
            "ferry": new_boat,
            "event": new_event,
            "restaurant": new_restaurant,
            "flight": new_flight,  # S029b
        }.get(key)
        if blank is not None:
            self.new_booking(blank())

    def _osm_on(self) -> bool:
        return (
            self.places is not None
            and self.sources is not None
            and self.sources.enabled(OSM_PLACES)
        )

    # --- places to stay nearby (S023b) ---

    def _open_nearby(self) -> None:
        places = self.places
        if places is None:
            return

        async def pick(c: Candidate) -> None:
            self._close_nearby()
            self.adding = new_stay()
            self.edit(stay_fields(c))

        def by_hand(_: Any) -> None:
            self._close_nearby()
            self.new_booking(new_stay())

        self._nearby = NearbySearch(
            self.trip.name if self.trip is not None else "",
            places.nearby,
            pick,
            by_hand,
            lambda _: self._close_nearby(),
        )
        self._show_nearby()

    def _show_nearby(self) -> None:
        if self._nearby is None or self._page is None:
            return
        dialog = self._nearby.dialog(sheet=self._sheet())
        dialog.on_dismiss = self._on_nearby_dismissed
        self._nearby_dialog = dialog
        self._page.show_dialog(dialog)

    def _close_nearby(self) -> None:
        if self._nearby is not None and self._page is not None:
            self._nearby = None
            self._page.pop_dialog()

    def _on_nearby_dismissed(self, e: Any) -> None:
        if getattr(e, "control", self._nearby_dialog) is self._nearby_dialog:
            self._nearby = None

    def new_booking(self, blank: ExtractedReservation) -> None:
        """The editor of ``blank``, empty but for the date of the trip on screen (S067);
        saving adds it to the store."""
        self.adding, self.adding_token = blank, None
        self._added_from = self._shown()
        self.edit()

    def _trip_day(self) -> str | None:
        """Where a booking added from a trip starts: today when the trip is under way,
        else its first day (S067)."""
        trip = self._added_from
        if trip is None:
            return None
        now = self.clock()
        day = now if trip.start <= now <= trip.end else trip.start
        return f"{day:%Y-%m-%d}"

    async def _save_new(self, new: ExtractedReservation) -> None:
        kept, self.adding, self.attachment = self.attachment, None, None
        if self.adding_token is not None:  # S026b
            new, self.adding_token = with_token(new, self.adding_token), None
        if kept is not None and kept.document is not None:  # S064
            new = replace(new, subject_of=(kept.document.id,))
            await self.store.add(kept.document, [new], kept.source)
        else:
            await self.store.add(None, [new])
        self._regroup(await self._grouped())
        trip = next((t for t in self.trips if new in t.reservations), None)
        origin, self._added_from = self._added_from, None
        elsewhere = (
            origin is not None
            and trip is not None
            and not any(r in trip.reservations for r in origin.reservations)
        )
        if elsewhere and trip is not None and self._page is not None:  # S067
            self._page.show_dialog(
                toast(tr("Added to another trip: {name}.").format(name=trip.name), self.width)
            )
        if trip is not None:
            if trip is self.trip:
                self.selected, self.browsed = Tab.CURRENT, None
            else:
                self.selected, self.browsed = Tab.TRIPS, trip
            self.detail = next(r for r in trip.reservations if r == new)
            self.highlight = segment_ref(self.detail)
        self._apply()
        self._update()
        await self._synced()

    edit_stay = edit

    async def save_edit(self, values: Any) -> None:
        """Write the edited booking to the store, then show its detail again."""
        old = self.adding or self.detail
        found = self._editor_for(old) if old is not None else None
        if old is None or found is None:
            return
        new = found[1](old, values)
        self._close_editor()
        if self.adding is not None:
            await self._save_new(new)
            return
        for other in self._batch(old):  # S005b: what they share, for everyone of the batch
            if other is not old:
                moved = reservation_from_jsonld(
                    _shared(old.raw, new.raw, other.raw), other.subject_of
                )
                if moved is not None and moved != other:
                    await self.store.replace(other, moved)
        await self._replaced(old, new)

    async def _replaced(self, old: ExtractedReservation, new: ExtractedReservation) -> None:
        """Store ``new`` in place of ``old``, then show its detail again."""
        await self.store.replace(old, new)
        self._regroup(await self._grouped())
        shown = self._shown()
        kept = [r for r in shown.reservations if r == new] if shown else []
        self.detail = kept[0] if kept else None
        if self.detail is not None:
            self.highlight = segment_ref(self.detail)
        self._apply()
        self._update()
        await self._synced()

    save_stay = save_edit

    async def _synced(self) -> None:
        await self.synchronise()
        await self.plan_reminders()

    async def _calendar_chosen(self) -> None:
        """A calendar chosen (or connected again): read all of it, not only its changes
        since the last sync, so that trips missing here come back (S013)."""
        target = self.account.target() if self.account is not None else None
        if target is not None:
            await self.store.set_calendar_token(target[1], None)
        await self._synced()

    async def _reminders_changed(self) -> None:
        """Every event is written again, with or without Escale's reminders (S065)."""
        await self.store.resend_all()
        await self._synced()

    async def synchronise(self) -> None:
        """Run the sync; show what it received (S008b). A detail whose reservation
        changed or went away elsewhere is closed."""
        if self.sync is None:
            return
        if self.account is not None and self.account.target() is None:
            report: object = await self.sync()  # nothing to sync: nothing to report
        else:
            try:
                report = await self.sync()
            except Exception as e:  # shown in the preferences (S066), not raised
                log.exception("calendar sync failed")
                self._synced_at(SyncOutcome(self.clock(), f"{type(e).__name__}: {e}"))
                return
            problem = getattr(report, "problem", None)
            said: str | None = problem.text() if isinstance(problem, Problem) else None
            detail = getattr(report, "detail", None)
            if said and detail:
                said = f"{said} ({detail})"  # which request, which item, which status
            self._synced_at(SyncOutcome(self.clock(), said))
        if getattr(report, "inbox", 0):  # files sent, or from another device (S025c)
            self._apply()
            self._update()
        if getattr(report, "cards", 0) and self.passes_page is not None:
            self.passes_page.render()  # cards from another device (S055b)
        if getattr(report, "received", 0):
            titles = [segment_ref_title(r) for r in getattr(report, "changed_elsewhere", ())]
            self._regroup(await self._grouped())
            shown = self._shown()
            if self.detail is not None and (shown is None or self.detail not in shown.reservations):
                self.detail = None
            self._apply()
            if titles and self._page is not None:
                self._page.show_dialog(toast(changed_elsewhere(titles), self.width))
            self._update()
        # the current trip's documents, so that they open offline (S009b)
        if (
            self.documents is not None
            and self.trip is not None
            and await self.documents.prefetch(self.trip.reservations)
        ):
            self._apply()
            self._update()
        if self.documents is not None:
            # then past trips' copies go, over the size limit (S009c)
            await self.documents.clean(await self._grouped(), self.clock())

    def _synced_at(self, outcome: SyncOutcome) -> None:
        self.last_sync = outcome
        if self.preferences is not None:
            self.preferences.render()

    # --- preferences (S006b) ---

    # --- first launch (S059) ---

    def _welcoming(self) -> bool:
        """A first launch: never welcomed, no account set up, no trip."""
        return (
            self.selected == Tab.CURRENT
            and self.options is not None
            and not self.options.option(WELCOMED, False)
            and not self.trips
            and self.account is not None
            and not self.account.saved.url
        )

    def _welcomed(self) -> None:
        if self.options is not None:
            self.options.save_option(WELCOMED, True)
        self._apply()
        self._update()

    def _on_welcome_skip(self, _: Any) -> None:
        self._welcomed()

    async def _on_welcome_connect(self, _: Any) -> None:
        self._welcomed()
        await self.open_preferences()

    # --- watched folder (S053) ---

    def _phone(self) -> bool:
        page = self._page
        return page is not None and page.platform in PHONES and not page.web

    async def _pick_folder(self) -> str | None:
        return await ft.FilePicker().get_directory_path(dialog_title=tr("Watched Folder"))

    async def watch_folder(self) -> None:
        """One look at the watched folder: a toast for each new ticket, whose action
        opens the import confirmation (S053). Never on a phone."""
        page = self._page
        if page is None or self.options is None or self._phone():
            return
        if self._watch is None:
            self._watch = FolderWatch(self.options)
        for path in self._watch.scan():
            notice = toast(
                tr("New ticket in {name}: {name2}").format(name=path.parent.name, name2=path.name),
                page.width,
                duration=15_000,
            )
            notice.action = tr("Import")

            async def open_it(_: Any = None, path: Path = path) -> None:
                await self.open_file(path)

            notice.on_action = open_it
            page.show_dialog(notice)

    async def open_preferences(self) -> None:
        if self.account is None or self._page is None:
            return
        self.preferences = Preferences(
            self.account,
            self._on_close_preferences,
            self._calendar_chosen,
            self.sources,
            self.options,
            self._reminders_changed,
            lambda: self.last_sync,
            self.clock,
            None if self._phone() else self._pick_folder,
            lambda: {WEATHER: self.weather_note} if self.weather_note else {},
            self.plan_reminders if self.reminders is not None and self._phone() else None,
            self.launch,
            self.addresses,
        )
        self._show_preferences()
        if self.account.connected and not self.account.calendars:
            await self.preferences.load()

    def _show_preferences(self) -> None:
        if self.preferences is None or self._page is None:
            return
        height = getattr(self._page, "height", None)
        self._page.show_dialog(
            self.preferences.dialog(
                self._on_preferences_dismissed,
                sheet=self._sheet(),
                # a sheet as tall as the editor's; a dialog no taller than 480 px
                height=_editor_height(height, True)
                if self._sheet()
                else min(_editor_height(height, False), 480),
            )
        )
        self._update()

    def _close_preferences(self) -> None:
        if self.preferences is not None and self._page is not None:
            self.preferences = None
            self._page.pop_dialog()

    def _on_close_preferences(self, _: Any) -> None:
        self._close_preferences()
        self._apply()  # the home country may have changed (S087)
        self._update()
        if self.weather is not None and self._page is not None:
            self._page.run_task(self.load_weather)  # the weather source may be on now

    def _on_preferences_dismissed(self, _: Any) -> None:
        self.preferences = None  # Esc, a click outside or a swipe: already gone

    async def _on_preferences(self, _: Any) -> None:
        await self.open_preferences()

    def _primary_menu(self) -> list[ft.Control]:
        """The main menu, last in the header bar of the main views (ADR-0008)."""
        if self.account is None:
            return []
        items: list[ft.PopupMenuItem] = []
        if self._shown() is not None and not self._undated_shown():
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Rename this trip…")), on_click=self._on_rename
                )
            )
            items += self._merge_split_items()
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Export this trip…")), on_click=self._export_trip
                )
            )
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Show on a map…")), on_click=self._show_on_map
                )
            )
        if self.trips:
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Export all trips…")), on_click=self._export_all
                )
            )
        if self.importer.passes is not None:
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Passes & programs")), on_click=self._on_passes
                )
            )
        items.append(
            ft.PopupMenuItem(content=menu_label(tr("Preferences")), on_click=self._on_preferences)
        )
        items.append(
            ft.PopupMenuItem(content=menu_label(tr("About Escale")), on_click=self._on_about)
        )
        return [
            ft.PopupMenuButton(
                icon=ft.Icons.MENU,
                tooltip=tr("Main Menu"),
                items=items,
                data={"primary_menu": True},
            )
        ]

    # --- passes & programs (S055a) ---

    def _on_passes(self, _: Any) -> None:
        self.open_passes()

    def open_passes(self) -> None:
        book = self.importer.passes
        if book is None or self._page is None:
            return
        self.passes_page = PassesPage(book, self.clock, self._close_passes)
        height = getattr(self._page, "height", None)
        self._page.show_dialog(
            self.passes_page.dialog(
                self._on_passes_dismissed,
                sheet=self._sheet(),
                height=min(_editor_height(height, self._sheet()), 560),
            )
        )
        self._update()

    def _close_passes(self, _: Any) -> None:
        if self.passes_page is not None and self._page is not None:
            self.passes_page = None
            self._page.pop_dialog()

    def _on_passes_dismissed(self, _: Any) -> None:
        self.passes_page = None  # Esc, a click outside or a swipe: already gone

    # --- Android's back (S071) ---

    async def _on_system_back(self, e: Any) -> None:
        """The system's back: one step back in the app, else let it close the app."""
        went_back = await self.back()
        await e.control.confirm_pop(not went_back)

    async def back(self) -> bool:
        """One step back: the ticket, the detail, a trip opened from "My trips", then
        another tab than "Current"; ``False`` when there is nothing to go back to."""
        if self.ticket is not None:
            await self.close_ticket()
        elif self.detail is not None:
            await self.close_detail()
        elif self.selected == Tab.TRIPS and (self.browsed is not None or self.undated_open):
            self.close_trip()
        elif self.selected != Tab.CURRENT:
            self.select(Tab.CURRENT)
        else:
            return False
        return True

    # --- about (S070) ---

    def _on_about(self, _: Any) -> None:
        self.open_about()

    def open_about(self) -> None:
        if self._page is None:
            return
        about = about_dialog(self._close_about, self.launch, sheet=self._sheet())
        about.on_dismiss = self._on_about_dismissed
        self._about = about
        self._page.show_dialog(about)

    def _close_about(self, _: Any) -> None:
        if self._about is not None and self._page is not None:
            self._about = None
            self._page.pop_dialog()

    def _on_about_dismissed(self, e: Any) -> None:
        if getattr(e, "control", self._about) is self._about:
            self._about = None  # Esc, a click outside or a swipe: already gone

    # --- rename (S036a) ---

    def _on_rename(self, _: Any, typed: str | None = None) -> None:
        trip = self._shown()
        if trip is None or self._page is None:
            return

        async def rename(name: str) -> None:
            await self.store.name_trip(trip.reservations, name)
            self._close_rename(None)
            self._regroup(await self._grouped())
            self._apply()
            self._update()
            await self._synced()

        name = trip.name if typed is None else typed
        self._renaming, self._rename_field = rename_dialog(
            name, rename, self._close_rename, sheet=self._sheet()
        )
        self._page.show_dialog(self._renaming)

    def _close_rename(self, _: Any) -> None:
        if self._renaming is not None and self._page is not None:
            self._renaming = None
            self._page.pop_dialog()

    # --- merge and split (S036b) ---

    def _neighbours(self) -> tuple[Trip | None, Trip | None]:
        """The trips just before and after the one shown, in time."""
        shown = self._shown()
        at = next((i for i, t in enumerate(self.trips) if t == shown), None)
        if at is None:
            return None, None
        before = self.trips[at - 1] if at > 0 else None
        after = self.trips[at + 1] if at + 1 < len(self.trips) else None
        return before, after

    def _merge_split_items(self) -> list[ft.PopupMenuItem]:
        shown = self._shown()
        before, after = self._neighbours()
        items: list[ft.PopupMenuItem] = []
        if before is not None:
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Merge with previous trip")),
                    on_click=lambda _: self.merge(before),
                )
            )
        if after is not None:
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Merge with next trip")),
                    on_click=lambda _: self.merge(after),
                )
            )
        if shown is not None and len(shown.reservations) > 1:
            items.append(
                ft.PopupMenuItem(content=menu_label(tr("Split trip…")), on_click=self._on_split)
            )
        items.append(
            ft.PopupMenuItem(content=menu_label(tr("Delete this trip…")), on_click=self._on_delete)
        )
        return items

    # --- a planned outing (S033) ---

    def _on_new_outing(self, _: Any, typed: tuple[str, str] | None = None) -> None:
        if self._page is None:
            return
        name, day = typed or ("", f"{self.clock():%Y-%m-%d}")

        async def create(chosen_name: str, chosen_day: date) -> None:
            self._close_outing(None)
            zone = self.clock().tzinfo or UTC
            planned = await create_outing(self.store, chosen_name, chosen_day, zone)
            self._regroup(await self._grouped())
            self.selected, self.detail = Tab.TRIPS, None
            self.browsed = next((t for t in self.trips if planned in t.reservations), None)
            self._apply()
            self._update()
            if self._page is not None:
                when = i18n.day(chosen_day)
                self._page.show_dialog(
                    toast(
                        tr("Planned {chosen_name} on {when}.").format(
                            chosen_name=chosen_name, when=when
                        ),
                        self.width,
                    )
                )
            await self._synced()

        self._planning = outing_dialog(
            name, day, create, self._close_outing, self._show_picker, sheet=self._sheet()
        )
        self._page.show_dialog(self._planning[0])

    def _on_new_trip(self, _: Any, typed: tuple[str, str, str] | None = None) -> None:
        """A trip before any ticket (S074): a name, a first and a last day."""
        if self._page is None:
            return
        today = f"{self.clock():%Y-%m-%d}"
        name, first, last = typed or ("", today, today)

        async def create(chosen_name: str, begins: date, ends: date) -> None:
            self._close_trip(None)
            zone = self.clock().tzinfo or UTC
            planned = await create_trip(self.store, chosen_name, begins, ends, zone)
            self._regroup(await self._grouped())
            self.selected, self.detail = Tab.TRIPS, None
            self.browsed = next((t for t in self.trips if planned in t.reservations), None)
            self._apply()
            self._update()
            if self._page is not None:
                when = tr("{day} to {day2}").format(day=i18n.day(begins), day2=i18n.day(ends))
                self._page.show_dialog(
                    toast(
                        tr("Planned {chosen_name}, {when}.").format(
                            chosen_name=chosen_name, when=when
                        ),
                        self.width,
                    )
                )
            await self._synced()

        self._trip_planning = trip_dialog(
            name, first, last, create, self._close_trip, self._show_picker, sheet=self._sheet()
        )
        self._page.show_dialog(self._trip_planning[0])

    def _close_trip(self, _: Any) -> None:
        if self._trip_planning is not None and self._page is not None:
            self._trip_planning = None
            self._page.pop_dialog()

    def _close_outing(self, _: Any) -> None:
        if self._planning is not None and self._page is not None:
            self._planning = None
            self._page.pop_dialog()

    # --- delete (S036d) ---

    def _pop_dialog(self, _: Any) -> None:
        if self._page is not None:
            self._page.pop_dialog()

    def _on_delete(self, _: Any) -> None:
        trip = self._shown()
        if trip is None or self._page is None:
            return
        count = len(trip.reservations)

        async def delete(_: Any) -> None:
            if self._page is not None:
                self._page.pop_dialog()
            await delete_trip(self.store, trip)
            self.detail, self.browsed = None, None
            self._regroup(await self._grouped())
            self._apply()
            self._update()
            if self._page is not None:
                self._page.show_dialog(
                    toast(tr("Deleted {name}.").format(name=trip.name), self.width)
                )
            await self._synced()

        self._page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(
                    tr("Delete {name}?").format(name=trip.name), size=17, weight=ft.FontWeight.W_700
                ),
                content=ft.Text(
                    ngettext(
                        "Its booking is deleted here and, at the next sync, from your calendar.",
                        "Its {n} bookings are deleted here and, at the next sync, from your "
                        "calendar.",
                        count,
                    ).format(n=count)
                ),
                actions=[
                    ft.TextButton(tr("Cancel"), on_click=self._pop_dialog),
                    ft.TextButton(
                        tr("Delete"),
                        on_click=delete,
                        style=ft.ButtonStyle(color=ft.Colors.ERROR),
                    ),
                ],
                shape=ft.RoundedRectangleBorder(radius=14),
                data={"delete_trip": True},
            )
        )

    async def merge(self, other: Trip) -> None:
        """Make the trip shown and ``other`` one trip."""
        shown = self._shown()
        if shown is None:
            return
        first, second = sorted((shown, other), key=lambda t: t.start)
        await merge_trips(self.store, first, second)
        await self._regrouped(first.reservations[0])
        if self._page is not None:
            self._page.show_dialog(toast(tr("Trips merged."), self.width))

    def _on_split(self, _: Any) -> None:
        trip = self._shown()
        if trip is None or self._page is None:
            return

        async def split(before: ExtractedReservation) -> None:
            self._close_split(None)
            await split_trip(self.store, trip, before)
            await self._regrouped(trip.reservations[0])
            if self._page is not None:
                self._page.show_dialog(toast(tr("Trip split."), self.width))

        self._splitting = split_dialog(trip, split, self._close_split, sheet=self._sheet())
        self._page.show_dialog(self._splitting)

    def _close_split(self, _: Any) -> None:
        if self._splitting is not None and self._page is not None:
            self._splitting = None
            self._page.pop_dialog()

    # --- move a booking (S036c) ---

    def _booking_menu(self) -> list[ft.Control]:
        """The detail's menu, last in its header bar: what applies to this booking."""
        shown = self._shown()
        if shown is None:
            return []
        items: list[ft.PopupMenuItem] = []
        if [t for t in self.trips if t != shown] and not self._undated_shown():
            items.append(
                ft.PopupMenuItem(
                    content=menu_label(tr("Move to Another Trip…")), on_click=self._on_move
                )
            )
        if (
            self.planner is not None
            and self.detail is not None
            and self.detail.type in ("TrainReservation", "BusReservation")
            and not replaced(self.detail)  # S042b: settled already
        ):
            items.append(  # S042a
                ft.PopupMenuItem(
                    content=menu_label(tr("Find Another Connection…")),
                    on_click=self._on_find_connections,
                )
            )
        if self.detail is not None:
            items.append(  # S088
                ft.PopupMenuItem(
                    content=menu_label(tr("Add Document…")), on_click=self._on_add_document
                )
            )
        items.append(  # S036e
            ft.PopupMenuItem(
                content=menu_label(tr("Delete Booking…")), on_click=self._on_delete_booking
            )
        )
        return [
            ft.PopupMenuButton(
                icon=ft.Icons.MORE_VERT,
                tooltip=tr("Booking Menu"),
                items=items,
                data={"booking_menu": True},
            )
        ]

    async def _on_find_connections(self, _: Any) -> None:
        if self.detail is not None:
            await self.find_connections(self.detail)

    async def find_connections(self, r: ExtractedReservation) -> None:
        """The other connections for ``r`` (S042a): the sheet opens at once, and lists
        them once the planner answers; one can be picked and put in the trip in place
        of ``r`` (S042b)."""
        if self._page is None or self.planner is None:
            return
        now = self.clock()
        query = query_for(r, now)
        trip = next((t for t in self.trips if r in t.reservations), None)
        picked: list[Journey] = []

        async def use(_: Any) -> None:
            if picked and trip is not None:
                self._close_sheet(None)
                await self._replace(trip, r, picked[0])

        can_use = trip is not None and not replaced(r)
        sheet, holder, button = connections_sheet(
            query, self._close_sheet, use if can_use else None
        )
        self._show_sheet(sheet)
        found = await alternatives(r, self.planner, now, at_most=6)  # fits a phone

        def show() -> None:
            holder.controls = journeys_body(
                found,
                query,
                *zones(r),
                now,
                pick if button is not None else None,
                picked[0] if picked else None,
            )
            with contextlib.suppress(RuntimeError):  # closed before the answer
                holder.update()

        def pick(journey: Journey) -> None:
            picked[:] = [journey]
            if button is not None:
                button.disabled = False
                with contextlib.suppress(RuntimeError):
                    button.update()
            show()

        show()

    def _departures(self, r: ExtractedReservation) -> Callable[[Any], Awaitable[None]] | None:
        if self.departures is None or board_query(r, self.clock()) is None:
            return None

        async def show(_: Any) -> None:
            await self.show_departures(r)

        return show

    async def show_departures(self, r: ExtractedReservation) -> None:
        """The next departures from ``r``'s station (S086): the sheet opens at once, and
        lists them once Transitous answers."""
        if self._page is None or self.departures is None:
            return
        now = self.clock()
        query, zone = board_query(r, now), zones(r)[0]
        sheet, holder = departures_sheet(query, zone, self._close_sheet)
        self._show_sheet(sheet)
        found = await board(r, self.departures, now)
        holder.controls = departures_body(found, query, zone)
        with contextlib.suppress(RuntimeError):  # closed before the answer
            holder.update()

    async def _replace(self, trip: Trip, old: ExtractedReservation, journey: Journey) -> None:
        """``journey`` in ``trip`` in place of ``old``, which is kept, replaced (S042b)."""
        added = await replace_with(self.store, trip, old, journey)
        self.detail = None
        if added:
            self.highlight = segment_ref(added[0])
        await self._regrouped(added[0] if added else old)
        if self._page is not None:
            self._page.show_dialog(toast(tr("Connection added to the trip."), self.width))

    def _on_delete_booking(self, _: Any) -> None:
        """Delete the booking shown, after a confirmation (S036e)."""
        booking = self.detail
        if booking is None or self._page is None:
            return
        title = segment_ref_title(booking)
        batch = self._batch(booking)

        def deleting(which: Sequence[ExtractedReservation]) -> Callable[[Any], Awaitable[None]]:
            async def delete(_: Any) -> None:
                if self._page is not None:
                    self._page.pop_dialog()
                for r in which:
                    await delete_booking(self.store, r)
                await deleted()

            return delete

        async def deleted() -> None:
            shown = self._shown()
            gone = batch if len(batch) > 1 else (booking,)
            kept = [r for r in shown.reservations if r not in gone] if shown else []
            kept = [r for r in kept if r != booking]
            self.detail = None
            if kept:
                await self._regrouped(kept[0])
            else:  # its trip is gone with it
                self.browsed = None
                self._regroup(await self._grouped())
                self._apply()
                self._update()
                await self._synced()
            if self._page is not None:
                self._page.show_dialog(
                    toast(tr("Deleted {title}.").format(title=title), self.width)
                )

        name = ", ".join(travellers(booking)) or tr("this traveller")
        self._page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(
                    tr("Delete {title}?").format(title=title), size=17, weight=ft.FontWeight.W_700
                ),
                content=ft.Text(
                    tr("It is deleted here and, at the next sync, from your calendar.")
                ),
                actions=[
                    ft.TextButton(tr("Cancel"), on_click=self._pop_dialog),
                    *(
                        [
                            ft.TextButton(
                                tr("Only {name}").format(name=name),
                                on_click=deleting((booking,)),
                                data={"delete_only": name},
                            ),
                            ft.TextButton(
                                tr("Everyone"),
                                on_click=deleting(batch),
                                style=ft.ButtonStyle(color=ft.Colors.ERROR),
                                data={"delete_everyone": True},
                            ),
                        ]
                        if len(batch) > 1  # S005b: this traveller, or everyone
                        else [
                            ft.TextButton(
                                tr("Delete"),
                                on_click=deleting((booking,)),
                                style=ft.ButtonStyle(color=ft.Colors.ERROR),
                            )
                        ]
                    ),
                ],
                shape=ft.RoundedRectangleBorder(radius=14),
                data={"delete_booking": True},
            )
        )

    def _on_move(self, _: Any) -> None:
        shown, booking = self._shown(), self.detail
        if shown is None or booking is None or self._page is None:
            return

        async def move(target: Trip) -> None:
            self._close_move(None)
            await move_booking(self.store, booking, shown, target)
            self.detail = None
            await self._regrouped(next((r for r in shown.reservations if r != booking), booking))
            if self._page is not None:
                self._page.show_dialog(
                    toast(tr("Moved to {name}.").format(name=target.name), self.width)
                )

        others = [t for t in self.trips if t != shown]
        self._moving = move_dialog(others, move, self._close_move, sheet=self._sheet())
        self._page.show_dialog(self._moving)

    def _close_move(self, _: Any) -> None:
        if self._moving is not None and self._page is not None:
            self._moving = None
            self._page.pop_dialog()

    async def _regrouped(self, kept: ExtractedReservation) -> None:
        """The trips after a merge or a split; the trip opened in "My trips" stays the
        one holding ``kept``."""
        self._regroup(await self._grouped())
        if self.browsed is not None or self.selected == Tab.TRIPS:
            self.browsed = next((t for t in self.trips if kept in t.reservations), None)
        self._apply()
        self._update()
        await self._synced()

    # --- export (S052) ---

    async def _export_trip(self, _: Any) -> None:
        trip = self._shown()
        if trip is not None:
            await self.export([trip], f"{trip.name} {trip.start:%Y-%m-%d}.itinerary")

    async def _show_on_map(self, _: Any) -> None:
        """The trip's places as KML, for the maps app (S054): shared on a phone, saved on
        the desktop."""
        trip, page = self._shown(), self._page
        if trip is None or page is None:
            return
        content = trip_kml(trip)
        if content is None:
            page.show_dialog(toast(tr("No place of this trip has coordinates."), self.width))
            return
        name = f"{trip.name} {trip.start:%Y-%m-%d}.kml"
        if self._phone():
            folder = Path(tempfile.mkdtemp(prefix="escale-map-"))
            path = folder / name.replace("/", "-")
            path.write_bytes(content)
            await self.share_file(path, KML_TYPE)
        elif await self.save_file(name, content):
            page.show_dialog(toast(tr("Map saved: open it with your maps app."), self.width))

    async def _export_all(self, _: Any) -> None:
        await self.export(self.trips, f"Escale {self.clock():%Y-%m-%d}.itinerary")

    async def export(self, trips: Sequence[Trip], name: str) -> None:
        """The trips as a KDE Itinerary file, where the user chooses to save it."""
        reservations = [r for t in trips for r in t.reservations]
        content = await export_itinerary(self.store, reservations)
        if await self.save_file(name, content) and self._page is not None:
            n = len(trips)
            said = ngettext("Exported {n} trip.", "Exported {n} trips.", n).format(n=n)
            self._page.show_dialog(toast(said, self.width))

    async def _save_file(self, name: str, content: bytes) -> bool:
        """The system's save dialog; it writes the bytes on Linux, Android and the web."""
        saved = await ft.FilePicker().save_file(
            dialog_title=tr("Export trips"), file_name=name, src_bytes=content
        )
        return bool(saved) or (self._page is not None and self._page.web)

    def _on_edit(self, _: Any) -> None:
        self.edit()

    def _on_cancel_edit(self, _: Any) -> None:
        self.cancel_edit()

    async def close_detail(self) -> None:
        ref = segment_ref(self.detail) if self.detail is not None else None
        self.detail = None
        self.editing = False
        if ref is None:
            self._apply()
            self._update()
            return
        await self.jump(ref)

    async def _on_jump(self, reservation: ExtractedReservation) -> None:
        await self.jump(segment_ref(reservation))

    def _open_jump_sheet(self, _: Any) -> None:
        trip = self._shown()
        if self._page is None or trip is None:
            return

        async def jump_from_sheet(reservation: ExtractedReservation) -> None:
            if self._page is not None:
                self._page.pop_dialog()
            await self.jump(segment_ref(reservation))

        self._page.show_dialog(
            ft.BottomSheet(
                clear_of_system_bars(
                    ft.Container(
                        ft.Column(
                            [
                                ft.Text(tr("Jump to"), size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                                *jump_entries(trip, jump_from_sheet),
                            ],
                            tight=True,
                            spacing=2,
                        ),
                        padding=16,
                    )
                ),
                show_drag_handle=True,
            )
        )

    def _jump_control(self) -> ft.Control | None:
        """Medium window: a "Jump to…" menu; narrow: a button opening a bottom sheet."""
        trip = self._shown()
        if trip is None or self.layout == Layout.WIDE or trip.kind == "outing":  # S103
            return None
        if self._compact():
            return ft.IconButton(
                ft.Icons.FORMAT_LIST_BULLETED,
                tooltip=tr("Jump to…"),
                on_click=self._open_jump_sheet,
                data={"jump_sheet": True},
            )
        return ft.PopupMenuButton(
            icon=ft.Icons.FORMAT_LIST_BULLETED,
            tooltip=tr("Jump to…"),
            items=[
                ft.PopupMenuItem(
                    content=menu_label(text),
                    on_click=lambda _, r=r: self._jump_soon(r),
                )
                for r, text in ((r, segment_ref_title(r)) for r in trip.reservations)
            ],
        )

    def _jump_soon(self, reservation: ExtractedReservation) -> Any:
        return self.jump(segment_ref(reservation))

    def select(self, tab: Tab) -> None:
        if tab != self.selected:
            self.selected = tab
            self._apply()
            self._update()

    async def refresh(self) -> None:
        """Reload the stored reservations and show the active trip in "Current"."""
        self._regroup(await self._grouped())
        self._keep({})  # S093: a deleted booking's times go with it
        self._apply()
        self._update()
        await self.load_weather()
        await self.load_live()
        await self.load_transfers()
        await self.plan_reminders()
        if self._opening is not None:  # a tap launched Escale before its trips were read
            key, self._opening = self._opening, None
            await self.open_from_notification(key)

    async def open_from_notification(self, key: str) -> None:
        """A reminder or a ticket's notice was tapped (S083): its booking's ticket, else
        its detail; said when the booking is gone."""
        if not self.trips and self._opening is None and self._page is not None:
            self._opening = key  # Escale is starting: after the first refresh
            return
        home_way = key.startswith("from_home:")  # S098: the way from home, on its trip
        key = key.removeprefix("from_home:")
        found = next((r for t in self.trips for r in t.reservations if segment_ref(r) == key), None)
        if found is not None and home_way:
            self._open_way_from_home(found)
        elif found is None:
            if self._page is not None:
                self._page.show_dialog(
                    toast(tr("This booking is no longer in Escale."), self.width)
                )
        elif has_ticket(found):
            await self.show_ticket(found)
        else:
            self.open_detail(found)

    def _open_way_from_home(self, r: ExtractedReservation) -> None:
        """The trip of ``r`` at its top, where the "From home" card is (S098)."""
        trip = next((t for t in self.trips if r in t.reservations), None)
        if trip is None:
            return
        self.detail = None
        if trip is self.trip:
            self.selected, self.highlight = Tab.CURRENT, None
            self._apply()
            self._update()
        else:
            self.selected = Tab.TRIPS
            self.open_trip(trip)

    async def plan_reminders(self) -> None:
        """Plan again the reminders of the coming departures on a phone (S041d): after a
        refresh, a sync, a live refresh. Off in Preferences, none are planned."""
        if self.reminders is None or not self._phone():
            return

        def wanted(option: str) -> bool:
            return self.options is None or self.options.option(option, True)

        every = [r for t in self.trips for r in t.reservations]
        now = self.clock()

        def expected(r: ExtractedReservation) -> datetime | None:
            live = self._live.get(segment_ref(r))
            return live.departure.expected if live and live.departure else None

        leaving = self.options.leave_home() if self.options is not None else {}
        reminders = (
            departure_reminders(  # S098: when to leave home, for a first train
                every, now, expected, segment_ref, lambda r: leaving.get(identity(r))
            )
            if wanted(DEPARTURE_REMINDERS)
            else []
        )
        tickets = (  # S083
            ticket_notices(every, now, has_ticket, segment_ref, expected)
            if wanted(TICKET_NOTICES)
            else []
        )
        await self.reminders.plan(reminders, tickets)

    async def load_weather(self) -> None:
        """The forecasts of the current and the opened trip (S051); the timeline is shown
        first and gains its chips when they arrive. A failure shows nothing."""
        if self.weather is None or self.sources is None or not self.sources.enabled(WEATHER):
            return
        now = self.clock()
        when = tr("today at {now}").format(now=f"{now:%H:%M}")
        trips = {id(t): t for t in (self.trip, self.browsed) if t is not None}.values()
        found: dict[str, DayWeather] = {}
        asked = [p for t in trips for p in weather_places(t.reservations, now)]
        if not asked:
            self.weather_note = tr(
                "Nothing to forecast: no booking with coordinates in the next nine days among "
                "the trips on screen."
            )
        for trip in trips:
            try:
                pairs = await trip_weather(trip.reservations, self.weather, now)
            except Exception as e:
                log.exception("weather failed")
                self.weather_note = tr("Weather failed {when}: {e}").format(when=when, e=e)
                break
            found.update((segment_ref(r), w) for r, w in pairs)
        else:
            if asked:
                n = len(found)
                note = ngettext(
                    "Updated {when}: {n} forecast.", "Updated {when}: {n} forecasts.", n
                )
                self.weather_note = note.format(when=when, n=n)
        if found != self._weather:
            self._weather = found
            self._apply()
            self._update()

    # --- shares from other apps, on Android (S025b) ---

    async def receive_shared(self, items: Sequence[SharedItem]) -> None:
        """A share: text is a place (S019); a file Escale reads on the phone (an
        ``.itinerary`` export, a wallet pass) opens its import sheet; any other file
        needs the Linux app (ADR-0003)."""
        if not items or self._page is None:
            return
        first = items[0]
        if first.is_text:
            await self.read_shared(first.path)
            return
        path = Path(first.path)
        if path.suffix.lower() in PHONE_READS:
            await self.open_file(path)
        else:
            await self.keep_for_linux(path)

    # --- the Inbox: what a phone cannot read, for Escale on Linux (S025c) ---

    async def keep_for_linux(self, path: Path, why: str | None = None) -> None:
        """A file the phone cannot read: kept in the Inbox, then sent to the Nextcloud.
        ``why``: what the phone could not read in it (S026b)."""
        if self.inbox is None:
            self._show_sheet(phone_sheet(self._close_sheet))
            return
        name = self.inbox.add(path).name
        connected = self.account is not None and self.account.target() is not None

        async def read(_: Any) -> None:
            await self.read_with_nextcloud(name)

        on_read = read if self._reading_server() is not None else None
        self._show_sheet(kept_sheet(connected, self._close_sheet, why, on_read))
        self._apply()
        self._update()
        await self._synced()

    def _inbox_card(self) -> ft.Control | None:
        items = self.inbox.items() if self.inbox is not None else []
        return inbox_card(items, self._phone(), self._open_inbox) if items else None

    def _open_inbox(self, _: Any) -> None:
        if self.inbox is None or self._page is None:
            return
        phone = self._phone()
        self._show_sheet(
            inbox_sheet(
                self.inbox.items(),
                phone,
                self.read_with_nextcloud
                if phone and self._reading_server() is not None
                else (None if phone else self.import_from_inbox),
                self.remove_from_inbox,
                self._close_sheet,
            )
        )

    async def import_from_inbox(self, name: str) -> None:
        """Escale on Linux: the file from the Nextcloud, in the usual confirmation; once
        its booking is saved, it leaves the Inbox."""
        if self.inbox is None or self._page is None:
            return
        target = self.account.target() if self.account is not None else None
        path = await self.inbox.fetch(name, target[0] if target is not None else None)
        self._close_sheet(None)
        if path is None:
            self._page.show_dialog(
                toast(tr("{name} is no longer on your Nextcloud").format(name=name), self.width)
            )
            return
        inbox = self.inbox
        await self.open_file(path, lambda: inbox.remove(name))

    def _reading_server(self) -> NextcloudServer | None:
        """The server that reads tickets for the phone: a Nextcloud with files (S096)."""
        target = self.account.target() if self.account is not None else None
        return target[0] if target is not None and has_files(target[0]) else None

    async def read_with_nextcloud(self, name: str) -> None:
        """A file of the Inbox read by the Nextcloud, in the usual confirmation (S096);
        once its booking is saved, it leaves the Inbox. Nothing read: it stays there,
        for a booking added by hand."""
        if self.inbox is None or self._page is None:
            return
        path = await self.inbox.fetch(name, self._reading_server())
        self._close_sheet(None)
        if path is None:
            return
        self._page.show_dialog(
            toast(tr("Asking your Nextcloud to read {name}…").format(name=name), self.width)
        )
        result = await extract(path, self.reader)
        if result.nothing_recognised:
            result = replace(result, error=tr(READ_NOTHING).format(name=name))
        inbox = self.inbox
        await self.open_file(path, lambda: inbox.remove(name), result)

    async def remove_from_inbox(self, name: str) -> None:
        if self.inbox is None:
            return
        self.inbox.remove(name)
        self._close_sheet(None)
        self._apply()
        self._update()
        await self._synced()

    # --- a shared place (S019) ---

    def _on_shared(self, _: Any) -> None:
        self.open_shared()

    def open_shared(self) -> None:
        if self._page is None:
            return

        async def go(text: str) -> None:
            self._close_shared(None)
            await self.read_shared(text)

        dialog, _ = paste_dialog(go, self._close_shared, sheet=self._sheet())
        self._pasting = dialog
        self._page.show_dialog(dialog)

    def _close_shared(self, _: Any) -> None:
        if self._pasting is not None and self._page is not None:
            self._pasting = None
            self._page.pop_dialog()

    async def read_shared(self, text: str) -> None:
        """What the pasted text names, as a sheet to add it as a stay (S019)."""
        page = self._page
        if page is None:
            return
        found = parse_shared(text)
        why = SHARED_NOTHING
        if isinstance(found, ShortLink):
            short, found = found, None
            if (
                self.google_links is None
                or self.sources is None
                or not self.sources.enabled(GOOGLE_LINKS)
            ):
                why = tr(LINKS_OFF)
            else:
                try:
                    found = await self.google_links.resolve(short)
                except (OSError, SourceOff):
                    why = SHARED_OFFLINE
        if found is not None and not found.latitude and self._osm_on() and self.places:
            found = await self._located(found)

        def stay(_: Any) -> None:
            self._close_sheet(None)
            if found is not None:
                self.adding = new_stay()
                self.edit(stay_fields(found))

        def manual(_: Any) -> None:
            self._close_sheet(None)
            self.attachment = None
            self.add_manually()

        shown = self._shown() or self.trip
        bookings = [r for r in (shown.reservations if shown else ()) if needs_coordinates(r)]

        def for_booking(_: Any) -> None:
            self._close_sheet(None)
            if found is not None:
                self._choose_booking(found, bookings)

        self._show_sheet(
            place_sheet(
                found,
                stay,
                manual,
                self._close_sheet,
                why,
                on_booking=for_booking if found is not None and bookings else None,
            )
        )

    def _choose_booking(self, found: Candidate, bookings: list[ExtractedReservation]) -> None:
        """The bookings a shared place can be given to; the one picked gets it (S075b)."""
        page = self._page
        if page is None:
            return

        async def pick(r: ExtractedReservation) -> None:
            self._close_sheet(None)
            new = placed(r, found)
            await self._replaced(r, new)
            if self._page is not None:
                self._page.show_dialog(
                    toast(
                        tr("Place added to {headline}").format(headline=headline(new)), self.width
                    )
                )

        self._show_sheet(bookings_sheet(bookings, pick, self._close_sheet))

    async def _located(self, c: Candidate) -> Candidate:
        """``c`` with OpenStreetMap's coordinates when its name and town find it (the
        "Places from OpenStreetMap" source, on); unchanged otherwise."""
        assert self.places is not None
        try:
            hits = await self.places.search(c.name, c.city or c.country)
        except (OSError, SourceOff):
            return c
        hit = next((h for h in hits if h.latitude and h.longitude), None)
        if hit is None:
            return c
        return replace(
            c,
            latitude=hit.latitude,
            longitude=hit.longitude,
            street=c.street or hit.street,
            postal_code=c.postal_code or hit.postal_code,
            city=c.city or hit.city,
            country=c.country or hit.country,
        )

    # --- live data (S038, S040a) ---

    def _live_on(self) -> bool:
        return (
            self.live is not None
            and self.sources is not None
            and self.sources.enabled(TRANSIT_LIVE)
        )

    def _followed(self) -> list[ExtractedReservation]:
        """The trains and buses of the trip on screen that are not over yet."""
        shown = self._shown()
        if shown is None:
            return []
        soon = self.clock() - LIVE_AFTER
        found = []
        for r in shown.reservations:
            ends = r.arrival.time if r.arrival and r.arrival.time else None
            ends = ends or (r.departure.time if r.departure else None)
            if ends is None and day_only(r) is not None:  # S089: followed for its day
                ends = (span(r) or (None, None))[1]
            known = self._live.get(segment_ref(r))  # a late train is over when it arrives
            late = known.arrival.expected if known and known.arrival else None
            if late is not None and (ends is None or late > ends):
                ends = late
            if trackable(r) and ends is not None and ends >= soon and not cancelled(r):
                found.append(r)
        return found

    def tracking(self, r: ExtractedReservation) -> str | None:
        """Whether a segment is followed live, or why not; ``None`` for what Transitous
        does not cover by nature (a stay, an event)."""
        updates = self.pass_updates if self._passes_on() else None
        pass_id = updates.updatable(r) if updates is not None else None
        if updates is not None and pass_id is not None:
            problem = updates.problems.get(pass_id)
            return (
                tr("Pass not updated: {problem}").format(problem=tr(problem))
                if problem
                else tr(PASS_FOLLOWED)
            )
        if r.type == "FlightReservation":
            return tr(NOT_TRACKED["flight"])
        if not trackable(r):
            return None
        over = self._over(r)  # S093: what was kept, live trains on or off
        if over is not None:
            return over
        if not self._live_on():
            return tr(NOT_TRACKED["off"])
        found = self._live.get(segment_ref(r))
        if found is None and self._past_its_date(r):
            return tr(PAST_ITS_DATE)
        if found is None:
            return tr("Not asked yet: Refresh to ask Transitous")
        if found.tracked:
            return tr(LIVE)
        return tr(NOT_TRACKED.get(found.reason or "", NOT_TRACKED["not covered"]))

    def _refresh_action(self) -> list[ft.Control]:
        """ "Refresh", in the header bar of a trip; disabled with its reason (S038)."""
        if self._shown() is None or self._undated_shown():
            return []
        if self._passes_on() and self._updatable(self._shown()):
            why: str | None = None
        elif not self._live_on():
            why = tr("Nothing to refresh: live trains are off in Preferences")
        elif not self._followed():
            why = tr("Nothing to refresh: no train or bus in this trip is followed live")
        else:
            why = None
        return [
            ft.IconButton(
                ft.Icons.REFRESH,
                tooltip=why or tr("Refresh live data"),
                disabled=why is not None,
                on_click=self._on_refresh_live,
                data={"refresh": True},
            )
        ]

    def live_due(self) -> bool:
        """Whether the periodic ask is due (S040b): the source is on and a train or bus
        of the trip on screen leaves within ``POLL_AHEAD`` or is under way."""
        if not self._live_on():
            return False
        now = self.clock()
        for r in self._followed():
            leaves = r.departure.time if r.departure else None
            if leaves is not None and leaves - now <= POLL_AHEAD:
                return True
        return False

    async def _on_refresh_live(self, _: Any) -> None:
        await self.load_live()
        await self.load_passes(self._shown())

    # --- pass updates (S045a) ---

    def _passes_on(self) -> bool:
        return self.pass_updates is not None and self.pass_updates.on()

    def _updatable(self, trip: Trip | None) -> list[ExtractedReservation]:
        """The bookings of ``trip`` that are not over and whose pass can be updated."""
        if trip is None or self.pass_updates is None:
            return []
        soon = self.clock() - LIVE_AFTER
        found = []
        for r in trip.reservations:
            ends = r.arrival.time if r.arrival and r.arrival.time else None
            ends = ends or (r.departure.time if r.departure else None)
            if ends is not None and ends >= soon and self.pass_updates.updatable(r):
                found.append(r)
        return found

    def passes_due(self) -> bool:
        """Whether the current trip's passes are to be asked again: the source is on, the
        trip has updatable passes, and the last ask is ``PASSES_EVERY`` old."""
        if not self._passes_on() or not self._updatable(self.trip):
            return False
        last = self._passes_asked
        return last is None or self.clock() - last >= PASSES_EVERY

    async def load_passes(self, trip: Trip | None) -> None:
        """Ask the issuers of ``trip``'s updatable passes for newer versions; a newer one
        updates its bookings, which the next sync sends to the calendar (S007)."""
        found = self._updatable(trip)
        if not self._passes_on() or self.pass_updates is None or not found:
            return
        problems = dict(self.pass_updates.problems)
        self._renewals = []
        try:
            changed = await self.pass_updates.update(found)
        finally:
            renewed, self._renewals = self._renewals, None
        self._passes_asked = self.clock()
        for old, new in renewed:  # S041a
            await self._notify(new, pass_news(old, new))
        if changed:
            opened = self.detail
            self._regroup(await self._grouped())
            if opened is not None and opened.subject_of:  # the same booking, renewed
                shown = self._shown()
                self.detail = next(
                    (
                        r
                        for r in (shown.reservations if shown else ())
                        if r.type == opened.type and set(r.subject_of) & set(opened.subject_of)
                    ),
                    None,
                )
                if self.detail is not None:
                    self._see(self.detail)  # the user is looking at it
        await self._tell_kept_passes()
        if changed or problems != self.pass_updates.problems:
            self._apply()
            self._update()
        if changed:
            await self._synced()

    def _kept_pass(self, document_id: str, moved: tuple[Changed, ...], issuer: str | None) -> None:
        """A phone kept a newer pass (S078): told once the refresh is over."""
        self._kept_passes.append((document_id, moved, issuer))

    async def _tell_kept_passes(self) -> None:
        """What the passes a phone kept moved, on their bookings and in a notification."""
        kept, self._kept_passes = self._kept_passes, []
        if not kept:
            return
        stored = await self.store.reservations()
        for document_id, moved, issuer in kept:
            for r in (r for r in stored if document_id in r.subject_of):
                if self.pass_changes is not None:
                    self.pass_changes.noted(r, moved, issuer)
                await self._notify(r, tuple(c.text() for c in moved))

    def _renewed(
        self, old: ExtractedReservation, new: ExtractedReservation, source: Path | None
    ) -> None:
        """A newer pass renewed ``old`` (S045b); during a pass refresh, it is told too
        (S041a)."""
        if self.pass_changes is not None:
            self.pass_changes.renewed(old, new, source)
        if self._renewals is not None:
            self._renewals.append((old, new))

    async def _notify(self, r: ExtractedReservation, lines: tuple[str, ...]) -> None:
        """Tell ``lines`` about ``r`` through the device's notifier: the desktop's (S041a),
        the phone's (S041c)."""
        if not lines or self.notifier is None:
            return
        title = headline(r)
        if r.departure and r.arrival and r.departure.name and r.arrival.name:
            title = f"{title} · {r.departure.name} → {r.arrival.name}"
        await self.notifier.notify(Notice(segment_ref(r), title, lines))

    def _keep(self, found: dict[str, Live]) -> None:
        """Keep the times Transitous gave (S093), for once the train is over; only the
        bookings still in Escale keep theirs."""
        known = {segment_ref(r) for t in self.trips for r in t.reservations}
        kept_now = {ref: live for ref, live in self._kept.items() if ref in known}
        for ref, live in found.items():
            if ref in known and kept(live) is not None:
                kept_now[ref] = live
        if kept_now != self._kept or len(kept_now) != len(self._kept):
            self._kept = kept_now
            if self.options is not None:
                self.options.save_real_times(
                    {ref: kept(live) for ref, live in kept_now.items() if kept(live)}
                )

    def _past_its_date(self, r: ExtractedReservation) -> bool:
        """Whether the day it arrived on is over (asked by the maintainer): Transitous is
        no longer asked about it. A train known by its day only (S089) is still asked
        once, for its times."""
        if day_only(r) is not None:
            return False
        ends = r.arrival.time if r.arrival and r.arrival.time else None
        ends = ends or (r.departure.time if r.departure else None)
        if ends is None:
            return False
        return self.clock().astimezone(ends.tzinfo).date() > ends.date()

    def _over(self, r: ExtractedReservation) -> str | None:
        """What became of a train or bus that is over (S093), from what was kept."""
        found = self._live.get(segment_ref(r)) or self._kept.get(segment_ref(r))
        if found is None or not found.tracked:
            return None
        end = found.arrival
        booked = r.arrival.time if r.arrival else None
        ends = (end.expected if end else None) or booked
        if ends is None or ends > self.clock():
            return None
        if found.cancelled:
            return tr("Cancelled by the operator")
        if end is None or end.expected is None or end.delay is None:
            return None
        minutes = round(end.delay.total_seconds() / 60)
        if minutes == 0:
            return tr("Arrived on time")
        at = end.expected.astimezone(booked.tzinfo) if booked else end.expected
        late = (
            tr("{minutes} min late").format(minutes=minutes)
            if minutes > 0
            else tr("{value} min early").format(value=-minutes)
        )
        return tr("Arrived {at} · {late}").format(at=f"{at:%H:%M}", late=late)

    async def load_transfers(self) -> None:
        """The ways from home to the trip on screen's first train and from its last one
        home (S043d), and between its places (S043e), asked once per trip and home place:
        again only after a failure."""
        shown = self._shown()
        home = self.options.home_place() if self.options is not None else None
        if shown is None or self.planner is None or shown.kind == "outing":
            found: list[Transfer] = []
        else:
            ends = home_ends(shown.reservations, home) if home is not None else []
            ends += between_ends(shown.reservations)  # S043e
            asked = (home, *((e.kind, e.station, e.origin, e.at) for e in ends))
            failed = any(t.reason in ("busy", "offline") for t in self._transfers)
            off = any(t.reason == "off" for t in self._transfers) and self._live_on()
            if asked == self._transfers_asked and not failed and not off:
                return
            self._transfers_asked = asked
            found = [await transfer(e, home, self.planner) for e in ends]
        await self._keep_leaving(found, shown, home)
        if found != self._transfers:
            self._transfers = found
            self._apply()
            self._update()

    async def _keep_leaving(
        self, found: list[Transfer], shown: Trip | None, home: HomePlace | None
    ) -> None:
        """Keep when to leave home for the trip's first train (S098), for the phone's
        reminder and Escale's alarm in the calendar: its event goes back in the outbox
        when that time changes or goes; all of them go without a home place."""
        if self.options is None:
            return
        saved = self.options.leave_home()
        kept = dict(saved)
        changed: list[ExtractedReservation] = []
        if home is None:
            kept = {}
            every = {identity(r): r for t in self.trips for r in t.reservations}
            changed = [every[k] for k in saved if k in every]
        for t in found:
            if t.end.kind != "from_home":
                continue
            key, leave = identity(t.end.reservation), t.leave_home()
            if leave is not None and saved.get(key) != leave:
                kept[key] = leave
                changed.append(t.end.reservation)
            elif leave is None and t.reason in (None, "off") and key in kept:
                del kept[key]  # no way, or the source turned off: back to 30 minutes
                changed.append(t.end.reservation)
        if kept == saved:
            return
        self.options.save_leave_home(kept)
        await self.store.resend(changed)
        await self.plan_reminders()

    def _transfer_there(self, t: Transfer) -> None:
        """ "Get There" on a way (S043d, S043e): where it goes, home included."""
        point = t.end.station.point if t.end.kind != "home" else None
        name = t.end.station.name
        if t.end.kind == "home" and self.options is not None:
            home = self.options.home_place()
            point, name = ((home.lat, home.lon), home.name) if home else (None, name)
        if point is None or self._page is None:
            return
        place = {"name": name, "geo": {"latitude": point[0], "longitude": point[1]}}
        links = directions(place)
        if links is None:
            return

        async def go() -> None:
            phone = self._phone() and await self.can_launch(links.geo)
            await self.launch(links.geo if phone else links.web)

        self._page.run_task(go)

    async def load_live(self) -> None:
        """The live data of the trip on screen's trains and buses (S038); nothing is
        asked while the source is off."""
        if not self._live_on() or self.live is None:
            return
        found = dict(self._live)
        timed: list[tuple[ExtractedReservation, ExtractedReservation]] = []
        for r in self._followed():
            ref = segment_ref(r)
            found[ref] = await self.live.live(r)
            await self._notify(r, live_news(r, self._live.get(ref), found[ref]))  # S041a
            new = self._timed(r, found[ref])
            if new is not None:  # S089: the times it lacked, from Transitous
                timed.append((r, new))
                found[segment_ref(new)] = found[ref]
        self._keep(found)
        if timed:
            self._live = found
            await self._fill_times(timed)
            return
        if found != self._live:
            self._live = found
            self._apply()
            self._update()
            await self.plan_reminders()  # a delay moves its reminder (S041d)

    async def _grouped(self) -> list[Trip]:
        """The trips, with the names the user gave them (S036a) and as the user merged
        or split them (S036b)."""
        store = self.store
        kept = await store.reservations()
        self.undated = undated(kept)
        # S088: the documents' names, for the detail's rows
        self.document_names = {d.id: d.name for d in await store.documents()}
        return group(kept, await store.trip_names(), await store.trip_ids())

    def _regroup(self, trips: list[Trip]) -> None:
        """The trips after a change; an opened trip stays open if it is still there."""
        self.trips = trips
        self.undated_open = self.undated_open and bool(self.undated)
        self.trip = active_trip(trips, self.clock())
        if self.browsed is not None:
            start = self.browsed.start
            self.browsed = next((t for t in trips if t.start == start), None)

    def _undated_shown(self) -> bool:
        return self.selected == Tab.TRIPS and self.undated_open

    def _add_context(self) -> AddContext:
        if self._shown() is not None and not self._undated_shown():
            return "trip"
        return "current" if self.selected == Tab.CURRENT else "browse"

    def _add_items(self) -> list[ft.PopupMenuItem]:
        """The "Add" menu for the page on screen (S074)."""
        actions: dict[str, Callable[[Any], Any]] = {
            IMPORT_ENTRY: self._on_import,
            SHARED_ENTRY: self._on_shared,  # S019
            TRIP_ENTRY: self._on_new_trip,
            OUTING_ENTRY: self._on_new_outing,  # S033
            MANUAL_ENTRY: self._on_add_manually,  # S018
        }
        return _add_menu_items(ADD_MENUS[self._add_context()], actions)

    def _shown(self) -> Trip | None:
        """The trip whose timeline the selected tab shows."""
        if self.selected == Tab.CURRENT:
            return self.trip
        if self.selected == Tab.TRIPS and self.undated_open:
            return self._undated_trip()
        return self.browsed if self.selected == Tab.TRIPS else None

    def _undated_trip(self) -> Trip:
        """The bookings without a date, as the pushed page their list is (S080): a trip
        only to the detail, the booking menu and the back button."""
        epoch = datetime.fromtimestamp(0).astimezone()
        return Trip("trip", tr(UNDATED), epoch, epoch, self.undated)

    # --- "My trips" (S035) ---

    def open_trip(self, trip: Trip) -> None:
        self.browsed, self.detail, self.highlight = trip, None, None
        self._apply()
        self._update()
        if self.weather is not None and self._page is not None:
            self._page.run_task(self.load_weather)
        if self._page is not None:
            self._page.run_task(self.load_transfers)

    def open_undated(self, _: Any = None) -> None:
        """The bookings without a date (S080)."""
        self.undated_open, self.browsed, self.detail = True, None, None
        self._apply()
        self._update()

    def _undated_card(self) -> ft.Control | None:
        return undated_card(len(self.undated), self.open_undated) if self.undated else None

    def close_trip(self) -> None:
        self.browsed, self.detail, self.undated_open = None, None, False
        self._apply()
        self._update()

    def _on_close_trip(self, _: Any) -> None:
        self.close_trip()

    def _on_stats_year(self, year: int | None) -> None:
        self.stats_year = year
        self._apply()
        self._update()

    def _on_trip_kind(self, kind: TripFilter) -> None:
        self.trip_kind = kind
        self._apply()
        self._update()

    def _on_trip_query(self, query: str) -> None:
        self.trip_query = query
        self._trip_sections.content = self._sections()  # the search entry keeps its focus
        self._update()

    def _columns(self) -> int:
        width = self.width or 1000
        return 1 if width < NARROW_BELOW else 2 if width < 900 else 3

    def _sections(self) -> ft.Control:
        found = browse(self.trips, self.clock(), self.trip_kind, self.trip_query)
        return trips_sections(found, self.open_trip, self._columns(), self._undated_card())

    async def show_ticket(self, reservation: ExtractedReservation) -> None:
        """The ticket full screen, screen brightness up while it is shown (S015)."""
        self.ticket = reservation
        await self._brightness(full=True)
        self._apply()
        self._update()

    async def close_ticket(self) -> None:
        self.ticket = None
        await self._brightness(full=False)
        self._apply()
        self._update()

    async def _brightness(self, full: bool) -> None:
        if not isinstance(self._page, ft.Page):
            return  # a test page, or not mounted
        try:
            service = ft.ScreenBrightness()
            if full:
                await service.set_application_screen_brightness(1.0)
            else:
                await service.reset_application_screen_brightness()  # type: ignore[no-untyped-call]
        except Exception:
            return

    def _open_document(
        self, reservation: ExtractedReservation, which: Sequence[str] | None = None
    ) -> Callable[[Any], Awaitable[None]] | None:
        """Open the reservation's document: the copy on this device, else downloaded
        (S009b); ``None`` when there is no way to get one. Its own document is the first
        one: those the user added (S088) come after it and are opened by their rows."""
        locate = getattr(self.store, "document_path", None)
        chosen = tuple(which) if which is not None else reservation.subject_of[:1]
        if locate is None or self._page is None or not chosen:
            return None
        reservation = replace(reservation, subject_of=chosen)
        local = next((p for d in reservation.subject_of if (p := locate(d))), None)
        connected = self.account is not None and self.account.connected
        if local is None and (self.documents is None or not connected):
            return None

        async def open_it(_: Any) -> None:
            path = local
            if path is None and self.documents is not None:
                for document_id in reservation.subject_of:
                    path = await self.documents.local(document_id)
                    if path is not None:
                        break
            if path is None:
                if self._page is not None:
                    self._page.show_dialog(toast(tr(NOT_ON_DEVICE), self.width))
                return
            if self._phone():  # Android refuses a file:// link handed to another app
                await self.share_file(path, mime_type_of(path))
            else:
                await self.launch(path.as_uri())

        return open_it

    def _share_flight(
        self, reservation: ExtractedReservation
    ) -> Callable[[Any], Awaitable[None]] | None:
        """ "Share flight": a Flightradar24 link, when the callsign is known (S016)."""
        link = follow_link(reservation)
        if link is None:
            return None
        text = tr("Follow flight {headline}: {link}").format(
            headline=headline(reservation), link=link
        )

        async def share_it(_: Any) -> None:
            message = await self.share(text)
            if message and self._page is not None:
                self._page.show_dialog(toast(message, self.width))

        return share_it

    async def _share_file(self, path: Path, mime_type: str) -> None:
        """The system's share sheet with the file: on Android it hands the chosen app a
        content:// link (share_plus's FileProvider), which a file:// one cannot be."""
        if not isinstance(self._page, ft.Page):
            return
        try:
            await ft.Share().share_files(
                [ft.ShareFile(path=str(path), mime_type=mime_type, name=path.name)], title=path.name
            )
        except Exception:
            log.exception("sharing a document failed")
            self._page.show_dialog(toast(tr("Could not open the document"), self.width))

    async def _launch_url(self, url: str) -> None:
        """A link handed to the system: browser, dialler, mail app (S017a)."""
        if isinstance(self._page, ft.Page):
            await ft.UrlLauncher().launch_url(url)

    async def _can_launch_url(self, url: str) -> bool:
        """Whether an app takes ``url``; when the system cannot tell, assume it does."""
        if not isinstance(self._page, ft.Page):
            return False
        try:
            return bool(await ft.UrlLauncher().can_launch_url(url))
        except Exception:
            return True

    def _complete_from_osm(
        self, r: ExtractedReservation
    ) -> Callable[[Any], Awaitable[None]] | None:
        """Look the stay up in OpenStreetMap; ``None`` unless its source is on and the
        stay has gaps to fill (S023a)."""
        places = self.places
        if places is None or not self._osm_on():
            return None
        if not needs_completion(r):
            return None

        async def look_up(_: Any) -> None:
            f = stays.fields_of(r)
            try:
                found = await places.search(f.name, f.city)
            except OSError:
                if self._page is not None:
                    self._page.show_dialog(toast(tr(OSM_UNREACHABLE), self.width))
                return
            if self._page is None:
                return

            async def pick(c: Candidate) -> None:
                self._close_candidates()
                await self._replaced(r, completed(r, c))

            self._candidates = (
                found,
                tr("“{name}” in {city}").format(name=f.name, city=f.city),
                pick,
            )
            self._show_candidates()

        return look_up

    def _takes_barcode(self, r: ExtractedReservation) -> bool:
        """Whether a code can be added to ``r``: not a stay, none yet, and something can
        read it, or keep the file for Escale on Linux (a phone)."""
        if r.type == "LodgingReservation" or ticket_of(r).barcode is not None:
            return False
        return self.barcodes is not None or self._phone()

    def _add_barcode(self, r: ExtractedReservation) -> Callable[[Any], Awaitable[None]] | None:
        """Add the ticket's code from a picture or a PDF (S026a); ``None`` for a stay, a
        booking that has one, or when nothing can read it. What the phone cannot read
        waits in the Inbox for Escale on Linux."""
        if not self._takes_barcode(r):
            return None

        async def add(_: Any) -> None:
            await self._barcode_from_file(self._keeper(r))

        return add

    def _scan_barcode(self, r: ExtractedReservation) -> Callable[[Any], Awaitable[None]] | None:
        """Scan the ticket's code with the phone's camera (S026b); ``None`` but on a
        phone that can read a code."""
        if not self._takes_barcode(r) or not self._phone() or self.barcodes is None:
            return None

        async def scan(_: Any) -> None:
            await self._barcode_from_camera(self._keeper(r))

        return scan

    def _keeper(self, r: ExtractedReservation) -> Callable[[Found], Awaitable[None]]:
        async def keep(f: Found) -> None:
            await self._replaced(r, with_token(r, token(f)))
            if self._page is not None:
                self._page.show_dialog(toast(tr("Barcode added."), self.width))

        return keep

    async def _camera(self) -> bytes | None:
        return await take_with_camera(self._page) if self._page is not None else None

    async def _barcode_from_file(self, keep: Callable[[Found], Awaitable[None]]) -> None:
        path = await self.choose_file()
        if path is None or self._page is None:
            return
        reader = self.barcodes
        if reader is None or (not reader.complete and path.suffix.lower() == ".pdf"):
            await self.keep_for_linux(path)
            return
        try:
            found = await asyncio.to_thread(reader.read, path)
        except UnreadableFile as error:
            self._page.show_dialog(toast(str(error), self.width))
            return
        if not found and not reader.complete:  # an Aztec or PDF417 code, maybe
            await self.keep_for_linux(path, tr(PHONE_CODES))
            return
        await self._found(found, keep, tr("No barcode found in {name}.").format(name=path.name))

    async def _barcode_from_camera(self, keep: Callable[[Found], Awaitable[None]]) -> None:
        reader = self.barcodes
        try:
            picture = await self.scan()
        except CameraRefused:

            async def pick(_: Any) -> None:
                self._close_sheet(None)
                await self._barcode_from_file(keep)

            self._show_sheet(refused_sheet(pick, self._close_sheet))
            return
        if picture is None or reader is None or self._page is None:
            return
        with tempfile.TemporaryDirectory(prefix="escale-scan-") as folder:
            photo = Path(folder) / "scan.jpg"
            photo.write_bytes(picture)
            try:
                found = await asyncio.to_thread(reader.read, photo)
            except UnreadableFile as error:
                self._page.show_dialog(toast(str(error), self.width))
                return
        missing = (
            tr("No barcode found.")
            if reader.complete
            else tr("No barcode found. {phone_codes}").format(phone_codes=tr(PHONE_CODES))
        )
        await self._found(found, keep, missing)

    async def _found(
        self, found: list[Found], keep: Callable[[Found], Awaitable[None]], missing: str
    ) -> None:
        """Keep the one code found, or let the user choose; ``missing`` if none."""
        if self._page is None:
            return
        if not found:
            self._page.show_dialog(toast(missing, self.width))
            return
        if len(found) == 1:
            await keep(found[0])
            return

        async def chosen(f: Found) -> None:
            self._close_sheet(None)
            await keep(f)

        self._show_sheet(barcodes_sheet(found, chosen, self._close_sheet))

    def _ticket_row(self, r: ExtractedReservation) -> list[ft.Control]:
        """Above a new booking's form: its barcode, and how to add one (S026b)."""
        if not self._takes_barcode(r):
            return []
        label = ft.Text(
            self._token_label(), size=13, color=ft.Colors.ON_SURFACE_VARIANT, expand=True
        )

        async def keep(f: Found) -> None:
            self.adding_token = token(f)
            label.value = self._token_label()
            with contextlib.suppress(RuntimeError, AssertionError):  # not on a page
                label.update()

        async def scan(_: Any) -> None:
            await self._barcode_from_camera(keep)

        async def add(_: Any) -> None:
            await self._barcode_from_file(keep)

        buttons: list[ft.Control] = []
        if self._phone() and self.barcodes is not None:
            buttons.append(ft.TextButton(tr("Scan"), on_click=scan, data={"scan_barcode": True}))
        buttons.append(ft.TextButton(tr("Picture…"), on_click=add, data={"barcode_picture": True}))
        icon = ft.Icon(ft.Icons.QR_CODE_2, size=16, color=ft.Colors.ON_SURFACE_VARIANT)
        return [ft.Row([icon, label, *buttons], spacing=6, data={"ticket_row": True})]

    def _token_label(self) -> str:
        if self.adding_token is None:
            return tr("No barcode")
        code = parse_token(self.adding_token)
        return (
            tr("Barcode: {value}").format(value=tr(KIND[code.kind]))
            if code is not None
            else tr("Barcode")
        )

    def _find_place(self, r: ExtractedReservation) -> Callable[[Any], Awaitable[None]] | None:
        """Look an event's venue or a table's restaurant up in OpenStreetMap; ``None``
        unless its source is on and the place has a name but no coordinates (S075a)."""
        query = venue_query(r)
        if query is None or not self._osm_on():
            return None

        async def look_up(_: Any) -> None:
            async def pick(c: Candidate) -> None:
                self._close_candidates()
                await self._replaced(r, located(r, c))

            await self._look_up_place(*query, pick)

        return look_up

    def _number_finder(self, r: ExtractedReservation) -> Finder[Any] | None:
        """ "Look Up" next to a new train's or bus's number (S091): its day and its
        departure station given, Transitous fills the departure and offers the stops
        after it as the arrival. Only fields left empty are filled."""
        finder = getattr(self.live, "look_up", None)
        if r.type not in ("TrainReservation", "BusReservation") or finder is None:
            return None

        async def look_up(typed: Any, fill: Callable[[Any], None]) -> list[Offer] | None:
            number, day = typed.number.strip(), typed.departure_date.strip()
            station = typed.departure_name.strip()
            if not (number and day and station):
                self._say(tr("Type the number, the date and the departure station first"))
                return None
            if not self._live_on():
                self._say(tr(LOOK_UP_OFF))
                return None
            point = editing_coordinates(typed.departure_latitude, typed.departure_longitude)
            place: dict[str, Any] = {"name": station}
            if isinstance(point, tuple):
                place["geo"] = {"latitude": point[0], "longitude": point[1]}
            try:
                found = await finder(
                    number, date.fromisoformat(day), place, bus=r.type == "BusReservation"
                )
            except (OSError, ValueError, PermissionError):
                self._say(tr("Transitous did not answer: check the network and try again."))
                return None
            if found is None:
                said = tr("No {number} from {station} that day in Transitous")
                self._say(said.format(number=number, station=station))
                return None
            fill(_empty_filled(typed, _departure_fields(found.departure)))
            return [_arrival_offer(call, lat, lon) for call, lat, lon in found.later]

        return Finder(
            "number", look_up, ft.Icons.MANAGE_SEARCH, tr("Look Up"), tr("Where do you get off?")
        )

    def _say(self, text: str) -> None:
        if self._page is not None:
            self._page.show_dialog(toast(text, self.width))

    def _venue_finder(self, r: ExtractedReservation) -> Finder[Any] | None:
        """The editor's "Find in OpenStreetMap" button, next to an event's venue or a
        table's name, when the source is on (S075a)."""
        field = {"EventReservation": "venue_name", "FoodEstablishmentReservation": "name"}
        if r.type not in field or not self._osm_on():
            return None
        town = "venue_city" if r.type == "EventReservation" else "city"

        async def look_up(typed: Any, fill: Callable[[Any], None]) -> None:
            name = getattr(typed, field[r.type]).strip()
            if not name:
                if self._page is not None:
                    self._page.show_dialog(toast(tr("Type the place's name first"), self.width))
                return

            async def pick(c: Candidate) -> None:
                fill(with_place(typed, c))  # before the editor may be rebuilt
                self._close_candidates()

            await self._look_up_place(name, getattr(typed, town).strip(), pick)

        return Finder(field[r.type], look_up)

    async def _look_up_place(
        self, name: str, town: str, pick: Callable[[Candidate], Awaitable[None]]
    ) -> None:
        """Places of any kind called ``name``, as candidates to pick from (S075a)."""
        places = self.places
        if places is None:
            return
        try:
            found = await places.find(name, town)
        except (OSError, SourceOff):
            if self._page is not None:
                self._page.show_dialog(toast(tr(OSM_UNREACHABLE), self.width))
            return
        if self._page is None:
            return
        self._candidates = (
            found,
            tr("“{name}” in {town}").format(name=name, town=town) if town else f"“{name}”",
            pick,
        )
        self._show_candidates()

    def _show_candidates(self) -> None:
        """The candidates OpenStreetMap found, as a dialog or a bottom sheet."""
        if self._candidates is None or self._page is None:
            return
        found, label, pick = self._candidates
        dialog = candidates_dialog(
            found, label, pick, lambda _: self._close_candidates(), sheet=self._sheet()
        )
        dialog.on_dismiss = self._on_candidates_dismissed
        self._candidates_dialog = dialog
        self._page.show_dialog(dialog)

    def _close_candidates(self, fit: bool = True) -> None:
        """Close OpenStreetMap's places; then the editor below them, if any, takes the
        presentation the window now asks for (S075a)."""
        if self._candidates is not None and self._page is not None:
            self._candidates = None
            self._page.pop_dialog()
            if fit:
                self._fit_editor()

    def _on_candidates_dismissed(self, e: Any) -> None:
        if getattr(e, "control", self._candidates_dialog) is self._candidates_dialog:
            self._candidates = None

    def _open_place(self, r: ExtractedReservation) -> Callable[[Any], Awaitable[None]] | None:
        """Open the booking's place in a map app, else on OpenStreetMap (S022)."""
        links = map_links(place_of(r))
        if links is None:
            return None

        async def open_it(_: Any) -> None:
            await self.launch(links.geo if await self.can_launch(links.geo) else links.web)

        return open_it

    def _get_there(self, r: ExtractedReservation) -> Callable[[Any], Awaitable[None]] | None:
        """The way to a journey's departure place in the user's routing app (S043a): a
        ``geo:`` link on a phone, which Android hands to the app the user picks;
        openstreetmap.org's directions elsewhere, or when nothing takes ``geo:``."""
        links = directions(departure_place(r))
        if links is None:
            return None

        async def go(_: Any) -> None:
            phone = self._phone() and await self.can_launch(links.geo)
            await self.launch(links.geo if phone else links.web)

        return go

    async def _share_text(self, text: str) -> str | None:
        page = self._page
        if not isinstance(page, ft.Page):
            return None
        try:
            if shares_with_sheet(page.platform):
                await ft.Share().share_text(text, subject=tr("Follow my flight"))
                return None
            await ft.Clipboard().set(text)
        except Exception:
            return tr("Could not share the link")
        return tr("Link copied")

    async def start_import(self) -> None:
        """Choose a file, show what it holds, save it only if the user confirms (S004)."""
        page = self._page
        if page is None:
            return
        phone = page.platform in PHONES and not page.web
        path = await self.choose_file()
        if path is None:
            return
        if phone and path.suffix.lower() != ".itinerary":
            # tickets need the extractor, on Linux only (ADR-0003); a KDE Itinerary
            # export is read with zipfile, on the phone too (S028)
            await self.keep_for_linux(path)
            return
        await self.open_file(path)

    async def open_file(
        self,
        path: Path,
        on_imported: Callable[[], None] | None = None,
        result: ExtractionResult | None = None,
    ) -> None:
        """The import confirmation for ``path``: a chosen file, or one opened with
        Escale (S025a); ``on_imported``: called once it is saved (S025c); ``result``:
        what was read already (by the Nextcloud, S096)."""
        page = self._page
        if page is None:
            return
        if result is None:
            result = await self.importer.preview(path)

        async def confirm(_: Any) -> None:
            done = await self.importer.confirm(result)
            if on_imported is not None:
                on_imported()
            await self.refresh()
            self._close_sheet(None)
            said = imported_text(done)
            if said is not None and self._page is not None:  # S079
                self._page.show_dialog(toast(said, self.width))
            await self._synced()

        def manual(_: Any) -> None:
            self._close_sheet(None)
            self.attachment = result if not result.reservations else None
            self.add_manually()

        store = self.store
        stored = await store.reservations()
        trips = destinations(  # a booking Escale has stays in its trip (S079)
            stored,
            [counterpart(stored, r) for r in result.reservations],
            await store.trip_names(),
            await store.trip_ids(),
        )
        changes = compare(stored, result.reservations)
        self._show_sheet(
            confirmation_sheet(result, confirm, self._close_sheet, manual, trips, changes)
        )

    def _show_sheet(self, sheet: ft.BottomSheet) -> None:
        """An import sheet, its actions laid out for the width (S075b)."""
        if self._page is not None:
            fit_sheet(sheet, self._sheet())
            self._import_sheet = sheet
            self._page.show_dialog(sheet)

    def _close_sheet(self, _: Any) -> None:
        if self._page is not None:
            self._page.pop_dialog()

    async def _pick_any_file(self) -> Path | None:
        """The system file chooser, any file (S088); copied in a browser or a phone."""
        page = self._page
        copied = page is not None and (page.web or page.platform in PHONES)
        files = await ft.FilePicker().pick_files(
            dialog_title=tr("Add a document"), with_data=copied
        )
        if not files:
            return None
        picked = files[0]
        if picked.path and not copied:
            return Path(picked.path)
        if picked.bytes is None:
            return Path(picked.path) if picked.path else None
        target = Path(tempfile.mkdtemp(prefix="escale-document-")) / Path(picked.name).name
        target.write_bytes(picked.bytes)
        return target

    def _added_documents(self, r: ExtractedReservation) -> list[tuple[str, Any]]:
        """A booking's documents as rows by their names (S088), but the one "Booking
        document" or "Show Ticket" opens: the first, unless the ticket is a barcode."""
        found = []
        start = 0 if ticket_of(r).barcode is not None else 1
        for document_id in r.subject_of[start:]:
            opener = self._open_document(r, (document_id,))
            if opener is not None:
                found.append((self.document_names.get(document_id, "Document"), opener))
        return found

    async def _on_add_document(self, _: Any) -> None:
        if self.detail is not None:
            await self.add_document(self.detail)

    async def add_document(self, r: ExtractedReservation) -> None:
        """Add any file to ``r`` (S088), after its own documents: its ticket stays."""
        path = await self.choose_document()
        if path is None:
            return
        try:
            added = await attach(self.store, r, path)
        except OSError as error:
            if self._page is not None:
                said = tr("Cannot read {name}: {value}").format(
                    name=path.name, value=error.strerror or error
                )
                self._page.show_dialog(toast(said, self.width))
            return
        self._regroup(await self._grouped())
        shown = self._shown()
        key = identity(added)
        kept = [b for b in shown.reservations if identity(b) == key] if shown else []
        self.detail = kept[0] if kept else self.detail
        self._apply()
        self._update()
        if self._page is not None:
            said = (
                tr("Already added.") if added is r else tr("Added {name}.").format(name=path.name)
            )
            self._page.show_dialog(toast(said, self.width))
        await self._synced()

    async def _pick_file(self) -> Path | None:
        """The system file chooser; in a browser the file is copied to a temporary folder."""
        page = self._page
        web = page is not None and page.web
        phone = page is not None and page.platform in PHONES and not web
        # Android's picker filters by MIME type, and ".itinerary" has none it knows:
        # on a phone every file is offered, and the extension is checked after
        files = await ft.FilePicker().pick_files(
            dialog_title=tr("Import a file"),
            allowed_extensions=None if phone else IMPORT_EXTENSIONS,
            with_data=web or phone,
        )
        if not files:
            return None
        picked = files[0]
        if picked.path:
            return Path(picked.path)
        if picked.bytes is None:
            return None
        target = Path(tempfile.mkdtemp(prefix="escale-import-")) / Path(picked.name).name
        target.write_bytes(picked.bytes)
        return target

    # --- rendering ---

    def _apply(self) -> None:
        index = [spec.tab for spec in TABS].index(self.selected)
        self._add_menu.items = self._add_items()  # S074: the menu follows the page
        self.add_menu_compact.items = self._add_items()
        self.switcher.selected = {self.selected.value}
        self.bottom_bar.selected_index = index
        if self.ticket is not None:
            self.body.content = ft.Container(
                ticket_view(self.ticket, self._open_document(self.ticket)),
                max_width=TICKET_WIDTH,
                expand=True,
            )
            self.body.alignment = ft.Alignment.TOP_CENTER
            self.appbar.leading = ft.IconButton(
                ft.Icons.ARROW_BACK, tooltip=tr("Back"), on_click=self._on_close_ticket
            )
            self.appbar.title = ft.Text(tr("Ticket"))
            self.appbar.actions = []
            if self._page is not None:
                self._page.navigation_bar = None
            return
        self.appbar.leading = None
        self.appbar.leading_width = None
        hide_tabs = False
        shown = self._shown()
        pushed = self.selected == Tab.TRIPS and shown is not None
        if shown is not None and self.detail is not None:
            self.body.content = ft.Container(
                detail_view(
                    self._together(self.detail),  # S005a: everyone of its batch
                    self._ticket_handler(self.detail) if has_ticket(self.detail) else None,
                    self._open_document(self.detail),
                    self._share_flight(self.detail),
                    self.launch,
                    titled=self.layout == Layout.WIDE,
                    narrow=self._sheet(),  # S103: "Show Ticket" across the width
                    on_map=self._open_place(self.detail),
                    on_complete=self._complete_from_osm(self.detail),
                    tracking=self.tracking(self.detail),
                    changed=self._seen_change(self.detail),
                    on_find=self._find_place(self.detail),
                    on_barcode=self._add_barcode(self.detail),
                    on_scan=self._scan_barcode(self.detail),
                    on_get_there=self._get_there(self.detail),
                    on_departures=self._departures(self.detail),
                    documents=self._added_documents(self.detail),
                    warnings=self.warnings(self.detail),
                    stops=self.stops(self.detail),
                    now=self.clock(),
                ),
                max_width=MAX_WIDTH,
                expand=True,
            )
            self.body.alignment = ft.Alignment.TOP_CENTER
            hide_tabs = self._compact() or pushed
        elif shown is not None and self._undated_shown():
            hide_tabs = pushed
            self.body.content = undated_page(self.undated, self.open_detail)
            self.body.alignment = ft.Alignment.TOP_CENTER
        elif shown is not None:
            hide_tabs = pushed
            outing = shown.kind == "outing"
            self._timeline = trip_view(
                shown,
                self.clock(),
                self._on_ticket,
                self.open_detail,
                self.highlight,
                self._jump_control(),
                self.launch,
                self._weather,
                ({**self._kept, **self._live} if self._live_on() else self._kept) or None,
                self.pass_changes.of if self.pass_changes is not None else None,
                self.find_connections if self.planner is not None else None,
                self._warning(shown),
                home=self.home(),
                transfers=[t for t in self._transfers if t.end.reservation in shown.reservations],
                on_get_there=self._transfer_there,
                header=outing_header(shown, self.clock(), self._open_place) if outing else None,
            )
            content: ft.Control = self._timeline
            if outing:  # S103: one evening out, no index, at most 720 px wide
                self.body.content = ft.Container(content, max_width=MAX_WIDTH, expand=True)
            elif self.layout == Layout.WIDE:
                content = ft.Row(
                    [
                        jump_panel(shown, self._on_jump),
                        ft.Container(self._timeline, expand=True),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    expand=True,
                )
            if not outing:
                self.body.content = ft.Container(content, max_width=MAX_WIDTH + 260, expand=True)
            self.body.alignment = ft.Alignment.TOP_CENTER
        elif self.selected == Tab.TRIPS and (self.trips or self._inbox_card() or self.undated):
            self._trip_sections.content = self._sections() if self.trips else self._undated_card()
            bar = trips_bar(
                self.trip_kind, self._on_trip_kind, self._trip_search, self._columns() == 1
            )
            self.body.content = trips_page(
                bar if self.trips else None, self._trip_sections, self._inbox_card()
            )
            self.body.alignment = ft.Alignment.TOP_CENTER
        elif self.selected == Tab.STATISTICS and self.trips:
            choices = years(self.trips)
            if self.stats_year is False or self.stats_year not in [*choices, None]:
                now = self.clock().year
                self.stats_year = now if now in choices else choices[0]
            chosen = self.stats_year if isinstance(self.stats_year, int) else None
            self.body.content = statistics_page(
                summary(self.trips, chosen), year_choice(choices, chosen, self._on_stats_year)
            )
            self.body.alignment = ft.Alignment.TOP_CENTER
        elif self._welcoming():
            self.body.content = welcome_page(
                self.sources, self._on_welcome_connect, self._on_welcome_skip
            )
            self.body.alignment = ft.Alignment.CENTER
        else:
            self.body.content = _empty_view(_spec(self.selected))
            self.body.alignment = ft.Alignment.CENTER
        wide = self.layout == Layout.WIDE
        in_detail = shown is not None and self.detail is not None
        if wide:
            # wide enough for longer labels than English's (S094c); the bar has room
            self.switcher.width = min(520, (self.width or 1000) - 460)
            self.appbar.title = self.switcher
            add: ft.Control = self.add_button
            navigation_bar = None
        else:
            self.appbar.title = ft.Text(tr(_spec(self.selected).label))
            add = self.add_menu_compact
            navigation_bar = None if hide_tabs else self.bottom_bar
        # Main actions at the start of the header bar, the rest at the end (ADR-0008).
        self.appbar.leading = add
        self.appbar.leading_width = 150 if wide else None
        self.appbar.actions = [
            *self._refresh_action(),
            *self._ticket_action(wide=wide),
            *self._primary_menu(),
        ]
        if pushed and shown is not None and not in_detail:
            self._trip_header_bar(shown, wide, add)
            navigation_bar = None
        if in_detail and shown is not None and self.detail is not None:
            self._detail_header_bar(shown.name, self.detail, wide)
            if pushed:
                navigation_bar = None
        if self._page is not None:
            self._page.navigation_bar = navigation_bar

    def _trip_header_bar(self, trip: Trip, wide: bool, add: ft.Control) -> None:
        """A trip opened from "My trips": back to the list in place of the tabs (ADR-0007),
        then "Add" with the trip's menu (S074)."""
        tooltip = tr("Back to My trips")
        icon = ft.Icons.ARROW_BACK_IOS_NEW
        back = (
            ft.TextButton(
                tr("My trips"),
                icon=icon,
                tooltip=tooltip,
                on_click=self._on_close_trip,
                data={"back": "trips"},
            )
            if wide
            else ft.IconButton(
                icon, tooltip=tooltip, on_click=self._on_close_trip, data={"back": "trips"}
            )
        )
        self.appbar.leading = ft.Row([back, add], spacing=4, tight=True)
        self.appbar.leading_width = 280 if wide else 96
        self.appbar.title = ft.Text(trip.name, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        self.appbar.actions = [
            *self._refresh_action(),
            *self._ticket_action(wide=wide),
            *self._primary_menu(),
        ]

    def _detail_header_bar(self, trip: str, detail: ExtractedReservation, wide: bool) -> None:
        """Back at the start, Edit at the end; Add is hidden (S061, ADR-0008)."""
        tooltip = tr("Back to {trip}").format(trip=trip)
        icon = ft.Icons.ARROW_BACK_IOS_NEW
        self.appbar.leading = (
            ft.TextButton(
                trip,
                icon=icon,
                tooltip=tooltip,
                on_click=self._on_close_detail,
                data={"back": True},
            )
            if wide
            else ft.IconButton(
                icon, tooltip=tooltip, on_click=self._on_close_detail, data={"back": True}
            )
        )
        self.appbar.leading_width = 180 if wide else None
        if not wide:
            self.appbar.title = ft.Text(
                segment_ref_title(detail), max_lines=1, overflow=ft.TextOverflow.ELLIPSIS
            )
        edit = (
            [
                ft.IconButton(
                    ft.Icons.EDIT_OUTLINED,
                    tooltip=tr("Edit"),
                    on_click=self._on_edit,
                    data={"edit": True},
                )
            ]
            if self._editor_for(detail) is not None
            else []
        )
        self.appbar.actions = [*edit, *self._ticket_action(wide=wide), *self._booking_menu()]

    def _update(self) -> None:
        if self._page is not None:
            self._page.update()

    # --- event handlers ---

    def current_ticket(self) -> ExtractedReservation | None:
        """The next segment of the active trip, if it has a ticket to show (S021)."""
        if self.trip is None:
            return None
        upcoming = next_segment(self.trip, self.clock())
        return upcoming if upcoming is not None and has_ticket(upcoming) else None

    def _ticket_action(self, wide: bool) -> list[ft.Control]:
        """The header bar's shortcut to the current ticket, on every tab."""
        if self.current_ticket() is None:
            return []
        tooltip = tr("Show the current ticket")
        icon = ft.Icons.CONFIRMATION_NUMBER_OUTLINED
        if wide:
            return [
                ft.TextButton(
                    tr("Ticket"),
                    icon=icon,
                    tooltip=tooltip,
                    on_click=self._on_current_ticket,
                    style=ft.ButtonStyle(color=ft.Colors.ON_SURFACE),
                ),
            ]
        return [ft.IconButton(icon, tooltip=tooltip, on_click=self._on_current_ticket)]

    def _on_current_ticket(self, _: Any) -> None:
        reservation = self.current_ticket()
        if reservation is not None:
            self._on_ticket(reservation)

    def _batch(self, r: ExtractedReservation) -> tuple[ExtractedReservation, ...]:
        """``r``'s batch (S005a): everyone on its train, in its room, at its table."""
        return batch_of(r, [o for t in self.trips for o in t.reservations])

    def _together(self, r: ExtractedReservation) -> ExtractedReservation:
        """``r`` as its detail shows it (S005a): with every traveller of its batch, and
        their seats when they differ. Shown only: the stored bookings are unchanged."""
        batch = self._batch(r)
        if len(batch) < 2:
            return r
        seats = [_seat_of(b) for b in batch]
        differ = len(set(seats)) > 1
        people = []
        for b, seat in zip(batch, seats, strict=True):
            for name in travellers(b):
                shown = (
                    tr("{name} (seat {seat})").format(name=name, seat=seat)
                    if differ and seat
                    else name
                )
                people.append({"@type": "Person", "name": shown})
        return replace(r, raw={**r.raw, "underName": people})

    def _on_ticket(self, reservation: ExtractedReservation) -> None:
        tickets = [b for b in self._batch(reservation) if has_ticket(b)]
        if len(tickets) > 1 and self._page is not None:  # S005a: whose ticket?
            self._ask_whose(tickets)
            return
        self._show_one_ticket(reservation)

    def _ask_whose(self, tickets: Sequence[ExtractedReservation]) -> None:
        page = self._page
        if page is None:
            return

        def shown(b: ExtractedReservation) -> Callable[[Any], Awaitable[None]]:
            async def show(_: Any) -> None:
                page.pop_dialog()
                await self.show_ticket(b)

            return show

        rows: list[ft.Control] = []
        for b in tickets:
            name = ", ".join(travellers(b)) or b.reference or "?"
            rows.append(
                ft.ListTile(
                    title=ft.Text(name),
                    leading=ft.Icon(ft.Icons.PERSON_OUTLINE),
                    on_click=shown(b),
                    data={"whose": name},
                )
            )
        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(tr("Whose ticket?")),
                content=ft.Column(rows, tight=True, spacing=0),
                actions=[ft.TextButton(tr("Cancel"), on_click=lambda _: page.pop_dialog())],
                data={"whose_ticket": True},
            )
        )

    def _show_one_ticket(self, reservation: ExtractedReservation) -> None:
        if self._page is not None and isinstance(self._page, ft.Page):
            self._page.run_task(self.show_ticket, reservation)
        else:
            self.ticket = reservation
            self._apply()

    def _ticket_handler(self, reservation: ExtractedReservation) -> Callable[[Any], None]:
        def show(_: Any) -> None:
            self._on_ticket(reservation)

        return show

    async def _on_close_detail(self, _: Any) -> None:
        await self.close_detail()

    async def _on_close_ticket(self, _: Any) -> None:
        await self.close_ticket()

    async def _on_import(self, _: Any) -> None:
        await self.start_import()

    def retranslate(self) -> None:
        """The system's language changed (S094c): the tabs' labels, then the page."""
        for segment, spec in zip(self.switcher.segments, TABS, strict=True):
            segment.label = ft.Text(tr(spec.label))
        for destination, spec in zip(self.bottom_bar.destinations, TABS, strict=True):
            destination.label = tr(spec.label)
        self._apply()
        self._update()

    def _on_resize(self, e: ft.PageResizeEvent) -> None:
        self.resize(e.width)

    def _on_switcher_change(self, e: ft.Event[ft.SegmentedButton]) -> None:
        if e.control.selected:  # a set since Flet 1.2
            self.select(Tab(next(iter(e.control.selected))))

    def _on_bottom_bar_change(self, e: ft.Event[ft.NavigationBar]) -> None:
        self.select(TABS[e.control.selected_index or 0].tab)
