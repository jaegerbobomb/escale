"""Demo mode for screenshots: ``ESCALE_DEMO=1`` opens the import sheets by route.

The UI is drawn on a canvas, so the screenshot tool cannot click through a file chooser;
in demo mode these routes open the sheet on a synthetic ticket instead. Nothing here
runs unless the variable is set.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import tempfile
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.attach import attach
from escale_core.barcodes import Found
from escale_core.connections import Journey, Query, Ride, Stop
from escale_core.departures import BoardQuery, Departure, guarded_pair
from escale_core.documents import Documents
from escale_core.extraction import Document, ExtractionResult
from escale_core.home_place import GatedFinder, HomePlace
from escale_core.importer import Imported, Importer, reservation_from_jsonld
from escale_core.inbox import FOLDER as INBOX
from escale_core.inbox import Inbox, InboxItem
from escale_core.osm import Candidate
from escale_core.pass_changes import PassChanges
from escale_core.pass_updates import PassUpdates
from escale_core.passes import PassBook, pass_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.pkpass import MIME_TYPE, generic_pass, pass_document_id
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import OSM_PLACES, PASS_UPDATES, TRANSIT_LIVE, WEATHER
from escale_core.stays import new_stay
from escale_core.store import InMemoryReservationStore
from escale_core.transit_edit import new_boat, new_bus, new_train
from escale_core.transitous import Live
from escale_core.venue_edit import new_event, new_restaurant
from escale_core.watched import WatchedFolder
from escale_core.weather import MetNorway
from escale_flet import preferences
from escale_flet.import_sheet import confirmation_sheet, imported_text, phone_sheet
from escale_flet.inbox_view import inbox_sheet, kept_sheet
from escale_flet.preferences import SyncOutcome
from escale_flet.scan_view import CameraRefused, scan_sheet, viewfinder
from escale_flet.shell import (
    NOT_ON_DEVICE,
    READ_NOTHING,
    WELCOMED,
    Shell,
    Tab,
    changed_elsewhere,
    toast,
)
from escale_flet.testing import button, tagged, walk

SAMPLE: dict[str, Any] = {
    "@context": "http://schema.org",
    "@type": "TrainReservation",
    "reservationNumber": "ESCDEMO",
    "underName": [
        {"@type": "Person", "name": "Jane Doe"},
        {"@type": "Person", "name": "John Doe"},
    ],
    "reservationFor": {
        "@type": "TrainTrip",
        "trainNumber": "IC 123",
        "departureStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
        "departureTime": "2027-03-14T08:04:00+01:00",
        "arrivalStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
        "arrivalTime": "2027-03-14T10:00:00+01:00",
    },
}


def _place(kind: str, name: str, town: str, street: str | None = None) -> dict[str, Any]:
    address: dict[str, Any] = {"@type": "PostalAddress", "addressLocality": town}
    if street:
        address["streetAddress"] = street
    return {"@type": kind, "name": name, "address": address}


_TRAVELLERS = [{"@type": "Person", "name": "Jane Doe"}, {"@type": "Person", "name": "Alex Martin"}]

LONDON_TRIP: list[dict[str, Any]] = [
    {
        "@type": "TrainReservation",
        "reservationNumber": "ESC-T1",
        "underName": _TRAVELLERS,
        "reservedTicket": {
            "@type": "Ticket",
            "ticketedSeat": {"@type": "Seat", "seatSection": "12", "seatNumber": "41"},
            "ticketToken": "qrCode:ESCALE-DEMO-IC9014-JANE-DOE",
            "ticketNumber": "8542 1176 9033",
        },
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "IC 9014",
            "departureStation": _place("TrainStation", "Paris Gare du Nord", "Paris"),
            "departurePlatform": "4",
            "departureTime": "2026-07-08T08:01:00+02:00",
            "arrivalStation": _place("TrainStation", "London St Pancras", "London"),
            "arrivalTime": "2026-07-08T09:30:00+01:00",
        },
    },
    {
        "@type": "LodgingReservation",
        "reservationNumber": "ESC-H1",
        "reservationStatus": "http://schema.org/ReservationConfirmed",
        "underName": _TRAVELLERS,
        "reservationFor": _place(
            "LodgingBusiness", "The Hoxton, Holborn", "London", "199-206 High Holborn"
        ),
        "checkinTime": "2026-07-08T15:00:00+01:00",
        "checkoutTime": "2026-07-10T11:00:00+01:00",
    },
    {
        "@type": "TrainReservation",
        "reservationNumber": "ESC-T2",
        "underName": _TRAVELLERS,
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "IC 9039",
            "departureStation": _place("TrainStation", "London St Pancras", "London"),
            "departureTime": "2026-07-10T17:04:00+01:00",
            "arrivalStation": _place("TrainStation", "Paris Gare du Nord", "Paris"),
            "arrivalTime": "2026-07-10T20:30:00+02:00",
        },
    },
]
"""A synthetic trip for screenshots and tests; no real booking."""

STAY_DETAILS: dict[str, Any] = {
    "lodgingUnitDescription": "Cosy room, one double bed",
    "potentialAction": {
        "@type": "UpdateAction",
        "target": "https://secure.booking.com/myreservations.html",
    },
}
"""What a Booking.com confirmation adds to the stay (S017a); the contact is made up."""

LONDON_TRIP_FULL: list[dict[str, Any]] = [
    LONDON_TRIP[0],
    {
        **LONDON_TRIP[1],
        **STAY_DETAILS,
        "reservationFor": {
            **LONDON_TRIP[1]["reservationFor"],
            "telephone": "+44 20 7946 0000",
            "email": "stay@example.com",
        },
    },
    {
        "@type": "EventReservation",
        "reservationNumber": "ESC-E1",
        "underName": _TRAVELLERS,
        "reservationFor": {
            "@type": "Event",
            "name": "Tate Modern",
            "startDate": "2026-07-09T11:00:00+01:00",
            "location": _place("Place", "Tate Modern", "London", "Bankside"),
        },
    },
    {
        "@type": "FoodEstablishmentReservation",
        "reservationNumber": "ESC-F1",
        "underName": _TRAVELLERS,
        "startTime": "2026-07-09T19:30:00+01:00",
        "reservationFor": _place(
            "FoodEstablishment", "Dishoom Covent Garden", "London", "12 Upper St Martin's Lane"
        ),
    },
    LONDON_TRIP[2],
]
"""The same trip with a museum and a dinner: five segments (S011)."""

FLIGHT: dict[str, Any] = {
    "@type": "FlightReservation",
    "reservationNumber": "ESC-F718",
    "underName": _TRAVELLERS[:1],
    "reservedTicket": {
        "@type": "Ticket",
        "ticketedSeat": {"@type": "Seat", "seatNumber": "23A"},
        "ticketToken": "pdf417:ESCALE-DEMO-AF718-JANE-DOE",
    },
    "reservationFor": {
        "@type": "Flight",
        "airline": {"@type": "Airline", "iataCode": "AF"},
        "flightNumber": "718",
        "departureAirport": {
            "@type": "Airport",
            "iataCode": "CDG",
            "name": "Paris Charles de Gaulle",
        },
        "departureTime": "2026-09-14T10:25:00+02:00",
        "arrivalAirport": {"@type": "Airport", "iataCode": "LHR", "name": "London Heathrow"},
        "arrivalTime": "2026-09-14T10:45:00+01:00",
    },
}
"""A synthetic flight for screenshots and tests (S016); no real booking."""
TO_BEAUVAIS: dict[str, Any] = {
    **FLIGHT,
    "reservationNumber": "ESC-F2011",
    "reservationFor": {
        **FLIGHT["reservationFor"],
        "airline": {"@type": "Airline", "iataCode": "FR"},
        "flightNumber": "2011",
        "departureAirport": {"@type": "Airport", "iataCode": "BCN", "name": "Barcelona"},
        "departureTime": "2026-09-14T10:25:00+02:00",
        "arrivalAirport": {"@type": "Airport", "iataCode": "BVA", "name": "Paris Beauvais"},
        "arrivalTime": "2026-09-14T12:20:00+02:00",
    },
}
"""A synthetic flight to Beauvais, far from Paris (S084)."""


class DemoPlaces:
    """OpenStreetMap's answers for the demo (S023a, S023b): no network call."""

    async def search(self, name: str, town: str) -> list[Candidate]:
        return [
            Candidate(
                name=name,
                kind="Hotel",
                street="199-206 High Holborn",
                postal_code="WC1V 7BD",
                city=town,
                country="GB",
                latitude="51.5174",
                longitude="-0.1137",
                telephone="+44 20 7946 0000",
                osm_url="https://www.openstreetmap.org/node/1",
            ),
            Candidate(name=f"{name} Annex", kind="Guest house", city=town),
        ]

    async def find(self, name: str, town: str) -> list[Candidate]:
        """Any kind of place (S075a): a nature reserve, then a village of that name."""
        return [
            Candidate(
                name=name,
                kind="Nature reserve",
                city=town or "Bandia",
                country="SN",
                latitude="14.5891",
                longitude="-17.0094",
                website="https://example.org/bandia",
                osm_url="https://www.openstreetmap.org/way/1",
            ),
            Candidate(name=name.split()[-1], kind="Village", country="SN"),
        ]

    async def nearby(self, place: str, radius: int) -> list[Candidate]:
        return [
            Candidate(
                name=name,
                kind=kind,
                street=street,
                city="London",
                country="GB",
                latitude="51.5174",
                longitude="-0.1137",
                stars=stars,
                distance=metres,
            )
            for name, kind, street, stars, metres in (
                ("The Hoxton, Holborn", "Hotel", "199-206 High Holborn", "4", 240.0),
                ("Bloomsbury Rooms", "Guest house", "12 Gower Street", "", 850.0),
                ("Generator London", "Hostel", "37 Tavistock Place", "", 1450.0),
            )
        ]


RENTAL_CAR: dict[str, Any] = {
    "@type": "RentalCarReservation",
    "reservationNumber": "ESC-C1",
    "underName": _TRAVELLERS[:1],
    "pickupTime": "2026-07-08T11:00:00+01:00",
    "dropoffTime": "2026-07-10T15:00:00+01:00",
    "pickupLocation": _place("Place", "St Pancras car park", "London"),
    "dropoffLocation": _place("Place", "St Pancras car park", "London"),
    "reservationFor": {
        "@type": "RentalCar",
        "name": "Fiat 500",
        "rentalCompany": {"@type": "Organization", "name": "Demo Cars"},
    },
}
"""A synthetic rental car for screenshots (S031b); no real booking."""

DEMO_MANAGE = "https://booking.example.org/manage?ref=ESC-T1"
"""Where the demo's cancelled train is managed (S010c); not a real site."""

BUS: dict[str, Any] = {
    "@type": "BusReservation",
    "reservationNumber": "ESC-B705",
    "underName": _TRAVELLERS[:1],
    "reservedTicket": {"@type": "Ticket", "ticketedSeat": {"@type": "Seat", "seatNumber": "12"}},
    "reservationFor": {
        "@type": "BusTrip",
        "busNumber": "N705",
        "departurePlatform": "B4",
        "departureBusStop": {
            "@type": "BusStation",
            "name": "Paris Bercy Seine",
            "address": {
                "@type": "PostalAddress",
                "addressLocality": "Paris",
                "addressCountry": "FR",
            },
        },
        "departureTime": "2026-09-20T08:00:00+02:00",
        "arrivalBusStop": {"@type": "BusStation", "name": "Lyon Perrache"},
        "arrivalTime": "2026-09-20T13:00:00+02:00",
    },
}
"""A synthetic coach trip for screenshots (S030); no real booking."""


def _stay(ref: str, name: str, town: str, checkin: str, checkout: str) -> dict[str, Any]:
    return {
        "@type": "LodgingReservation",
        "reservationNumber": ref,
        "reservationFor": _place("LodgingBusiness", name, town),
        "checkinTime": f"{checkin}T15:00:00+01:00",
        "checkoutTime": f"{checkout}T11:00:00+01:00",
    }


MORE_TRIPS: list[dict[str, Any]] = [
    {
        "@type": "EventReservation",
        "reservationNumber": "QX7RTB",
        "reservationFor": {
            "@type": "Event",
            "name": "Concert at the Philharmonie",
            "startDate": "2026-07-18T19:30:00+02:00",
            "location": _place("Place", "Philharmonie de Paris", "Paris"),
        },
    },
    {
        "@type": "FoodEstablishmentReservation",
        "reservationNumber": "ESC-F2",
        "startTime": "2026-07-18T22:30:00+02:00",
        "reservationFor": _place("FoodEstablishment", "Le Grand Café", "Paris"),
    },
    _stay("ESC-L1", "Casa do Bairro", "Lisbon", "2026-08-22", "2026-08-24"),
    _stay("ESC-G1", "Hôtel des Alpes", "Geneva", "2026-03-06", "2026-03-08"),
    _stay("ESC-B1", "Hotel Arts", "Barcelona", "2025-01-05", "2025-01-09"),
]
"""Other synthetic trips for "My trips" (S035): an outing, a trip to come, two past ones."""

PLACES_GEO: dict[str, tuple[float, float, str]] = {
    "Paris Gare du Nord": (48.8809, 2.3553, "FR"),
    "London St Pancras": (51.5319, -0.1263, "GB"),
    "Paris Charles de Gaulle": (49.0097, 2.5479, "FR"),
    "London Heathrow": (51.4700, -0.4543, "GB"),
}
"""Rounded coordinates for the Statistics demo (S037): distances need them."""


VENUES_GEO: dict[str, tuple[float, float]] = {
    "The Hoxton, Holborn": (51.5174, -0.1137),
    "Tate Modern": (51.5076, -0.0994),
    "Dishoom Covent Garden": (51.5124, -0.1269),
}
"""The London trip's hotel and venues, for the ways between them (S043e)."""


def with_venues(element: Any) -> Any:
    """``element`` with ``geo`` on the places of ``VENUES_GEO`` (S043e)."""
    if isinstance(element, list):
        return [with_venues(e) for e in element]
    if not isinstance(element, dict):
        return element
    found = {k: with_venues(v) for k, v in element.items()}
    known = VENUES_GEO.get(found.get("name", ""))
    if known is not None and found.get("@type") not in ("Event",):
        found["geo"] = {"@type": "GeoCoordinates", "latitude": known[0], "longitude": known[1]}
    return found


def with_geo(element: Any) -> Any:
    """``element`` with ``geo`` and a country on the places of ``PLACES_GEO``."""
    if isinstance(element, list):
        return [with_geo(e) for e in element]
    if not isinstance(element, dict):
        return element
    found = {k: with_geo(v) for k, v in element.items()}
    known = PLACES_GEO.get(found.get("name", ""))
    if known is not None:
        lat, lon, country = known
        found["geo"] = {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon}
        found["address"] = {**found.get("address", {}), "addressCountry": country}
    return found


DAKAR_TRIP: list[dict[str, Any]] = [
    {
        "@type": "FlightReservation",
        "reservationNumber": "ESC-AF1",
        "reservationFor": {
            "@type": "Flight",
            "flightNumber": "718",
            "airline": {"@type": "Airline", "iataCode": "AF", "name": "Air France"},
            "departureAirport": {
                "@type": "Airport",
                "iataCode": "CDG",
                "name": "Paris Charles de Gaulle",
                "address": {"@type": "PostalAddress", "addressCountry": "FR"},
            },
            "arrivalAirport": {
                "@type": "Airport",
                "iataCode": "DSS",
                "name": "Dakar Blaise Diagne",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": "Dakar",
                    "addressCountry": "SN",
                },
            },
            "departureTime": "2026-12-10T10:35:00+01:00",
            "arrivalTime": "2026-12-10T14:20:00+00:00",
        },
    },
    {
        **_stay("ESC-D1", "Hôtel Terrou-Bi", "Dakar", "2026-12-10", "2026-12-17"),
        "checkinTime": "2026-12-10T15:00:00+00:00",  # Dakar is on UTC
        "checkoutTime": "2026-12-17T11:00:00+00:00",
    },
]
"""A trip to Dakar for the border card's exchange rate (S049b): the CFA franc."""

DAY_ONLY_FLIGHT: dict[str, Any] = {
    "@type": "FlightReservation",
    "reservationNumber": "ESC-AF1",
    "reservedTicket": {"@type": "Ticket", "ticketToken": "aztecCode:M1DOE/JANE ESC-AF1"},
    "reservationFor": {
        "@type": "Flight",
        "flightNumber": "719",
        "airline": {"@type": "Airline", "iataCode": "AF", "name": "Air France"},
        "departureAirport": {"@type": "Airport", "iataCode": "DSS", "name": "Dakar Blaise Diagne"},
        "arrivalAirport": {
            "@type": "Airport",
            "iataCode": "CDG",
            "name": "Paris Charles de Gaulle",
        },
        "departureDay": "2026-12-17",
    },
}
"""The way back from Dakar as KDE Itinerary keeps a boarding pass it scanned on its own:
the day, no time (S080)."""

UNDATED_TABLE: dict[str, Any] = {
    "@type": "FoodEstablishmentReservation",
    "reservationNumber": "ESC-T9",
    "reservationFor": {"@type": "FoodEstablishment", "name": "Chez Lulu"},
}
"""A table booked with no date Escale could read (S080)."""


DST_TRIP: list[dict[str, Any]] = [
    {
        "@type": "LodgingReservation",
        "reservationNumber": "ESC-P1",
        "reservationFor": {
            "@type": "LodgingBusiness",
            "name": "Hôtel du Nord",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "102 Quai de Jemmapes",
                "addressLocality": "Paris",
                "addressCountry": "FR",
            },
        },
        "checkinTime": "2026-10-24T15:00:00+02:00",
        "checkoutTime": "2026-10-27T11:00:00+01:00",
    },
    {
        "@type": "EventReservation",
        "reservationNumber": "ESC-P2",
        "reservationFor": {
            "@type": "Event",
            "name": "Musée d'Orsay",
            "startDate": "2026-10-25T10:00:00+01:00",
            "location": {
                "@type": "Place",
                "name": "Musée d'Orsay",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": "Paris",
                    "addressCountry": "FR",
                },
            },
        },
    },
]
"""A weekend in Paris across the end of summer time (S050)."""

RAIL_CARD: dict[str, Any] = {
    "@type": "ProgramMembership",
    "programName": "Carte Avantage Jeune",
    "membershipNumber": "29090100112345678",
    "member": {"@type": "Person", "name": "Jane Doe"},
    "validFrom": "2026-03-15T00:00:00+01:00",
    "validUntil": "2027-03-14T23:59:59+01:00",
    "token": "qrCode:CAJ-29090100112345678-JANE-DOE",
}
"""A synthetic rail card (S055a); the number and code mean nothing."""
MUSEUM_PASS: dict[str, Any] = {
    "formatVersion": 1,
    "passTypeIdentifier": "pass.org.example.museum",
    "serialNumber": "M-2026-0042",
    "organizationName": "Musée d'Orsay",
    "description": "Annual pass",
    "expirationDate": "2027-06-30T23:59:59+02:00",
    "barcodes": [{"format": "PKBarcodeFormatQR", "message": "DEMO-MUSEUM-0042"}],
    "generic": {"primaryFields": [{"key": "member", "label": "Member", "value": "Jane Doe"}]},
}
"""A synthetic wallet pass with no trip (S055c), as a .pkpass's pass.json."""
SHARED_GEO = "Tate Modern\ngeo:51.5076,-0.0994?q=51.5076,-0.0994(Tate Modern)"
"""A place shared from CoMaps (S075b): coordinates, no network; approximate."""
SHARED_TEXT = "Hôtel du Nord\n102 Quai de Jemmapes, 75010 Paris\nhttps://maps.app.goo.gl/AbCdEf123"
"""A place as shared from a maps app (S019); the link is a made-up one."""
CARDS: tuple[dict[str, Any], ...] = (
    RAIL_CARD,
    {
        "@type": "ProgramMembership",
        "programName": "Interrail Global Pass",
        "membershipNumber": "IR-4471-0093",
        "member": {"@type": "Person", "name": "Jane Doe"},
        "validUntil": "2026-12-31T23:59:59+01:00",
    },
    {
        "@type": "ProgramMembership",
        "programName": "Railcard 16-25",
        "membershipNumber": "RC 8120 5543",
        "member": {"@type": "Person", "name": "Jane Doe"},
        "validUntil": "2025-06-30T23:59:59+01:00",
    },
)


def _updatable_pass(folder: Path) -> tuple[Document, list[Any], Path]:
    """The demo flight and its boarding pass, one its issuer can update (S045a)."""
    kind, serial = "pass.org.example.air", "DEMO1"
    path = folder / "boarding.pkpass"
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": kind,
        "serialNumber": serial,
        "webServiceURL": "https://passes.example.org/",
        "authenticationToken": "demo-token-0123456789",
        "organizationName": "Example Air",
    }
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pass.json", json.dumps(content))
    pass_id = pass_document_id(kind, serial)
    flight = [r for r in [reservation_from_jsonld(FLIGHT, (pass_id,))] if r]
    return Document(pass_id, "boarding.pkpass", MIME_TYPE), flight, path


def _offline(url: str, headers: dict[str, str]) -> Any:
    """No issuer is asked in the demo (S045a)."""
    raise OSError("the demo asks no issuer")


ROUTES: dict[str, list[dict[str, Any]] | None] = {
    "/import-found": [SAMPLE],
    "/import-nothing": [],
    "/import-outing": [MORE_TRIPS[0]],  # a concert on its own: a new outing (#136)
    "/import-update": [FLIGHT],  # S079: the flight Escale has, now with its ticket
    "/import-updated": [FLIGHT],
    "/import-phone": None,
    "/trip": None,
    "/ticket": None,
    "/trip-jump": None,
    "/trip-detail": None,
    "/event-documents": None,
    "/trip-live": None,
    "/trip-from-home": None,
    "/trip-between": None,
    "/trip-from-home-off": None,
    "/timetable-offer": None,
    "/trip-timetable": None,
    "/trip-real-times": None,
    "/batch": None,
    "/batch-ticket": None,
    "/batch-ticket-next": None,
    "/batch-detail": None,
    "/batch-delete": None,
    "/trip-real-times-detail": None,
    "/departures": None,
    "/shared-paste": None,
    "/shared-found": None,
    "/shared-for-booking": None,
    "/shared-bookings": None,
    "/trip-delayed": None,
    "/trip-cancelled-live": None,
    "/flight-detail": None,
    "/flight-misleading": None,
    "/trip-misleading": None,
    "/flight-editor": None,
    "/flight-editor-date": None,
    "/flight-pass-updates": None,
    "/flight-pass-changed": None,
    "/trip-pass-changed": None,
    "/add-manually": None,
    "/new-stay": None,
    "/bus-editor": None,
    "/train-editor": None,
    "/event-editor": None,
    "/event-editor-travellers": None,
    "/new-restaurant": None,
    "/new-restaurant-travellers": None,
    "/stay-complete": None,
    "/stays-nearby": None,
    "/event-osm": None,
    "/event-find": None,
    "/event-find-candidates": None,
    "/event-find-filled": None,
    "/trip-cancelled": None,
    "/connections": None,
    "/connections-off": None,
    "/connection-picked": None,
    "/connection-used": None,
    "/trip-later": None,
    "/trip-car": None,
    "/trip-new-train": None,
    "/look-up": None,
    "/trip-rename": None,
    "/trip-split": None,
    "/trip-move": None,
    "/trip-delete": None,
    "/statistics-year": None,
    "/booking-delete": None,
    "/trip-dst": None,
    "/trip-dakar": None,
    "/trip-day-only": None,
    "/trips-undated": None,
    "/undated-list": None,
    "/undated-detail": None,
    "/scan-detail": None,
    "/scan-camera": None,
    "/scan-refused": None,
    "/scan-new-event": None,
    "/trip-border": None,
    "/trip-weather": None,
    "/trip-stay": None,
    "/preferences-weather": None,
    "/welcome": None,
    "/watched-ticket": None,
    "/preferences-watched": None,
    "/new-outing": None,
    "/outing-planned": None,
    "/new-trip": None,
    "/trip-planned": None,
    "/trip-planned-empty": None,
    "/my-trips-planned": None,
    "/new-ferry": None,
    "/new-flight": None,
    "/new-bus-attached": None,
    "/stay-detail": None,
    "/stay-editor": None,
    "/stay-editor-country": None,
    "/stay-editor-country-known": None,
    "/stay-editor-country-unknown": None,
    "/preferences": None,
    "/import-card": [RAIL_CARD],
    "/import-wallet": [],
    "/passes": None,
    "/pass": None,
    "/preferences-refused": None,
    "/preferences-connected": None,
    "/preferences-caldav": None,
    "/preferences-sync-failed": None,
    "/preferences-phone": None,
    "/preferences-home": None,
    "/preferences-home-found": None,
    "/preferences-home-set": None,
    "/about": None,
    "/changed-elsewhere": None,
    "/document-not-here": None,
    "/my-trips": None,
    "/import-itinerary": [],
    "/my-trips-opened": None,
    "/my-trips-outing": None,
    "/my-trips-outing-past": None,
    "/my-trips-outing-event": None,
    "/my-trips-inbox": None,
    "/inbox-sheet": None,
    "/inbox-remove": None,
    "/inbox-phone": None,
    "/inbox-kept": None,
    "/inbox-read": None,
    "/read-nothing": None,
}
"""Demo route -> what the extractor returns (``None``: no import sheet).

``/trip`` shows the synthetic London trip in "Current", 40 minutes before it starts;
``/ticket`` opens its first train's ticket; ``/flight-detail`` opens a flight's detail,
``/flight-misleading`` a flight to Beauvais's, warned about, ``/trip-misleading`` its card
(S084),
``/stay-detail`` the hotel's,
``/stay-editor`` its editor (``/stay-editor-country`` with "Se" typed in its
country, S097; ``/stay-editor-country-known`` with "Deutschland" and
``/stay-editor-country-unknown`` with "Atlantis", S102), ``/flight-editor`` the flight's (S029a) and
``/flight-editor-date`` with its departure's date picker open; ``/flight-pass-updates``
the flight's detail, its boarding pass followed for newer versions (S045a);
``/trip-pass-changed`` the flight's card after a newer pass moved its gate and time,
``/flight-pass-changed`` its detail (S045b); ``/add-manually`` the
kinds of booking to add by hand, ``/new-stay`` the editor of a new stay (S018);
``/train-editor`` the first train's editor (S012); ``/event-editor`` the museum's
editor (``/event-editor-travellers`` scrolled to its travellers),
``/new-restaurant`` a new table's (S031a), with "ja" typed in its travellers
(``/new-restaurant-travellers``, S073); ``/trip-cancelled`` the trip with
its first train cancelled, ``/trip-later`` the trip an hour after that train arrived
(S010c); ``/trip-car`` the trip with a rental car (S031b); ``/trip-new-train`` a new
train's editor opened from the London trip, on its first day (S067); ``/trip-rename``
the window that renames it (S036a); ``/trip-split`` the window that splits it (S036b);
``/trip-move`` the hotel's "Move to Another Trip" window (S036c); ``/trip-delete``
the confirmation that deletes the trip (S036d); ``/statistics-year`` the Statistics tab, the
London trip's year (S037); ``/booking-delete`` the confirmation that deletes the
first train (S036e); ``/trip-dst`` a weekend in Paris when the clocks go back (S050);
``/trip-dakar`` a flight to Dakar, with the CFA franc's rate on the border card (S049b);
``/trip-stay`` the London trip on its second morning, the hotel checked in (S072);
``/trip-weather`` the London trip with the weather source on (S051, a made-up
forecast), ``/preferences-weather`` its preferences with how the weather last went;
``/welcome`` the first launch's welcome page (S059); ``/watched-ticket`` the toast
of a ticket saved in the watched folder (S053), ``/preferences-watched`` the preferences
scrolled to it; ``/trip-border`` the London trip
with its stations' countries, so the border cards show
(S049a);
``/new-outing`` the "New outing" window, ``/outing-planned`` the outing "Birthday" it
made, with a dinner booked since (S033); ``/new-trip`` the "New trip" window,
``/trip-planned`` the trip "Scotland" it made, with a stay booked since (S074),
``/trip-planned-empty`` the same before any booking, ``/my-trips-planned`` its card;
``/shared-for-booking`` a place shared from CoMaps during the London trip, which
can be given to a booking, ``/shared-bookings`` the bookings it can be given to (S075b);
``/stay-complete`` the hotel's candidates in OpenStreetMap (S023a);
``/event-osm`` the concert's detail with OpenStreetMap on, ``/event-find`` a new
event's editor with its venue typed, ``/event-find-candidates`` the places found for
it, ``/event-find-filled`` the editor once one is picked (S075a); ``/stays-nearby``
the places to stay near London (S023b); ``/bus-editor`` a coach trip's editor,
``/new-ferry`` a new ferry crossing's (S030);
``/new-bus-attached`` a new coach trip's, keeping the file of an import that found
nothing (S064);
``/preferences*`` the preferences, empty, after a refused
password, and connected to a fake Nextcloud (S006b), after a sync that failed
(``/preferences-sync-failed``, S066); ``/about`` About Escale (S070);
``/changed-elsewhere`` the trip with
the toast of a change that gave way to one made on another device (S008c);
``/document-not-here`` the hotel's detail, offline, after "Booking document" was clicked
for a document not on the device (S009b); ``/my-trips`` "My trips" with the London trip,
a flight, an outing and past trips, ``/my-trips-opened`` the London trip opened from it,
``/my-trips-outing`` the concert's outing (``-past`` a month after it, ``-event`` the
concert's detail, S103)
(S035); ``/import-itinerary`` the confirmation of a KDE Itinerary export (S028).
"""


def demo_forecast(url: str, headers: dict[str, str]) -> dict[str, Any]:
    """A made-up Locationforecast answer around the London trip (S051): nothing is asked."""
    start = datetime.fromisoformat("2026-07-07T00:00:00+00:00")
    series = []
    for h in range(9 * 24):
        at = start + timedelta(hours=h)
        warm = 14 + 8 * max(0.0, 1 - abs(at.hour - 14) / 9)
        code = "partlycloudy_day" if at.day % 2 else "lightrain"
        series.append(
            {
                "time": at.isoformat(),
                "data": {
                    "instant": {"details": {"air_temperature": round(warm, 1)}},
                    "next_1_hours": {"summary": {"symbol_code": code}},
                },
            }
        )
    return {"properties": {"timeseries": series}}


async def _scroll_dialog_down(page: ft.Page, to: str | None = None) -> None:
    """The open dialog's scrolling list, to its end or to the control keyed ``to`` (for
    a screenshot)."""
    for _ in range(3):  # until a sheet has its height
        await asyncio.sleep(0.5)
        for found in walk(getattr(page, "_dialogs", None)):
            if isinstance(found, ft.Column) and found.scroll is not None:
                if to is None:
                    await found.scroll_to(offset=-1, duration=0)
                else:
                    await found.scroll_to(scroll_key=to, duration=0)


def demo_export(path: Path) -> Path:
    """A KDE Itinerary export (S028): two stays and their PDFs, a pass and settings."""
    with zipfile.ZipFile(path, "w") as z:
        for n, element in enumerate(MORE_TRIPS[2:4]):
            content = f"%PDF-1.4 demo {n}".encode()
            doc_id = hashlib.sha256(content).hexdigest()
            z.writestr(f"reservations/{n}.json", json.dumps({**element, "subjectOf": [doc_id]}))
            meta = {"@type": "DigitalDocument", "name": f"booking-{n}.pdf"}
            z.writestr(f"documents/{doc_id}/meta.json", json.dumps(meta))
            z.writestr(f"documents/{doc_id}/booking-{n}.pdf", content)
        z.writestr("passes/pass.org.example.rail/QUJD.pkpass", b"demo")
        z.writestr("custom/org.kde.itinerary/settings/settings.ini", b"[General]")
    return path


def enabled() -> bool:
    return os.environ.get("ESCALE_DEMO") == "1"


async def _demo_look_up(number: str, day: Any, station: Any, bus: bool = False) -> Any:
    """S091 for the screenshots: the first train of the London trip, by its number."""
    from escale_core.transitous import Call, Found, Stop

    def at(hhmm: str, zone: str) -> datetime:
        offset = "+02:00" if zone == "Europe/Paris" else "+01:00"
        return datetime.fromisoformat(f"{day.isoformat()}T{hhmm}:00{offset}")

    later = (
        (
            Call("Lille Europe", Stop(at("09:03", "Europe/Paris"), None, "44"), "Europe/Paris"),
            50.6392,
            3.0755,
        ),
        (
            Call("Calais-Fréthun", Stop(at("09:33", "Europe/Paris"), None, None), "Europe/Paris"),
            50.9013,
            1.8113,
        ),
        (
            Call(
                "London St Pancras", Stop(at("09:30", "Europe/London"), None, "5"), "Europe/London"
            ),
            51.5319,
            -0.1263,
        ),
    )
    return Found(Stop(at("08:01", "Europe/Paris"), None, "4", "Europe/Paris"), later)


class DemoLive:
    """Transitous for the screenshots: every train found, on time (S038); the first one
    15 min late from platform 7 (``late``) or cancelled (``cancelled``) (S040b)."""

    def __init__(self, late: bool = False, cancelled: bool = False, moved: bool = False) -> None:
        self.late, self.cancelled = late, cancelled
        self.moved = moved
        """S090: the first train's timetable says 4 minutes later than its booking."""

    look_up = staticmethod(_demo_look_up)  # S091

    async def live(self, r: Any) -> Live:
        from escale_core.transitous import Call, Stop, trackable

        if not trackable(r) or r.departure is None or r.arrival is None:
            return Live(False, "not covered")
        leaves, arrives = r.departure.time, r.arrival.time
        first = r.reference == "ESC-T1"
        if first and self.cancelled:
            return Live(True, cancelled=True, real_time=True)
        delay = timedelta(minutes=15) if first and self.late else timedelta(0)
        stops: tuple[Call, ...] = ()
        if first and leaves is not None:  # S085: the stops between, synthetic
            lille, calais = leaves + timedelta(minutes=62), leaves + timedelta(minutes=92)
            stops = (
                Call("Lille Europe", Stop(lille, lille + delay, "44"), "Europe/Paris"),
                Call(
                    "Calais-Fréthun",
                    Stop(calais, calais + delay + timedelta(minutes=4), None),
                    "Europe/Paris",
                ),
            )
        if first and self.moved and leaves is not None and arrives is not None:
            leaves, arrives = leaves + timedelta(minutes=4), arrives + timedelta(minutes=4)
        return Live(
            True,
            departure=Stop(leaves, leaves + delay if leaves else None, "7" if delay else "4"),
            arrival=Stop(arrives, arrives + delay if arrives else None, None),
            real_time=True,
            stops=stops,
        )


SCOTLAND_STAY = {
    "@type": "LodgingReservation",
    "reservationNumber": "OTR-2218",
    "checkinTime": "2026-12-08T15:00:00+00:00",
    "checkoutTime": "2026-12-10T11:00:00+00:00",
    "reservationFor": {
        "@type": "LodgingBusiness",
        "name": "Old Town Rooms",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "12 Cockburn Street",
            "addressLocality": "Edinburgh",
            "addressCountry": "GB",
        },
    },
}
"""A made-up stay that joins the planned trip "Scotland" (S074)."""


BARCODE_ROUTES = ("/barcode-add", "/barcode-choose", "/barcode-added")
"""S026a: "Add barcode…" on a train's detail, two codes to choose from, one added."""
SCAN_ROUTES = ("/scan-detail", "/scan-camera", "/scan-refused", "/scan-new-event")
"""S026b, as on a phone: "Scan barcode" on a train's detail, the camera's sheet, the
camera refused, and a new event whose QR code was scanned."""


CONNECTION_ROUTES = ("/connections", "/connections-off", "/connection-picked", "/connection-used")
"""S042a: the other connections for the cancelled first train; live trains off. S042b:
one picked, then put in the trip."""


def _ride(name: str, origin: str, leaves: str, destination: str, arrives: str) -> Ride:
    return Ride(
        "train",
        name,
        Stop(origin, datetime.fromisoformat(leaves)),
        Stop(destination, datetime.fromisoformat(arrives)),
    )


class DemoBoard:
    """Made-up departures from Paris Gare du Nord for the screenshots (S086)."""

    async def departures(self, query: BoardQuery) -> list[Departure]:
        rows = [
            ("IC 9014", "London St Pancras", 0, 0, "4", False),
            ("TER 847203", "Lille Flandres", 6, 0, "11", False),
            ("RER B", "Aéroport CDG 2", 8, 3, "42", False),
            ("TGV 7031", "Lille Europe", 15, 0, "6", False),
            ("TER 847105", "Amiens", 22, 0, "17", True),
            ("ES 9016", "London St Pancras", 72, 0, "3", False),
        ]
        start = query.after
        return [
            Departure(
                line,
                direction,
                start + timedelta(minutes=at),
                start + timedelta(minutes=at + late),
                platform,
                cancelled,
            )
            for line, direction, at, late, platform, cancelled in rows
        ]


class DemoAddresses:
    """Addresses for "10 rue de Rivoli, Paris" without asking Transitous (S043c)."""

    async def find(self, text: str) -> list[HomePlace]:
        return [
            HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602),
            HomePlace("107 Rue de Rivoli, Paris", 48.8632, 2.3330),
            HomePlace("10 Rue de Rivoli, Lyon", 45.7640, 4.8357),
        ]


class DemoPlanner:
    """Made-up journeys from Paris to London for the screenshots (S042a)."""

    async def plan(self, query: Query) -> list[Journey]:
        if "local" in query.modes:  # S043d: from home by the metro, or back
            start = query.after - timedelta(minutes=22) if query.arrive_by else query.after
            start += timedelta(minutes=0 if query.arrive_by else 6)
            walk, ride = start + timedelta(minutes=5), start + timedelta(minutes=14)
            return [
                Journey(
                    (
                        Ride("walk", "", Stop("START", start), Stop("Châtelet", walk)),
                        Ride(
                            "local", "4", Stop("Châtelet", walk), Stop("Nord", ride), kind="metro"
                        ),
                        Ride(
                            "walk", "", Stop("Nord", ride), Stop("END", ride + timedelta(minutes=3))
                        ),
                    )
                )
            ]
        nord, pancras, lille = "Paris Gare du Nord", "London St Pancras", "Lille Europe"
        return [
            Journey(
                (
                    _ride(
                        "ES 9016", nord, "2026-07-08T09:13+02:00", pancras, "2026-07-08T10:30+01:00"
                    ),
                )
            ),
            Journey(
                (
                    _ride(
                        "TGV 7031", nord, "2026-07-08T09:16+02:00", lille, "2026-07-08T10:20+02:00"
                    ),
                    _ride(
                        "ES 9112",
                        lille,
                        "2026-07-08T10:35+02:00",
                        pancras,
                        "2026-07-08T11:06+01:00",
                    ),
                )
            ),
            Journey(
                (
                    _ride(
                        "ES 9020", nord, "2026-07-08T10:13+02:00", pancras, "2026-07-08T11:31+01:00"
                    ),
                )
            ),
            Journey(
                (
                    _ride(
                        "ES 9024", nord, "2026-07-08T12:13+02:00", pancras, "2026-07-08T13:30+01:00"
                    ),
                )
            ),
        ]


class DemoReminders:
    """Departure reminders planned nowhere: the screenshots only show the switch (S041d)."""

    async def plan(self, reminders: Any, tickets: Any = ()) -> None:
        return None


class DemoBarcodes:
    """Codes "found" in the chosen file, without zxing-cpp (S026a)."""

    complete = True

    def __init__(self, route: str) -> None:
        self.route = route

    def read(self, path: Path) -> list[Found]:
        qr = Found("qr", b"ESCALE-DEMO-IC9014-JANE-DOE", "ESCALE-DEMO-IC9014-JANE-DOE")
        if self.route == "/barcode-choose":
            return [qr, Found("code128", b"8542117690330", "8542117690330")]
        return [qr]


async def run(page: ft.Page) -> None:
    """Mount the shell and open the sheet that ``page.route`` names."""
    preferences.SCROLL_KEYS = True  # its screenshots scroll to a group
    elements = ROUTES.get(page.route.rstrip("/"))
    ticket = Path(tempfile.mkdtemp(prefix="escale-demo-")) / "ticket.pdf"
    ticket.write_bytes(b"%PDF-1.4 demo")

    async def choose_file() -> Path | None:
        if page.route.rstrip("/") == "/import-itinerary":
            return demo_export(ticket.parent / "export.itinerary")
        if page.route.rstrip("/") == "/import-wallet":  # S055c: a pass with no trip
            wallet = ticket.parent / "museum.pkpass"
            with zipfile.ZipFile(wallet, "w") as z:
                z.writestr("pass.json", json.dumps(MUSEUM_PASS))
            return wallet
        return ticket

    route = page.route.rstrip("/")
    store = InMemoryReservationStore()
    clock = None
    renewed: tuple[Any, Any, Path] | None = None  # S045b: a newer pass, its changes
    trip_routes = (
        "/trip",
        "/ticket",
        "/trip-jump",
        "/trip-detail",
        "/event-documents",
        "/trip-live",
        "/trip-from-home",
        "/trip-from-home-off",
        "/trip-between",
        "/timetable-offer",
        "/trip-timetable",
        "/departures",
        "/trip-delayed",
        "/trip-cancelled-live",
        "/stay-detail",
        "/stay-editor",
        "/stay-editor-country",
        "/stay-editor-country-known",
        "/stay-editor-country-unknown",
        "/train-editor",
        "/event-editor",
        "/stay-complete",
        "/stays-nearby",
        "/event-osm",
        "/shared-for-booking",
        "/shared-bookings",
        "/changed-elsewhere",
        "/document-not-here",
        "/my-trips",
        "/my-trips-opened",
        "/my-trips-outing",
        "/my-trips-outing-past",
        "/my-trips-outing-event",
        "/my-trips-inbox",
        "/trips-undated",
        "/undated-list",
        "/undated-detail",
        "/inbox-sheet",
        "/inbox-remove",
        "/trip-cancelled",
        *CONNECTION_ROUTES,
        "/trip-later",
        "/trip-real-times",
        "/trip-real-times-detail",
        "/batch",
        "/batch-ticket",
        "/batch-ticket-next",
        "/batch-detail",
        "/batch-delete",
        "/trip-car",
        "/trip-new-train",
        "/look-up",
        "/trip-rename",
        "/trip-split",
        "/trip-move",
        "/trip-delete",
        "/statistics-year",
        "/booking-delete",
        "/trip-border",
        "/trip-weather",
        "/event-editor-travellers",
        "/preferences-weather",
        "/trip-stay",
        "/new-restaurant-travellers",
        "/passes",
        "/pass",
        *BARCODE_ROUTES,
        *SCAN_ROUTES,
    )
    if route in trip_routes:
        elements = list(LONDON_TRIP_FULL)
        if route.startswith("/batch"):  # S005a: two tickets on the first train
            head, seats = elements[0], ("41", "42")
            elements[0:1] = [
                {
                    **head,
                    "reservationNumber": f"ESC-T1-{n + 1}",
                    "underName": person,
                    "reservedTicket": {
                        **head["reservedTicket"],
                        "ticketedSeat": {"@type": "Seat", "seatSection": "12", "seatNumber": seat},
                        "ticketToken": f"qrCode:ESCALE-DEMO-IC9014-{n + 1}",
                    },
                }
                for n, (person, seat) in enumerate(zip(_TRAVELLERS, seats, strict=True))
            ]
        if route in (*BARCODE_ROUTES, *SCAN_ROUTES):  # S026a: the first train, no code
            kept = {k: v for k, v in elements[0]["reservedTicket"].items() if k != "ticketToken"}
            elements[0] = {**elements[0], "reservedTicket": kept}
        if route in ("/trip-cancelled", *CONNECTION_ROUTES):
            elements[0] = {
                **elements[0],
                "reservationStatus": "http://schema.org/ReservationCancelled",
                "potentialAction": {"@type": "UpdateAction", "target": DEMO_MANAGE},
            }
        if route == "/trip-car":
            elements.append(RENTAL_CAR)
        if route in ("/trips-undated", "/undated-list", "/undated-detail"):  # S080
            elements.append(UNDATED_TABLE)
        if route in (
            "/statistics-year",
            "/trip-border",
            "/trip-weather",
            "/preferences-weather",
            "/trip-from-home",  # S043d: the stations' points
            "/trip-from-home-off",
            "/trip-between",
        ):
            elements = with_geo(elements)
        if route == "/trip-between":  # S043e: the hotel's and the venues' points too
            elements = with_venues(elements)
        found = [reservation_from_jsonld(e, ("demo",)) for e in elements]
        await store.add(Document("demo", "ticket.pdf", "application/pdf"), [r for r in found if r])
        if route.startswith("/my-trips") or route in (
            "/trip-move",
            "/statistics-year",
            "/inbox-sheet",
            "/inbox-remove",
        ):
            others = [*MORE_TRIPS, FLIGHT]
            if route.startswith("/my-trips-outing"):  # S103: the concert with its ticket
                code = {"@type": "Ticket", "ticketToken": "qrCode:QX7RTB-1"}
                others[0] = {**MORE_TRIPS[0], "reservedTicket": code}
            more = [reservation_from_jsonld(e, ()) for e in with_geo(others)]
            await store.add(Document("more", "more.pdf", "application/pdf"), [r for r in more if r])
        # 40 minutes before the first train leaves; "later": an hour after it arrived.
        start = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["departureTime"])
        if route in ("/trip-later", "/trip-real-times", "/trip-real-times-detail"):
            start = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["arrivalTime"])
            start += timedelta(minutes=100)
        clock = lambda: start - timedelta(minutes=40)  # noqa: E731
        if route == "/my-trips-outing-past":  # S103: a month after the concert
            concert = datetime.fromisoformat(MORE_TRIPS[0]["reservationFor"]["startDate"])
            clock = lambda: concert + timedelta(days=30)  # noqa: E731
        if route == "/trip-stay":  # S072: during the stay, before the Tate Modern
            during = datetime.fromisoformat("2026-07-09T09:00:00+01:00")
            clock = lambda: during  # noqa: E731
    elif route in ("/trip-dakar", "/trip-day-only"):  # S049b; S080: the way back by day
        back = [DAY_ONLY_FLIGHT] if route == "/trip-day-only" else []
        found = [reservation_from_jsonld(e, ("demo",)) for e in [*DAKAR_TRIP, *back]]
        await store.add(Document("demo", "ticket.pdf", "application/pdf"), [r for r in found if r])
        leaves = datetime.fromisoformat("2026-12-10T08:00:00+01:00")
        clock = lambda: leaves  # noqa: E731
    elif route == "/trip-dst":
        found = [reservation_from_jsonld(e, ("demo",)) for e in DST_TRIP]
        await store.add(Document("demo", "ticket.pdf", "application/pdf"), [r for r in found if r])
        arrives = datetime.fromisoformat("2026-10-24T09:00:00+02:00")
        clock = lambda: arrives  # noqa: E731
    elif route in ("/new-outing", "/outing-planned"):
        today = datetime.fromisoformat("2027-03-01T09:00:00+01:00")
        clock = lambda: today  # noqa: E731
        if route == "/outing-planned":
            from zoneinfo import ZoneInfo

            from escale_core.outings import create_outing

            paris = ZoneInfo("Europe/Paris")
            await create_outing(store, "Birthday", today.date().replace(day=12), paris)
            dinner = reservation_from_jsonld(MORE_TRIPS[1], ())
            if dinner is not None:
                late = dict(dinner.raw)
                late["startTime"] = "2027-03-12T20:00:00+01:00"
                moved = reservation_from_jsonld(late, ())
                await store.add(None, [moved] if moved else [])
    elif route in ("/new-trip", "/trip-planned", "/trip-planned-empty", "/my-trips-planned"):
        today = datetime.fromisoformat("2026-12-03T09:00:00+00:00")
        clock = lambda: today  # noqa: E731
        if route != "/new-trip":
            from datetime import date
            from zoneinfo import ZoneInfo

            from escale_core.outings import create_trip

            london = ZoneInfo("Europe/London")
            await create_trip(store, "Scotland", date(2026, 12, 7), date(2026, 12, 12), london)
            if route == "/trip-planned":
                stay = reservation_from_jsonld(SCOTLAND_STAY, ())
                await store.add(None, [stay] if stay else [])
    elif route == "/bus-editor":
        [bus] = [r for r in [reservation_from_jsonld(BUS, ("demo",))] if r]
        await store.add(Document("demo", "coach.pdf", "application/pdf"), [bus])
        leaves = datetime.fromisoformat(BUS["reservationFor"]["departureTime"])
        clock = lambda: leaves - timedelta(hours=2)  # noqa: E731
    elif route == "/flight-pass-updates":  # S045a: an updatable boarding pass
        await store.add(*_updatable_pass(ticket.parent))
        leaves = datetime.fromisoformat(FLIGHT["reservationFor"]["departureTime"])
        clock = lambda: leaves - timedelta(hours=2)  # noqa: E731
    elif route in ("/flight-pass-changed", "/trip-pass-changed"):  # S045b
        document, [before], path = _updatable_pass(ticket.parent)
        moved = json.loads(json.dumps(FLIGHT))
        moved["reservationFor"].update(
            departureGate="K40", departureTime="2026-09-14T10:40:00+02:00"
        )
        [after] = [r for r in [reservation_from_jsonld(moved, before.subject_of)] if r]
        await store.add(document, [after], path)
        before = (
            reservation_from_jsonld(
                dict(FLIGHT, reservationFor=dict(FLIGHT["reservationFor"], departureGate="K32")),
                before.subject_of,
            )
            or before
        )
        renewed = (before, after, path)
        leaves = datetime.fromisoformat(FLIGHT["reservationFor"]["departureTime"])
        clock = lambda: leaves - timedelta(hours=2)  # noqa: E731
    elif route in ("/flight-misleading", "/trip-misleading"):  # S084
        [flight] = [r for r in [reservation_from_jsonld(TO_BEAUVAIS, ("demo",))] if r]
        await store.add(None, [flight])
        leaves = datetime.fromisoformat(TO_BEAUVAIS["reservationFor"]["departureTime"])
        clock = lambda: leaves - timedelta(hours=4)  # noqa: E731
    elif route in ("/flight-detail", "/flight-editor", "/flight-editor-date"):
        [flight] = [r for r in [reservation_from_jsonld(FLIGHT, ("demo",))] if r]
        await store.add(Document("demo", "boarding-pass.pdf", "application/pdf"), [flight])
        leaves = datetime.fromisoformat(FLIGHT["reservationFor"]["departureTime"])
        clock = lambda: leaves - timedelta(hours=2)  # noqa: E731
    server = FakeNextcloud(["Personal", "Work"], password_ok=route != "/preferences-refused")
    settings = SettingsFile(ticket.parent / "settings.json")
    sources = NetworkSources(settings)
    if route != "/welcome":
        settings.save_option(WELCOMED, True)  # only "/welcome" shows the first launch
    settings.save_home_country("FR")  # S087: Jane Doe lives in France, whatever the machine
    if route == "/watched-ticket":  # S053: a ticket just saved in the watched folder
        downloads = ticket.parent / "Downloads"
        downloads.mkdir()
        (downloads / "boarding-pass.pdf").write_bytes(b"%PDF-1.4 demo")
        settings.save_watched(WatchedFolder(True, str(downloads), 1.0))
    if route in (
        "/stay-complete",
        "/stays-nearby",
        "/event-osm",
        "/event-find",
        "/event-find-candidates",
        "/event-find-filled",
    ):
        sources.set(OSM_PLACES, True)
    if route in ("/trip-weather", "/preferences-weather"):
        sources.set(WEATHER, True)
    if route == "/flight-pass-updates":
        sources.set(PASS_UPDATES, True)
    if route in ("/trip-real-times", "/trip-real-times-detail"):  # S093: kept, 50 min late
        from escale_core.transitous import Stop
        from escale_core.transitous import kept as kept_of

        first = LONDON_TRIP[0]["reservationFor"]
        left = datetime.fromisoformat(first["departureTime"])
        came = datetime.fromisoformat(first["arrivalTime"])
        fifty = timedelta(minutes=50)
        was = Live(
            True,
            departure=Stop(left, left + fifty, "4"),
            arrival=Stop(came, came + fifty, None),
        )
        settings.save_real_times({"ESC-T1": kept_of(was)})
    if route in (
        "/trip-live",
        "/departures",
        "/trip-delayed",
        "/trip-cancelled-live",
        "/timetable-offer",
        "/trip-timetable",
        "/look-up",
        "/preferences-home-found",  # S043c
        "/trip-from-home",  # S043d
        "/trip-between",  # S043e
    ) or (route in CONNECTION_ROUTES and route != "/connections-off"):
        # S038, S040b, S042a
        sources.set(TRANSIT_LIVE, True)
    caldav_server = FakeNextcloud(["Personal", "Work"], nextcloud=True, has_files=False)
    account = Account(
        settings,
        MemoryPasswords(lasting=True),
        lambda url, login, password: (
            FakeNextcloud(nextcloud=False) if route == "/preferences-caldav" else server
        ),
        caldav_for=lambda url, login, password: caldav_server,  # S095a
    )
    connected = (
        "/preferences-refused",
        "/preferences-connected",
        "/preferences-caldav",
        "/preferences-sync-failed",
        "/preferences-phone",
        "/preferences-home",
        "/preferences-home-found",
        "/preferences-home-set",
    )
    if route in (*connected, "/document-not-here"):
        await account.connect("cloud.example.org", "jane", "demo-app-password")
    if account.calendars:
        await account.choose(account.calendars[0])
    book = PassBook(ticket.parent)
    if route in ("/passes", "/pass"):
        wallet_file = ticket.parent / "museum.pkpass"
        with zipfile.ZipFile(wallet_file, "w") as z:
            z.writestr("pass.json", json.dumps(MUSEUM_PASS))
        wallet = generic_pass(wallet_file)
        if wallet is not None:
            book.add(wallet)
        for element in CARDS:
            card = pass_from_jsonld(
                element, hashlib.sha256(json.dumps(element).encode()).hexdigest()
            )
            if card is not None:
                book.add(card)
    if route in ("/import-update", "/import-updated"):  # S079: stored without its ticket
        seat_only = {"@type": "Ticket", "ticketedSeat": FLIGHT["reservedTicket"]["ticketedSeat"]}
        earlier = reservation_from_jsonld({**FLIGHT, "reservedTicket": seat_only}, ())
        await store.add(None, [earlier] if earlier else [])
    importer = Importer(FakeExtractor(elements or []), store, book)
    inbox = Inbox(ticket.parent / "inbox")  # S025c: two files shared on a phone
    if route in ("/my-trips-inbox", "/inbox-sheet", "/inbox-remove"):
        server.files[f"{INBOX}/Eurostar-booking.pdf"] = b"%PDF-1.4 demo"
        server.files[f"{INBOX}/Hotel confirmation.eml"] = b"Subject: demo"
        await inbox.sync(server)
    updated = datetime.fromisoformat(FLIGHT["reservationFor"]["departureTime"])
    changes = PassChanges(None, lambda: updated - timedelta(hours=2, minutes=8))
    if renewed is not None:
        changes.renewed(*renewed)
    planner, departures = guarded_pair(
        DemoPlanner(),
        DemoBoard(),
        lambda: sources.enabled(TRANSIT_LIVE),
        clock or (lambda: datetime.now().astimezone()),
    )
    shell = Shell(
        importer=importer,
        choose_file=choose_file,
        clock=clock,
        account=account,
        documents=Documents(store, account),
        sources=sources,
        places=DemoPlaces(),
        weather=MetNorway(demo_forecast, allowed=lambda: sources.enabled(WEATHER)),
        live=DemoLive(
            late=route == "/trip-delayed",
            cancelled=route == "/trip-cancelled-live",
            moved=route in ("/timetable-offer", "/trip-timetable"),
        ),
        options=settings,
        pass_updates=PassUpdates(store, importer, lambda: sources.enabled(PASS_UPDATES), _offline),
        pass_changes=changes,
        inbox=inbox,
        barcodes=DemoBarcodes(route) if route in (*BARCODE_ROUTES, *SCAN_ROUTES) else None,
        planner=planner,
        departures=departures,
        addresses=GatedFinder(DemoAddresses(), lambda: sources.enabled(TRANSIT_LIVE)),
    )
    if route in ("/preferences-home-set", "/trip-from-home", "/trip-from-home-off"):  # S043c
        settings.save_home_place(HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602))
    shell.mount(page)
    await shell.refresh()
    if route == "/add-manually":
        shell.add_manually()
    elif route == "/new-stay":
        shell.new_booking(new_stay())
    elif route == "/new-flight":  # S029b: airports typed, their names shown
        from escale_core.flight_edit import new_flight

        shell.new_booking(new_flight())
        typed = {
            "flight_number": "AF 1080",
            "departure_airport": "CDG",
            "departure_date": "2027-03-12",
            "departure_time": "07:15",
            "arrival_airport": "LHR",
            "arrival_date": "2027-03-12",
            "arrival_time": "07:40",
        }
        for name, value in typed.items():
            field = tagged(getattr(page, "_dialogs", None), "field", name)
            field.value = value
            field.on_change(None)
    elif route == "/new-ferry":
        shell.new_booking(new_boat())
    elif route == "/new-bus-attached":
        shell.attachment = await shell.importer.preview(ticket)
        shell.new_booking(new_bus())
    elif route == "/trip-rename":
        shell._on_rename(None)  # S036a
    elif route == "/trip-split":
        shell._on_split(None)  # S036b
    elif route == "/trip-move" and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[1])  # the hotel
        shell._on_move(None)  # S036c
    elif route == "/trip-delete":
        shell._on_delete(None)  # S036d
    elif route in CONNECTION_ROUTES and shell.trip is not None:  # S042a, S042b
        await shell.find_connections(shell.trip.reservations[0])
        if route in ("/connection-picked", "/connection-used"):
            sheet = getattr(page, "_dialogs", None)
            first = next(c for c in walk(sheet) if isinstance(c.data, dict) and "journey" in c.data)
            first.on_click(None)
        if route == "/connection-used":
            await tagged(getattr(page, "_dialogs", None), "use_connection").on_click(None)
    elif route in BARCODE_ROUTES and shell.trip is not None:  # S026a
        shell.open_detail(shell.trip.reservations[0])
        if route != "/barcode-add":
            await tagged(shell.body, "action", "Add barcode…").on_click(None)
        if route == "/barcode-added":  # the toast, held for the capture
            page.show_dialog(toast("Barcode added.", page.width, duration=60_000))
    elif route in SCAN_ROUTES and shell.trip is not None:  # S026b, as on a phone
        shell._phone = lambda: True  # type: ignore[method-assign]

        async def camera() -> bytes | None:
            if route == "/scan-refused":
                raise CameraRefused("CameraAccessDenied")
            return b"a picture"

        shell.scan = camera
        if route == "/scan-new-event":
            shell.new_booking(new_event())
            typed = {"name": "Musée des Confluences", "start_time": "10:00"}
            for name, value in typed.items():
                field = tagged(getattr(page, "_dialogs", None), "field", name)
                field.value = value
                field.on_change(None)
            await tagged(getattr(page, "_dialogs", None), "scan_barcode").on_click(None)
        else:
            shell.open_detail(shell.trip.reservations[0])
        if route == "/scan-camera":

            async def take(_: Any) -> None:
                return None

            height = getattr(page, "height", None)
            shell._show_sheet(scan_sheet(viewfinder(), take, shell._close_sheet, height))
        elif route == "/scan-refused":
            await tagged(shell.body, "action", "Scan barcode").on_click(None)
    elif route == "/trip-new-train":
        shell.new_booking(new_train())  # from the London trip: on its first day (S067)
    elif route == "/look-up":  # S091: IC 9014 by its number, then its arrivals offered
        shell.new_booking(new_train())
        editor = shell._editor
        for name, value in (("number", "IC 9014"), ("departure_name", "Paris Gare du Nord")):
            tagged(editor, "field", name).value = value
        await tagged(editor, "find", "number").on_click(None)
    elif route == "/bus-editor" and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[0])
        shell.edit()
    elif route == "/import-phone":
        shell._show_sheet(phone_sheet(shell._close_sheet))
    elif route in ("/inbox-sheet", "/inbox-remove"):  # S025c, on Linux: the files to import
        shell.select(Tab.TRIPS)
        shell._open_inbox(None)
        if route == "/inbox-remove":  # its bin asks in place
            tagged(shell._import_sheet, "inbox_remove", "Eurostar-booking.pdf").on_click(None)
    elif route == "/inbox-phone":  # S025c, on a phone: one sent, one not yet
        shared = [
            InboxItem("Eurostar-booking.pdf", None, True),
            InboxItem("Hotel confirmation.eml", None, False),
        ]
        shell._show_sheet(inbox_sheet(shared, True, None, lambda _: None, shell._close_sheet))
    elif route == "/inbox-kept":  # S025c: a shared PDF, kept for Linux
        shell._show_sheet(kept_sheet(True, shell._close_sheet))
    elif route == "/inbox-read":  # S096: the Nextcloud can read it now
        shell._show_sheet(kept_sheet(True, shell._close_sheet, None, lambda _: None))
    elif route == "/read-nothing":  # S096: the Nextcloud read nothing in it
        nothing = ExtractionResult(
            document=Document("d", "Eurostar-booking.pdf", "application/pdf"),
            error=READ_NOTHING.format(name="Eurostar-booking.pdf"),
        )
        sheet = confirmation_sheet(nothing, lambda _: None, shell._close_sheet, lambda _: None)
        shell._show_sheet(sheet)
    elif route == "/ticket" and shell.trip is not None:
        await shell.show_ticket(shell.trip.reservations[0])
    elif route == "/trip-jump":
        await shell.jump("ESC-E1")
    elif route == "/shared-paste":  # S019: the paste window, a share pasted
        shell.open_shared()
        field = tagged(getattr(page, "_dialogs", None), "field", "shared_place")
        field.value = SHARED_TEXT
    elif route == "/shared-found":  # S019: what Escale understood
        await shell.read_shared(SHARED_TEXT)
    elif route in ("/shared-for-booking", "/shared-bookings"):  # S075b
        await shell.read_shared(SHARED_GEO)
        if route == "/shared-bookings":
            tagged(getattr(page, "_dialogs", None), "action_button", "booking").on_click(None)
    elif (
        route in ("/trip-live", "/timetable-offer", "/trip-real-times-detail", "/batch-detail")
        and shell.trip is not None
    ):  # S038, S090, S093, S005a
        shell.open_detail(shell.trip.reservations[0])
    elif route in ("/batch-ticket", "/batch-ticket-next") and shell.trip is not None:
        first = shell.trip.reservations[0]  # S104: the travellers' tickets, a swipe apart
        shell._on_ticket(first)
        if route == "/batch-ticket-next" and len(shell.tickets) > 1:
            shell._on_ticket(shell.tickets[1])  # the second traveller's, as once swiped
    elif route == "/batch-delete" and shell.trip is not None:  # S005b: one, or everyone
        shell.open_detail(shell.trip.reservations[0])
        shell._on_delete_booking(None)
    elif route == "/departures" and shell.trip is not None:  # S086
        shell.open_detail(shell.trip.reservations[0])
        await shell.show_departures(shell.trip.reservations[0])
    elif route == "/event-documents" and shell.trip is not None:  # S088
        event = next(r for r in shell.trip.reservations if r.reference == "ESC-E1")
        plan = ticket.parent / "floor-plan.pdf"
        plan.write_bytes(b"%PDF-1.4 demo floor plan")
        added = await attach(store, event, plan)
        await shell.refresh()
        shell.open_detail(next(r for r in shell.trip.reservations if r == added))
    elif route == "/trip-detail" and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[-1])
    elif route == "/stay-detail" and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[1])
    elif route in ("/event-editor", "/event-editor-travellers") and shell.trip is not None:
        shell.open_detail(next(r for r in shell.trip.reservations if r.reference == "ESC-E1"))
        shell.edit()
        if route == "/event-editor-travellers":  # the travellers' field, at the end
            await _scroll_dialog_down(page)
    elif route in ("/new-restaurant", "/new-restaurant-travellers"):
        shell.new_booking(new_restaurant())
        if route == "/new-restaurant-travellers":  # S073: "ja" typed, Jane Doe suggested
            field = tagged(getattr(page, "_dialogs", None), "field", "under_name")
            field.value = "ja"
            field.on_change(None)
            await _scroll_dialog_down(page)
    elif route == "/train-editor" and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[0])
        shell.edit()
    elif route == "/stay-complete" and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[1])
        complete = tagged(shell.body, "action", "Complete from OpenStreetMap")
        await complete.on_click(None)
    elif route == "/event-osm" and shell.trip is not None:  # S075a
        shell.open_detail(next(r for r in shell.trip.reservations if r.reference == "ESC-E1"))
    elif route in ("/event-find", "/event-find-candidates", "/event-find-filled"):
        shell.new_booking(new_event())
        dialogs = getattr(page, "_dialogs", None)
        venue = tagged(dialogs, "field", "venue_name")
        venue.value = "Réserve naturelle de Bandia"
        venue.on_change(None)
        if route != "/event-find":
            await tagged(dialogs, "find", "venue_name").on_click(None)
        if route == "/event-find-filled":
            await tagged(getattr(page, "_dialogs", None), "candidate", 0).on_click(None)
            await _scroll_dialog_down(page)
    elif route == "/stays-nearby":
        shell._on_manual_kind("stay")
        if shell._nearby is not None:
            await shell._nearby.search()
    elif route.startswith("/stay-editor") and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[1])
        shell.edit_stay()
        entered = {  # S097: "Se" typed; S102: a country known in German, one unknown
            "/stay-editor-country": "Se",
            "/stay-editor-country-known": "Deutschland",
            "/stay-editor-country-unknown": "Atlantis",
        }.get(route)
        if entered is not None:
            field = tagged(getattr(page, "_dialogs", None), "field", "country")
            field.value = entered
            field.on_change(None)
            field.update()
            await _scroll_dialog_down(page, "field-country")
    elif route == "/document-not-here" and shell.trip is not None:
        server.reachable = False
        shell.open_detail(shell.trip.reservations[1])
        page.show_dialog(toast(NOT_ON_DEVICE, page.width, duration=60_000))
    elif route == "/booking-delete" and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[0])  # the first train
        shell._on_delete_booking(None)  # S036e
    elif route == "/new-outing":
        shell._on_new_outing(None, ("Birthday", "2027-03-12"))  # S033
    elif route == "/new-trip":
        shell._on_new_trip(None, ("Scotland", "2026-12-07", "2026-12-12"))  # S074
    elif route == "/my-trips-planned":
        shell.select(Tab.TRIPS)
    elif route in ("/trip-planned", "/trip-planned-empty"):
        shell.select(Tab.TRIPS)
        planned = next((t for t in shell.trips if t.name == "Scotland"), None)
        if planned is not None:
            shell.open_trip(planned)
    elif route == "/outing-planned":
        shell.select(Tab.TRIPS)
        planned = next((t for t in shell.trips if t.name == "Birthday"), None)
        if planned is not None:
            shell.open_trip(planned)
    elif route == "/watched-ticket":
        await shell.watch_folder()
        await shell.watch_folder()  # its size held still: offered
    elif route == "/statistics-year":
        shell.select(Tab.STATISTICS)  # S037
    elif route in ("/trips-undated", "/undated-list", "/undated-detail"):  # S080
        shell.select(Tab.TRIPS)
        if route != "/trips-undated":
            shell.open_undated()
        if route == "/undated-detail":
            shell.open_detail(shell.undated[0])
    elif route == "/trip-day-only" and shell.trip is not None:  # S080
        shell.open_detail(shell.trip.reservations[-1])
    elif route.startswith("/my-trips"):
        shell.select(Tab.TRIPS)
        if route == "/my-trips-opened" and shell.trip is not None:
            shell.open_trip(shell.trip)
        if route.startswith("/my-trips-outing"):  # S103: the concert's outing
            outing = next(t for t in shell.trips if t.kind == "outing")
            shell.open_trip(outing)
            if route == "/my-trips-outing-event":
                shell.open_detail(outing.reservations[0])
    elif route == "/about":
        shell.open_about()
    elif route in ("/passes", "/pass"):
        shell.open_passes()  # S055a
        if route == "/pass" and shell.passes_page is not None:
            shell.passes_page.open(book.all(shell.clock())[0])
    elif route == "/changed-elsewhere":
        text = changed_elsewhere(["The Hoxton, Holborn"])
        page.show_dialog(toast(text, page.width, duration=60_000))
    elif route.startswith("/preferences"):
        if route in ("/preferences-connected", "/preferences-caldav"):
            shell.last_sync = SyncOutcome(shell.clock() - timedelta(minutes=3))
        elif route == "/preferences-sync-failed":
            reason = "ZoneInfoNotFoundError: 'No time zone found with key Europe/Paris'"
            shell.last_sync = SyncOutcome(shell.clock() - timedelta(minutes=3), reason)
        if route == "/preferences-phone":  # S041d: the departure reminders' switch
            shell._phone = lambda: True  # type: ignore[method-assign]
            shell.reminders = DemoReminders()
            shell.last_sync = SyncOutcome(shell.clock() - timedelta(minutes=3))
        await shell.open_preferences()
        if route == "/preferences-refused" and shell.preferences is not None:
            shell.preferences.draft.update(
                url="cloud.example.org", login="jane", password="demo-app-password"
            )
            shell.preferences.render()
        if route in ("/preferences-watched", "/preferences-weather"):  # scrolled down
            await _scroll_dialog_down(page)
        if route == "/preferences-phone":
            await _scroll_dialog_down(page, to="reminders")
        if route.startswith("/preferences-home"):  # S087, S043c
            await _scroll_dialog_down(page, to="home")
            if route == "/preferences-home-found":
                field = tagged(getattr(page, "_dialogs", None), "home_place_field")
                field.value = "10 rue de Rivoli, Paris"
                field.update()  # as typed: on the screen before the search
                await field.on_submit(None)
                await _scroll_dialog_down(page, to="home")
    elif route.startswith("/flight-") and shell.trip is not None:
        shell.open_detail(shell.trip.reservations[0])
        if route.startswith("/flight-editor"):
            shell.edit()
        if route == "/flight-editor-date":
            tagged(shell._editor, "picker", "departure_date").on_click(None)
    elif elements is not None and route not in trip_routes:
        await shell.start_import()
        if route == "/import-updated":  # S079: confirmed; the toast held for the capture
            await button(shell._import_sheet, "Update").on_click(None)
            said = imported_text(Imported(updated=1))
            page.show_dialog(toast(said or "", page.width, duration=60_000))
