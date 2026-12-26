---
id: S095a
title: "Connect to a CalDAV server"
epic: sync
depends_on: [S095]
status: done
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller whose calendar is not on Nextcloud, **I want** Escale to connect to
> my CalDAV server, **so that** my trips are in my calendar.

## Technical description

- A `CalDav` adapter: the calendar operations of the Nextcloud one, on the DAV root the
  server gives — the address as typed, else `/.well-known/caldav` (RFC 6764) — and no
  files (`has_files` is false).
- The account tries Nextcloud first, then CalDAV when no Nextcloud answers, and keeps
  which one (`kind` in the settings) to come back to it at the next start.
- Without files, connecting creates no `Escale` folder, and ticket files, passes and
  the inbox are not synced: they stay on the device.
- CI: a Radicale container, as the `nextcloud` job.

## Acceptance Criteria

### Scenario: A Radicale calendar

* **Given** a CalDAV server that is not a Nextcloud
* **When** the user connects to it and picks a calendar
* **Then** their trips are written to its calendar, and no files are asked of it

### Scenario: Nextcloud as before

* **Given** a Nextcloud server
* **When** the user connects to it
* **Then** both the calendar and the Escale folder are used, as today

## Notes

- 2026-12-26 (todo): split from S095, validated by the maintainer ("Oui je valide,
  enchaîne S095a").
- 2026-12-26 (done): checked against a real Radicale 3.9 here and in the CI's new
  `caldav` job (connect, a calendar created, an event written, read, listed by
  sync-collection and deleted; the account falling back from Nextcloud to CalDAV).
