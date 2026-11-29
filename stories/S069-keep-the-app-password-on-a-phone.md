---
id: S069
title: "Keep the app password on a phone"
epic: sync
depends_on: [S006b, S013]
status: done
estimate: S
bdd: true
updated: "2026-11-29"
released_in: "0.43.0"
---

## User story

> **As a** traveller on Android, **I want** Escale to remember my Nextcloud app
> password, **so that** I do not type it again each time the app starts.

## Technical description

- On Linux the app password is in the system keyring (S006b). Android has no
  keyring that Python's `keyring` reaches, so the app keeps it in memory only (S013)
  and the account is connected again at each start.
- On a phone (Android, later iOS), the password goes to **`flet-secure-storage`**,
  Flet's own extension (Apache-2.0, compatible with GPL-3.0), version-locked with Flet.
  It wraps `flutter_secure_storage`, which encrypts with a key held by the Android
  Keystore and stores in the app's private storage (checked in its README, version
  10.3.1, the one `flet-secure-storage` 1.1.3 embeds: AES-GCM data, its key wrapped by
  an RSA OAEP key of the Keystore).
- A `Passwords` adapter in `escale-flet` (the core never imports Flet, ADR-0002):
  `get`, `set`, `delete`, the same contract as `SystemKeyring`. If the secure storage
  is not available, the password stays in memory and the preferences say so, as now.
- Disconnecting removes it. Uninstalling the app removes it (app-private data).
- Linux and the web keep the system keyring: the extension is used on phones only.

## Acceptance Criteria

### Scenario: The account comes back after a restart

* **Given** an account connected on a phone
* **When** the app is closed and opened again
* **Then** the account is connected without typing the app password

### Scenario: Disconnect forgets it

* **Given** an account connected on a phone
* **When** the user disconnects
* **Then** the secure storage no longer holds the app password

## Notes

- Asked by the maintainer on 2026-11-29 while testing the APK ("il me faudrait la
  conservation des identifiants").
- Checked: `flet-secure-storage` 1.1.3 on PyPI requires `flet==1.1.3`; its wheel holds
  the Apache-2.0 licence. The device check (restart, then connected) is the
  maintainer's, as for S013.
- 2026-11-29: validated by the maintainer (`todo`).
- Android's auto backup is turned off for the app
  (`[tool.flet.android.manifest_application] allowBackup = false`): restored on another
  device, the encrypted password could not be decrypted ("Failed to unwrap key",
  flutter_secure_storage's README). The trips are in Nextcloud anyway.
- 2026-11-29, first device check: after a restart the account was not connected. A Flet service created before the page reaches the phone answers nothing, and the app read the password at start, before showing anything; the password is now read once the page (and the storage with it) has been sent (`restore_account`, red → green: `test_the_password_is_read_once_the_storage_reached_the_phone`). The maintainer also could not tell which APK was installed: the version and, on a test APK, its commit and CI build (`ESCALE_BUILD`, from `packaging/android/build-info.txt` written by CI) are shown in About Escale (S070).
- Delivered in 0.43.0; the maintainer checked it on a phone: the account stays connected after a restart.
