---
id: S075a
title: "Find an event's or a table's place"
epic: import
depends_on: [S022, S023a, S031a]
status: todo
estimate: M
bdd: true
updated: "2026-12-03"
---

## User story

> **As a** traveller, **I want** to find an event's or a restaurant's place in
> OpenStreetMap and open it in my map app, **so that** I do not have to type its address.

## Technical description

- **Open in a map app** (S022) on an event's and a table's detail, for their place (an
  event's `reservationFor.location`, a table's `reservationFor`), when it has
  coordinates or an address (`maps.map_links`, unchanged).
- **Find in OpenStreetMap…** when the source "Places from OpenStreetMap" is on (S039)
  and the place has no coordinates:
  - on the event's and the table's detail;
  - in their editors, next to the venue (or the restaurant's name): it looks up what
    is typed, and fills the editor's fields, saved with the booking.
- The search: Nominatim with the venue's name and its town when known, **any kind of
  place** (S023a's search keeps to lodgings for a stay). Each candidate shows its kind
  and its town, as the search may be worldwide without a town. The chosen candidate
  fills the place's **empty** fields only (street, postal code, town, country,
  coordinates, telephone, website), as S023a does for a stay; OpenStreetMap's
  attribution is shown with the candidates.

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

### Scenario: Find a venue from the editor

* **Given** the source "Places from OpenStreetMap" is on
* **And** the editor of a new event with the venue "Réserve naturelle de Bandia"
* **When** the user chooses "Find in OpenStreetMap…" and picks the reserve
* **Then** the editor's town and coordinates are the reserve's

### Scenario: The source is off

* **Given** the source "Places from OpenStreetMap" is off
* **When** the user opens an event's detail with no coordinates
* **Then** it does not offer "Find in OpenStreetMap…"

## Notes

- Split from S075 on 2026-12-03, validated by the maintainer with the editor button.
