# ADR-0018 — An Android build from sources, for F-Droid

- **Status**: accepted (2026-12-28)
- **Date**: 2026-12-28
- **Deciders**: project maintainer (asked for F-Droid, a 1.0 criterion)
- **Related**: investigation #171; ADR-0002, ADR-0006, ADR-0013; stories S099–S101

## Context

F-Droid builds every app from its sources and accepts prebuilt binaries only from a few
trusted places (Debian, trusted Maven repositories, the Android and Flutter SDKs, PyPI).
Flet 1.2's guide "Publishing to F-Droid" builds CPython and Flet's bridge from source and
turns off Flet's own package index, which is where `flet build` takes the Android builds
of native Python packages today.

Checked on the 0.116.0 APK (2026-12-28), the native packages it takes from Flet's index:

| Package | Pulled by | Used on a phone? |
|---|---|---|
| lxml (+ libxml2, libxslt), PyYAML (+ libyaml) | `caldav` (the calendar sync) | Yes |
| Pillow (+ freetype, jpeg, tiff, webp) | drawing a ticket's barcode | Yes |
| zbar (pyzbar) | the camera's barcode reader (S026b, ADR-0013) | Yes |
| cryptography, cffi (+ jeepney, SecretStorage) | `keyring` | No: a phone keeps the password in Android's secure storage (S069) |
| msgpack, charset-normalizer | Flet, niquests | Yes; both have pure-Python versions on PyPI |

None of the used ones publishes an Android wheel on PyPI (checked 2026-12-28; only
charset-normalizer does). qh3 (HTTP/3) is not in the APK.

## Decision

1. **The native packages are built from their sources in the F-Droid recipe**, with
   Flet's own build recipes (mobile-forge, which makes Flet's index) and the libraries'
   sources as F-Droid "srclibs": lxml with libxml2 and libxslt, Pillow with libjpeg,
   freetype, libwebp and libtiff; PyYAML and msgpack in their pure-Python form.
   `caldav` and Pillow stay as they are.
   **The F-Droid build has no camera reader** (maintainer, 2026-12-28): zbar is not
   built, pyzbar left out (`packaging/fdroid/prepare.sh`), and Escale then offers no
   "Scan", as on a desktop; the GitHub APK keeps it. It may come back once the rest
   builds.
2. **No keyring on a phone** (S099): `keyring` and `jeepney` only where
   `platform_system != "Android"`, imported only on the desktop, so that cryptography and
   cffi need no build at all.
3. **Barcodes drawn as SVG** (S100), optional: would take Pillow out of the phone's build
   (a smaller APK, a shorter recipe); not needed for F-Droid.
4. **The recipe** (S101): an fdroiddata recipe following Flet's guide, tried in a CI job
   with `fdroidserver`'s build container before the maintainer submits it; the store's
   texts and screenshots in `fastlane/metadata/android`.
5. **F-Droid's version code comes from VERSION** (amended 2026-12-30, S101):
   `build_number` in `packaging/android/pyproject.toml`, major × 1000000 + minor × 1000 +
   patch, raised with the version at each release (a test checks it), so that F-Droid's
   bot reads it from each tag. The GitHub APK keeps the number of commits: the two are
   signed by different keys and do not update each other anyway.
6. **One build script for the recipe and the CI** (amended 2026-12-30, S101):
   `packaging/fdroid/build.sh`; the recipe runs it, the CI's trial runs it on the
   srclibs of `packaging/fdroid/srclibs.txt`. Flutter, python-build and dart-bridge are
   pinned to the versions the locked flet-cli expects (`fdroid lint` refuses a branch):
   they move with each Flet upgrade. The C libraries' recipes lose their iOS-only
   `config.sub` patches, which do not apply to sources prepared with autoreconf.

## Consequences

**Positive**
- No rewrite: the app's code stays as it is, but for the keyring.
- An APK built only from sources and PyPI: F-Droid, and reproducible builds later.

**Costs / risks**
- Not checked: that mobile-forge's recipes build inside F-Droid's build environment
  (Debian, network only to declared sources). The CI trial of S101 tells; if they do
  not, the fallbacks are S100 (no Pillow) and dropping the camera's reader from the
  F-Droid build at first.
- A longer recipe to keep in step with Flet's versions.
- F-Droid signs with its own key: an APK from GitHub and one from F-Droid cannot update
  each other (unless reproducible builds make F-Droid ship ours; not checked).
- Anti-features to settle with F-Droid's reviewers: the opt-in Google Maps links
  (S019, `maps.app.goo.gl`) may count as "NonFreeNet" (not verified).
