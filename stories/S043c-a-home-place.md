---
id: S043c
title: "A home place"
epic: live
depends_on: [S039]
status: done
bdd: true
adr: [14]
updated: "2026-12-27"
---

## User story

> **As a** traveller, **I want** to tell Escale where I live, **so that** it can show the
> way from home to my first train and back (S043b).

## Technical description

- **Preferences › Home**: under the home country (S077), a **Home place** row: an address
  typed and found by name, the user picking one of the answers; "Remove" clears it.
- Found with Transitous's `geocode` (`type=ADDRESS`), gated by "Live trains from
  Transitous" (S039) like the other Transitous requests; while the source is off the row
  says so and nothing is sent.
- Kept on this device only (`settings.json`, the name and its point), never in the
  calendar nor on the Nextcloud: an address is personal.

## Acceptance Criteria

### Scenario: Set a home place

* **Given** "Live trains from Transitous" on
* **When** the user types "10 rue de Rivoli, Paris" under Home place and picks the first answer
* **Then** Preferences show that address as the home place, and it is kept after a restart

### Scenario: The source is off

* **Given** "Live trains from Transitous" off
* **When** the user opens Preferences › Home
* **Then** the Home place row says it needs Transitous, and no address is searched

## Notes

- 2026-12-27 (proposed): taken out of S043b, which held two things (where home is, and
  the transfer cards) and would have gone well past ~300 lines of code; S043b then uses
  this home place. To validate with S043b's narrower scope.
- 2026-12-27 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
- 2026-12-27 (done): the search is a port (`home_place.AddressFinder`), as journey
  planning is (ADR-0014), with `GatedFinder` asking nothing while the source is off and
  `adapters.transitous_addresses` asking MOTIS's `geocode` (`type=ADDRESS`, checked on
  api.transitous.org on 2026-12-27: "10 rue de Rivoli, Paris" answers ten addresses,
  the first being 107 Rue de Rivoli, so the user picks rather than Escale). An answer
  reads as its name and its town, the area MOTIS marks `default`; at most six. Searched
  on Return or the search button, not as letters are typed: one request per search.
  The Transitous source's description now says the home address is sent when searched.
  A home place already set still shows, with Remove, while the source is off. Kept as
  `home_place` in `settings.json`.
- 2026-12-29 (fix): on a phone the address field lost the keyboard at once. Flet gives
  a control with a `ScrollKey` a new `GlobalKey` at each build (`control_widget.dart`),
  and the keyboard rebuilds the page: the Home group, keyed for the demo's screenshots,
  was built anew with its field. The groups have no key outside the demo
  (`preferences.SCROLL_KEYS`); `test_preferences_rebuild_no_field_when_the_keyboard_opens`,
  red then green. On a phone the sheet is as tall as the editor's (90 % of the window)
  rather than 480 px; `test_on_a_phone_the_preferences_take_most_of_the_screen`.
