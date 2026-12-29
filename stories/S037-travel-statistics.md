---
id: S037
title: "Travel statistics"
epic: browse
depends_on: [S035]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.51.0"
---

## User story

> **As a** traveller, **I want** to see how far and how I travelled, **so that** I can watch the environmental impact of my trips.

## Technical description

- The **Statistics** tab, empty until now, shows a summary per year (a switcher: the
  years with bookings, most recent first, and "All").
- Figures, computed locally from the bookings (`escale_core.statistics`), as KDE
  Itinerary's statistics page does (`src/app/statisticsmodel.cpp`):
  - **Trips**: the trips that start in the year and hold at least one transport;
  - **Distance** and **CO₂**, in total and by mode (flight, train, bus, ferry, rental
    car), with the number of journeys;
  - **Nights** in a stay (check-in to check-out dates);
  - **Countries**: those of the stations, airports and stays (their address's
    country code).
- A booking counts in the year it starts; cancelled bookings do not count.
- **Distance**: as the crow flies between the departure and arrival places (their `geo`
  coordinates, as KDE Itinerary's `LocationHelper::distance`). A journey whose places
  have no coordinates counts as a journey but adds no distance, and the page says how
  many such journeys there are.
- **CO₂**: distance × an average emission per passenger-kilometre by mode. The factors
  are KDE Itinerary's (g/km: flight 285, train 14, bus 68, car 158, ferry 113), which
  its source says come from Wikipedia's "Environmental impact of transport" article. The
  page says it is an estimate and where the factors come from.
- No live data (KDE Itinerary prefers a journey's own CO₂ from its public transport
  backend when there is one); that comes with the `live` epic.

## Acceptance Criteria

### Scenario: Year summary

* **Given** two train trips and one flight in 2026
* **Then** the 2026 statistics show the distance by mode and a CO₂ estimate

### Scenario: Another year

* **Given** a trip in 2025 and a trip in 2026
* **When** the user picks 2025
* **Then** only the 2025 trip is counted

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-11-30: taken during the night the maintainer delegated ("je te laisse avancer
  sur les épiques, considère que je valide"): the last story of the `browse` epic. The
  second scenario was added then.
- KDE Itinerary's factors read in `src/app/statisticsmodel.cpp` (`emissionPerKm`, with
  the comment "from https://en.wikipedia.org/wiki/Environmental_impact_of_transport");
  the Wikipedia article itself was not checked.
- 2026-11-30, delivered in 0.51.0:
  - `escale_core.statistics` (`summary`, `years`, `EMISSIONS`) and `escale_core.geo`
    (`distance_m`, which `osm` now uses too, and `coordinates`);
  - the Statistics tab (`statistics_view`): a year choice, defaulting to this year if it
    has trips, else the most recent; five tiles; the modes as a boxed list; the note on
    the CO₂ factors;
  - demo view `statistics-year`, whose London stations and airports get rounded
    coordinates;
  - explanation: `docs/explanation/how-statistics-are-computed.md`.
- 2026-12-29 (fix): bookings written in other languages counted a country more than
  once ("Sénégal", "Senegal", "SN": three). A country is counted by its ISO code, its
  name recognised in English, the user's language or a seller's
  (`countries.BOOKING_LANGUAGES`); `test_a_country_written_in_another_language_is_counted_once`,
  red then green.
