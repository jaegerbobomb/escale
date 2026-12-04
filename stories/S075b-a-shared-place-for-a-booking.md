---
id: S075b
title: "A shared place for a booking"
epic: import
depends_on: [S019, S025b, S075a]
status: done
bdd: true
updated: "2026-12-04"
released_in: "0.77.0"
---

## User story

> **As a** traveller, **I want** to share a place from my map app to a booking I already
> have, **so that** an event typed by hand gets its point on the map.

## Technical description

- The "Place found" sheet of a shared place (S019, and Android's share, S025b) gets
  **Use for a booking…** next to "Add as a stay". It lists the bookings of the trip on
  screen (else the current trip) whose place has no coordinates: events, tables, stays.
- The one chosen gets the shared place's coordinates, and its name, street and town
  where they are empty. No network when the link carries coordinates (CoMaps, `geo:`),
  as in S019.
- With no such booking, the entry is not offered.

## Acceptance Criteria

### Scenario: A shared place for an existing booking

* **Given** the current trip has an event at "Réserve naturelle de Bandia" with no coordinates
* **When** the user shares a CoMaps place and chooses "Use for a booking…", then the event
* **Then** the event's place has the shared place's coordinates

### Scenario: Nothing to locate

* **Given** every booking of the current trip has coordinates
* **When** the user shares a CoMaps place
* **Then** the sheet does not offer "Use for a booking…"

## Notes

- Split from S075 on 2026-12-03, validated by the maintainer.
- 2026-12-04, delivered in 0.77.0: `osm.needs_coordinates` and `osm.placed` (an event
  or a table through S075a's `located`, a stay through S023a's `completed`);
  `shared_view.bookings_sheet`; the booking's detail opens after, with a toast; demo
  views `shared-for-booking`, `shared-bookings`; how-to `add-a-shared-place.md`.
