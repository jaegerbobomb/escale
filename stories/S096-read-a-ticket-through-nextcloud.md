---
id: S096
title: "Read a ticket through your Nextcloud"
epic: import
depends_on: [S009a, S008b]
status: todo
estimate: M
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
  `Escale/Inbox/` (the folder the user tags for that app's flow, explained in the doc),
  then syncs until the event comes back (a few minutes at most), and shows it as an
  import found (S003); nothing comes back → it says so and keeps the file (S064).
- Escale checks nothing on the server it cannot see: the doc says how to install the
  app and set its flow; the preferences link to that doc.
- Not in this story: an Escale "light" build without the extractor on Linux (a
  packaging decision once this works).

## Acceptance Criteria

### Scenario: A PDF read by Nextcloud

* **Given** a phone connected to a Nextcloud with that app's flow on `Escale/Inbox`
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
