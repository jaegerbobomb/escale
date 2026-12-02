---
id: S029b
title: "Add a flight by hand"
epic: timeline
depends_on: [S029a]
status: done
released_in: 0.67.0
bdd: true
updated: "2026-11-28"
---

## User story

> **As a** traveller, **I want** to add a flight that no ticket file gave Escale, **so
> that** my timeline has it.

## Technical description

- Child of S029. "Add → Flight" opens the flight editor (S029a) empty, with the
  departure and arrival airports chosen by IATA code; each airport gives its name and
  time zone, so that times are entered in local time.
- The airport table (`data/airports.csv`: IATA code, English name, country,
  coordinates, IANA time zone) is built by `tools/airports_from_wikidata.py` and ships
  with the app (about 0.5 MB, read on the device, no network):
  - airports from Wikidata (CC0): an IATA code of best rank, coordinates, not
    dissolved; two items with the same code: the one with more Wikipedia articles;
  - time zones computed from the coordinates at build time with `timezonefinder`
    (MIT), whose boundaries are timezone-boundary-builder's, from OpenStreetMap (ODbL):
    credited in the file and in About. Wikidata alone gives an IANA zone for about
    three airports in four (6,847 of 9,138, checked 2026-12-01).
- Every flight editor gets a "Airport" field (IATA code) in Departure and in Arrival;
  under it, the airport's name, or "Unknown airport code" (the flight cannot be saved
  with one). A known airport writes `departureAirport`/`arrivalAirport` (name, IATA
  code, coordinates, country) and its time zone in the times, as KItinerary does
  (`timezone` of the time object); the date and time typed are read in that zone.
- Saving adds a `FlightReservation` to the store and sends it to the calendar.

## Acceptance Criteria

### Scenario: Unknown airport

* **Given** the flight editor opened from "Add → Flight"
* **When** the user types "XQZ" as the departure airport
* **Then** the editor says the airport code is unknown and cannot save

### Scenario: Add a flight

* **Given** the flight editor opened from "Add → Flight"
* **When** the user enters AF 718 from CDG to LHR with its times and saves
* **Then** the flight is in the timeline with Paris and London times

## Notes

- 2026-11-28: split of S029 approved by the maintainer; waits for the airport data
  investigation.
- 2026-12-01: investigation #52 done during the delegated night (see the issue): the
  table is built from Wikidata and timezonefinder; English names only in v1.
- 2026-12-02: the ODbL credit (About, CSV header) validated by the maintainer.
