# App icon

Original artwork for Escale, under the project's licence (GPL-3.0-or-later).

| File | Use |
|---|---|
| `hicolor/scalable/apps/io.github.jaegerbobomb.Escale.svg` | the app icon (desktop entry, app grid, README) |
| `hicolor/symbolic/apps/io.github.jaegerbobomb.Escale-symbolic.svg` | the symbolic icon (16 px, one colour), for places GNOME draws monochrome icons |
| `packages/escale-flet/src/escale_flet/assets/icon.png` | the app icon rendered at 512 × 512 with `rsvg-convert`, for `flet build` (Android, later iOS) |
| `packages/escale-flet/src/escale_flet/assets/favicon.png` | the same at 64 × 64, the browser tab icon of `escale --web` |

Drawn on the 128 px grid of the GNOME app icon guidelines with colours from the GNOME
palette: a blue suitcase seen from the front, its darker bottom edge giving depth, a
telescopic handle, two wheels, a yellow sticker with a paper plane and a green tag.
The symbolic icon is the same suitcase as a single `#2e3436` shape, its ribs cut out.

To regenerate the PNG after editing the SVG:

```bash
rsvg-convert -w 512 -h 512 \
  packaging/linux/icons/hicolor/scalable/apps/io.github.jaegerbobomb.Escale.svg \
  -o packages/escale-flet/src/escale_flet/assets/icon.png
rsvg-convert -w 64 -h 64 \
  packaging/linux/icons/hicolor/scalable/apps/io.github.jaegerbobomb.Escale.svg \
  -o packages/escale-flet/src/escale_flet/assets/favicon.png
```
