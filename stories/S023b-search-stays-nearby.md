---
id: S023b
title: "Search stays nearby in OpenStreetMap"
epic: import
depends_on: [S023a]
status: done
bdd: true
updated: "2026-11-29"
released_in: "0.37.0"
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
- Delivered in 0.37.0. "Stay" in "Add manually…" opens the search when the source is
  on (the empty editor otherwise); the search is an action dialog, a bottom sheet under
  450 px. `escale_core.osm.OpenStreetMap` gathers Nominatim (search, locate) and
  Overpass (`nwr(around:…)[tourism~…][name]; out center tags 50;`).
- Not checked against the real services (the development environment's network
  refuses them): Overpass's JSON with `out center` (a `center` object with `lat` and
  `lon` on ways and relations) is taken from its documentation and examples.
