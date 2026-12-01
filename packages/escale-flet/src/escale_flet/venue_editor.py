"""The event and restaurant editors (S031a): KDE Itinerary's ``EventEditor`` and
``RestaurantEditor`` fields, in an action dialog; the place's address is a list of its
own."""

from __future__ import annotations

from typing import Any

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
        (f"{prefix}street", "Street", ""),
        (f"{prefix}postal_code", "Postal code", ""),
        (f"{prefix}city", "City", ""),
        (f"{prefix}region", "Region", ""),
        (f"{prefix}country", "Country", ""),
        (f"{prefix}latitude", "Latitude", "51.5076"),
        (f"{prefix}longitude", "Longitude", "-0.0994"),
    )


def _when(end: str, label: str) -> Rows:
    return ((f"{end}_date", f"{label} date", DATE), (f"{end}_time", f"{label} time", TIME))


_BOOKING = (
    "Booking",
    (
        ("reference", "Booking reference", ""),
        ("under_name", "Travellers", "Ada Lovelace, Alan Turing"),
    ),
)

EVENT: EditorKind[EventFields] = EditorKind(
    "Edit Event",
    (
        (
            "Event",
            (
                ("name", "Name", ""),
                *_when("door", "Entrance"),
                *_when("start", "Start"),
                *_when("end", "End"),
                ("website", "Website", "https://"),
            ),
        ),
        ("Venue", (("venue_name", "Name", ""),)),
        ("Venue address", _address("venue_")),
        _BOOKING,
    ),
    event_fields,
    problems,
)
RESTAURANT: EditorKind[RestaurantFields] = EditorKind(
    "Edit Restaurant",
    (
        ("Restaurant", (("name", "Name", ""),)),
        ("Address", _address("")),
        (
            "Contact",
            (
                ("telephone", "Telephone", ""),
                ("email", "E-mail", ""),
                ("website", "Website", "https://"),
            ),
        ),
        (
            "Reservation",
            (*_when("start", "Start"), *_when("end", "End"), ("party_size", "Party size", "2")),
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
