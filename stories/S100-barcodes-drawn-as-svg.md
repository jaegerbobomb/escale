---
id: S100
title: "Barcodes drawn as SVG"
epic: packaging
depends_on: [S015]
status: todo
estimate: S
bdd: false
adr: [18]
updated: "2026-12-28"
---

## User story

> **As a** maintainer, **I want** the tickets' barcodes drawn without Pillow on a phone,
> **so that** the APK is smaller and F-Droid's recipe has no imaging library to build
> (ADR-0018, optional).

## Technical description

- QR (segno), Aztec (`save_svg`), PDF417 (`render_svg`) and Code 128 / EAN
  (python-barcode's `SVGWriter`) drawn as SVG, shown by Flet's `Image`; the quiet zone
  and the size as today (S015).
- Pillow leaves `escale-flet`'s dependencies; it stays in `escale-core`'s `barcodes`
  extra, for reading a picture on Linux (S026a).

## Acceptance Criteria

- The ticket screen shows the same barcodes (screenshots of `ticket` and the passes,
  1000/500/380 px, light and dark), and a phone's scanner reads them (tried with the
  demo's codes).
- The APK holds no `PIL`.

## Notes
- 2026-12-28 (proposed): from investigation #171 (ADR-0018).
- Optional for F-Droid since the native packages are built from source (ADR-0018).
- 2026-12-28 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
