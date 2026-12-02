---
id: S055c
title: "Wallet passes that belong to no trip"
epic: comfort
depends_on: [S055a]
status: done
released_in: 0.68.0
bdd: true
updated: "2026-12-02"
---

## User story

> **As a** traveller, **I want** a `.pkpass` that is not a trip (a museum pass, a
> loyalty card) kept with my rail cards, **so that** every card is in one place.

## Technical description

- An imported `.pkpass` with no reservation in it is kept whole and listed in Passes &
  programs, with its barcode, its description, its holder and its validity; KDE
  Itinerary keeps it as a "generic pass" (`GenericPkPass`) and exports it under
  `passes/`.
- The card is `GenericPkPass` JSON-LD (`name`, `pkpassPassTypeIdentifier`,
  `pkpassSerialNumber`, `validUntil`, `token`, `description`, `member`), id derived
  from the pass's type and serial (the same pass has the same id on every device), and
  syncs as the rail cards do (S055b). The `.pkpass` itself is kept on the device under
  `passes/<type>/<serial>.pkpass`.
- The extractor (KItinerary 5.24.5) returns nothing for such a pass (checked
  2026-12-01 on a synthetic `generic` pass with a QR code): Escale reads its
  `pass.json` itself, with `zipfile`, as it reads `.itinerary` files (S028). To check
  before coding: how KDE Itinerary's export names a generic pass under `passes/`.

## Acceptance Criteria

### Scenario: Museum pass

* **Given** a museum's annual pass as a `.pkpass`
* **When** the user imports it
* **Then** it is listed in Passes & programs with its barcode

## Notes

- Split from S055 on 2026-12-01.
- 2026-12-02: validated by the maintainer ("Ok pour tout"), moved to todo.
- 2026-12-02: done during the second delegated night. Not done: the pass's colours
  (shown in Apple Wallet), and the `.pkpass` file on Nextcloud (the card's JSON, with
  its barcode, does go there, so other devices show it). `GenericPkPass` is the name
  KDE Itinerary's app uses; it is not in the installed KItinerary 5.24.5 library, so
  the exact property names are not checked against KDE Itinerary.
