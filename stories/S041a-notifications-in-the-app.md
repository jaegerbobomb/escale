---
id: S041a
title: "Notify changes on Linux while Escale is open"
epic: live
depends_on: [S040b, S045]
status: todo
estimate: M
bdd: true
updated: "2026-12-07"
---

## User story

> **As a** traveller, **I want** a notification when my train or flight changes while
> Escale runs, **so that** I do not have to keep looking at it.

## Technical description

- A change found by a refresh (S040b for trains, S045 for a boarding pass's gate and
  boarding time) and worth telling (a delay of 5 min or more, a platform or gate, a
  cancellation) becomes one notification per change, grouped per segment.
- Linux: a desktop notification through the freedesktop service
  (`org.freedesktop.Notifications.Notify` on the session D-Bus). The Python client is
  chosen and its licence checked first (candidates: `jeepney`, MIT, pure Python; or
  `gdbus call`, part of GLib, no new dependency). Android is S041c.
- Only while the app runs; S041b covers the rest.

## Acceptance Criteria

### Scenario: Platform change

* **Given** a tracked train on platform 7
* **When** a refresh finds platform 9
* **Then** a notification says "Platform now 9"

### Scenario: Gate change

* **Given** a boarding pass that the airline updates
* **When** a refresh finds gate K40
* **Then** a notification says "Gate now K40"

## Notes

- Split from S041 on 2026-12-03 (investigation #115). To validate.
- 2026-12-06: validated by the maintainer ("les stories en attente").
- 2026-12-07 (proposed): re-scoped to Linux. Android's local notification needs a
  Flet extension wrapping a Flutter plugin (as S025b's share extension), its licence
  checked, and an APK build to see it work: S041c. Both together are over a day.
- 2026-12-07: split validated by the maintainer ("je valide les proposed").
