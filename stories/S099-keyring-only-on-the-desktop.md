---
id: S099
title: "No keyring on a phone"
epic: packaging
depends_on: [S069]
status: proposed
estimate: S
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
