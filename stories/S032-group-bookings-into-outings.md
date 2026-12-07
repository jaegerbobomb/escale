---
id: S032
title: "Group bookings into outings"
epic: outings
depends_on: [S010a, S031]
status: done
bdd: true
updated: "2026-12-07"
released_in: "0.54.0"
---

## User story

> **As a** city dweller, **I want** a concert and the dinner before it to form one outing, **so that** my evenings are as easy to follow as a trip.

## Technical description

- S010a already makes an **outing** of bookings on one day with no stay and no journey,
  named after its bookings ("Le Grand Café + Concert at the Philharmonie"), in the
  outings' purple (`#9141ac`, S035). What it lacks is closeness: the trip rules join
  bookings within a day, so a museum in the morning and a dinner in the evening make one
  outing, and a concert on Saturday night and a museum on Sunday make one "trip".
- Rule (mockup "Sorties"): among bookings with no stay and no journey, an outing holds
  those **on the same day, close in time** (the next one starts at most **4 h** after the
  previous one ends) **and in place** (the same town, when both say). Otherwise a new
  outing starts.
- It applies to Escale's own grouping only: trips merged or split by hand (S036b) keep
  their bookings together, outings included.
- Turning an outing into a trip and back is merging and splitting (S036b): no other
  control.

## Acceptance Criteria

### Scenario: Concert and dinner

* **Given** a restaurant at 19:00 and a concert at 21:00 the same day in Paris
* **Then** they form one outing named after both

### Scenario: A hotel makes it a trip

* **Given** the same bookings and a stay that night
* **Then** they form a trip, not an outing

### Scenario: A morning and an evening

* **Given** a museum at 10:00 and a dinner at 20:00 the same day in Paris
* **Then** they form two outings

### Scenario: Two days without a stay

* **Given** a concert on Saturday at 21:00 and a museum on Sunday at 11:00 in Paris
* **Then** they form two outings, not a trip

### Scenario: A concert on its own is offered as a new outing

* **Given** no trip and no outing
* **When** the user imports a concert booking for an evening, with no stay and no journey
* **Then** the import sheet says "Add to: New outing"
* **And** its button says "Add to outing"

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-11-30: taken at the maintainer's request ("Ensuite tu peux enchaîner sur les
  outings"). Before coding, against what S010a had delivered:
  - the colour and the outing kind already exist;
  - the name stays the bookings' names: "Dinner + concert" would need to know a booking
    is a concert, which the data does not say (an `EventReservation` is any event);
  - the scenarios were made concrete, and two added (a morning and an evening, two
    days);
  - "turn an outing into a trip and back (S038)" pointed at the wrong story (S038 is
    tracking): S036b's merge and split already do it.
- 2026-11-30, delivered in 0.54.0: `trips.group` splits Escale's own groups that have no
  journey and no stay into outings (`_outings`, `OUTING_GAP` = 4 h, same day, same town
  when both say), before the user's merges and splits (S036b) apply. The demo's trips
  and outings are unchanged (compared before and after). Explanation:
  `docs/explanation/how-trips-are-grouped.md`.
- 2026-11-30, 0.55.1: the outings' purple (SPEC, S035) was only on "My trips" cards. An
  opened outing now shows it too, at the maintainer's request ("On avait décidé de
  mettre une autre couleur pour les outings non?"): the next card's band and border, the
  tint of the card jumped to, and an "Outing" badge under its name; trips stay blue.
  The band is the light variant's purple in both variants, as the accent's blue, so that
  its white text stays readable in dark mode. Test:
  `test_s032_outing_timeline.py`.
- 2026-12-07, bug #136: the import sheet said "Add to: New trip" for a booking that
  makes a new outing (the booking itself was grouped right once saved).
  `trips.destinations` now also says the kind of the group a new booking starts, and the
  sheet says "New outing" or "New trip"; its button says "Add to outing" when every booking
  goes to an outing, "Add to trip" otherwise (the maintainer, on the screenshots: "corrige
  le bouton dans cette PR"). Scenario added: "A concert on its own is offered
  as a new outing". Test: `test_s032_import_sheet.py`.
