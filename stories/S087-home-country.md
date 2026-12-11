---
id: S087
title: "Home country"
epic: comfort
depends_on: [S049a]
status: proposed
estimate: S
bdd: true
updated: "2026-12-11"
---

## User story

> **As a** traveller, **I want** Escale to know my home country, **so that** the first
> border card of a trip tells me what differs from home, even when I fly.

## Technical description

- **Home country** in Preferences, guessed from the device's region, changeable.
- The first border card of a trip (S049a) compares with the home country when the trip
  starts abroad (a flight from home to Lisbon shows "Entering Portugal" from home, not
  from nowhere); the plug rule compares with the home country's plugs, which are the
  traveller's chargers, on every card of the trip.
- Kept on the device. Nothing is asked online.

## Acceptance Criteria

### Scenario: Flying from home

* **Given** home is France, and a trip whose first booking is a stay in London
* **Then** the trip starts with "Entering United Kingdom", saying plugs differ and
  traffic drives on the left

### Scenario: The chargers from home

* **Given** home is France, and a trip from Switzerland to Italy
* **Then** the card for Italy speaks of the French chargers, not of Swiss ones

## Notes

- 2026-12-11 (proposed): from the inventory of KDE Itinerary's features ("Home
  Country" in its My Data page). To validate.
