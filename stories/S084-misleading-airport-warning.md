---
id: S084
title: "Warn about a misleading airport"
epic: comfort
depends_on: [S029b]
status: proposed
estimate: S
bdd: true
updated: "2026-12-11"
---

## User story

> **As a** traveller, **I want** to be warned when my airport or port is much further
> from the city in its name than it suggests, **so that** I plan the way there in time.

## Technical description

- On a flight's or ferry's detail, and on its card in the timeline, a warning when its
  departure or arrival is on a short list of places whose marketing name suggests a
  city they are far from: "Beauvais (BVA) is about 85 km from Paris. Plan the way
  there." With **Ignore for This Trip** and **Ignore Always**, kept on the device.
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
* **Then** a warning says Beauvais is about 85 km from Paris

### Scenario: Ignored for the trip

* **Given** that warning
* **When** the user chooses "Ignore for This Trip"
* **Then** it is not shown again in that trip, and still is in another

## Notes

- 2026-12-11 (proposed): from the inventory of KDE Itinerary's features the maintainer
  asked for. To validate.
- To check while building: each distance, from the airports' and the cities'
  coordinates.
