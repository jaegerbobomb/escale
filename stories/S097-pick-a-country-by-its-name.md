---
id: S097
title: "Pick a country by its name"
epic: comfort
depends_on: [S077, S094c]
status: done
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
- 2026-12-27 (done): the country field stays a text field, with suggestion chips under
  it as the Travellers field has (S073), rather than Flet's filtered dropdown, so that a
  name Escale does not know can still be typed and kept. A name typed whole (in the
  user's language or English, accents or not) is saved as its code too; so is an
  English name an older booking kept, once its editor is saved. English keeps the
  table's names (CLDR's British ones read "St Lucia", "Hong Kong SAR China"); other
  languages take CLDR's, as they are ("R.A.S. chinoise de Hong Kong"). The home country
  list is sorted accents aside, "Åland" among the A, in English too (S087's test
  completed). S094c's French "Entrée en {country}" read "Entrée en Royaume-Uni": it
  became "Entrée : {country}", for a country the table lacks.
  Two letters not in capitals ("Se") are a name begun, not a code (Sweden's): the
  screenshots showed "Se" turning into "Suède" when the editor was rebuilt for a phone's
  width; a code is taken in capitals only ("SE"), as a booking keeps it.
- 2026-12-29 (fix): a country named in a language other than English and the user's
  ("Deutschland", "Alemania") was not recognised. `country_code` also knows the names in
  `BOOKING_LANGUAGES`; `test_a_name_in_a_language_other_than_the_user_s_is_known`, red
  then green.
- 2026-12-30 (fix): on a phone the statistics stopped on "unknown locale 'de'": a
  seller's language Babel cannot load is now left out (fewer names known, no crash), and
  Babel's copy beside the app's archive is checked file by file, those missing copied
  again (a copy found whole by its marker lacked some);
  `test_a_seller_s_language_babel_lacks_is_skipped`,
  `test_a_copy_missing_files_is_made_again`, red then green.
