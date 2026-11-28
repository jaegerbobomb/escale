---
id: S010c
title: "Segment card densities"
epic: timeline
depends_on: [S010b]
status: done
bdd: true
updated: "2026-11-28"
released_in: "0.35.0"
adr: [7]
---

## User story

> **As a** traveller, **I want** cards that show more or less depending on where I am,
> **so that** a disruption stands out and lists stay compact.

## Technical description

- One card component, three densities (mockup "Carte-segment — 3 densités"): compact
  (lists), detailed (timeline, S010b), disruption (cancellation in focus, recovery
  action visible without a click).
- **Compact**: in a trip's timeline, a segment that is over (it ended before now) is one
  line: icon, title, day and time. It still opens its detail.
- **Disruption**: a cancelled booking (`reservationStatus` `ReservationCancelled`, the
  only source until the `live` epic) gets an accented error card with a "CANCELLED"
  band; the recovery actions that exist today are on the card: the booking's manage
  link ("Manage booking on <site>") when the ticket has one, and "Ticket". A cancelled
  booking is never the "next" one.
- "See alternatives" comes with S042 (alternative connections, Transitous).

## Acceptance Criteria

### Scenario: A cancelled train uses the disruption card

* **Given** a current trip with a cancelled train
* **When** the "Current" tab is shown
* **Then** that train's card shows the cancellation and a "Manage booking" action

### Scenario: A finished segment is compact

* **Given** a current trip whose first train has arrived
* **When** the "Current" tab is shown
* **Then** that train's card is one line and the next one is detailed

## Notes

- Child of S010 (split validated by the maintainer, 2026-11-24). Cancellations come
  from real-time data (`live` epic); until then only from the ticket's own status.
- 2026-11-24: validated by the maintainer (`todo`).
- 2026-11-28, asked before coding (the mockup is not in the repository): "See
  alternatives" is left to S042, the first scenario now expects the action that exists
  ("Manage booking"); the compact density is used for the segments that are over.
  Both answers from the maintainer.
- Delivered in 0.35.0: `timeline.density(r, now)` picks the card; a disruption card is
  out of the boxed list, like the "next" one, with a red band and a 2 px error border.
  "Ticket" stays on a cancelled booking's card: the ticket is the proof for a refund.
