---
id: S081
title: "Offer the next journey to other apps"
epic: comfort
depends_on: [S041c]
status: proposed
estimate: M
bdd: true
updated: "2026-12-10"
---

## User story

> **As a** traveller, **I want** other apps on my phone (a watch bridge, an automation
> app, a home-screen widget) to know my next departure, **so that** they show it or act
> on it without my copying anything.

## Technical description

- What exists already: the trips are calendar events in KDE Itinerary's format
  (S007), which any calendar app or widget reads once the calendar is synced; and
  Escale receives what other apps share to it (S025b). This story adds what a calendar
  does not carry: the live state of the next departure.
- A read-only content provider, `content://io.github.jaegerbobomb.Escale.trips/next`:
  the next departure (kind, number, from, to, booked and expected times, platform,
  gate, cancelled) and the rest of the current trip's segments, as rows. No barcode, no
  booking reference, no traveller's name.
- Guarded by Escale's own permission, `io.github.jaegerbobomb.Escale.permission.READ_TRIPS`
  (protection level `dangerous`): Android asks the user before an app may read it.
- A broadcast to the apps holding that permission when the next departure changes (a
  delay, a platform), for automation apps (Tasker and the like).
- Escale writes the rows to a small file in its storage after each change; the provider
  (Kotlin, in an Escale extension) serves that file, so it answers with Escale closed.
- Escale offers it; it does not use another app's (see Notes).

## Acceptance Criteria

### Scenario: Another app reads the next departure

* **Given** an app the user allowed to read Escale's trips, and a train at 10:12
* **When** it queries the next departure
* **Then** it gets TGV 6613, Paris Gare de Lyon, 10:12, platform 7

### Scenario: Not allowed

* **Given** an app the user did not allow
* **When** it queries the next departure
* **Then** Android refuses it, and Escale gives nothing

## Notes

- 2026-12-10 (proposed): from the maintainer ("est-ce que nous on aurait des choses
  intéressantes à proposer en API aux autres applis ?"); low priority. To validate.
- To check before `todo`: that an Escale Flet extension can carry Android code of its
  own (a content provider and its permission), not only Dart over an existing plugin.
- The reverse (Escale using another app's routes, OsmAnd's AIDL API and the like) is
  investigation #149, low priority.
