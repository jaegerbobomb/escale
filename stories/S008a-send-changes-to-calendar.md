---
id: S008a
title: "Send local reservations to the calendar"
epic: sync
depends_on: [S006b, S007, S014]
status: done
estimate: M
bdd: true
updated: "2026-11-27"
adr: [4]
released_in: "0.20.0"
---

## User story

> **As a** traveller who imports a ticket on my laptop, **I want** it written to my
> Nextcloud calendar, **so that** my other devices and KDE Itinerary can get it.

## Technical description

- Child of S008. The local store keeps, per reservation, the event `UID` and the last
  known `ETag`, and an outbox of what has not reached the server yet (added, changed).
- Core service `sync`, push half: for each outbox entry, `PUT` the event of S007 to the
  calendar chosen in the preferences — `If-None-Match: *` for a new one, `If-Match:
  <etag>` for a change — then store the new ETag and clear the entry.
- When the push runs: after an import or an edit, at start, and every 10 minutes while
  the app is open. No account, no calendar chosen, or no network: the outbox waits, the
  app works as before.
- A `412` is left in the outbox for S008c; until then it is retried at the next push.
- Deleting a reservation is not in the app yet (S036); when it comes, it goes through
  the same outbox (`DELETE` with `If-Match`).
- Tested against the fake Nextcloud, and against the real one in the CI's `nextcloud`
  job.

## Acceptance Criteria

### Scenario: An imported reservation reaches the calendar

* **Given** a device connected to a calendar
* **When** a reservation is saved on the device
* **Then** the calendar has an event holding that reservation

### Scenario: An edit made offline is sent later

* **Given** a device without network
* **When** the user edits a reservation
* **And** the network comes back
* **Then** the edit is on the server

### Scenario: Without an account nothing is sent

* **Given** a device with no Nextcloud account
* **When** a reservation is saved on the device
* **Then** the reservation is kept on the device only

## Notes

- Split from S008 (2026-11-27), validated by the maintainer (`todo`).
- 2026-11-27, implemented: `escale_core/sync.py` (`Sync.run`, one run at a time), the
  outbox in both stores (`unsent`, `sent`; SQLite table `calendar_events`, schema
  version 2), `put_event` on the server port (`If-None-Match: *` / `If-Match`, `412`
  raised as `EventChanged`). The push also runs once a calendar is chosen or created in
  the preferences. A reservation without any date has no event and stays local.
- Checked against Nextcloud 31.0.14 (local container and CI): `PUT` answers with an
  `ETag`; a second `If-None-Match: *` or a stale `If-Match` gets `412`; the event read
  back keeps `X-KDE-KITINERARY-RESERVATION` intact, escaped commas and semicolons
  included — part of issue #3 (KDE Itinerary's side is still open there).
- 2026-11-29 (found with S013's APK): choosing another calendar removed every trip from the device at the next sync (the full listing of the new calendar did not hold the events of the previous one, taken for deleted elsewhere). Now the events of another calendar go back to the outbox and are written in the chosen one under the same UID (`ReservationStore.relocate`); the previous calendar keeps its copies; only the chosen calendar's events can be taken for deleted. Choosing a calendar also reads all of it again, so that trips wrongly removed come back. Red → green: `test_choosing_another_calendar_moves_the_trips_there`, `test_choosing_a_calendar_reads_all_of_it_again`.
- 2026-11-29 (S013's APK showed "No Nextcloud answers at this address" while the calendars were listed fine): any error the server answered to a write was taken for "not a Nextcloud" and stopped the whole sync. A refused write is now `ChangeRefused` ("The server refused a change.", with the request, the item and the status); the other events and documents still go, the refused ones wait for the next sync, and the sync status names the first (S066). Tests: `test_s008a_refused_items.py`, `test_a_refused_change_is_named`.
