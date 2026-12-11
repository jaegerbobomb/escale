---
id: S043a
title: "Get there in another app"
epic: live
depends_on: [S017a]
status: done
bdd: true
updated: "2026-12-11"
released_in: 0.93.0
---

## User story

> **As a** traveller, **I want** to open the way to my station, airport or next place
> in the routing app I use, **so that** I get there without Escale having to know the
> local transport.

## Technical description

- **Get There** on a train's, bus's, ferry's and flight's detail: the departure
  station, stop, terminal or airport, handed over as "Open in a map app" already does
  for a stay or a venue (a `geo:` link with the place's name; Android asks which app
  when several can). The app the user picks (CoMaps, OsmAnd, Transportr, Google Maps,
  Citymapper…) finds the way from where the user is.
- On Linux and in a browser, the place opens on openstreetmap.org's directions page,
  the user's start left to them.
- The place needs coordinates or an address; without either the action is not shown.
- Escale sends nothing itself and asks no online service: the app picked does what it
  does with the place.

## Acceptance Criteria

### Scenario: To the station

* **Given** a train from Paris Gare de Lyon, the station with coordinates
* **When** the user chooses "Get There" on the train's detail
* **Then** Escale opens a `geo:` link to Paris Gare de Lyon

### Scenario: Nowhere to go

* **Given** a train whose departure station has no coordinates and no address
* **Then** its detail offers no "Get There"

## Notes

- Split from S043 on 2026-12-10 at the maintainer's choice ("les deux"), after the
  question "est-ce possible d'utiliser une autre application sur le téléphone, comme
  Citymapper ?". Validated with it.
- Not checked: which apps answer a `geo:` link with a way rather than a place, and
  whether Citymapper answers `geo:` at all (it may need its own link). The user's
  choice of app decides; Escale only hands the place over.
- 2026-12-11: delivered. `maps.departure_place` and `maps.directions`: the same `geo:`
  link as "Open in a map app", and `openstreetmap.org/directions?route=;lat,lon` on the
  web. By address only, the place itself (OSM's search), with no directions. On a phone
  the `geo:` link is used when something takes it; elsewhere the web page.
- Not checked: that openstreetmap.org's directions page fills the destination from
  `route=;lat,lon` with an empty start (not reachable from the dev session's tests).

