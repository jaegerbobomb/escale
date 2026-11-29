---
id: S066
title: "See whether the calendar sync works"
epic: sync
depends_on: [S008a, S008b, S006b]
status: done
estimate: S
bdd: true
updated: "2026-11-29"
released_in: "0.42.0"
---

## User story

> **As a** traveller, **I want** to see when my trips last synced with the calendar, and
> why not when it failed, **so that** a sync that silently stopped does not leave my
> devices out of step.

## Technical description

- The shell keeps the outcome of the last sync run: when it ended, and the problem if
  any — a `SyncReport.problem` (server unreachable, credentials refused) or any other
  error, named by its type and message, since an unexpected one is exactly what needs
  reporting. A failed run is also written to the log.
- Preferences › Calendar shows it under the calendars, as a GNOME status line:
  "Last synced today at 14:05", or "Sync failed at 14:05: <reason>", or "Not synced
  yet" before the first run. It follows the runs while the preferences are open.
- No toast and no badge in the timeline: the sync runs every 10 minutes, and a
  repeated alert for an offline phone would be noise. (A visible sign outside the
  preferences can come later if wanted.)

## Acceptance Criteria

### Scenario: A sync that worked

* **Given** a connected account with a chosen calendar
* **When** a sync ends without a problem at 14:05
* **Then** the preferences say "Last synced today at 14:05"

### Scenario: A sync that failed

* **Given** a connected account with a chosen calendar
* **When** a sync fails at 14:05 because of an unexpected error
* **Then** the preferences say the sync failed at 14:05, with the error's type and message

## Notes

- Proposed and validated by the maintainer on 2026-11-29, after the first APK (S013):
  the phone neither received the trips from the calendar nor sent its own, and nothing
  said why. Delivered in the same PR as S013, so that the next APK shows the reason.
- Delivered in 0.42.0; the device check was done by the maintainer on 2026-11-29 (APK installed, account connected, trips synced, an `.itinerary` imported).
