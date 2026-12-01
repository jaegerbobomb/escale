---
id: S054
title: "Show the trip in a maps app"
epic: comfort
depends_on: [S010b]
status: done
released_in: 0.64.0
bdd: true
updated: "2026-12-01"
---

## User story

> **As a** traveller, **I want** to see my trip's places in my maps app, **so that** I
> see the whole journey at a glance, offline, with the maps I already downloaded.

## Technical description

- The main menu of a trip gains **Show on a map…**. Escale writes the trip's places as a
  KML file (KDE Itinerary's own trip map is replaced by the user's maps app: Organic
  Maps and Google Earth import KML; CoMaps, a fork of Organic Maps, should too, not
  checked on a device):
  - one placemark per place with coordinates: stations and airports of each journey,
    the stay, an event's venue, a car's pick-up and drop-off, a table; its name, and
    the booking and its time as description;
  - one line through them in time order, the route of the trip;
  - a place seen twice (the same coordinates and name) once.
- On a phone the file goes through the share sheet (S009b's way), where the maps app
  is chosen; on the desktop it is saved where the user says, as the `.itinerary`
  export is (S052).
- Places without coordinates are left out; a trip without any says so in a toast
  instead of sending an empty file.
- Nothing is sent online: the maps app shows the places with its own maps, offline when
  they are downloaded. (Sharing one offline map download between several apps was
  looked at: CoMaps' `.mwm` maps can only be drawn by its own engine, and Android keeps
  each app's folder to itself.)

## Acceptance Criteria

### Scenario: Map of a trip

* **Given** a trip Paris → London with a stay in London, the stations with coordinates
* **When** the user chooses "Show on a map…"
* **Then** a KML file holds the two stations and the hotel as placemarks
* **And** a line from Paris to London

### Scenario: No coordinates

* **Given** a trip whose places have no coordinates
* **When** the user chooses "Show on a map…"
* **Then** Escale says no place of the trip has coordinates and shares nothing

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review
  against apps.kde.org/itinerary and its release notes).
- 2026-12-01: reworked with the maintainer: instead of an embedded map with tiles
  (issue #23), the trip goes to the maps app as KML ("l'export KML c'est très bien,
  vas-y"). The maintainer would like one map download shared by every app; that is out
  of Escale's reach today (see above).
