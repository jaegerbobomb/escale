"""The train, bus and ferry editors (S012, S030): KDE Itinerary's ``TrainEditor``,
``BusEditor`` and ``BoatEditor`` fields, in an action dialog. Each stop's address is a
list of its own, under the stop."""

from __future__ import annotations

from typing import Any

from escale_core.i18n import N_, tr
from escale_core.transit_edit import (
    BoatFields,
    BusFields,
    TrainFields,
    boat_fields,
    bus_fields,
    problems,
    train_fields,
)
from escale_flet.editor import DATE, TIME, EditorKind

Rows = tuple[tuple[str, str, str], ...]


def _stop(end: str, word: str, platform: bool) -> Rows:
    rows: Rows = (
        (f"{end}_date", N_("Date"), DATE),
        (f"{end}_time", N_("Time"), TIME),
        (f"{end}_name", _NAMES[word], ""),
    )
    return (*rows, (f"{end}_platform", N_("Platform"), "")) if platform else rows


def _address(end: str) -> Rows:
    return (
        (f"{end}_street", tr("Street"), ""),
        (f"{end}_postal_code", tr("Postal code"), ""),
        (f"{end}_city", tr("City"), ""),
        (f"{end}_region", tr("Region"), ""),
        (f"{end}_country", tr("Country"), ""),
        (f"{end}_latitude", tr("Latitude"), "45.7494"),
        (f"{end}_longitude", tr("Longitude"), "4.8270"),
    )


_NAMES = {"Stop": N_("Stop name"), "Station": N_("Station name"), "Terminal": N_("Terminal name")}
_ADDRESSES = {
    ("departure", "Stop"): N_("Departure stop address"),
    ("arrival", "Stop"): N_("Arrival stop address"),
    ("departure", "Station"): N_("Departure station address"),
    ("arrival", "Station"): N_("Arrival station address"),
    ("departure", "Terminal"): N_("Departure terminal address"),
    ("arrival", "Terminal"): N_("Arrival terminal address"),
}


def _ends(word: str, platform: bool) -> tuple[tuple[str, Rows], ...]:
    return (
        (N_("Departure"), _stop("departure", word, platform)),
        (_ADDRESSES["departure", word], _address("departure")),
        (N_("Arrival"), _stop("arrival", word, platform)),
        (_ADDRESSES["arrival", word], _address("arrival")),
    )


_BOOKING = (
    N_("Booking"),
    (
        ("reference", N_("Booking reference"), ""),
        ("under_name", N_("Travellers"), "Ada Lovelace, Alan Turing"),
    ),
)

BUS: EditorKind[BusFields] = EditorKind(
    N_("Edit Bus"),
    (
        (N_("Bus"), (("number", N_("Bus number"), "N705"),)),
        *_ends("Stop", platform=True),
        (N_("Seat"), (("seat", N_("Seat"), ""),)),
        _BOOKING,
    ),
    bus_fields,
    problems,
)
TRAIN: EditorKind[TrainFields] = EditorKind(
    N_("Edit Train"),
    (
        (N_("Train"), (("number", N_("Train number"), "TGV 6611"),)),
        *_ends("Station", platform=True),
        (
            N_("Seat"),
            (
                ("coach", N_("Coach"), ""),
                ("seat", N_("Seat"), ""),
                ("travel_class", N_("Class"), ""),
            ),
        ),
        _BOOKING,
    ),
    train_fields,
    problems,
)
FERRY: EditorKind[BoatFields] = EditorKind(
    N_("Edit Ferry"), (*_ends("Terminal", platform=False), _BOOKING), boat_fields, problems
)

KINDS: dict[str, EditorKind[Any]] = {
    "TrainReservation": TRAIN,
    "BusReservation": BUS,
    "BoatReservation": FERRY,
}
