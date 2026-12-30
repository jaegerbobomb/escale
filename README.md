<div align="center">

<img src="packaging/linux/icons/hicolor/scalable/apps/io.github.jaegerbobomb.Escale.svg" width="128" height="128" alt="Escale logo: a blue suitcase with a yellow sticker">

# Escale

**Your trips, on your devices, on your terms.**

A privacy-first travel companion: train, bus and flight tickets, hotels, events and
restaurant tables in one timeline per trip — kept in step across your devices through
**your own Nextcloud**. A GNOME-styled app that is **compatible with
[KDE Itinerary](https://apps.kde.org/itinerary/)**: same data, same calendar events,
same document layout.

[![Quality](https://github.com/jaegerbobomb/escale/actions/workflows/quality.yml/badge.svg)](https://github.com/jaegerbobomb/escale/actions/workflows/quality.yml)
[![Stories](https://github.com/jaegerbobomb/escale/actions/workflows/stories.yml/badge.svg)](https://github.com/jaegerbobomb/escale/actions/workflows/stories.yml)
[![Licence: GPL-3.0-or-later](https://img.shields.io/badge/licence-GPL--3.0--or--later-blue)](LICENSE)
![Version](https://img.shields.io/badge/version-0.119.2-informational)
![Platforms](https://img.shields.io/badge/platforms-Linux%20%C2%B7%20Android%20(test%20build)%20%C2%B7%20iOS%20(later)-lightgrey)
[![Built with Flet](https://img.shields.io/badge/UI-Flet-5c6bc0)](https://flet.dev)
[![StorySpec](https://img.shields.io/badge/method-StorySpec-8e44ad)](https://github.com/jaegerbobomb/story-spec)

**[jaegerbobomb.github.io/escale](https://jaegerbobomb.github.io/escale/)**

</div>

> [!WARNING]
> **Early development.** Escale runs on Linux, imports real tickets and syncs them
> with your Nextcloud. The Android build, real-time data and packages are not there yet.

## 🤝 Compatible with KDE Itinerary

Escale is not just inspired by KDE Itinerary: it is built to **work alongside it**, on
the same trips. Use Escale on GNOME and KDE Itinerary on Plasma or Android, and keep
one set of bookings.

| What | Shared with KDE Itinerary | In Escale |
|---|---|---|
| Ticket reading | KDE's own extraction engine (`kitinerary-extractor`) | ✅ |
| Reservations | schema.org JSON-LD, stored as is | ✅ |
| Calendar events | `X-KDE-KITINERARY-RESERVATION`, `KIT-` uids: Escale reads KDE Itinerary's events and writes its own in that format | ✅ |
| Ticket documents | the same `documents/<id>/` layout, in your Nextcloud | ✅ |
| Editors | the fields of KDE Itinerary's train, flight, bus, ferry, hotel, event and restaurant editors | ✅ |
| `.itinerary` files | import and export ([S028](stories/S028-import-a-kde-itinerary-file.md), [S052](stories/S052-export-itinerary-file.md)) | ✅ |
| Round trip with a real KDE Itinerary | being checked ([#3](https://github.com/jaegerbobomb/escale/issues/3), [#4](https://github.com/jaegerbobomb/escale/issues/4)) | 🟡 |

Escale is an independent project, not affiliated with KDE.

## ✨ Why Escale

- 🔒 **Local first.** Everything works offline. The only network calls are the ones you
  switch on, source by source.
- ☁️ **No account of ours.** Your devices sync through your Nextcloud calendar and files.
  Escale hosts nothing and sees nothing.
- 🙋 **Nothing silent.** Every import is confirmed; a disabled button tells you why.
- 🎨 **Feels at home on GNOME.** An Adwaita look that follows the GNOME HIG and adapts
  from desktop to phone width.

## 🚆 What it does today (0.119.2)

- **Import tickets** — PDF, pkpass, e-mail… read on your machine, confirmed before
  anything is saved. **Open with Escale** from your file manager, or bring in a whole
  KDE Itinerary export (`.itinerary`). A failed import keeps its file for a manual entry.
- **Export trips** — one trip or all of them as an `.itinerary` file that KDE Itinerary
  (or Escale on another device) imports.
- **Rail cards and passes** — discount cards and wallet passes (`.pkpass`) imported
  like a ticket, listed in **Passes & programs** with their barcode and validity, and
  synced through your Nextcloud. A boarding pass its airline updates is fetched again,
  on Linux and on a phone, its new gate or seat shown on the card.
- **Show a trip on a map** — its places and route as a KML file for your maps app
  (Organic Maps, Google Earth…), with the maps you already downloaded.
- **See your trips** — bookings grouped into trips, which you can rename, merge,
  split or delete; **My trips** lists upcoming and past ones; the current trip is a
  timeline with a "next" card, compact cards for what is over, a jump index and a
  detail page for every booking; everyone's tickets for one train or one hotel are one
  card, **Ticket** shows their tickets a swipe apart; a change of time edits
  everyone's.
- **Clock changes** — a line in the timeline when you reach another time zone or when
  the clocks go forward or back during a trip.
- **Statistics** — per year: trips, distance and an estimate of the CO₂ by mode, nights
  in a stay and countries, computed on your device.
- **Fix or add anything by hand** — trains, flights (airports by their IATA code, in
  their time zone), buses, ferries, stays, events, restaurant tables and rental cars
  (pick-up and drop-off cards), with KDE Itinerary's fields; a train or a bus filled
  from its number, its day and its station (Transitous).
- **Barcodes and documents** — add a ticket's barcode from a picture or a PDF, or scan
  it with the phone's camera; attach any document to a booking, its ticket kept.
- **Evenings out** — a dinner and a concert as one outing, grouped for you or made by
  hand, on a page of its own: its day in full, its hours, when it is ("In 10 days",
  "Tonight", "Past") and its venues with directions; an event's detail starts the same
  way, its ticket's button under it.
- **Sync with your Nextcloud** — bookings become calendar events in KDE Itinerary's
  format, changes come back from other devices, a conflict keeps the server's version,
  ticket files follow in your `Escale` folder (old ones trimmed past a size limit), and
  optional reminders before each booking. The preferences say when the last sync
  ended, or why it failed. Another CalDAV server (Radicale, Baïkal…) works too, for the
  calendar only.
- **On Android** — the APK of each version on the
  [Releases page](https://github.com/jaegerbobomb/escale/releases/latest) (see
  [Install the Android test build](docs/how-to/install-the-android-test-build.md)):
  your synced trips, editors, tickets, `.itinerary` imports, the account kept between
  starts, and Android's back button.
- **Show your ticket** — full screen with its barcode, offline, one tap from the header.
- **Share to Escale on Android** — from the share sheet: a place, a KDE Itinerary
  export, a wallet pass; PDF tickets are read on Linux, or by your Nextcloud with its
  kitinerary app.
- **Add a shared place** — paste a place shared from Google Maps or CoMaps to make it
  a stay; a Google short link is read only if you allow it, with one request.
- **Know where you sleep** — stay details, "Manage booking on Booking.com / Airbnb",
  **Open in a map app**, and stays completed or found nearby from OpenStreetMap (opt-in).
- **Trains live** — opt-in, from Transitous: delays (the booked time struck through),
  changed platforms and cancellations on the timeline, asked again while a train is
  near; the stops on the way; the platform written into the booking; the timetable's
  times offered when the booking's are wrong; how late it arrived, kept once it is
  over. Each segment says whether it is followed and why not.
- **Told when it changes** — a delay, a new platform or a cancellation as a
  notification on Linux and Android while Escale is open; reminders before you leave
  on the phone, even when Escale is closed, with the ticket one tap away.
- **Another way there** — when a train is cancelled, other connections from Transitous,
  put in the trip in one tap; the next departures from a station.
- **Crossing a border** — a card with the currency and an approximate exchange rate,
  the plugs and the driving side; the weather forecast for each place (opt-in, MET
  Norway); a warning when an airport's name misleads.
- **Home** — your home country, for the border cards and your chargers' plugs, and your
  home address, found with Transitous (opt-in) and kept on this device only; then, in
  the trip, when to leave home for the first train and how to get back from the last
  one, by the metro, tram or bus, and the way between the trip's places, the station
  and the hotel (opt-in, Transitous); a reminder to leave home, on the phone and as the
  calendar event's alarm.
- **Share a flight** — a Flightradar24 link so whoever picks you up can follow it live.
- **In English or French** — Escale follows your system's language, its dates written
  as that language writes them ("mer. 8 juil."), countries named in it ("Entrée au
  Sénégal") and picked by their name when you correct an address, the editor saying
  which country it will keep, or that it does not know the one typed.

## 🗺️ Where it is going

```mermaid
flowchart LR
    F["✅ foundation"] --> I["🟡 import"] --> T["✅ timeline"] --> O["outings"] --> S["🟡 sync"]
    S --> B["✅ browse"] --> L["live"] --> ST["stations"] --> C["comfort"] --> P["packaging"]
```

| Epic | What you get | Done |
|---|---|---|
| `foundation` | the app shell, light and dark, desktop to phone, About, Android's back | 4 / 4 |
| `timeline` | the current trip, tickets, editors for every kind of booking | 23 / 23 |
| `sync` | your devices in step through Nextcloud, the Android build | 15 / 16 |
| `import` | tickets, stays, shared places, Booking/Airbnb, KDE Itinerary files | 25 / 27 |
| `browse` | all your trips, statistics | 10 / 10 |
| `outings` | a dinner and a concert as one evening out | 3 / 4 |
| `live` | delays, platforms, alternatives, notifications (Transitous) | 24 / 28 |
| `stations` | station maps, where your coach stops | 0 / 2 |
| `comfort` | country changes, weather, trip map, `.itinerary` export, passes, Matrix location sharing | 18 / 20 |
| `packaging` | releases with the APK, Flatpak, signed APK, F-Droid, iOS later | 3 / 8 |

Counted from the stories at 0.119.2 (split stories count through their parts). Each
epic's exit criteria are in the [roadmap](docs/explanation/roadmap.md).

## 🧩 How it is built

```mermaid
flowchart TB
    UI["escale-flet<br/>Flet UI, Adwaita look"] --> CORE["escale-core<br/>pure Python, asyncio, no UI"]
    CORE --> KIT["kitinerary-extractor<br/>(Linux)"]
    CORE --> NC["your Nextcloud<br/>CalDAV + WebDAV"]
    CORE --> NET["opt-in sources<br/>OpenStreetMap, Transitous…"]
    CORE --> DB[("SQLite cache")]
```

The core never imports the UI (a test enforces it), so a native GTK 4 / libadwaita app
can reuse it later.

## 🛠️ Try it (Linux)

```bash
git clone https://github.com/jaegerbobomb/escale.git && cd escale
sudo apt install libkpim5itinerary5      # Debian/Ubuntu: ships kitinerary-extractor
uv sync --all-packages --all-extras       # needs uv: https://docs.astral.sh/uv/
uv run escale                             # or: uv run escale --web --port 8550
```

Then [import a ticket](docs/how-to/import-a-ticket.md),
[connect your Nextcloud](docs/how-to/connect-your-nextcloud.md) or
[open files with Escale](docs/how-to/open-files-with-escale.md); every guide is in
[`docs/how-to/`](docs/how-to/).

## 📚 Read more

| Read | For |
|---|---|
| [Vision](docs/explanation/vision.md) | what Escale is, what it reuses from KDE Itinerary |
| [Roadmap](docs/explanation/roadmap.md) | the ten epics, in order, with their exit criteria |
| [SPEC.md](SPEC.md) | architecture, data model, formats, UI rules |
| [Decisions](docs/adr/README.md) | why Flet, why Nextcloud, why this licence… |
| [Design](docs/design/README.md) | the reference mockup |
| [Changelog](CHANGELOG.md) | what changed, version by version |

## 🤝 Contributing

Every feature starts as a **user story** in [`stories/`](stories/), following
[StorySpec](https://github.com/jaegerbobomb/story-spec): proposed, validated by the
maintainer, then built tests first. Open questions are issues labelled
[`investigation`](https://github.com/jaegerbobomb/escale/labels/investigation) — a good
place to start. Commits are signed off (DCO): see [CONTRIBUTING.md](CONTRIBUTING.md).

**Help translate** Escale into your language, or correct the French, on
[Weblate](https://hosted.weblate.org/projects/escale): no code needed, each change comes back as a pull request.

<details>
<summary><b>All user stories</b></summary>

| Story | Title | Epic | Status |
|---|---|---|---|
| [S001](stories/S001-workspace-and-core-boundary.md) | Workspace and core boundary | foundation | done |
| [S002](stories/S002-adaptive-shell.md) | Adaptive shell with Adwaita theme | foundation | done |
| [S003](stories/S003-extract-ticket-with-kitinerary.md) | Extract a ticket with kitinerary | import | done |
| [S004](stories/S004-import-confirmation.md) | Import with confirmation | import | done |
| [S005](stories/S005-merge-traveller-batches.md) | Merge reservations into traveller batches | import | split |
| [S005a](stories/S005a-one-card-for-everyone-on-a-train.md) | One card for everyone on a train | import | done |
| [S005b](stories/S005b-edit-or-delete-a-batch.md) | Edit or delete a batch of travellers | import | done |
| [S006](stories/S006-connect-nextcloud-account.md) | Connect a Nextcloud account | sync | split |
| [S006a](stories/S006a-nextcloud-connection-core.md) | Nextcloud connection (core) | sync | done |
| [S006b](stories/S006b-nextcloud-account-preferences.md) | Nextcloud account in the preferences | sync | done |
| [S007](stories/S007-reservation-event-mapping.md) | Map reservations to calendar events | sync | done |
| [S008](stories/S008-two-way-calendar-sync.md) | Two-way calendar sync | sync | split |
| [S008a](stories/S008a-send-changes-to-calendar.md) | Send local reservations to the calendar | sync | done |
| [S008b](stories/S008b-receive-changes-from-calendar.md) | Receive changes from the calendar | sync | done |
| [S008c](stories/S008c-conflicting-edit.md) | A conflicting edit keeps the server version | sync | done |
| [S009](stories/S009-sync-documents.md) | Sync ticket documents | sync | split |
| [S009a](stories/S009a-send-documents.md) | Send ticket documents to Nextcloud | sync | done |
| [S009b](stories/S009b-documents-on-demand.md) | Ticket documents on every device | sync | done |
| [S009c](stories/S009c-document-cache-limit.md) | Limit the space taken by ticket documents | sync | done |
| [S010](stories/S010-trip-grouping-and-timeline.md) | Trip grouping and timeline | timeline | split |
| [S010a](stories/S010a-group-reservations-into-trips.md) | Group reservations into trips | timeline | done |
| [S010b](stories/S010b-current-trip-timeline.md) | Current trip timeline | timeline | done |
| [S010c](stories/S010c-segment-card-densities.md) | Segment card densities | timeline | done |
| [S011](stories/S011-jump-index-and-segment-detail.md) | Jump index and segment detail | timeline | done |
| [S012](stories/S012-train-segment-editor.md) | Train segment editor | timeline | done |
| [S013](stories/S013-android-sync-preview.md) | Android build listing synced reservations | sync | done |
| [S014](stories/S014-local-store-sqlite.md) | Local store in SQLite | import | done |
| [S015](stories/S015-full-screen-ticket.md) | Full-screen ticket, offline | timeline | done |
| [S016](stories/S016-follow-flight-link.md) | Share a flight to follow it live | timeline | done |
| [S017](stories/S017-stay-detail-and-editor.md) | Stay detail and editor | timeline | split |
| [S017a](stories/S017a-stay-detail.md) | Stay detail | timeline | done |
| [S017b](stories/S017b-stay-editor.md) | Stay editor | timeline | done |
| [S018](stories/S018-add-a-stay-by-hand.md) | Add a stay by hand | import | done |
| [S019](stories/S019-import-a-shared-place.md) | Import a shared place (Google Maps, CoMaps, OpenStreetMap) | import | done |
| [S020](stories/S020-current-trip-look.md) | Current trip looks like the mockup | timeline | done |
| [S021](stories/S021-current-ticket-shortcut.md) | Shortcut to the current ticket | timeline | done |
| [S022](stories/S022-open-place-in-map-app.md) | Open a place in a map app | timeline | done |
| [S023](stories/S023-find-a-stay-in-openstreetmap.md) | Find a stay in OpenStreetMap | import | split |
| [S023a](stories/S023a-complete-a-stay-from-openstreetmap.md) | Complete a stay from OpenStreetMap | import | done |
| [S023b](stories/S023b-search-stays-nearby.md) | Search stays nearby in OpenStreetMap | import | done |
| [S024](stories/S024-import-booking-airbnb-stays.md) | Import Booking.com and Airbnb stays | import | proposed |
| [S025](stories/S025-share-a-file-to-escale.md) | Share a file to Escale | import | split |
| [S025a](stories/S025a-open-with-escale-on-linux.md) | Open a file with Escale on Linux | import | done |
| [S025b](stories/S025b-share-a-ticket-on-android.md) | Share to Escale on Android | import | done |
| [S025c](stories/S025c-android-inbox-for-linux.md) | Android inbox read by the Linux app | import | done |
| [S026](stories/S026-add-a-ticket-barcode.md) | Add a barcode to a reservation | import | split |
| [S026a](stories/S026a-add-a-barcode-from-a-picture.md) | Add a barcode from a picture or PDF | import | done |
| [S026b](stories/S026b-scan-a-barcode-with-the-camera.md) | Scan a barcode with the phone's camera | import | done |
| [S027](stories/S027-import-online-train-ticket.md) | Import an online train ticket | import | proposed |
| [S028](stories/S028-import-a-kde-itinerary-file.md) | Import a KDE Itinerary file | import | done |
| [S029](stories/S029-flight-segment-editor.md) | Flight segment editor | timeline | split |
| [S029a](stories/S029a-edit-a-flight.md) | Edit a flight | timeline | done |
| [S029b](stories/S029b-add-a-flight.md) | Add a flight by hand | timeline | done |
| [S030](stories/S030-bus-and-ferry-editors.md) | Bus and ferry editors | timeline | done |
| [S031](stories/S031-event-restaurant-car-editors.md) | Event, restaurant and car editors | timeline | split |
| [S031a](stories/S031a-event-and-restaurant-editors.md) | Event and restaurant editors | timeline | done |
| [S031b](stories/S031b-rental-car-cards.md) | Rental car pick-up and drop-off cards | timeline | done |
| [S032](stories/S032-group-bookings-into-outings.md) | Group bookings into outings | outings | done |
| [S033](stories/S033-create-an-outing-by-hand.md) | Create an outing by hand | outings | done |
| [S034](stories/S034-outing-walks-and-last-ride.md) | Walks and the last ride home | outings | proposed |
| [S035](stories/S035-my-trips-list.md) | My trips list | browse | done |
| [S036](stories/S036-manage-trips.md) | Rename, merge, split, delete trips | browse | split |
| [S036a](stories/S036a-rename-a-trip.md) | Rename a trip | browse | done |
| [S036b](stories/S036b-merge-and-split-trips.md) | Merge and split trips | browse | done |
| [S036c](stories/S036c-move-a-booking.md) | Move a booking to another trip | browse | done |
| [S036d](stories/S036d-delete-a-trip.md) | Delete a trip | browse | done |
| [S036e](stories/S036e-delete-a-booking.md) | Delete a booking | browse | done |
| [S037](stories/S037-travel-statistics.md) | Travel statistics | browse | done |
| [S038](stories/S038-segment-tracking-indicator.md) | Show whether a segment is tracked | live | done |
| [S039](stories/S039-network-sources-preferences.md) | One switch per network source | live | done |
| [S040](stories/S040-train-real-time.md) | Train delays and platform changes | live | split |
| [S040a](stories/S040a-transitous-live-data.md) | Live data of a train from Transitous | live | done |
| [S040b](stories/S040b-delays-on-the-timeline.md) | Delays, platforms and cancellations on the timeline | live | done |
| [S041](stories/S041-change-notifications.md) | Notify changes | live | split |
| [S041a](stories/S041a-notifications-in-the-app.md) | Notify changes on Linux while Escale is open | live | done |
| [S041b](stories/S041b-ntfy-watcher.md) | Notify changes through ntfy, Escale closed | live | proposed |
| [S041c](stories/S041c-notifications-on-android.md) | Notify changes on Android while Escale is open | live | done |
| [S041d](stories/S041d-departure-reminders-on-the-phone.md) | Departure reminders on the phone, Escale closed | live | done |
| [S042](stories/S042-alternative-connections.md) | Find alternative connections | live | split |
| [S042a](stories/S042a-search-alternative-connections.md) | Search alternative connections | live | done |
| [S042b](stories/S042b-replace-a-segment-with-a-connection.md) | Put an alternative connection in the trip | live | done |
| [S043](stories/S043-local-transfers.md) | Local transfers between places | live | split |
| [S043a](stories/S043a-get-there-in-another-app.md) | Get there in another app | live | done |
| [S043b](stories/S043b-transfer-cards.md) | Transfer cards between places | live | split |
| [S043d](stories/S043d-from-home-to-the-first-train.md) | From home to the first train, and back | live | done |
| [S043e](stories/S043e-between-two-places-of-a-trip.md) | Between two places of a trip | live | done |
| [S098](stories/S098-time-to-leave-home.md) | Time to leave home | live | done |
| [S099](stories/S099-keyring-only-on-the-desktop.md) | No keyring on a phone | packaging | done |
| [S100](stories/S100-barcodes-drawn-as-svg.md) | Barcodes drawn as SVG | packaging | todo |
| [S101](stories/S101-escale-on-f-droid.md) | Escale on F-Droid | packaging | in_progress |
| [S102](stories/S102-say-whether-a-country-is-known.md) | Say whether a country is known | comfort | done |
| [S103](stories/S103-an-outing-s-own-page.md) | An outing's own page | outings | done |
| [S104](stories/S104-swipe-between-tickets.md) | Swipe between tickets | timeline | done |
| [S043c](stories/S043c-a-home-place.md) | A home place | live | done |
| [S044](stories/S044-plan-a-train-journey.md) | Plan a train journey | live | todo |
| [S045](stories/S045-pass-updates.md) | Update passes | live | split |
| [S045a](stories/S045a-fetch-pass-updates.md) | Fetch newer versions of updatable passes | live | done |
| [S045b](stories/S045b-pass-changes-on-the-booking.md) | Pass changes shown on the booking | live | done |
| [S078](stories/S078-pass-updates-on-a-phone.md) | Pass updates on a phone | live | done |
| [S046](stories/S046-onboard-live-status.md) | Live status on board | live | proposed |
| [S047](stories/S047-station-map.md) | Station and airport map | stations | proposed |
| [S048](stories/S048-coach-layout.md) | Coach layout and platform section | stations | proposed |
| [S049](stories/S049-country-change-card.md) | Country change card | comfort | split |
| [S049a](stories/S049a-border-card.md) | Border card: currency, plugs, driving side | comfort | done |
| [S049b](stories/S049b-currency-converter.md) | Approximate exchange rate on the border card | comfort | done |
| [S050](stories/S050-time-zone-and-dst.md) | Time zone and DST changes | comfort | done |
| [S051](stories/S051-weather-forecast.md) | Weather forecast | comfort | done |
| [S052](stories/S052-export-itinerary-file.md) | Export an .itinerary file | comfort | done |
| [S053](stories/S053-watched-folder.md) | Watched folder on Linux | comfort | done |
| [S054](stories/S054-trip-map.md) | Show the trip in a maps app | comfort | done |
| [S055](stories/S055-passes-and-programs.md) | Discount cards and passes | comfort | split |
| [S055a](stories/S055a-passes-and-programs-page.md) | Passes & programs: rail cards on the device | comfort | done |
| [S055b](stories/S055b-passes-on-nextcloud.md) | Passes & programs on Nextcloud | comfort | done |
| [S055c](stories/S055c-wallet-passes.md) | Wallet passes that belong to no trip | comfort | done |
| [S056](stories/S056-share-location-matrix.md) | Share my location over Matrix | comfort | proposed |
| [S057](stories/S057-linux-flatpak.md) | Linux package with the extractor | packaging | todo |
| [S058](stories/S058-signed-release-apk.md) | Signed release APK from a tag | packaging | split |
| [S058a](stories/S058a-release-each-version.md) | A GitHub release for each version | packaging | done |
| [S058b](stories/S058b-release-key-in-secrets.md) | Releases signed with a private key | packaging | todo |
| [S059](stories/S059-first-run-screen.md) | First-run screen | packaging | done |
| [S060](stories/S060-ios-build.md) | iOS build | packaging | proposed |
| [S061](stories/S061-detail-and-editor-follow-the-hig.md) | Detail and editor follow the GNOME HIG | timeline | done |
| [S062](stories/S062-transport-detail-looks-like-the-mockup.md) | Transport detail looks like the mockup | timeline | done |
| [S063](stories/S063-gnome-online-accounts.md) | Use the Nextcloud account of GNOME Online Accounts | sync | proposed |
| [S064](stories/S064-keep-the-file-of-a-failed-import.md) | Keep the file of a failed import | import | done |
| [S065](stories/S065-calendar-reminders.md) | Reminders in the calendar events | sync | done |
| [S066](stories/S066-sync-status.md) | See whether the calendar sync works | sync | done |
| [S067](stories/S067-add-to-a-trip.md) | Add a booking from a trip | browse | done |
| [S068](stories/S068-days-off-stay-in-the-trip.md) | Days without bookings stay in the trip | browse | done |
| [S069](stories/S069-keep-the-app-password-on-a-phone.md) | Keep the app password on a phone | sync | done |
| [S070](stories/S070-about-escale.md) | About Escale | foundation | done |
| [S071](stories/S071-android-back-button.md) | Android's back button goes back in the app | foundation | done |
| [S072](stories/S072-stay-check-in-and-check-out.md) | A stay's check-in and check-out in the timeline | timeline | done |
| [S073](stories/S073-suggest-known-travellers.md) | Suggest known travellers | timeline | done |
| [S074](stories/S074-add-menu-by-context.md) | Add menu by context, New trip | browse | done |
| [S075](stories/S075-place-of-an-event-or-a-table.md) | Locate an event's or a table's place | import | split |
| [S075a](stories/S075a-find-an-event-or-a-table-in-openstreetmap.md) | Find an event's or a table's place | import | done |
| [S075b](stories/S075b-a-shared-place-for-a-booking.md) | A shared place for a booking | import | done |
| [S076](stories/S076-keep-a-booking-pass-by-type-and-serial.md) | Keep booking passes by type and serial | import | split |
| [S076a](stories/S076a-keep-a-new-booking-pass-by-type-and-serial.md) | Keep new booking passes by type and serial | import | done |
| [S076b](stories/S076b-move-stored-passes-and-itinerary-files.md) | Move stored passes; passes in .itinerary files | import | done |
| [S077](stories/S077-country-names-in-addresses.md) | Country names in addresses | import | done |
| [S079](stories/S079-a-newer-file-updates-a-booking.md) | A newer file updates a known booking | import | done |
| [S080](stories/S080-no-booking-is-hidden.md) | No booking is hidden | timeline | done |
| [S081](stories/S081-offer-trips-to-other-apps.md) | Offer the next journey to other apps | comfort | proposed |
| [S082](stories/S082-ntfy-watcher-boarding-passes.md) | Boarding pass changes through ntfy | live | proposed |
| [S083](stories/S083-ticket-in-a-notification.md) | The ticket in a notification | live | done |
| [S084](stories/S084-misleading-airport-warning.md) | Warn about a misleading airport | comfort | done |
| [S085](stories/S085-intermediate-stops.md) | Intermediate stops of a train or a bus | live | done |
| [S086](stories/S086-departures-board.md) | Departures from a station | live | done |
| [S087](stories/S087-home-country.md) | Home country | comfort | done |
| [S088](stories/S088-add-a-document-to-a-booking.md) | Add a document to a booking | import | done |
| [S089](stories/S089-follow-a-train-known-by-its-day.md) | Follow a train known only by its day | live | done |
| [S090](stories/S090-correct-times-from-the-timetable.md) | Offer the timetable's times instead of wrong ones | live | done |
| [S091](stories/S091-a-new-train-from-its-number.md) | A new train or bus from its number | import | done |
| [S092](stories/S092-platform-from-transitous.md) | Keep the platform Transitous gives | live | done |
| [S093](stories/S093-keep-a-trips-real-times.md) | Keep a train's real times | live | done |
| [S094](stories/S094-escale-in-your-language.md) | Escale in your language | comfort | split |
| [S094a](stories/S094a-dates-through-babel.md) | Dates written by one module | comfort | done |
| [S094b](stories/S094b-strings-through-a-catalogue.md) | Every text through the catalogue | comfort | done |
| [S094c](stories/S094c-escale-in-french.md) | Escale in French | comfort | done |
| [S094d](stories/S094d-translations-on-weblate.md) | Translations on Weblate | comfort | done |
| [S095](stories/S095-sync-with-any-caldav-calendar.md) | Sync with any CalDAV calendar | sync | split |
| [S095a](stories/S095a-connect-to-a-caldav-server.md) | Connect to a CalDAV server | sync | done |
| [S095b](stories/S095b-say-what-stays-on-the-device.md) | Say what stays on the device | sync | done |
| [S096](stories/S096-read-a-ticket-through-nextcloud.md) | Read a ticket through your Nextcloud | import | done |
| [S097](stories/S097-pick-a-country-by-its-name.md) | Pick a country by its name | comfort | done |

</details>

## 📄 Licence

GPL-3.0-or-later ([LICENSE](LICENSE)), with an App Store notice
([COPYING.iOS](COPYING.iOS)). See [ADR-0006](docs/adr/0006-licence-gpl3-with-app-store-notice.md).

Ticket extraction by [KItinerary](https://invent.kde.org/pim/kitinerary) (KDE).
App icon: original artwork for Escale, drawn to the GNOME app icon guidelines; see
[packaging/linux/icons](packaging/linux/icons/README.md).
