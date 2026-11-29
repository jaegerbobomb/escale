---
id: S031a
title: "Event and restaurant editors"
epic: timeline
depends_on: [S011, S018]
status: done
bdd: true
updated: "2026-11-29"
released_in: "0.38.0"
---

## User story

> **As a** traveller, **I want** to correct or add an event or a table, **so that** my
> evenings sit in the same timeline as trains.

## Technical description

- The fields of KDE Itinerary's editors:
  - **Event** (`EventReservation`, `EventEditor.qml`): name, entrance time
    (`doorTime`), start and end (`startDate`, `endDate`), website; the venue's name and
    address with coordinates (`location`); booking reference and name.
  - **Restaurant** (`FoodEstablishmentReservation`, `RestaurantEditor.qml`): name,
    address with coordinates, telephone, e-mail and website; start and end of the
    reservation (`startTime`, `endTime`); booking reference and name. Escale adds the
    party size (`partySize`), which KDE's editor does not have.
- Validation, as KDE: the name and the start are required; the end, when given, is
  after the start.
- "Edit" on an event's or a table's detail opens its editor; "Add → Add manually…"
  enables **Event** and **Restaurant** (the S018 flow).

## Acceptance Criteria

### Scenario: Add a restaurant

* **Given** a trip to Paris
* **When** the user adds a table for 4 at "Chez Paul", 8 rue de Charonne, Paris, at 20:00
* **Then** the timeline shows it at 20:00 with the address

### Scenario: Correct an event

* **Given** the detail of the event "Tate Modern"
* **When** the user sets its start to 14:00 and saves
* **Then** the detail shows 14:00

### Scenario: A name is required

* **Given** the empty editor of a new event
* **When** the user fills only the start
* **Then** "Save" is insensitive and the editor says the name is required

## Notes

- Child of S031 (split during the night run of 2026-11-29, see S031's notes).
- Delivered in 0.38.0: `escale_core.venue_edit` and `escale_flet.venue_editor`, on the
  generic action editor. KDE's warning "entrance after the start" is not shown (Escale's
  editor has only blocking problems); an entrance that is not a valid date and time
  blocks. "Add manually…" now has only Flight insensitive (S029b).
