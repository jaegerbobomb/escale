---
id: S041c
title: "Notify changes on Android while Escale is open"
epic: live
depends_on: [S041a, S025b]
status: todo
estimate: M
bdd: true
updated: "2026-12-07"
---

## User story

> **As a** traveller with Escale on my phone, **I want** a notification when my train or
> flight changes while Escale runs, **so that** I do not have to keep looking at it.

## Technical description

- The changes S041a finds (a delay of 5 min or more, a platform or a gate, a
  cancellation), shown as Android local notifications, one per change, grouped per
  segment.
- A Flet extension wrapping a Flutter plugin, built into the APK as S025b's
  `escale-share` is. The plugin is chosen and its licence checked first (candidate:
  `flutter_local_notifications`, BSD-3-Clause, compatible with GPL-3.0: to check on
  pub.dev). Android 13 and later ask the user for the notification permission the first
  time one is needed.
- Only while the app runs; S041b covers the rest.

## Acceptance Criteria

### Scenario: Platform change on the phone

* **Given** a tracked train on platform 7, Escale open on Android
* **When** a refresh finds platform 9
* **Then** an Android notification says "Platform now 9"

### Scenario: Permission refused

* **Given** the user refused notifications to Escale
* **When** a refresh finds a change
* **Then** the change is shown in the app only, without an error

## Notes

- Split from S041a on 2026-12-07 (proposed), to validate.
- 2026-12-07: validated by the maintainer ("je valide les proposed").
