---
id: S102
title: "The camera reader for F-Droid"
epic: packaging
depends_on: [S026b, S103]
status: proposed
estimate: S
bdd: false
adr: [18]
updated: "2026-12-28"
---

## User story

> **As a** traveller installing Escale from F-Droid, **I want** to know whether I can
> scan a ticket with the camera, **so that** a missing button does not surprise me.

## Technical description

- To decide (ADR-0018, point 4): (a) zbar built from source in the F-Droid recipe;
  (b) a Flutter decoder built from source; (c) the F-Droid build without scanning at
  first. Recommended: (c), then (a).
- With (c): the F-Droid build is told apart at build time (an environment variable of
  the recipe); without a decoder, "Scan a barcode" is not offered, as on a desktop.

## Acceptance Criteria

- In the F-Droid build, the booking menu has no "Scan a barcode"; the GitHub APK keeps
  it.

## Notes
- 2026-12-28 (proposed): from investigation #171 (ADR-0018).
