---
id: S031b
title: "Rental car pick-up and drop-off cards"
epic: timeline
depends_on: [S031a]
status: proposed
estimate: S
bdd: true
updated: "2026-11-29"
---

## User story

> **As a** traveller, **I want** a rental car to show where and when I pick it up and
> drop it off, **so that** a road trip sits in the same timeline as trains.

## Technical description

- A `RentalCarReservation` shows two cards, as KDE Itinerary's `CarRentalDelegate`:
  "Rental Car Pick-up" at `pickupTime` with `pickupLocation` (name, address), and
  "Rental Car Drop-off" at `dropoffTime` with `dropoffLocation`. Both open the same
  detail: the company (`reservationFor.rentalCompany`), the car
  (`reservationFor.name`/`model`), both places and times, the booking reference.
- The trip spans from pick-up to drop-off (trip grouping, S010a).
- No editor: KDE Itinerary has none; one can be proposed later.

## Acceptance Criteria

### Scenario: A rental car spans the trip

* **Given** a rental car picked up on 3 July and dropped off on 9 July
* **Then** the timeline shows a pick-up card on 3 July and a drop-off card on 9 July

## Notes

- Child of S031 (split during the night run of 2026-11-29, see S031's notes);
  `proposed`, to be validated by the maintainer.
