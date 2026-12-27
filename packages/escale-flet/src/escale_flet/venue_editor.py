"""The event and restaurant editors (S031a): KDE Itinerary's ``EventEditor`` and
``RestaurantEditor`` fields, in an action dialog; the place's address is a list of its
own."""

from __future__ import annotations

from typing import Any

from escale_core.i18n import N_
from escale_core.venue_edit import (
    EventFields,
    RestaurantFields,
    event_fields,
    problems,
    restaurant_fields,
)
from escale_flet.editor import DATE, TIME, EditorKind

Rows = tuple[tuple[str, str, str], ...]


def _address(prefix: str) -> Rows:
    return (
        (f"{prefix}street", N_("Street"), ""),
        (f"{prefix}postal_code", N_("Postal code"), ""),
        (f"{prefix}city", N_("City"), ""),
        (f"{prefix}region", N_("Region"), ""),
        (f"{prefix}country", N_("Country"), ""),
        (f"{prefix}latitude", N_("Latitude"), "51.5076"),
        (f"{prefix}longitude", N_("Longitude"), "-0.0994"),
    )


_WHEN = {
    "door": (N_("Entrance date"), N_("Entrance time")),
    "start": (N_("Start date"), N_("Start time")),
    "end": (N_("End date"), N_("End time")),
}


def _when(end: str, label: str) -> Rows:
    """The date and time fields of ``end``; ``label`` names it in the code only."""
    day, time = _WHEN[end]
    return ((f"{end}_date", day, DATE), (f"{end}_time", time, TIME))


_BOOKING = (
    N_("Booking"),
    (
        ("reference", N_("Booking reference"), ""),
        ("under_name", N_("Travellers"), "Ada Lovelace, Alan Turing"),
    ),
)

EVENT: EditorKind[EventFields] = EditorKind(
    N_("Edit Event"),
    (
        (
            N_("Event"),
            (
                ("name", N_("Name"), ""),
                *_when("door", N_("Entrance")),
                *_when("start", N_("Start")),
                *_when("end", N_("End")),
                ("website", N_("Website"), "https://"),
            ),
        ),
        (N_("Venue"), (("venue_name", N_("Name"), ""),)),
        (N_("Venue address"), _address("venue_")),
        _BOOKING,
    ),
    event_fields,
    problems,
)
RESTAURANT: EditorKind[RestaurantFields] = EditorKind(
    N_("Edit Restaurant"),
    (
        (N_("Restaurant"), (("name", N_("Name"), ""),)),
        (N_("Address"), _address("")),
        (
            N_("Contact"),
            (
                ("telephone", N_("Telephone"), ""),
                ("email", N_("E-mail"), ""),
                ("website", N_("Website"), "https://"),
            ),
        ),
        (
            N_("Reservation"),
            (
                *_when("start", N_("Start")),
                *_when("end", N_("End")),
                ("party_size", N_("Party size"), "2"),
            ),
        ),
        _BOOKING,
    ),
    restaurant_fields,
    problems,
)

KINDS: dict[str, EditorKind[Any]] = {
    "EventReservation": EVENT,
    "FoodEstablishmentReservation": RESTAURANT,
}
