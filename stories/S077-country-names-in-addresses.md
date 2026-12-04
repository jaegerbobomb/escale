---
id: S077
title: "Country names in addresses"
epic: import
depends_on: [S017a, S019, S023a, S049a, S075a]
status: done
bdd: true
updated: "2026-12-04"
released_in: "0.76.0"
---

## User story

> **As a** traveller, **I want** an address to say "Senegal", not "SN", **so that** I read
> where a place is without decoding it.

## Technical description

- Bookings keep the country as they have it: an ISO 3166-1 code most of the time
  (KItinerary's, OpenStreetMap's), sometimes a name. Nothing changes in the stored data,
  the sync or the `.itinerary` export.
- Where an address is **shown**, an ISO code becomes the country's English name, from
  the table S049a already ships (`data/countries.csv`, `countries.country`); a name, or a
  code the table does not know, is shown as it is:
  - a stay's address (S017a), and the address a map app is asked for (S022);
  - OpenStreetMap's candidates (S023a, S075a): "Nature reserve · Bandia, Senegal";
  - the "Place found" sheet of a shared place (S019).
- The editors keep showing and taking what is stored (the code), as KDE Itinerary's do.

## Acceptance Criteria

### Scenario: A stay's address names its country

* **Given** a stay at "1 Test Street, London" in the country "GB"
* **When** the user opens its detail
* **Then** its address ends with "United Kingdom"

### Scenario: OpenStreetMap's candidates name their country

* **Given** OpenStreetMap finds "Réserve naturelle de Bandia" in Bandia, country "SN"
* **When** the candidates are shown
* **Then** the reserve's line says "Nature reserve · Bandia, Senegal"

### Scenario: An unknown code is shown as it is

* **Given** a place in the country "XZ"
* **When** its address is shown
* **Then** it ends with "XZ"

## Notes

- 2026-12-04, the maintainer, on the candidates' "Bandia, SN": "Les pays il vaut mieux
  que je mette l'indicatif, comme SN ou le nom comme Sénégal ?" Answered: keep the code
  in the data, show the name; "oui pour le nom du pays", so the story starts in `todo`.
- English names, as the rest of the app; translated names come with the translations.
- 2026-12-04, delivered in 0.76.0: `countries.country_name`; `maps.place_address`
  (so a stay's address and the map app's query), `place_search` and `shared_view`
  use it. The S017a test's address now ends with "United Kingdom".
