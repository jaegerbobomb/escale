---
id: S041c
title: "Notify changes on Android while Escale is open"
epic: live
depends_on: [S041a, S025b]
status: done
bdd: true
updated: "2026-12-15"
released_in: 0.90.0
adr: [15]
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
- 2026-12-09: delivered. Plugin: `flutter_local_notifications` 22.3.3 (BSD-3-Clause,
  pub.dev), the last on AGP 8 and compileSdk 36; 23.0.0 needs AGP 9.1.1, which Flet
  1.1.3's template does not have (AGP 8.13.2). Java desugaring enabled in
  `packaging/android` (`gradle_dependencies`, `compile_options`). ADR-0015.
- One notification per notice, as on Linux: per segment and refresh, its changes as
  lines, grouped by segment (`groupKey`), rather than one per change.
- The shell no longer skips phones (S041a's "not on a phone" test is replaced): the
  device's notifier is picked by `app.notifier_for`.
- On a phone only live trains are told: pass updates do not run there yet (S078).
- Not checked from the dev container (no Android SDK): a notification shown on a phone,
  the permission prompt, the small icon (the launcher's). CI checks that the APK carries
  the plugin's code and `POST_NOTIFICATIONS`; the rest is checked on the CI's APK.
- No screen of Escale changes (the permission prompt is Android's): no screenshots.
- 2026-12-15 (fix): on the maintainer's phone the small icon was "a big empty disc".
  Android draws it from the image's alpha, and the launcher's icon is opaque. Escale
  now ships a white silhouette of its suitcase and paper plane,
  `packaging/android/res/drawable/ic_stat_escale.xml`, copied into the app's `res` by
  `flet build` (`tool.flet.android.res_dir`, read in Flet 1.1.3's `build_base.py`),
  and initialises the plugin with it. Red → green test:
  `test_s041c_notification_icon.py`; CI checks the icon's name in the APK's resource
  table. To check on a phone: the icon itself.

