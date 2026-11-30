---
id: S050
title: "Time zone and DST changes"
epic: comfort
depends_on: [S010b]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.53.0"
---

## User story

> **As a** traveller, **I want** the timeline to tell me when the clock changes, **so that** I do not miss a train after a time change.

## Technical description

- Times are already shown in the place's time zone (S010b). The timeline adds a marker
  between cards (`escale_core.clocks.clock_changes`), as KDE Itinerary does:
  - **time zone change**: a journey (train, flight, bus, ferry) that arrives at another
    UTC offset than it left, e.g. "London time: 1 h behind", after the journey;
  - **DST change**: a daylight saving transition while the traveller is in one place,
    e.g. "Clocks go back 1 h · Sun 25 Oct, 03:00", where it falls in time.
- The place's time zone (IANA) comes from KItinerary's `timezone` on a date when there
  is one, else from the place's country when that country has a single time zone
  (`zone1970.tab` of the `tzdata` package). Without one, no DST marker: better none
  than a wrong one. A journey whose ends have the same known zone is not a zone change.

## Acceptance Criteria

### Scenario: DST during a trip

* **Given** a trip from 24 to 27 October 2026 in Paris
* **Then** the timeline shows a "Clocks go back 1 h" marker on 25 October

### Scenario: Another time zone

* **Given** a train from Paris to London
* **Then** the timeline shows "London time: 1 h behind" after the train

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-11-30: taken after the maintainer's "tu peux continuer c'est très bien", as the
  first offline story of the `comfort` epic; the second scenario was added then.
- 2026-11-30, delivered in 0.53.0:
  - `escale_core.clocks`: `clock_changes` and `zone_of_country`, which reads
    `zone1970.tab` from `tzdata`, else the system's;
  - the transition is searched in UTC, because Python adds two times of one zone in
    wall-clock time;
  - the timeline adds a line before the first card after each change (`clock_change`),
    a globe for a zone change, a clock for DST;
  - demo view `trip-dst`; the London trip's views now show "London time: 1 h behind"
    and "Paris time: 1 h ahead";
  - explanation: `docs/explanation/time-zones-and-clock-changes.md`.
