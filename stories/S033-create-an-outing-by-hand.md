---
id: S033
title: "Create an outing by hand"
epic: outings
depends_on: [S032]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.55.0"
---

## User story

> **As a** user, **I want** to create an outing before I have any ticket, **so that** I can plan an evening and add bookings as they come.

## Technical description

- "Add → New outing…" asks for a name and a day. It makes a **planned outing**: an
  event booking named so, covering the whole day (00:00 to 23:59, local time) and marked
  pending (`reservationStatus: ReservationPending`, schema.org). The outing gets that
  name as the user's own (S036a), so it keeps it when bookings join.
- Because it covers the day, the bookings of that day join it through S032's rule (they
  start before it ends). Nothing else is needed to attach them.
- It syncs like any booking. KDE Itinerary shows it as an all-day event with that name.
- In the timeline, a planned outing shows "Planned · all day", not a time.

## Acceptance Criteria

### Scenario: Empty outing

* **Given** no outing on 12 March
* **When** the user creates "Birthday" on 12 March
* **Then** "My trips" lists an empty outing "Birthday" on 12 March

### Scenario: A booking joins it

* **Given** the outing "Birthday" on 12 March
* **When** a dinner at 20:00 on 12 March is added
* **Then** the dinner is in the outing "Birthday"

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-11-30: the maintainer chose, between a planned event and a new kind of synced
  object, the planned event ("peut-être le cas « prévu » ? Je sais pas trop"): no new
  storage or sync format. The second scenario was added then. The earlier note "never
  regrouped automatically (`X-ESCALE-TRIP`)" is not needed: the outing is its planned
  event, and its name is the user's.
- 2026-11-30, delivered in 0.55.0:
  - `escale_core.outings`: `new_outing`, `create_outing` and `is_planned`;
  - "Add → New outing…" is enabled: name and day, with the editors' date picker, a
    bottom sheet on a phone, and it follows the window across 450 px;
  - after Create, "My trips" opens on the outing, with a toast;
  - a planned outing is never the timeline's "next" card;
  - demo views `new-outing` and `outing-planned`; how-to `docs/how-to/plan-an-outing.md`.
