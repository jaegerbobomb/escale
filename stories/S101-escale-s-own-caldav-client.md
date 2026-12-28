---
id: S101
title: "Escale's own CalDAV client"
epic: packaging
depends_on: [S006a, S095a]
status: proposed
estimate: M
bdd: false
adr: [18]
updated: "2026-12-28"
---

## User story

> **As a** maintainer, **I want** the calendar sync on Escale's own CalDAV requests,
> **so that** the APK holds neither lxml nor PyYAML (ADR-0018).

## Technical description

- The adapters behind the Nextcloud and CalDAV ports talk CalDAV/WebDAV through
  niquests and `xml.etree`: discovery (`/.well-known/caldav`, principal, calendar home),
  `PROPFIND`, `REPORT` (`sync-collection`, `calendar-query`), `GET`/`PUT`/`DELETE` with
  ETags, `MKCALENDAR`, and the WebDAV files of S055 and S096.
- The `caldav` library leaves the dependencies; the errors keep their names (S008c's
  conflicts, S095a's refused writes).

## Acceptance Criteria

- The `nextcloud` and `caldav` CI jobs, against real servers, pass unchanged.
- The APK holds no `lxml` nor `yaml`.

## Notes

- 2026-12-28 (proposed): likely past ~300 lines: to split when it is taken (discovery
  and reading first, then writing).
- 2026-12-28 (proposed): from investigation #171 (ADR-0018).
