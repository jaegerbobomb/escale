---
id: S036d
title: "Delete a trip"
epic: browse
depends_on: [S036b]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.50.0"
---

## User story

> **As a** traveller, **I want** to delete a trip, **so that** cancelled plans go away.

## Technical description

- **Delete Trip…** in the main menu removes its bookings after a confirmation, here and
  in the calendar: the adapter learns `DELETE` (with `If-Match`), and the store keeps a
  record of the events to delete until the next sync sends them. An event holding
  bookings of another trip too is written again without the deleted ones.
- A deleted event that changed elsewhere in the meantime (`412`): the server wins, as
  for any conflict (S008c), and the trip comes back.

## Acceptance Criteria

### Scenario: Delete

* **Given** a trip with two bookings
* **When** the user deletes the trip and confirms
* **Then** the trip and its bookings are gone, on every device after sync

## Notes

- Split from S036 on 2026-11-30 (first as part of S036c, moved out the same day).
- 2026-11-30, delivered in 0.50.0: `NextcloudServer.delete_event` (`DELETE` with
  `If-Match`; `404` is fine, `412` is `EventChanged`), checked against the real Nextcloud
  in CI (`test_delete_event_with_its_etag`). `ReservationStore.delete` /
  `doomed_events` / `event_deleted` (SQLite schema 7: `doomed_events`). The sync deletes
  them after the uploads and before writing events. An event changed elsewhere comes
  back, whether the pull or the `DELETE` finds it. A pull skips a doomed event as long
  as it is unchanged. The main menu has **Delete this trip…**, with a confirmation that
  names the trip and counts its bookings, then a toast. Ticket files stay in Nextcloud.
  Demo view `trip-delete`. How-to: `docs/how-to/delete-a-trip.md`.
- 2026-11-30, in review (CI against Nextcloud 31): a `DELETE` with `If-Match` on an
  event already gone gets `412`, not `404` (If-Match fails on a missing resource). The
  adapter now asks for the event after a `412`: gone is done, still there is
  `EventChanged`. Red → green: `test_deleting_an_event_already_gone_is_fine`, against
  a local server that answers as Nextcloud does.
