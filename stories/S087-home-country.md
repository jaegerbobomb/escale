---
id: S087
title: "Home country"
epic: comfort
depends_on: [S049a]
status: done
bdd: true
updated: "2026-12-13"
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
* **Then** the trip starts with "Entering United Kingdom", plugs and driving side included

### Scenario: The chargers from home

* **Given** home is France, and a trip from Switzerland to Italy
* **Then** the card for Italy needs no adapter for French plugs, unlike Swiss ones

## Notes

- 2026-12-11 (proposed): from the inventory of KDE Itinerary's features ("Home
  Country" in its My Data page). To validate.
- 2026-12-13 (todo): validated by delegation (night mode). The second scenario is now
  written from the country table: Italy's sockets (C, F, L) take French plugs (C, E,
  as the CEE 7/7 hybrid), so the card for Italy has no plug line with French chargers,
  and one for type J with Swiss chargers. The currency and the driving side still
  compare with the country left. The device's region is read from its locale
  (`LANG`, else Python's `locale`); on Android it may not be set, then there is no home
  country until the user chooses one (not checked on a phone).
- 2026-12-28 (fix): tried on a phone (the F-Droid trial APK), the menu opened and
  closed at once: an editable menu opens the keyboard, the window shrinks and Flutter
  closes the menu. On a phone it is now a plain list (no typing, no filter);
  `test_on_a_phone_the_home_country_menu_opens_no_keyboard`, red then green.
- 2026-12-29 (fix): the menu's closing had the same cause as the home place's field
  (S043c): the menu takes typing on a phone again, the plain list of 2026-12-28 undone.
