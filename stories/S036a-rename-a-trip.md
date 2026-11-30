---
id: S036a
title: "Rename a trip"
epic: browse
depends_on: [S010a, S008a]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.47.0"
---

## User story

> **As a** traveller, **I want** to give a trip my own name, **so that** "Wedding" or
> "Holidays with Léa" says more than the town Escale picked.

## Technical description

- A trip's header has a **Rename…** action: a small dialog with the name, prefilled with
  the current one; saving gives the name to every booking of the trip.
- The name is kept per booking in the store (SQLite schema 5: `trip_name`) and sent
  in the booking's calendar event as `X-ESCALE-TRIP` (S007's property), so that every
  device shows it after a sync; an event that comes back with it keeps it.
- Grouping (S010a, S068) is unchanged: a trip whose bookings carry a name shows that
  name instead of the town. An empty name gives the town back.
- Renaming marks the trip's bookings to be sent again (the outbox), like an edit.

## Acceptance Criteria

### Scenario: Rename

* **Given** a trip "Lyon"
* **When** the user renames "Lyon" to "Wedding"
* **Then** the trip is called "Wedding"

### Scenario: On every device

* **Given** a trip renamed "Wedding" on a device
* **When** another device syncs
* **Then** the trip is called "Wedding" there too

## Notes

- Split from S036 on 2026-11-30.
- 2026-11-30, delivered in 0.47.0: `ReservationStore.trip_names` / `name_trip` (both stores; SQLite schema 5 adds `trip_name`), `Outgoing.trip` written as `X-ESCALE-TRIP`, `received(..., trip)` keeps it; `trips.group(reservations, names)`; main menu **Rename this trip…** (dialog, bottom sheet on a phone, follows the window across 450 px). Demo view `trip-rename`.
