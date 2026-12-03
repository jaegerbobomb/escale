---
id: S041
title: "Notify changes"
epic: live
depends_on: [S040]
status: split
bdd: true
updated: "2026-12-03"
---

## User story

> **As a** traveller, **I want** a notification when my train changes, **so that** I do not have to watch the app.

## Technical description

- Local notifications (Flet 1.1) for delay over a threshold, platform change, cancellation; one per change, grouped per segment.
- Android: no push service; only while the app or a foreground service runs (to investigate). Linux: desktop notification.

## Acceptance Criteria

### Scenario: Platform change

* **Given** a tracked train on platform 7
* **When** the platform becomes 9
* **Then** a notification says "Platform now 9"

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-03: the maintainer chose notifications for the night, "surtout utile pour
  intégrer les portes dans les aéroports, l'embarquement ou les retards", and through
  ntfy rather than Google. Investigation #115: flights' gate and boarding come from
  the boarding pass's own updates (S045); a notification while Escale is closed needs
  something that watches, which a Flet app on Android does not do. Split, to
  validate: **S041a** notifications while the app is open, **S041b** a watcher on the
  user's server that publishes to ntfy (with an ADR: a new deployable part).
