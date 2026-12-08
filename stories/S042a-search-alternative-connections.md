---
id: S042a
title: "Search alternative connections"
epic: live
depends_on: [S040a, S040b]
status: done
bdd: true
updated: "2026-12-08"
released_in: 0.87.0
adr: [14]
---

## User story

> **As a** traveller with a cancelled train or a missed connection, **I want** to see the
> other ways to reach my destination, **so that** I can pick one quickly.

## Technical description

- From the disruption card ("Find another connection…", next to "Manage booking") and
  from the segment's detail menu: a sheet lists the journeys Transitous finds from the
  booking's departure station to its arrival station, leaving from now (or from the
  booked time, if later). Each row: departure and arrival times, the trains or buses
  and their numbers, the changes, the duration. Cancelled journeys are left out.
- Transitous's `plan` (`api/v1/plan`, checked 2026-12-07), with the "Live trains from
  Transitous" source (S039): nothing is asked while it is off, and the sheet says so.
- Picking a journey is S042b; here the sheet only lists them.

## Acceptance Criteria

### Scenario: Alternatives to a cancelled train

* **Given** a cancelled train from Paris Gare de Lyon to Lyon Part-Dieu
* **When** the user chooses "Find another connection…"
* **Then** the sheet lists the next trains to Lyon Part-Dieu, with their times

### Scenario: Live trains off

* **Given** the "Live trains from Transitous" source is off
* **When** the user chooses "Find another connection…"
* **Then** the sheet says that live trains are off in Preferences, and nothing is asked

## Notes

- Split from S042 on 2026-12-07 (proposed), to validate.
- 2026-12-07: validated by the maintainer ("je valide les proposed").
- 2026-12-08: built behind a journey planner port, at the maintainer's request ("clean
  architecture", to change provider if Transitous goes away or is asked too often):
  ADR-0014. Transitous is one adapter; the app gates, caches (2 min) and limits
  (6 a minute) whatever provider it uses. The sheet lists at most six journeys, so it
  fits a phone. "Find another connection…" is on the cancelled card and in the menu of
  any train's or bus's detail.
