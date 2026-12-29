---
id: S102
title: "Say whether a country is known"
epic: comfort
depends_on: [S097]
status: done
bdd: true
updated: "2026-12-29"
---

## User story

> **As a** traveller, **I want** the editor to tell me whether the country I typed is one
> Escale knows, **so that** I do not keep a misspelt country that then counts apart in
> my statistics and borders.

## Technical description

- Under a country field of the editor (S097), a line says what will be kept, as the user
  types or once a suggestion is picked:
  - a known country, by its code, its name in English, in the user's language or in a
    seller's (`countries.BOOKING_LANGUAGES`): its name in the user's language,
    "Recognised: Senegal";
  - anything else: "Not a country Escale knows: kept as typed", in the error colour.
    Saving is still allowed: a booking may name a region or a country that the table
    lacks (Kosovo's code is not in ISO 3166-1, for instance).
- Nothing changes for an empty field, nor while two lowercase letters are a name begun
  (S097's `_begun`).
- A known country is kept by its code, as today; the stored name of an imported booking
  is not rewritten until the user saves the booking.

## Acceptance Criteria

### Scenario: A country typed in another language is known

* **Given** Escale in English and a stay being edited
* **When** the user types "Deutschland" in its country field
* **Then** the field says "Germany" is kept, and saving keeps "DE"

### Scenario: A country Escale does not know

* **Given** a stay being edited
* **When** the user types "Atlantis" in its country field
* **Then** the field says it is not a country Escale knows and is kept as typed, and saving keeps "Atlantis"

## Notes

- 2026-12-29 (proposed): asked by the maintainer ("ce n'est pas contraignant ou au moins
  on n'a pas d'info sur si le pays est ok ou pas"). The statistics' count (3 countries
  for "Sénégal", "Senegal", "SN") is fixed apart, as a bug of S037; this story is only
  the editor's feedback. Not made a constraint (a closed list) on purpose.
- 2026-12-29 (todo): validated by the maintainer: "la simple indication", not a closed
  list.
- 2026-12-29 (done): `editor.country_helper` gives the field's helper ("Recognised:
  Germany") or its error ("Not a country Escale knows: kept as typed"), refreshed as it
  changes and when a suggestion is picked. Two changes from the description: no flag,
  as Flutter's fonts have no emoji on every system (the screenshots showed empty boxes);
  and nothing is said while the text still starts countries' names ("Sén"), so that the
  error does not flash at each letter. Demo views `stay-editor-country-known` and
  `stay-editor-country-unknown`.
