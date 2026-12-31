# Escale on F-Droid (S101, ADR-0018)

F-Droid builds every app from its sources, without Flet's package index. This folder
holds Escale's F-Droid build, on top of `packaging/android`:

- `build.sh`: the whole build, run by the fdroiddata recipe and by the CI's trial alike.
  Flet's recipe ("Publishing to F-Droid"): CPython and Flet's bridge built from source,
  Flet's index off; then lxml (libxml2, libxslt) and Pillow (libjpeg-turbo, FreeType,
  libwebp, libtiff) built from source by Flet's mobile-forge recipes, Flet's index taken
  out of mobile-forge too, and found by `flet build` through `PIP_FIND_LINKS`; PyYAML and
  msgpack in their pure-Python form.
- `sources.sh`: the six C libraries from their git repositories (F-Droid's srclibs), their
  build scripts generated as a release archive ships them, packed where mobile-forge
  looks for its downloads; the build checks that none was downloaded again.
- `prepare.sh`: the build without the camera's barcode reader (pyzbar and zbar); Escale
  then offers no "Scan", nor reads a barcode from a picture.
- `srclibs.txt`: the git repositories and revisions F-Droid clones beside Escale.
- `metadata/io.github.jaegerbobomb.Escale.yml` and `srclibs/*.yml`: the recipe and the
  srclibs, as they go in fdroiddata (`metadata/`, `srclibs/`; fdroiddata has `flutter`).
- The store's texts and screenshots are in `fastlane/metadata/android` (en-US, fr-FR).

The version code is `packaging/android/pyproject.toml`'s `build_number`, VERSION's:
major × 1000000 + minor × 1000 + patch (0.119.1 is 119001). F-Droid's bot reads it from
each tag (`UpdateCheckData`) and adds a build for each new version; the CI's own APKs
keep the number of commits. `tests/test_fdroid_recipe.py` keeps the recipe, the srclibs
and the version code in step.

## Tried in CI

`.github/workflows/fdroid-trial.yml`, on every change here:

- `recipe`: `fdroid lint` and `fdroid rewritemeta` (which must change nothing) on the
  recipe, with fdroiddata's configuration; F-Droid's scanner on Escale's sources, with
  the recipe's `scanignore`: the two Flutter extensions' `pubspec.yaml` have no
  `pubspec.lock`, being packages that `flet build` puts in the app it generates, whose
  dependencies it resolves and locks there (their `flet` is a path only it resolves).
- `build`: the srclibs cloned as F-Droid clones them, then `build.sh`; the APK's
  packages listed (no pyzbar, no zbar).

`.github/workflows/fdroid-build.yml`, by hand and when the recipe changes: the recipe
built as fdroiddata's CI builds a merge request, `fdroid build --on-server` in F-Droid's
buildserver image (`registry.gitlab.com/fdroid/fdroidserver:buildserver-trixie`), at the
commit under test.

## Submitting (the maintainer's)

1. Tag a version that holds this folder (`v0.119.2` or later) and set the recipe's
   `Builds` entry, `CurrentVersion` and `CurrentVersionCode` to it.
2. In a fork of [fdroiddata](https://gitlab.com/fdroid/fdroiddata), copy
   `metadata/io.github.jaegerbobomb.Escale.yml` and the `srclibs/*.yml` fdroiddata does
   not have yet; run `fdroid lint` and `fdroid rewritemeta` there, then
   `fdroid build io.github.jaegerbobomb.Escale` if you can.
3. Open the merge request; F-Droid signs the APK.
