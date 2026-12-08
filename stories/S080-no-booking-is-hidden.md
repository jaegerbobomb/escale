---
id: S080
title: "No booking is hidden"
epic: timeline
depends_on: [S010a, S036e]
status: done
estimate: M
released_in: 0.85.0
bdd: true
updated: "2026-12-08"
---

## User story

> **As a** traveller, **I want** every booking Escale keeps to show somewhere, **so
> that** nothing I imported is saved where I cannot see it, correct it or delete it.

## Technical description

- Today `trips.group` leaves out a booking without any time (S010a: "Reservations
  without any time are left out"). It is saved, synced, counted nowhere and shown
  nowhere: the maintainer's boarding pass scanned alone in KDE Itinerary (only
  `reservationFor.departureDay`) was saved that way and could not be found (S079).
- **A day without a time counts**: `trips.span` falls back on the day when the JSON-LD
  has one and no time — `departureDay` for a transport (KItinerary's
  `Flight.departureDay`, also on trains), the date part of a date-only `startDate` or
  `checkinTime`. The booking takes the end of that day (23:59:59, floating), as KDE
  Itinerary sorts it, and joins its trip as any other; its card shows the day without
  an hour ("--:--").
  The calendar event (S008) is an all-day event on that day.
- **No date at all**: the booking goes to a "Without a date" card at the end of the
  "My trips" list (inside the list that scrolls). Opening it lists those bookings; each opens its detail, where it can
  be edited (S017b, S029b…) to give it a date, or deleted (S036e).
- Statistics (S037) keep leaving out a booking with no date at all; one with a day
  counts on that day.
- An invariant test guards it: for any stored booking, it is in a trip, an outing or
  the "Without a date" list.

## Acceptance Criteria

### Scenario: A booking known only by its day joins its trip

* **Given** a saved flight on 7 December known only by its day
* **When** the user opens its trip from "My trips"
* **Then** its card shows 7 December without an hour
* **And** its full-screen ticket can be opened

### Scenario: A booking with no date at all can still be found

* **Given** a saved booking with no date at all
* **When** the user opens "My trips"
* **Then** a "Without a date" card lists that booking
* **And** from its detail it can be deleted

## Notes

- 2026-12-08: asked by the maintainer after S079's fix: "Comment ça se fait qu'on puisse
  avoir des évènements non visibles dans Escale, ça ne devrait pas être possible".
  S010a specified the leaving out, so this is a new story, not a bug fix.
- Not checked: how KDE Itinerary shows a reservation with no date at all.
- 2026-12-08, checked in KItinerary's sources (commit 46bc85a, Feb 2024):
  `departureDay` is a property of `Flight` (`flight.h:46`) and `TrainTrip`
  (`traintrip.h:42`), not of bus or boat trips. KDE sorts a booking known only by its
  day at 23:59:59 that day (`sortutil.cpp:67`, `:76`).
- 2026-12-08: validated by the maintainer ("Oui je valide S080, vas-y").
- Delivered in 0.85.0. `trips.span` falls back on `trips.day_only` (23:59:59 that day,
  floating); `trips.undated` lists the rest; `to_event` writes an all-day event for a
  booking known by its day. The transport detail has a "Day · time not known" row. The
  list is a pushed page from "My trips" (`undated_view.py`); its detail is shown through
  a "Without a date" stand-in trip from `Shell._shown`, so that the detail, the editor,
  the booking menu (without "Move to Another Trip…") and Back work as in a trip; the
  trip menu, Refresh and adding to it are left out. Tests:
  `test_s080_no_booking_hidden.py` (core, with the invariant),
  `test_s080_bookings_never_hidden.py` (flet). Demo views `trip-day-only`,
  `trips-undated`, `undated-list`, `undated-detail`.
- The maintainer chose one story over the split proposed on 2026-12-08 ("Keep it
  whole").
