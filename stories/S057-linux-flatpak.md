---
id: S057
title: "Linux package with the extractor"
epic: packaging
depends_on: [S003]
status: todo
estimate: L
bdd: false
updated: "2026-12-10"
adr: [3]
---

## User story

> **As a** Linux user, **I want** to install Escale in one step, **so that** I do not
> build anything.

## Technical description

- A Flatpak, `io.github.jaegerbobomb.Escale` (ADR-0010), built from a manifest in
  `packaging/flatpak/`: Escale's Linux build (`flet build linux`) and
  `kitinerary-extractor` inside, as ADR-0003 decided.
- How the extractor gets in is the first step, recorded in an investigation issue:
  KDE's static build if one is published and its licence and refresh are fine, else
  built in the manifest on the KDE runtime (`org.kde.Platform`), which has the KDE
  Frameworks KItinerary needs. The runtime is chosen by that answer.
- A desktop entry, an AppStream metainfo file and the icon: the desktop then shows
  Escale's icon in its notifications (S041a) and lists the app.
- Sandbox: network; the file chooser and "open with" through portals; the session bus
  names Escale uses (`org.freedesktop.Notifications`, `org.freedesktop.secrets` for the
  app password, S006b); the watched folder (S053) through the file chooser portal.
- CI builds the `.flatpak` bundle and runs the extractor inside it on a test ticket.
  Publishing on Flathub is the maintainer's (an account, a review): not in this story.

## Acceptance Criteria

- The CI's Flatpak bundle installs with `flatpak install --user` on a system with only
  Flatpak and the runtime.
- Inside it, `kitinerary-extractor` reads the repository's test ticket.
- Escale starts from the desktop entry and imports a ticket with nothing else installed.

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review
  against apps.kde.org/itinerary and its release notes).
- 2026-12-10: validated by the maintainer; re-read: bdd off (packaging, checked by CI),
  estimate L (the extractor's build is the unknown), Flathub publishing left out. If the
  investigation shows the extractor must be built from source, the story is split
  (the extractor's module, then the app's).
