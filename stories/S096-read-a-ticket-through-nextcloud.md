---
id: S096
title: "Read a ticket through your Nextcloud"
epic: import
depends_on: [S009a, S008b]
status: done
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller on a phone (or a build without KDE's extractor), **I want** a PDF
> ticket read by my Nextcloud, **so that** I can import it without
> `kitinerary-extractor` on the device.

## Technical description

- The Nextcloud app **Automated kitinerary parsing** (`MCMic/workflow_kitinerary`,
  AGPL-3.0, Nextcloud 32–35, a static `kitinerary-extractor` inside) turns a file put in
  a tagged folder into a calendar event; its events carry the JSON-LD in
  `X-KDE-KITINERARY-RESERVATION`, the property Escale already reads when it pulls the
  calendar (S008b).
- Where no extractor runs locally (Android today, a light build later), importing a
  file Escale cannot read offers **Read with my Nextcloud**: Escale uploads it to
  `Escale/Reader/` (the folder the user tags for that app's flow, explained in the doc),
  then syncs until the event comes back (a few minutes at most), and shows it as an
  import found (S003); nothing comes back → it says so and keeps the file (S064).
- Escale checks nothing on the server it cannot see: the doc says how to install the
  app and set its flow; the preferences link to that doc.
- Not in this story: an Escale "light" build without the extractor on Linux (a
  packaging decision once this works).

## Acceptance Criteria

### Scenario: A PDF read by Nextcloud

* **Given** a phone connected to a Nextcloud with that app's flow on `Escale/Reader`
* **When** the user imports a PDF ticket and chooses "Read with my Nextcloud"
* **Then** the train it holds is shown to be added, as an import from the device would

### Scenario: Nothing comes back

* **Given** a Nextcloud without that app
* **When** the user chooses "Read with my Nextcloud"
* **Then** Escale says Nextcloud read nothing, and keeps the file for a manual entry

## Notes

- 2026-12-26 (proposed): from the maintainer's idea of a Nextcloud-side extraction and a
  light build; the server side already exists in that app. The end-to-end path (upload,
  event created, pulled by Escale) is untested: to check with that app in the CI's
  Nextcloud before coding.
- 2026-12-26 (todo): validated by the maintainer ("Oui").
- 2026-12-26 (done): the end-to-end path checked first, on a Nextcloud 32 here with the
  app 1.9.1 from its GitHub release (apps.nextcloud.com is not reachable from this
  environment): the app reads during the upload itself (the PUT returns once the events
  exist), names each event `<file name><UID>.ics`, and writes the JSON-LD Escale reads.
  So Escale reads the events back at once (two later looks for a slower server), then
  deletes them and the file: the bookings go through the usual import sheet, and Escale
  writes its own events. A flow on *File created* and *File updated* reads a file twice:
  the doc says *File created* only. The folder is `Escale/Reader`, not `Escale/Inbox`:
  `Escale/inbox` is already the shared files' folder (S025c), synced to every device.
  The CI's `nextcloud-reader` job sets that server up (the app, a tag, the flow through
  the OCS API; the server is restarted once the app is on, or the flow is refused) and
  runs `test_nextcloud_reader_server.py`. The phone's Inbox also offers "Read".
