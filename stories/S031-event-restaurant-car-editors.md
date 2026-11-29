---
id: S031
title: "Event, restaurant and car editors"
epic: timeline
depends_on: [S011]
status: split
estimate: M
bdd: true
updated: "2026-11-29"
---

## User story

> **As a** traveller, **I want** to correct or add an event, a table or a rental car, **so that** my evenings and road trips sit in the same timeline as trains.

## Technical description

- Event (`EventReservation`): name, venue, address, start, end, seat. Restaurant (`FoodEstablishmentReservation`): name, address, time, party size. Rental car (`RentalCarReservation`): company, pick-up and drop-off place and time, car.
- A rental car shows two cards (pick-up, drop-off), as in KDE Itinerary.
- "Add → Event / Restaurant / Rental car".

## Acceptance Criteria

### Scenario: A rental car spans the trip

* **Given** a rental car picked up on 3 July and dropped off on 9 July
* **Then** the timeline shows a pick-up card on 3 July and a drop-off card on 9 July

### Scenario: Add a restaurant

* **Given** a trip to Paris
* **When** the user adds a table for 4 at "Chez Paul" at 20:00
* **Then** the timeline shows it at 20:00 with the address

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-11-28: validated by the maintainer (`todo`), to do after S010c and S023.
- 2026-11-29: split during the night run the maintainer delegated (to review in the
  morning recap): S031a, the event and restaurant editors (KDE Itinerary's
  `EventEditor.qml` and `RestaurantEditor.qml`), and S031b, the rental car's two
  timeline cards. KDE Itinerary has no rental car editor (`src/app` on `master` holds
  `CarRentalPage.qml` and `CarRentalDelegate.qml`, no editor), so S031b proposes none.
