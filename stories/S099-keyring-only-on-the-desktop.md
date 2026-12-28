---
id: S099
title: "No keyring on a phone"
epic: packaging
depends_on: [S069]
status: done
bdd: false
adr: [18]
updated: "2026-12-28"
---

## User story

> **As a** maintainer, **I want** the phone's build without the desktop's password store,
> **so that** it has no native package it does not use (ADR-0018).

## Technical description

- `keyring` and `jeepney` only where `platform_system != "Android"` (`escale-core`'s
  dependencies); `escale_flet.app` imports `SystemKeyring` only off a phone.
- The APK then holds neither cryptography nor cffi, SecretStorage, jeepney.

## Acceptance Criteria

- The APK's `sitepackages.zip` has no `keyring`, `cryptography` nor `cffi` (checked in
  the `android` CI job).
- On the desktop the password still goes to the system keyring (S006b's tests).

## Notes
- 2026-12-28 (proposed): from investigation #171 (ADR-0018).
- 2026-12-28 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
- 2026-12-28 (done): `keyring` is wanted where `platform_system != "Android"`, and
  `jeepney` too: `flet build` installs a phone's packages with Linux's `sys_platform`
  but Android's `platform_system`, as the APK shows (urllib3-future's qh3, under such a
  marker, is not in it). `escale_flet.app` imports `SystemKeyring` only off a phone.
  The `android` CI job now lists the APK's packages (`tools/apk_contents.py`) and fails
  if keyring, cryptography, cffi, SecretStorage or jeepney is there; that check runs
  on this PR's APK for the first time, so the marker is proven there, not here.
