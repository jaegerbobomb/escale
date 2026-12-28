# Architecture Decision Records

| # | Title | Status | Date |
|---|---|---|---|
| [0001](0001-flet-with-an-adwaita-look.md) | Flet, with an Adwaita look, for every platform | accepted | 2026-11-24 |
| [0002](0002-core-separate-from-the-ui.md) | A UI-independent core, asynchronous | accepted | 2026-11-24 |
| [0003](0003-kitinerary-extractor-as-a-subprocess.md) | Ticket extraction through `kitinerary-extractor`, Linux only in v1 | accepted | 2026-11-24 |
| [0004](0004-nextcloud-as-source-of-truth.md) | The user's Nextcloud is the source of truth | accepted | 2026-11-24 |
| [0005](0005-transitous-for-public-transport.md) | Transitous for public transport data; no flight tracking in v1 | accepted | 2026-11-24 |
| [0006](0006-licence-gpl3-with-app-store-notice.md) | GPL-3.0-or-later, with an App Store notice | accepted | 2026-11-24 |
| [0007](0007-navigation-model.md) | Navigation model: the timeline is home, the index only jumps | accepted | 2026-11-24 |
| [0008](0008-actions-follow-the-gnome-hig.md) | Actions follow the GNOME HIG: header bar, one suggested action, action dialogs | accepted | 2026-11-26 |
| [0009](0009-incoming-shares-through-an-escale-flet-extension.md) | Incoming shares through Escale's own Flet extension | accepted | 2026-11-28 |
| [0010](0010-application-id.md) | Application ID `io.github.jaegerbobomb.Escale` | accepted | 2026-11-28 |
| [0011](0011-weather-from-met-norway.md) | Weather forecasts from MET Norway | accepted | 2026-12-01 |
| [0012](0012-rail-cards-as-files-on-nextcloud.md) | Rail cards as files on Nextcloud, not calendar events | accepted | 2026-12-01 |
| [0013](0013-camera-and-barcode-decoder-on-android.md) | The phone's camera and barcode decoder: flet-camera and zbar | accepted | 2026-12-08 |
| [0014](0014-journey-planning-behind-a-port.md) | Journey planning behind a port, with replaceable providers | accepted | 2026-12-08 |
| [0015](0015-notifications-behind-a-port.md) | Notifications behind a port: the desktop's and Android's | proposed | 2026-12-09 |
| [0016](0016-a-watcher-on-the-users-server.md) | A watcher on the user's own server, telling changes through ntfy | proposed | 2026-12-10 |
| [0017](0017-translations-with-gettext-and-babel.md) | Translations with gettext, dates with Babel | accepted | 2026-12-27 |
| [0018](0018-an-android-build-from-sources-for-f-droid.md) | An Android build from sources, for F-Droid | proposed | 2026-12-28 |

These seven record the decisions taken while planning, before any code. New ADRs start
as `proposed` (template: `.story-spec/modules/adr/templates/NNNN-title.md`).
