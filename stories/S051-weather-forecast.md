---
id: S051
title: "Weather forecast"
epic: comfort
depends_on: [S039, S010b]
status: done
bdd: true
adr: [11]
updated: "2026-12-01"
released_in: "0.60.0"
---

## User story

> **As a** traveller, **I want** the weather at my destination on arrival day, **so that** I pack and plan accordingly.

## Technical description

- Source: MET Norway's Locationforecast 2.0 (ADR-0011), a source of S039 ("Weather from
  MET Norway"), **off by default**. It is sent a place's coordinates only (4 decimals),
  with Escale's `User-Agent`; answers are cached until they expire.
- Places: those with coordinates (`geo`) in the booking: a journey's arrival, a stay, an
  event's venue, a car's pick-up. No coordinates, no forecast.
- In the timeline, such a booking's card shows a chip for its day when that day is in
  the forecast's range (about nine days): the day's lowest and highest temperature and
  an icon for the weather around the booking's time, e.g. "☀ 14–22 °C".
- The forecasts of the trip on screen are fetched in the background when it is shown and
  the source is on; the timeline is shown at once and gains the chips when they arrive.
  A failure shows nothing (no error toast for the weather).
- "Data from MET Norway" is credited in Preferences, under the source.

## Acceptance Criteria

### Scenario: Forecast shown

* **Given** the weather source is on and an arrival in Lyon tomorrow
* **Then** the arrival card shows tomorrow's forecast for Lyon

### Scenario: Source off

* **Given** the weather source is off and an arrival in Lyon tomorrow
* **Then** no request is made and the card shows no forecast

### Scenario: Too far ahead

* **Given** the weather source is on and an arrival in Lyon in three weeks
* **Then** the card shows no forecast

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-01: `todo` then `in_progress` on the night delegation, now that S039 lets a
  source stay off by default. ADR-0011 (proposed) records the choice of MET Norway; it
  could not be tried from the session (`api.met.no` is not reachable from it), so the
  answers in the tests follow MET Norway's documented format.
- 2026-12-01, delivered in 0.60.0: `escale_core.weather` (`MetNorway`, `hours`,
  `day_weather`, `trip_weather`), the source `weather` in `escale_core.sources`;
  `Shell.load_weather` after each refresh, on opening a trip and on closing
  Preferences; the chip in `timeline.weather_chip`. Not tried against the live service
  (it cannot be reached from the session): to check on a device before ADR-0011 is
  accepted. How-to: `docs/how-to/see-the-weather.md`.
