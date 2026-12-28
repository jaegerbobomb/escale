# ADR-0018 — An Android build from sources, for F-Droid

- **Status**: proposed (2026-12-28)
- **Date**: 2026-12-28
- **Deciders**: project maintainer (asked for F-Droid, a 1.0 criterion)
- **Related**: investigation #171; ADR-0002, ADR-0006, ADR-0013; stories S099–S103

## Context

F-Droid builds every app from its sources and accepts prebuilt binaries only from a few
trusted places (Debian, trusted Maven repositories, the Android and Flutter SDKs, PyPI).
Flet 1.2's guide "Publishing to F-Droid" builds CPython and Flet's bridge from source and
turns off Flet's own package index, which is where `flet build` takes the Android builds
of native Python packages. With it off, a native package needs an Android build from
source in the recipe, or must go.

Checked on the 0.116.0 APK (2026-12-28): `assets/sitepackages.zip` holds 57
distributions; the native ones, all from Flet's index, are:

| Package | Pulled by | Needed on a phone? |
|---|---|---|
| Pillow (+ freetype, jpeg, tiff, webp) | `escale_flet.barcode` (drawing a ticket's barcode), pdf417gen | Only to draw barcodes as pictures |
| lxml (+ libxml2, libxslt), PyYAML (+ libyaml) | `caldav`, used by `adapters.nextcloud_dav` | The CalDAV client; Escale uses a small part of it |
| cryptography, cffi (+ jeepney, SecretStorage) | `keyring` (desktop password store) | No: a phone uses the secure storage (S069) |
| zbar (pyzbar) | the camera's barcode reader (S026b, ADR-0013) | Yes, for scanning |
| msgpack, charset-normalizer | Flet, niquests | No: both have pure-Python versions on PyPI |

qh3 (HTTP/3) is not in the APK: urllib3-future leaves it out where the platform is not
Linux, Windows or macOS.

## Decision

The Android app becomes buildable from sources with **pure-Python dependencies only**,
except zbar:

1. **No keyring on a phone** (S099): `keyring` and `jeepney` only where
   `platform_system != "Android"`, and imported only on the desktop.
2. **Barcodes drawn as SVG** (S100): python-barcode's SVG writer, pdf417gen's
   `render_svg`, aztec's `save_svg`, segno's SVG; Flet's `Image` shows SVG. Pillow stays
   for reading pictures on Linux (S026a's extra) only.
3. **Escale's own CalDAV client** (S101): the requests Escale makes (discovery,
   `PROPFIND`, `REPORT` with a sync token, `GET`/`PUT`/`DELETE` with ETags,
   `MKCALENDAR`) on niquests and the standard library's XML, behind the same port; the
   `caldav` library, lxml and PyYAML go. The tests against a real Nextcloud (the
   `nextcloud` CI job) stay the judge.
4. **The camera's reader** (S102): to decide between
   - (a) zbar built from source in the F-Droid recipe, as Flet's guide does for CPython;
   - (b) a Flutter decoder built from source (zxing-cpp through a plugin), replacing
     pyzbar on Android;
   - (c) the F-Droid build without scanning at first, the GitHub APK keeping it.
   **Recommended: (c) first, then (a)**: it ships on F-Droid without waiting, and (a)
   keeps ADR-0013's decoder.
5. **The recipe** (S103): an fdroiddata recipe following Flet's guide, tried in CI with
   `fdroidserver`'s build container before it is submitted, the store's texts and
   screenshots in `fastlane/metadata/android` (F-Droid reads that layout).

## Consequences

**Positive**
- An APK built only from sources and PyPI: F-Droid, and reproducible builds later.
- A smaller APK: Pillow, lxml, cryptography and their libraries weigh about 20 MB in
  `lib/arm64-v8a` (approximately, from the 0.116.0 APK).
- Fewer dependencies to follow for security fixes.

**Costs / risks**
- An own CalDAV client is code to maintain; its scope is what Escale asks, checked
  against Nextcloud and a plain CalDAV server (S095a) in CI.
- F-Droid signs with its own key: an APK from GitHub and one from F-Droid cannot update
  each other (unless reproducible builds make F-Droid ship ours; not checked).
- Anti-features to settle with F-Droid's reviewers: the opt-in Google Maps links
  (S019, `maps.app.goo.gl`) may count as "NonFreeNet" (not verified).
