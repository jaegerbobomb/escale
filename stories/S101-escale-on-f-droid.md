---
id: S101
title: "Escale on F-Droid"
epic: packaging
depends_on: [S099]
status: in_progress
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
  Flet's index off) that also builds, from their sources with Flet's mobile-forge
  recipes, the native packages Escale uses: lxml (libxml2, libxslt), Pillow and its
  libraries, zbar; PyYAML and msgpack in their pure-Python form (ADR-0018).
- The version code from `VERSION`; the recipe tried in a CI job with `fdroidserver`'s
  build container before it is submitted. If a native package will not build there,
  the fallbacks are S100 (no Pillow) and the F-Droid build without the camera's reader.
- The store's texts and screenshots in `fastlane/metadata/android/en-US` (and `fr`),
  from the README and the existing captures.
- The merge request to fdroiddata (GitLab) is the maintainer's; F-Droid signs the APK.

## Acceptance Criteria

- The CI job builds the APK from the recipe, and F-Droid's scanner finds no prebuilt
  binary.
- The README's "On Android" says where to get Escale on F-Droid once it is there.

## Notes
- 2026-12-28 (proposed): from investigation #171 (ADR-0018).
- 2026-12-28: renumbered from S103 when S101 (an own CalDAV client) and S102 (the camera
  reader) were dropped: the native packages are built from source instead (maintainer).
- 2026-12-28 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
- 2026-12-28 (in progress): the maintainer chose the F-Droid build without the camera
  reader, keeping lxml and Pillow (built from source). Done in steps, each tried in CI
  (`.github/workflows/fdroid-trial.yml`, `packaging/fdroid/README.md`): 1. Flet's
  recipe as it is (CPython and the bridge from source, Flet's index off), lxml and
  Pillow expected to fail; 2. lxml and Pillow with mobile-forge from release archives;
  3. from git repositories (srclibs); 4. the fdroiddata recipe.
