---
id: S070
title: "About Escale"
epic: foundation
depends_on: [S069]
status: done
estimate: S
bdd: true
updated: "2026-11-29"
released_in: "0.43.0"
---

## User story

> **As a** user, **I want** an About window with the version and a link to the
> project, **so that** I know which build I run and where to report a problem.

## Technical description

- The main menu ends with **About Escale** (GNOME HIG: last item of the primary menu,
  like libadwaita's `AdwAboutDialog`).
- The window shows the app icon, "Escale", the version and, on a test APK, its commit
  and CI build (`ESCALE_BUILD`, S069), a one-line description, the licence
  (GPL-3.0-or-later), and two links: the project on GitHub and its issues. The links
  open in the browser. On a phone it is a bottom sheet, as the preferences.
- It replaces the version line added at the bottom of the preferences in S069.

## Acceptance Criteria

### Scenario: Which build runs

* **Given** a test APK built from commit fe21498 by CI build 135
* **When** the user opens "About Escale" from the main menu
* **Then** the window says "Version 0.42.0 (fe21498, build 135)"

### Scenario: The project's page

* **Given** the About window
* **When** the user taps "Project on GitHub"
* **Then** https://github.com/jaegerbobomb/escale opens in the browser

## Notes

- Asked by the maintainer on 2026-11-29 ("mets moi aussi un petit about pour avoir la
  version et le lien vers GitHub dans l'App"); written as asked, `todo` on that request,
  and delivered in the same PR as S069 because it takes over S069's version line.
- 2026-11-29: the window follows the window size across 450 px (dialog ↔ bottom sheet), as the preferences do; found on the first screenshots, where it stayed a dialog at 380 px after a resize (red → green: `test_it_follows_the_window_across_450_px`).
- Delivered in 0.43.0; the maintainer used it to tell the APKs apart, and checked the new icon.
