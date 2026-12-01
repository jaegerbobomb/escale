---
id: S073
title: "Suggest known travellers"
epic: timeline
depends_on: [S012]
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.63.0"
---

## User story

> **As a** traveller adding a booking by hand, **I want** the names of the people I
> already travel with suggested, **so that** I type them once and they match.

## Technical description

- Under the **Travellers** field of every editor (S012), the names already on Escale's
  bookings are suggested as chips: those starting with what is being typed after the
  last comma (any of their words), without the ones already in the field, the most
  frequent first, five at most. A click puts the name in place of what was being typed
  and adds ", " for the next one.
- **Case does not matter** when names are compared: "jane doe" matches "Jane Doe" in the
  suggestions; the same name twice in the field, whatever its case, is kept once when
  saved; a trip counts "Jane Doe" and "JANE DOE" as one traveller. The spelling kept is
  the one found most often.
- The names come from the bookings on the device; nothing is asked online.

## Acceptance Criteria

### Scenario: A known name is suggested

* **Given** bookings for "Jane Doe" and "Alex Martin"
* **When** "ja" is typed in the Travellers field of a new booking
* **Then** "Jane Doe" is suggested and "Alex Martin" is not

### Scenario: A click completes it

* **Given** the Travellers field holds "Alex Martin, ja"
* **When** the suggestion "Jane Doe" is clicked
* **Then** the field holds "Alex Martin, Jane Doe, "

### Scenario: Case does not matter

* **Given** "Jane Doe, jane doe" typed in the Travellers field
* **When** the booking is saved
* **Then** it has one traveller, "Jane Doe"

## Notes

- 2026-12-01: asked by the maintainer ("une proposition de remplissage automatique à
  partir des voyageurs existants … et pas prendre en compte la casse pour la
  comparaison"), as a step before S005.
- 2026-12-01, delivered in 0.63.0: `escale_core.travellers` (`known_travellers`,
  `suggest`, `complete`, `same_people`); `editing.put_names` keeps each name once, case
  aside; the trip header counts with `same_people`; `editor.action_editor` takes
  `known_travellers`, which the shell gives from every trip's bookings. How-to:
  `docs/how-to/name-the-travellers.md`.
