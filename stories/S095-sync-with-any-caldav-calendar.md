---
id: S095
title: "Sync with any CalDAV calendar"
epic: sync
depends_on: [S006a, S007]
status: split
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller whose calendar is not on Nextcloud (Radicale, Baïkal, a mail
> provider's CalDAV), **I want** Escale to keep my trips in it, **so that** I see them
> on all my devices without running Nextcloud.

## Technical description

- Today (checked 2026-12-26): the account is Nextcloud only. `nextcloud.endpoints()`
  always adds `/remote.php/dav` to what the user types, and connecting needs the
  `Escale` files folder: another CalDAV server fails.
- The account asks for a server address; Escale finds its CalDAV service by RFC 6764
  (`/.well-known/caldav`, then the address as typed), and Nextcloud is recognised as
  today (calendars **and** files).
- On a CalDAV server without Nextcloud's files, only the calendar is synced: bookings
  and their reminders (S007, S065). Ticket files, passes and the inbox stay on the
  device, and the preferences say so.
- The app password stays in the keyring (S006b, S069) whatever the server.

## Acceptance Criteria

### Scenario: A Radicale calendar

* **Given** a CalDAV server that is not a Nextcloud
* **When** the user connects to it and picks a calendar
* **Then** their trips are written to it, and the preferences say ticket files stay on
  this device

### Scenario: Nextcloud as before

* **Given** a Nextcloud server
* **When** the user connects to it
* **Then** both the calendar and the `Escale` folder are used, as today

## Notes

- 2026-12-26 (proposed): asked by the maintainer before 1.0 ("proposer un calendrier
  caldav standard si on n'a pas nextcloud"). Tested against a Radicale container in CI
  as the `nextcloud` job tests Nextcloud.
- 2026-12-26 (split): validated, then split by the maintainer's go into S095a (the
  connection, no files) and S095b (what the screens say).
