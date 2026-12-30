---
id: S059
title: "First-run screen"
epic: packaging
depends_on: [S006, S039]
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.58.0"
---

## User story

> **As a** new user, **I want** a first screen that tells me what Escale needs, **so that** I start in a minute.

## Technical description

- On a first launch (no account set up, no trip, never welcomed), "Current" shows a
  welcome page instead of its empty state, in the style of libadwaita's status page:
  - "Welcome to Escale", one line on what it does and that nothing leaves the device
    unless the user chooses;
  - **Connect Nextcloud…** (the suggested action): opens Preferences on the account
    (S006);
  - **Use Without Sync**: the empty "Current" (S010b), Preferences › Account still
    there;
  - under them, the online-services switches (S039), each off, with what it sends.
- Either button marks the device as welcomed (a device option, `welcomed`); the page
  never comes back. An existing install with an account or trips never sees it.
- Import and "Add" stay available from the header bar while the page is shown.

## Acceptance Criteria

### Scenario: Skip sync

* **Given** a first launch
* **When** the user chooses "Use Without Sync"
* **Then** the empty timeline is shown and Preferences › Account stays available

### Scenario: Connect

* **Given** a first launch
* **When** the user chooses "Connect Nextcloud…"
* **Then** Preferences opens on the account

### Scenario: Not twice

* **Given** a device already welcomed
* **When** Escale starts again without an account or a trip
* **Then** the empty timeline is shown, not the welcome page

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-01: `todo` then `in_progress` on the night delegation. One page rather than
  steps: the switches sit under the two buttons, so nothing is forced.
- 2026-12-01, delivered in 0.58.0: `escale_flet.welcome.welcome_page`; the shell shows
  it in place of "Current"'s empty state while `_welcoming()` (device option
  `welcomed`, no account URL, no trip). The "Online services" group is shared with
  Preferences (`preferences.sources_group`). The demo marks every route welcomed but
  `/welcome`, so the other screenshots are unchanged.
- 2026-12-29 (fix): the scrollbar ran down beside the text, mid-window. What scrolls
  takes the window's width, the text staying 440 px wide;
  `test_the_page_scrolls_from_the_window_s_edge`, red then green.
- 2026-12-30 (fix): on a phone the welcome page was cut on the right: its text was a
  fixed 440 px, wider than a 412 px screen, since the scrollbar's fix (0.116.4). It is
  at most 440 px wide (`max_width`), narrower on a phone;
  `test_the_page_scrolls_from_the_window_s_edge`, red then green.
