---
id: S036b
title: "Merge and split trips"
epic: browse
depends_on: [S036a]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.48.0"
---

## User story

> **As a** traveller, **I want** to merge two trips or split one, **so that** the
> automatic grouping never traps me.

## Technical description

- The main menu, for the trip shown: **Merge with previous trip**, **Merge with next
  trip** (the trips just before and after it in time) and **Split trip…**, which lists
  the trip's bookings to choose the one the new trip starts with.
- The choice is a **trip id** on each booking (SQLite schema 6: `trip_id`), sent in
  its calendar event as the `X-ESCALE-ID` parameter of `X-ESCALE-TRIP` (`SPEC.md`:
  "trip id and name"), so that it syncs; an event that comes back with it keeps it.
- Grouping follows it before its own rules: bookings with the same id are one trip,
  whatever the gap; within one of Escale's own groups, a booking without an id (a new
  import, a booking added by hand) goes with the pinned booking before it, else the
  first one after it.
- A merged trip keeps the name the user gave the first trip (else the second's); after
  a split, the name stays with the first part.

## Acceptance Criteria

### Scenario: Split

* **Given** a trip with an outbound and a return two weeks later
* **When** the user splits before the return
* **Then** there are two trips, and a new import does not merge them back

### Scenario: Merge

* **Given** two trips a week apart
* **When** the user merges the first with the next
* **Then** there is one trip

### Scenario: On every device

* **Given** two trips merged on a device
* **When** another device syncs
* **Then** it shows one trip too

## Notes

- Split from S036 on 2026-11-30.
- 2026-11-30: `SPEC.md` says `X-ESCALE-TRIP` carries the trip "id and name". Since
  S036a writes the name as its value, the id goes in an `X-ESCALE-ID` parameter, so
  that an event written by 0.47.0 still reads the same. The third scenario (on every
  device) was added while implementing.
- 2026-11-30, delivered in 0.48.0: `trip_changes.merge_trips` / `split_trip` pin a
  trip id on each booking (`ReservationStore.pin_trip` / `trip_ids`; SQLite schema 6
  adds `trip_id`), sent as `X-ESCALE-TRIP;X-ESCALE-ID=…` and kept by `received`.
  `trips.group(reservations, names, ids)` applies it over Escale's own groups
  (`_pinned`). Main menu: **Merge with previous trip**, **Merge with next trip** and
  **Split trip…** (dialog, bottom sheet on a phone, follows the window across
  450 px). Demo view `trip-split`. How-to: `docs/how-to/merge-or-split-trips.md`.
