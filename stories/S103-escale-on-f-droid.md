---
id: S103
title: "Escale on F-Droid"
epic: packaging
depends_on: [S099, S100, S101, S102]
status: proposed
estimate: M
bdd: false
adr: [18]
updated: "2026-12-28"
---

## User story

> **As a** traveller, **I want** to install Escale from F-Droid, **so that** it comes from
> a store that builds it from its sources.

## Technical description

- A recipe for fdroiddata following Flet's guide (CPython and Flet's bridge from source,
  Flet's index off), the version code from `VERSION`, tried in a CI job with
  `fdroidserver`'s build container before it is submitted.
- The store's texts and screenshots in `fastlane/metadata/android/en-US` (and `fr`),
  from the README and the existing captures.
- The merge request to fdroiddata (GitLab) is the maintainer's; F-Droid signs the APK.

## Acceptance Criteria

- The CI job builds the APK from the recipe, and F-Droid's scanner finds no prebuilt
  binary.
- The README's "On Android" says where to get Escale on F-Droid once it is there.

## Notes
- 2026-12-28 (proposed): from investigation #171 (ADR-0018).
