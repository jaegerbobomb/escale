---
id: S053
title: "Watched folder on Linux"
epic: comfort
depends_on: [S003, S004]
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.59.0"
---

## User story

> **As a** Linux user, **I want** Escale to pick up tickets I save in a folder, **so that** downloading a ticket is enough.

## Technical description

- Preferences › Watched folder (Linux only; the group is not shown on a phone): a
  switch, off by default, and the folder, `~/Downloads` until the user chooses another
  one ("Choose…").
- While it is on, Escale looks at the folder every few seconds for **new** PDF,
  `.pkpass` and `.eml` files: modified after the switch was turned on, not hidden, and
  whose size did not change since the previous look (a download still being written is
  not taken).
- A new file raises a toast, "New ticket in Downloads: ticket.pdf", with **Import**:
  it opens the usual import confirmation (S004). Never a silent import. A file is
  offered once, even across restarts (its name and time are remembered), whether the
  user imports it or not.
- Files already in the folder when the switch is turned on are not offered.

## Acceptance Criteria

### Scenario: New ticket

* **Given** the watched folder is on
* **When** a ticket PDF is saved in it
* **Then** Escale offers to import it

### Scenario: Once only

* **Given** a ticket PDF Escale already offered
* **When** Escale looks at the folder again, after a restart
* **Then** it is not offered again

### Scenario: Off

* **Given** the watched folder is off
* **When** a ticket PDF is saved in it
* **Then** nothing is offered

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-01: `todo` then `in_progress` on the night delegation. A toast with an
  action rather than the confirmation opening by itself: a download should not take
  over the window.
- 2026-12-01, delivered in 0.59.0: `escale_core.watched` (`FolderWatch.scan`,
  `WatchedFolder`, kept in the settings file under `watched_folder`, the last 200
  offered files remembered as `name|mtime`); `Shell.watch_folder`, run every 5 s by
  `app.keep_watching`; the Preferences group, shown when the shell gives a folder
  chooser, which it does not on a phone. How-to: `docs/how-to/import-tickets-from-a-folder.md`.
  The demo's `/preferences-watched` scrolls to the group at 1000 px only; at 500 and
  380 px the capture stops higher (the group is in the same scrolling list).
