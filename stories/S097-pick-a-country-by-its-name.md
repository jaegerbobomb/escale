---
id: S097
title: "Pick a country by its name"
epic: comfort
depends_on: [S077, S094c]
status: todo
estimate: S
bdd: true
updated: "2026-12-27"
---

## User story

> **As a** traveller fixing an address by hand, **I want** to pick its country by its
> name in my language, **so that** I do not have to know that Senegal is "SN".

## Technical description

- The country field of the editors (stay, event, restaurant, rental car, the stations
  and stops of a train, bus or ferry) becomes a field that suggests countries by name as
  the user types ("Sén" → Sénégal), in the user's language, and keeps the ISO code
  (`SN`) in the booking, as KDE Itinerary does (S077). A name already stored that is not
  a code stays as it is, and can be kept.
- Country names come from Babel's CLDR data in the user's language (S094, ADR-0017),
  instead of the English names of `countries.csv`, wherever Escale shows a country: an
  address, a border card ("Entrée au Sénégal"), the home country list (sorted by its
  names in that language).
- French prepositions before country names ("au Sénégal", "en France", "aux Pays-Bas")
  from a small table of Escale's own, with the border card's wording per preposition;
  a language without such a table reads "Entrée : Sénégal"-like ("Entering Senegal" in
  English needs none).
- The Android build keeps Babel's data for the shipped languages only (S094c): the
  territory names are in those files, nothing to add.

## Acceptance Criteria

### Scenario: Pick a country by its name

* **Given** Escale in French and a stay's editor open
* **When** the user types "Sén" in the country field and picks "Sénégal"
* **Then** the stay is saved with the country "SN", and its address reads "Sénégal"

### Scenario: A country shown in the user's language

* **Given** Escale in French and a trip from France to Senegal
* **When** the timeline shows the border
* **Then** the card reads "Entrée au Sénégal"

### Scenario: A name stored as it is

* **Given** a stay whose country was saved as "Lusitania"
* **When** its editor opens
* **Then** the country field still reads "Lusitania", and saving keeps it

## Notes

- 2026-12-27 (proposed): asked by the maintainer ("pouvoir voir le nom du pays à
  sélectionner quitte à le stocker dans son code"). French prepositions before country
  names ("au Sénégal", "en France", "aux Pays-Bas") are not in CLDR: the border card
  would read "Entrée : Sénégal" unless a small table of French prepositions is added —
  to decide at validation.
- 2026-12-27 (validated, todo): with the French prepositions table. Should CLDR, or
  another maintained source, come to carry them, use it and drop ours.
