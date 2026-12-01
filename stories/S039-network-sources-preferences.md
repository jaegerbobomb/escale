---
id: S039
title: "One switch per network source"
epic: live
depends_on: []
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.57.0"
---

## User story

> **As a** privacy-minded user, **I want** to choose which online services Escale may call, **so that** nothing leaves my device without my consent.

## Technical description

- Preferences → Online services: one switch per source, with what is sent and to whom.
  The group exists since S023a with its first source, "Places from OpenStreetMap"
  (Nominatim and Overpass). The sources that do not exist yet (Transitous, weather,
  operator imports, pkpass updates, map tiles, Matrix) are not listed ahead of time:
  each story that adds one adds its switch, its row and its declaration below.
- **Off by default, all of them** (decided 2026-12-01): a source is turned on by the
  user, in Online services or where a feature offers it.
- The sources are declared in the core (`escale_core.sources`: key, title, what is
  sent, hosts), and the Preferences rows come from there.
- **The core checks the switch, not only the UI**: an adapter is given whether its
  source is on, and when it is off it raises `SourceOff` before any request.
- **A test keeps it so**: any core module that can reach the network (`urllib.request`,
  `http.client`, `socket`, `caldav`, `httpx`, `requests`, `aiohttp`) must be declared,
  with its source or as the user's own Nextcloud account (which is set up, not switched).
- Links Escale hands to the system (a map, a booking's "manage" page) are not sources:
  the browser or the map app sends the request, when the user clicks.

## Acceptance Criteria

### Scenario: A source turned off

* **Given** the source "Places from OpenStreetMap" is off
* **When** a stay is searched in OpenStreetMap
* **Then** no request is made

### Scenario: A source turned on

* **Given** the source "Places from OpenStreetMap" is on
* **When** a stay is searched in OpenStreetMap
* **Then** Nominatim is asked

### Scenario: No undeclared network access

* **Given** the core's modules
* **Then** every module that can reach the network is declared with its source or as the account

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-01: `todo` then `in_progress` on the night delegation ("tu peux enchaîner sur
  d'autres épiques et les passer en todo si tu le sens"). The weather scenario became
  the OpenStreetMap one: weather is S051, not there yet. The default ("to decide") was
  settled as off for every source, as S023a already did.
- 2026-12-01, delivered in 0.57.0: `escale_core.sources` (`SOURCES`, `NETWORK_MODULES`,
  `SourceOff`); `OpenStreetMap(allowed=...)` refuses before any request, `allowed`
  defaulting to off; Preferences builds its rows from `SOURCES`. The architecture test
  reads the core's modules for `urllib.request`, `http.client`, `socket`, `caldav`,
  `httpx`, `requests` and `aiohttp` imports. Reference: `docs/reference/online-services.md`.
