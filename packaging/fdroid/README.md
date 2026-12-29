# Escale on F-Droid (S101, ADR-0018)

F-Droid builds every app from its sources, without Flet's package index. This folder
holds what Escale's F-Droid build needs on top of `packaging/android`:

- `prepare.sh`: the Android build without the camera's barcode reader (pyzbar and zbar),
  which F-Droid would have to build from source; Escale then offers no "Scan".

The build is tried in CI (`.github/workflows/fdroid-trial.yml`), step by step:

1. Flet's recipe ("Publishing to F-Droid"): CPython and Flet's bridge built from source,
   Flet's index off. Native packages without a build on PyPI (lxml, Pillow) are
   expected to fail there.
2. lxml and Pillow, with their libraries, built from their release archives with Flet's
   mobile-forge recipes, against the Python built in step 1, Flet's index taken out of
   mobile-forge too; `flet build` finds them through `PIP_FIND_LINKS`.
3. The same from git repositories (F-Droid's srclibs), as F-Droid requires.
4. The recipe for fdroiddata, checked with `fdroid lint`.
