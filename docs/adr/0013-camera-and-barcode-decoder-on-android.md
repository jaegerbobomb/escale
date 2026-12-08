# ADR-0013 — The phone's camera and barcode decoder: flet-camera and zbar

- **Status**: proposed (2026-12-08)
- **Date**: 2026-12-08
- **Deciders**: project maintainer (validated S026b's plan; this records the choice of
  libraries, to accept with the story's screens)
- **Related stories**: S026a, S026b; ADR-0002, ADR-0006

## Context

S026b scans a ticket's barcode with the phone's camera. S026a reads codes on Linux with
`zxing-cpp`, the library KItinerary uses. Investigation #90 found no `zxing-cpp` wheel for
Android. A new Android dependency is costly to reverse: it ships in every APK, and its
licence binds the app.

Checked on 2026-12-08 in the dev container, on sources only (no phone):

- `flet-camera` 1.1.3 (Apache-2.0) is Flet's own extension, at Flet's version. It
  offers a preview, `take_picture() -> bytes` and frame streaming. On Android it wraps
  Flutter's `camera` plugin, which asks for the camera permission when the camera
  starts and fails if it is refused.
- Flet's `mobile-forge` builds `pyzbar` 0.1.9 (MIT) and `flet-libzbar` 0.23.93
  (zbar, LGPL-2.1-or-later). It patches pyzbar to load the bundled `libzbar.so`. There
  is no `zxing-cpp` recipe.
- zbar reads QR codes and 1D codes, Code 128 among them. It reads no Aztec code, and
  its PDF417 decoder is unfinished.
- `flet build` has a `camera` permission bundle, which adds `CAMERA` and does not
  require a camera to install the app.

## Decision

- The camera is `flet-camera`, a dependency of `escale-flet`. One picture is taken,
  then decoded; frames are not decoded live, because each frame would be sent to
  Python.
- The phone's decoder is zbar, through `pyzbar`, a dependency of the APK only
  (`packaging/android`). It reads QR codes and Code 128. `escale_core.barcodes.reader()`
  prefers `zxing-cpp` where it is installed (Linux) and falls back to zbar.
- There is no `flet-permission-handler`. The camera plugin asks for the permission
  itself; when starting the camera fails, Escale says why it needs the camera and
  offers to pick a picture instead.
- The APK declares `CAMERA` (flet build's `camera` bundle). `RECORD_AUDIO` is removed:
  Escale records no video.
- No Google ML Kit. It is proprietary, which would break F-Droid and the local-first
  promise.
- What the phone cannot read waits in the Inbox (S025c) for Escale on Linux: a picture
  with no QR code or Code 128 (perhaps an Aztec or PDF417 code), or a PDF.

## Consequences

- Most rail tickets (UIC 918.3, Aztec) and boarding passes (PDF417, often Aztec in an
  app) cannot be read on the phone yet. They are read on Linux. A `zxing-cpp` recipe for
  `mobile-forge` (C++20, CMake), built in our CI or upstream, would lift this. It would
  then replace zbar behind the same `BarcodeReader` port.
- zbar is LGPL-2.1-or-later, dynamically linked in the APK. That is compatible with
  GPL-3.0-or-later. For the iOS build (ADR-0006), whether to ship it must be checked
  before iOS.
- Not checked on a phone from the dev container: the camera preview, the permission
  prompt, the decoding time of a 12 MP photo. These are checked on the CI's APK.
