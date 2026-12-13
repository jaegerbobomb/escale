---
id: S084
title: "Warn about a misleading airport"
epic: comfort
depends_on: [S029b]
status: done
bdd: true
updated: "2026-12-13"
---

## User story

> **As a** traveller, **I want** to be warned when my airport or port is much further
> from the city in its name than it suggests, **so that** I plan the way there in time.

## Technical description

- On a flight's or ferry's detail, and on its card in the timeline, a warning when its
  departure or arrival is on a short list of places whose marketing name suggests a
  city they are far from: "Beauvais-Tillé Airport (BVA) is about 70 km from Paris as
  the crow flies. Plan the way there." With **Ignore for This Trip** and **Ignore
  Always**, kept on the device.
- The list, in the core, by IATA code for airports and by name for ports, each with the
  city it suggests and the distance: BVA (Paris), CRL (Brussels), HHN (Frankfurt), NRN
  (Düsseldorf), and the port of Tanger Med (Tangier). These are the places KDE
  Itinerary warns about (its `scamwarningmanager.cpp`, read on 2026-12-11), with its
  criteria: 50 km or more from the city, a naming controversy, poor public transport
  into the city. The distances are computed from coordinates, not copied.
- Nothing is asked online.

## Acceptance Criteria

### Scenario: Beauvais

* **Given** a flight arriving at Beauvais (BVA)
* **When** the user opens the flight
* **Then** a warning says Beauvais is about 70 km from Paris

### Scenario: Ignored for the trip

* **Given** that warning
* **When** the user chooses "Ignore for This Trip"
* **Then** it is not shown again in that trip, and still is in another

## Notes

- 2026-12-11 (proposed): from the inventory of KDE Itinerary's features the maintainer
  asked for. To validate.
- To check while building: each distance, from the airports' and the cities'
  coordinates.
- 2026-12-13 (todo): validated by delegation (night mode). The distances, computed
  straight from the coordinates and rounded to 5 km: BVA 70 km from Paris, CRL 45 km from
  Brussels, HHN 105 km from Frankfurt, NRN 60 km from Düsseldorf, Tanger Med 35 km from
  Tangier. The 85 km first written for Beauvais is a road distance (not checked); the
  text says "as the crow flies" so that it stays true. The cities' centres are
  approximate (their Wikipedia coordinates, not checked one by one).
- "Ignore for This Trip" is kept with every booking of the trip, so the trip still
  knows it when a booking is added or the trip is split.
