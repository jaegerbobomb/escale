---
id: S023a
title: "Complete a stay from OpenStreetMap"
epic: import
depends_on: [S018]
status: done
bdd: true
updated: "2026-11-29"
released_in: "0.36.0"
---

## User story

> **As a** traveller, **I want** Escale to find my hotel in OpenStreetMap, **so that**
> its address, coordinates and phone number fill themselves in.

## Technical description

- **Network source "Places from OpenStreetMap"** in the preferences, off by default. Its
  description names the service contacted (Nominatim, nominatim.openstreetmap.org).
  This is Escale's first network-source switch; S039 will gather them.
- **"Complete from OpenStreetMap"** on a stay's detail, when the source is on and the
  stay has a name and a town but lacks its street, coordinates or contact. Escale
  searches Nominatim for lodgings with that name in that town (`format=jsonv2`,
  `extratags=1`, `addressdetails=1`), lists the candidates (name, street, town, kind),
  and fills only the **empty** fields of the chosen one: street, postal code, town,
  country, coordinates, telephone, e-mail, website. It never overwrites what the user
  or the ticket gave. The change is saved and synced like an edit.
- Nominatim's usage policy: a user agent naming Escale, at most one request per second,
  results cached for the session. "© OpenStreetMap contributors" under the candidates.
- The OSM object's link (`https://www.openstreetmap.org/<type>/<id>`) is kept with the
  place (`sameAs`).
- No network request when the source is off, nor when the stay is complete.

## Acceptance Criteria

### Scenario: Completing a stay from OpenStreetMap

* **Given** the source "Places from OpenStreetMap" is enabled
* **And** a stay "Hôtel du Nord" in Paris without address nor coordinates
* **When** the user chooses "Complete from OpenStreetMap" and picks the first candidate
* **Then** the stay has the candidate's address and coordinates
* **And** its name is unchanged

### Scenario: Fields given by the user are kept

* **Given** the source "Places from OpenStreetMap" is enabled
* **And** a stay "Hôtel du Nord" in Paris whose telephone was typed by the user
* **When** the user completes it from a candidate with another telephone
* **Then** the stay keeps the telephone typed by the user

### Scenario: The source is disabled

* **Given** the source "Places from OpenStreetMap" is disabled
* **When** the user opens a stay without address
* **Then** no "Complete from OpenStreetMap" action is shown
* **And** no network request is made

## Notes

- Child of S023 (split validated by the maintainer, 2026-11-28).
- Delivered in 0.36.0. `escale_core.osm` (Nominatim client with the standard library:
  no new dependency), `settings.NetworkSources` (the switches, under
  `network_sources` in the settings file), `escale_flet.place_search` (the candidates
  dialog, a bottom sheet under 450 px, rebuilt when the window crosses it).
- Nominatim's `jsonv2` fields (`category`, `type`, `extratags`, `osm_type`, `osm_id`)
  were checked in its documentation; no request to the real service could be made
  from the development environment (network policy), so the client is tested with a
  fake answer only.
