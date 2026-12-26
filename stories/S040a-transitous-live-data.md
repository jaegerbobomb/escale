---
id: S040a
title: "Live data of a train from Transitous"
epic: live
depends_on: [S039]
status: done
released_in: 0.69.0
bdd: true
adr: [5]
updated: "2026-12-26"
---

## User story

> **As a** train traveller, **I want** Escale to find my train in Transitous and read
> its live departure, arrival and platform, **so that** the timeline can show them
> (S040b) without my typing anything.

## Technical description

- A new online service (S039), **off by default**: "Live trains from Transitous".
  Under its switch: what it sends (a station's coordinates or name, a day and time)
  and the attribution Transitous asks for (its sources page, OpenStreetMap).
- For a train or bus booking with a departure time, in the core
  (`escale_core.transitous`), with the API checked on 2026-12-02 (MOTIS 2):
  1. the departure stop: `reverse-geocode` on the station's coordinates
     (`type=STOP`), else `geocode` on its name;
  2. the trip: `stoptimes` at that stop around the departure (`radius` 300 m), the
     departure whose scheduled time is the booking's, and whose train number is the
     booking's when it has one (`tripShortName`, `displayName`);
  3. its live data: `trip`, read at the departure and at the arrival station (nearest
     to its coordinates, else by name): expected and scheduled times, platform
     (`track`), cancelled, and whether the data is real time (`realTime`).
- The result says why when there is none: the source is off, the network failed, no
  stop or no trip matched (the line is not covered).
- Each match is kept (stop and trip ids) so that a refresh asks `trip` only: one
  request per tracked train. Requests carry Escale's `User-Agent` with its address.

## Acceptance Criteria

### Scenario: A delayed TGV

* **Given** the live source is on and a booking for TGV 6613 from Paris Gare de Lyon to Lyon Part-Dieu
* **When** Transitous reports it 15 minutes late at Lyon Part-Dieu, platform E
* **Then** the train's live data says arrival expected 15 minutes late, platform E

### Scenario: Source off

* **Given** the live source is off
* **Then** no request is made and the live data says the source is off

### Scenario: Not covered

* **Given** the live source is on and a train Transitous does not know at that time
* **Then** the live data says the line is not covered

## Notes

- Split from S040 on 2026-12-02. Field names from real answers of
  `api.transitous.org` (2026-12-02), saved as test fixtures (trimmed).
- Transitous asks to be told on Matrix before many users poll: the maintainer's call
  before a public release that turns S040b's polling on.
- 2026-12-02: checked end to end against the live API: TGV INOUI 6613 boarded at Lyon
  Part-Dieu (a stop along its trip) found 15 min late at departure and arrival,
  platforms E and B. The timeline shows nothing yet: S038 and S040b use this.
- 2026-12-24 (S090): a booking at a time Transitous does not have is now also looked for
  by its number on its day; found at another time, it is a wrong booked time, offered to
  correct. "Not known at that time" in the scenario means a number not on that day.
- 2026-12-26 (fix, red → green `test_a_number_only_in_the_trip_id_is_found`): some feeds
  give no trip number, only the line's name (TER BreizhGo: "Nantes - Le Croisic"); the
  number is then read in the trip's id (runs of 4 to 6 digits past its date). A TER
  found on its day was "not covered" three days later, once Transitous served it from
  that feed (reported by the maintainer).
