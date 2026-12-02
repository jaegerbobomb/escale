---
id: S051
title: "Weather forecast"
epic: comfort
depends_on: [S039, S010b]
status: done
bdd: true
adr: [11]
updated: "2026-12-02"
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

### Scenario: An hour later

* **Given** a forecast received for Lyon
* **When** the trip is shown again more than an hour later
* **Then** Escale asks MET Norway with "If-Modified-Since" and keeps the forecast on a 304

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
- 2026-12-01, fixed in 0.60.1: the maintainer saw no forecast on the phone with the
  source on. Likely cause, not confirmed on the device: Python's `urllib` finds no
  certificate store on Android, so every HTTPS request failed and the failure was only
  logged. The weather and OpenStreetMap now go through `escale_core.http`, on niquests,
  the client the Nextcloud sync already uses there (through caldav). Preferences now
  says under the source how the last forecasts went: "Updated today at 08:12: 2
  forecasts.", "Weather failed …: <reason>", or "Nothing to forecast: no booking with
  coordinates …", the other likely cause. Tests:
  `test_requests_go_through_the_stack_nextcloud_uses`,
  `test_preferences_say_when_the_weather_failed`,
  `test_preferences_say_when_no_place_has_coordinates`,
  `test_preferences_say_when_it_last_worked`.
- 2026-12-02: completed after reading MET Norway's revised terms (2026-11-05): a kept
  answer is checked again with `If-Modified-Since`, `Expires` is honoured when longer
  than an hour, a 203 (deprecated) is logged, and the credit links the CC BY 4.0
  licence. ADR-0011 accepted.
