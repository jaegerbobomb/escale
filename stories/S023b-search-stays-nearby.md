---
id: S023b
title: "Search stays nearby in OpenStreetMap"
epic: import
depends_on: [S023a]
status: todo
estimate: S
bdd: true
updated: "2026-11-29"
---

## User story

> **As a** traveller, **I want** to pick a place to stay near my destination without
> typing it, **so that** adding a stay takes a few taps.

## Technical description

- "Add → Add manually… → Stay" offers "Search nearby" when the source "Places from
  OpenStreetMap" (S023a) is on: around a town, a station or the destination of the
  current trip, Escale lists OpenStreetMap's lodgings (`tourism=hotel | guest_house |
  hostel | motel | apartment | chalet | camp_site`) through Overpass (`around` query,
  within a radius the user can widen), with name, kind, stars and distance.
- Choosing one opens the stay editor of S018 pre-filled (name, address, coordinates,
  contact); the dates are left for the user to set.
- Overpass public instance within its usage limits; results cached for the session;
  "© OpenStreetMap contributors" under the list. The source's description names
  Overpass too.
- No prices, no availability: OpenStreetMap describes places, it does not sell rooms.

## Acceptance Criteria

### Scenario: Picking a stay near the destination

* **Given** the source "Places from OpenStreetMap" is enabled
* **And** OpenStreetMap has three guest houses within 2 km of the trip's destination
* **When** the user searches stays nearby
* **Then** the three guest houses are listed with their distance
* **And** choosing one opens the stay editor with its name and address

## Notes

- Child of S023 (split validated by the maintainer, 2026-11-28).
