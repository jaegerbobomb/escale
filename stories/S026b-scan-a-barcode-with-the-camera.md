---
id: S026b
title: "Scan a barcode with the phone's camera"
epic: import
depends_on: [S026a, S013]
status: todo
estimate: L
bdd: true
updated: "2026-12-07"
---

## User story

> **As a** traveller who has just bought a ticket at a counter, **I want** to scan its
> barcode with my phone, **so that** the booking and its code are in Escale at once.

## Technical description

- Part two of S026, after investigation #90: the camera, on Android.
- Camera: **`flet-camera`** (official Flet extension, Apache-2.0; Android, iOS and web,
  not desktop). A preview, then "Take picture" (`take_picture() -> bytes`), decoded by
  S026a's `BarcodeReader`. Live decoding of every frame is not promised: it sends
  each frame to Python. Camera permission: `flet-permission-handler`.
- Decoder on Android: there is no `zxing-cpp` wheel for Android. A recipe for Flet's
  mobile wheels (`flet-dev/mobile-forge`) has to be written (C++20, CMake) and built in
  our CI, or contributed upstream. Until it exists, the APK could ship `pyzbar` (already
  in mobile-forge): it reads QR and 1D codes only, so Escale would say "Aztec and PDF417
  codes can be read on the desktop app" instead of failing without a word.
- No Google ML Kit (`mobile_scanner` on Android): it is proprietary, which breaks
  F-Droid and the local-first promise.
- A new dependency of the Android build is structural: an ADR records the choice of
  camera and decoder.
- Linux has no camera control in Flet: there, S026a's picture or PDF stays the way.
- "Add barcode" also in the editor of a new event (S031a), for a ticket just bought
  (moved here from S026a).

## Acceptance Criteria

### Scenario: Scan a QR code

* **Given** a train reservation without a ticket, on a phone
* **When** the user scans a QR code with the camera
* **Then** the full-screen ticket shows that QR code

### Scenario: A museum ticket just bought

* **Given** the editor of a new event, with its name and time filled in, on a phone
* **When** the user scans the ticket's QR code and saves
* **Then** the event is in the timeline
* **And** its full-screen ticket shows that QR code

### Scenario: The camera is refused

* **Given** the user refused Escale the camera
* **When** they tap "Scan barcode"
* **Then** Escale says the camera is needed and offers to pick a picture instead

## Notes

- Split from S026 on 2026-12-07, along investigation #90's findings.
- To try before `todo`, on a real phone (not possible from the dev container):
  - build `zxing-cpp` for Android arm64 with mobile-forge, and decode a 12 MP photo on
    a mid-range phone (time, memory);
  - `flet-camera` preview and `take_picture()` in our APK (S013), with the permission
    prompt;
  - decode a real Aztec rail ticket and a PDF417 boarding pass photographed at an angle.
- The museum scenario: the maintainer's request of 2026-12-01 (S026's notes). The code
  carries no booking details: they stay typed by hand.
- 2026-12-07: split validated by the maintainer ("Oui je valide").
