---
id: S075
title: "Locate an event's or a table's place"
epic: import
depends_on: [S022, S023a, S019, S031a]
status: split
estimate: M
bdd: true
updated: "2026-12-03"
---

## User story

> **As a** traveller, **I want** to give an event or a restaurant its place on the map
> without typing an address, **so that** I can open it in my map app like my hotel.

## Technical description

- Today only a stay has **Open in a map app** (S022) and **Complete from
  OpenStreetMap** (S023a). An event's or a table's detail has neither, and an event
  typed by hand has a venue name only: no address, no coordinates.
- **Open in a map app** on an event's and a table's detail, for their place (an
  event's `reservationFor.location`, a table's `reservationFor`), when it has
  coordinates or an address (`maps.map_links`, unchanged).
- **Find in OpenStreetMap…** on those details, when the source "Places from
  OpenStreetMap" is on (S039) and the place has no coordinates: Nominatim with the
  venue's name, and its town when known, **any kind of place** (S023a searches
  lodgings only). The candidates show their town, as the search may be worldwide
  without one. The chosen candidate fills the place's **empty** fields only (street,
  postal code, town, country, coordinates, telephone, website), as S023a does for a
  stay.
- **A shared place for a booking**: the "Place found" sheet of a shared place (S019,
  and Android's share, S025b) gets **Use for a booking…** next to "Add as a stay". It
  lists the bookings of the trip on screen (else the current trip) whose place has no
  coordinates: events, tables, stays. The one chosen gets the shared place's
  coordinates, and its name or address where they are empty.
- Nothing is sent anywhere while the source is off; the shared place needs no network
  when the link carries coordinates (CoMaps, geo:), as in S019.

## Acceptance Criteria

### Scenario: Open an event's place in a map app

* **Given** an event at "Philharmonie de Paris, 221 avenue Jean-Jaurès, Paris"
* **When** the user opens its detail
* **Then** it offers "Open in a map app"

### Scenario: Find a venue in OpenStreetMap

* **Given** the source "Places from OpenStreetMap" is on
* **And** an event at "Réserve naturelle de Bandia" with no address
* **When** the user chooses "Find in OpenStreetMap…" and picks the reserve
* **Then** the event's place has the reserve's coordinates and town
* **And** its detail offers "Open in a map app"

### Scenario: A shared place for an existing booking

* **Given** the current trip has an event at "Réserve naturelle de Bandia" with no coordinates
* **When** the user shares a CoMaps place and chooses "Use for a booking…", then the event
* **Then** the event's place has the shared place's coordinates

### Scenario: The source is off

* **Given** the source "Places from OpenStreetMap" is off
* **When** the user opens an event's detail with no coordinates
* **Then** it does not offer "Find in OpenStreetMap…"

## Notes

- 2026-12-03, the maintainer, on an event's detail (screenshot of "Réserve naturelle
  de Bandia" on his phone): "Pourquoi il n'y a pas les boutons open street map etc ?
  Et je suis un peu embêté parce qu'on n'est pas assez aidé pour le remplissage, donc
  là j'ai beau mettre la venue, j'ai pas de moyen simple de lui mettre un point osm."
  He then tried to share a CoMaps point to attach it to the event; the share crashed
  (fixed in 0.74.1, S025b).
- Likely over 300 lines of production code: proposed split S075a (the map action and
  "Find in OpenStreetMap…" on events and tables) and S075b (a shared place for a
  booking). To decide at validation.
- Open question: also offer "Find in OpenStreetMap" in the event and table editors,
  next to the venue field? Left out here: the detail is where S023a put it for stays.
- 2026-12-03, validated by the maintainer ("Ok et ok"): split into S075a ("Open in a
  map app" and "Find in OpenStreetMap…" on events and tables, scenarios 1, 2 and 4)
  and S075b (a shared place for a booking, scenario 3); "Find in OpenStreetMap" also
  goes in the event and table editors, next to the venue (S075a).
