# ADR-0015 — Notifications behind a port: the desktop's and Android's

- **Status**: proposed (2026-12-09)
- **Date**: 2026-12-09
- **Deciders**: project maintainer (validated S041a and S041c; this records the libraries)
- **Related stories**: S041a, S041b, S041c; ADR-0002, ADR-0009, ADR-0014

## Context

S041a and S041c tell a change found by a refresh (a platform, a delay, a cancellation, a
gate) as a notification while Escale runs: on Linux and on Android. Each platform has
its own service, and Android's needs a Flutter plugin in the APK, which is costly to
reverse: it ships in every build, and its licence binds the app.

Checked on 2026-12-09:

- Linux: the freedesktop notification service (`org.freedesktop.Notifications.Notify`
  on the session D-Bus) is what GNOME Shell and KDE Plasma answer. `jeepney` (MIT, pure
  Python) is already installed on Linux as a dependency of `keyring`. `gdbus` would be a
  system binary for the app to find.
- Android: `flutter_local_notifications` (BSD-3-Clause, on pub.dev, a Flutter
  Favorite). 23.0.0 needs AGP 9.1.1 and compileSdk 37; Flet 1.1.3's build template has
  AGP 8.13.2 and Flutter's compileSdk. 22.3.3 needs Flutter 3.38.1, compileSdk 36 and
  AGP 8.11.1. Every version since 10 needs Java desugaring, which `flet build` 1.1.3
  can enable from `pyproject.toml` (`[tool.flet.android] gradle_dependencies` and
  `compile_options`). The plugin declares `POST_NOTIFICATIONS`.

## Decision

- The core owns `notifications.Notifier` (a port) and what is worth telling
  (`live_news`, `pass_news`); the shell tells its notifier, whichever it is.
- Linux: `adapters.freedesktop_notifier`, through `jeepney`, an explicit Linux-only
  dependency of the core.
- Android: Escale's own Flet extension `escale-notify` (as `escale-share`, ADR-0009),
  a Python service paired with a Dart service on `flutter_local_notifications` 22.3.3,
  pinned. The app enables desugaring in `packaging/android`. Android 13 and later ask
  for the permission the first time a notification is shown; refused, the change stays
  in the app only.
- `app.notifier_for` picks the notifier from the platform.
- CI checks that the APK carries the plugin's code and `POST_NOTIFICATIONS`.

## Consequences

- Escale cannot move to `flutter_local_notifications` 23 before Flet's template moves
  to AGP 9; the pin says why.
- Dart code to maintain, as for `escale-share`.
- A notification needs Escale running; S041b (ntfy) is the one for a closed app.
- Not checked from the dev container: a notification on a real phone, the permission
  prompt. They are checked on the CI's APK.
- The small icon is a white silhouette shipped in `packaging/android/res` (2026-12-15):
  the launcher's opaque icon showed as a plain disc.
