---
id: S101
title: "Escale on F-Droid"
epic: packaging
depends_on: [S099]
status: in_progress
estimate: M
bdd: false
adr: [18]
updated: "2026-12-30"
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
- 2026-12-29: steps 1 and 2 (PR #200) built the APK: CPython 3.14.11 and dart-bridge,
  then lxml and Pillow with their six C libraries, all from source, Flet's index off;
  tried on a phone by the maintainer (it found the Babel and keyboard bugs fixed since).
- 2026-12-30 (steps 3 and 4): one script, `packaging/fdroid/build.sh`, for the recipe and
  the CI's trial; the C libraries from their git repositories (`sources.sh`: autoreconf,
  freetype's autogen.sh, packed where mobile-forge looks for its downloads, their
  iOS-only `config.sub` patches dropped, a check that none was downloaded again);
  `srclibs.txt` and fdroiddata's `srclibs/*.yml`; the recipe
  (`packaging/fdroid/metadata/io.github.jaegerbobomb.Escale.yml`) passes `fdroid lint`
  and `rewritemeta` (tried here with fdroidserver 2.4.6, and in CI with fdroiddata's
  configuration). The version code: `build_number` from VERSION (ADR-0018, point 5).
  `fastlane/metadata/android` in English and French, four phone screenshots each. The
  trial builds on GitHub's runner, not in fdroidserver's build container: not checked
  there. F-Droid's scanner found two problems in the sources: the two Flutter extensions'
  `pubspec.yaml` without a `pubspec.lock`. No lock can be made for them (their `flet`
  is a path only `flet build` resolves, which locks the app it generates), so the
  recipe's `scanignore` lists them, and the CI's scanner runs with it: no problem left.
  The trial's build passed at once: the six C libraries built from git (each
  `sha256sum -c` OK), lxml 6.1.3 and Pillow 13.0.0, a 78.5 MB APK of 44 packages
  without pyzbar nor zbar. Left:
  the merge request to fdroiddata (the maintainer's), and the README's "On Android"
  once Escale is on F-Droid.
- 2026-12-30: the recipe built in F-Droid's own buildserver image
  (`.github/workflows/fdroid-build.yml`, fdroiddata's "fdroid build" job: fdroidserver at
  fdroiddata's commit, `fdroid fetchsrclibs` and `fdroid build --test --refresh-scanner
  --on-server` as `vagrant`): its source scan found nothing, "1 build succeeded", a
  78 MB APK. The recipe then pointed at v0.119.2, which has the fixes found on a phone.
