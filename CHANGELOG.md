# Changelog

All notable changes to Escale are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.119.2] - 2026-12-30

### Fixed

- On a phone, the statistics stopped on "unknown locale 'de'": a language Babel cannot
  load is left out of the countries' names, and Babel's data copied beside the app's
  archive is completed when files are missing (S097).
- On a phone, the welcome page was cut on the right; its text is at most 440 px wide,
  narrower on a phone (S059).

## [0.119.1] - 2026-12-30

### Changed

- Escale's F-Droid build (S101): one script for the fdroiddata recipe and the CI's trial,
  the C libraries of lxml and Pillow built from their git repositories, the recipe and
  its srclibs (`packaging/fdroid`), the store's texts and screenshots in English and
  French (`fastlane/metadata/android`). F-Droid's version code comes from VERSION
  (`build_number` in `packaging/android/pyproject.toml`).

## [0.119.0] - 2026-12-30

### Added

- The full-screen ticket of a booking with several travellers' tickets is a carousel: a
  swipe, or the arrows on a computer, goes from one traveller's ticket to the next,
  "2 of 3 · Alex Martin" and dots saying whose is shown (S104).

### Changed

- "Ticket" on a card for several travellers no longer asks "Whose ticket?": it opens
  their tickets side by side (S005a, S104).

## [0.118.0] - 2026-12-29

### Added

- An outing opens on a page of its own: its day in full, its hours, when it is ("In 10
  days", "Tonight", "Past") and its venues with directions, without the "Jump to" index;
  an event's or a table's detail starts the same way, "Show Ticket" under it (S103).

## [0.117.0] - 2026-12-29

### Added

- The editor says which country it will keep under a country's field ("Recognised:
  Germany" for "Deutschland"), or that it does not know the one typed, kept as typed
  (S102).

## [0.116.4] - 2026-12-29

### Fixed

- On a phone, the home address field and the home country's menu lost the keyboard as
  soon as they got it; the country's menu takes typing again (S043c, S087).
- On a phone, Preferences take most of the screen, as the editor does (S043c).
- The welcome page's scrollbar is at the window's edge, not beside the text (S059).

## [0.116.3] - 2026-12-29

### Fixed

- On Android, Escale stayed in English: its translations are now read from inside the
  app's package archive (S094c).
- A country written in another language than English or Escale's ("Sénégal",
  "Deutschland", "Alemania") is recognised, and the statistics count it once (S037,
  S097).

## [0.116.2] - 2026-12-28

### Fixed

- On Android, My trips stopped with "Not a directory: …/babel/locale-data": the app's
  Python packages run from a zip archive, where Babel could not read its date data
  (since 0.109.1). The data is now copied out once (S094a).
- On a phone, the home country menu closed as soon as it opened: it is now a plain list,
  without the keyboard (S087).

### Changed

- A CI workflow tries F-Droid's build of Escale from sources (S101, steps 1–2: CPython,
  Flet's bridge, lxml and Pillow built from source; the F-Droid build has no camera
  reader).

## [0.116.1] - 2026-12-28

### Changed

- The Android app no longer carries the desktop's password store (keyring, and with it
  cryptography and cffi): a phone keeps the app password in Android's secure storage,
  as before. A step towards F-Droid (S099, ADR-0018).

## [0.116.0] - 2026-12-28

### Added

- Translations on Weblate (https://hosted.weblate.org/projects/escale): anyone can
  translate Escale or correct the French in the browser; each change comes back as a
  pull request (S094d).

### Changed

- Escale reads its translations from the `.po` files, compiled in memory; no `.mo` is
  kept, and the check refuses a translation that would break a placeholder.

## [0.115.0] - 2026-12-28

### Added

- Time to leave home: on a phone, a reminder 5 minutes before the time to leave home for
  a trip's first train, in place of the one half an hour before, opening the trip on its
  "From home" card; in the calendar, Escale's alarm on that train moves to the time to
  leave home (S098).

## [0.114.0] - 2026-12-28

### Added

- Between two places of a trip: a card with the way from the station to the hotel, from
  the hotel to the next event or train, found with Transitous while its source is on;
  "Get There" opens it in your maps app (S043e).

## [0.113.0] - 2026-12-28

### Added

- From home to the first train, and back: with a home place, a trip starts with a
  "From home" card (when to leave, how long, the metro, tram or bus lines) and ends with
  a "Home" card, found with Transitous while its source is on; "Get There" opens the way
  in your maps app (S043d).

### Changed

- S043b (transfer cards) split into S043d, done, and S043e (between two places of a
  trip), to come.

## [0.112.0] - 2026-12-27

### Added

- A home place: Preferences › Home keeps the address you live at, found with Transitous
  while "Live trains from Transitous" is on, and kept on this device only (S043c). The
  transfer cards from home to the first train come next (S043b).

### Changed

- The Transitous source's description says the home address is sent when you search
  for it.

## [0.111.0] - 2026-12-27

### Added

- Pick a country by its name: an editor's country field shows the country's name in
  your language and suggests countries as you type ("Sén" → Sénégal); the booking keeps
  its code (`SN`), as KDE Itinerary does (S097).

### Changed

- Countries are named in your language everywhere (addresses, border cards, the home
  country list), and French border cards read "Entrée au Sénégal", "en France", "aux
  Pays-Bas".

## [0.110.0] - 2026-12-27

### Added

- Escale in French: it follows the system's language (Linux and Android), dates written
  as French writes them; a first full translation, to be reviewed on Weblate. Any
  other language stays English (S094c).

### Changed

- The header's view switcher and My trips' filter are a little wider, for longer
  labels; the Android build keeps only the shipped languages' date data (under 1 MB of
  32 MB).

## [0.109.3] - 2026-12-27

### Changed

- Every text of the UI goes through the translation catalogue too (621 texts), with
  plurals and whole sentences; a pseudo-translation (`tools/catalogue.py pseudo`,
  `ESCALE_LANGUAGE=xx`) shows what is left; Escale still reads English (S094b).

### Fixed

- A language Babel does not know no longer stops dates from being written (falls back
  to British English); two tests that failed when a second ticked between two zips.

## [0.109.2] - 2026-12-27

### Changed

- The core's texts (reminders, notifications, border facts, editors' checks, import
  errors…) go through gettext's catalogue, `escale.pot`, ready to be translated; still in
  English (S094b, first part).

## [0.109.1] - 2026-12-27

### Changed

- Every date Escale shows is written by one module, `escale_core.i18n`, with Babel's
  CLDR data (BSD-3-Clause), ready for other languages; what the screens show does not
  change (S094a, ADR-0017).

## [0.109.0] - 2026-12-27

### Added

- Pass updates on a phone: a boarding pass its issuer updates is fetched again and kept
  as sent, its moved fields shown under the airline's labels ("GATE K32 → K40") on the
  card and in a notification, and the new pass sent to the Nextcloud (S078).

## [0.108.0] - 2026-12-26

### Added

- A ticket the phone cannot read can be read by your Nextcloud, with its app
  "Automated kitinerary parsing": "Read with my Nextcloud" in the sheet that keeps the
  file, and "Read" in the Inbox; the booking comes back in the usual import sheet. The
  preferences link to the help to set the app up (S096).

## [0.107.0] - 2026-12-26

### Changed

- The account's form is "Sync account" and says what is synced: trips on any server,
  tickets and passes on Nextcloud too. Connected to a CalDAV server, it says "Only your
  trips are synced. Your tickets, passes and shared files stay on this device: syncing
  them needs Nextcloud." (S095b)

## [0.106.0] - 2026-12-26

### Added

- Escale connects to a CalDAV server that is not a Nextcloud (Radicale, Baïkal…),
  found at the address typed or at `/.well-known/caldav`: trips go to its calendar;
  ticket files, passes and the inbox stay on the device (S095a).

## [0.105.0] - 2026-12-26

### Added

- Editing the card of several travellers changes what they share (times, stations,
  platforms, number) for everyone, their names, seats and references staying theirs;
  deleting it asks: only this traveller, or everyone (S005b).

## [0.104.0] - 2026-12-26

### Added

- Everyone's tickets for one train, bus, flight, stay or table are one card ("2
  travellers"); its detail lists every traveller with their seat, and **Ticket** asks
  whose ticket to show (S005a). Each ticket stays a booking of its own.

## [0.103.3] - 2026-12-26

### Changed

- Built with Flet 1.2 (Flutter 3.50): the Linux desktop client needs glibc 2.31 or later
  (Ubuntu 20.04, Debian 11); the APK is built with JDK 21. A step toward F-Droid, whose
  build recipe Flet 1.2 documents.

## [0.103.2] - 2026-12-26

### Changed

- Once the day a train or bus arrived on is over, Escale no longer asks Transitous about
  it; its detail shows what was kept, else "Over: Transitous is no longer asked" (S093).

## [0.103.1] - 2026-12-26

### Fixed

- A train whose feed gives no trip number, only its line's name (TER BreizhGo), is found
  by the number in its trip id: it was "not covered" (S040a).

## [0.103.0] - 2026-12-26

### Added

- A train's or bus's real times are kept on the device once it is over: its folded card
  says "50 min late" and its detail "Arrived 13:00 · 50 min late", after a restart and
  with live trains off (S093).

### Fixed

- A late train's card stays detailed, with its expected times, until it really arrives,
  not only until its booked arrival (S093).

## [0.102.1] - 2026-12-25

### Fixed

- A late train or bus stays followed until 30 min after its expected arrival, not its
  booked one: 50 min late, it was dropped before it arrived and its delay vanished (S038).

## [0.102.0] - 2026-12-24

### Added

- **Look Up** next to a train's or bus's number in its editor: with the date and the
  departure station given, Transitous fills the departure time and platform and offers
  the stops after it as the arrival (S091).

## [0.101.0] - 2026-12-24

### Added

- The departure and arrival platforms Transitous gives are written into the booking, so
  the detail and the calendar show them; a departure platform where there was none is
  told: "Leaves from platform 4" (S092).

## [0.100.0] - 2026-12-24

### Added

- When a train's or bus's booked departure or arrival is not the timetable's, its detail
  shows "The timetable says 17:34 → 20:34" with **Use These Times** and **Not Now**, and
  its card a "Timetable" chip; a train not found at its booked time is looked for by its
  number on its day (S090). Delays are not offered.

## [0.99.1] - 2026-12-24

### Fixed

- A train known only by its day gets its times when its detail is opened after that day,
  not only while the day lasts (S089).

## [0.99.0] - 2026-12-23

### Added

- A train or bus known only by its day and number is found in Transitous among that
  day's departures from its station, and the times it lacked are filled in; it is then
  followed live like any other (S089).

### Fixed

- A train number with leading zeros ("08905") matched no train in Transitous; a train
  with neither a time nor a number said "Transitous does not know this train" instead of
  having no time to match on (S089).

## [0.98.0] - 2026-12-16

### Added

- **Add Document…** in a booking's menu: any file goes with the booking, beside its
  ticket, shown on its detail by its name, sent to Nextcloud and linked from the
  calendar event as KDE Itinerary does (S088).

### Changed

- A booking whose ticket is a document (an event's PDF) shows its first document as the
  ticket, rather than any document on the device (S088).

## [0.97.1] - 2026-12-15

### Fixed

- On Android, the notifications' small icon is Escale's suitcase, white on transparent,
  instead of a plain disc: Android draws it from the image's alpha, and the launcher's
  full colour icon has none to show (S041c).

## [0.97.0] - 2026-12-13

### Added

- **Departures** on a train's or bus's detail: the next departures from its station
  from the booked time (or now), from Transitous, with their times, delays, lines,
  directions and platforms, cancelled ones marked (S086). Behind a port of its own, as
  the journey planner (ADR-0014), gated by "Live trains from Transitous", cached, and
  within the same six questions a minute as the connections.

## [0.96.0] - 2026-12-13

### Added

- **Home country** in Preferences, guessed from the device's region until chosen, kept on
  the device (S087). A trip that starts abroad starts with a border card from home, and
  every card's plug line speaks of the chargers from home.

## [0.95.0] - 2026-12-13

### Added

- **Stops** on a train's or bus's detail: the stations between the booked departure and
  arrival, from Transitous, each with its time at its own time zone and its platform; a
  late stop struck through with the expected time in red, the stops passed dimmed
  (S085). Asked once when the detail opens for a train not followed yet; with live
  trains off, the section says so.

## [0.94.0] - 2026-12-13

### Added

- A warning on a flight or a ferry whose airport or port is far from the city its name
  suggests (Beauvais, Charleroi, Frankfurt-Hahn, Weeze, Tanger Med), with the distance
  as the crow flies, on its card and its detail; **Ignore for This Trip** and **Ignore
  Always**, kept on the device (S084).

## [0.93.0] - 2026-12-11

### Added

- **Get There** on a train's, bus's, ferry's or flight's detail: the departure station,
  stop, terminal or airport opens in the routing app the user picks on a phone (a `geo:`
  link), or on openstreetmap.org's directions elsewhere (S043a). Escale sends nothing
  itself.

## [0.92.0] - 2026-12-10

### Added

- On an Android phone, the ticket in a lasting notification while it is about to be
  needed, from shortly before a train, a flight or an event until it ends; a tap, or
  **Show Ticket**, opens the ticket in Escale, running or not (S083). Tapping a departure
  reminder (S041d) opens the booking's ticket too. Off in Preferences, "The ticket in a
  notification during a trip".

## [0.91.0] - 2026-12-10

### Added

- On an Android phone, a reminder before each departure of the coming week, shown even
  with Escale closed: 30 minutes before a train, a bus or a ferry, 3 hours before a flight
  and at its boarding time (S041d). Planned again after an import, an edit, a sync or a
  live refresh; off in Preferences, "Departure reminders on this phone".

### Changed

- The APK declares flutter_local_notifications's scheduled-notification receivers and
  `RECEIVE_BOOT_COMPLETED`; CI checks them.
- Stories: S044, S043a, S043b, S057 and S041d validated; S041b back to proposed (low
  priority) with ADR-0016 (proposed); S081 and S082 proposed; investigation #149 opened.

## [0.90.0] - 2026-12-09

### Added

- On Android, while Escale is open, a change found by a refresh (a platform, a delay of
  5 minutes or more, a cancellation) is shown as a notification (S041c, ADR-0015). Android
  13 and later ask for the permission the first time; refused, the change stays in the
  app.

### Changed

- The APK ships Escale's `escale-notify` extension on `flutter_local_notifications`
  22.3.3 (BSD-3-Clause), with Java desugaring enabled; CI checks the APK carries it.

## [0.89.0] - 2026-12-09

### Added

- On Linux, while Escale is open, a refresh that finds a change to the current trip's
  trains, buses or flights tells it through the desktop's notifications: a new platform,
  a delay of 5 minutes or more, a cancellation, a gate or boarding time moved by a newer
  pass (S041a).

### Changed

- The core depends on `jeepney` (MIT) on Linux, for the session D-Bus; it was already
  installed through `keyring`. CI installs `dbus` to test the notifications on a real bus.

## [0.88.0] - 2026-12-09

### Added

- In the "Other connections" sheet, pick a journey, then **Use This Connection**: its
  trains and buses join the trip as planned bookings, and the old booking is kept,
  struck out and marked **Replaced** (S042b). The calendar, and KDE Itinerary, read it
  cancelled; its ticket and reference stay, for a refund.

### Changed

- ADR-0014 (journey planning behind a port) is accepted.

## [0.87.0] - 2026-12-08

### Added

- **Find another connection…** on a cancelled train's or bus's card, and in a train's or
  bus's detail menu: a sheet lists the next journeys Transitous finds between the booked
  stations, with their times, trains, changes and length (S042a). Nothing is asked while
  "Live trains from Transitous" is off; the sheet says so.
- Journey planning sits behind a port with replaceable providers (ADR-0014): Transitous
  is one adapter; the app asks it at most six times a minute and keeps an answer for two
  minutes.

### Changed

- ADR-0013 (the phone's camera and zbar) is accepted.

## [0.86.0] - 2026-12-08

### Added

- On a phone, **Scan barcode** on a booking's detail takes a picture of the ticket's
  code with the camera and adds it (S026b, ADR-0013). If the camera is refused, Escale
  says why it needs it and offers to pick a picture instead.
- The form of a new booking (an event, a train…) can take a barcode before it is saved:
  **Scan** on a phone, **Picture…** everywhere (S026b).
- On a phone, **Add barcode…** now reads QR codes and Code 128 from a picture (zbar).
  A picture with an Aztec or PDF417 code, or a PDF, still waits in the Inbox for Escale
  on Linux.

### Changed

- The APK asks for the camera permission (and declares no audio recording); it ships
  `flet-camera`, `pyzbar` and zbar (LGPL-2.1-or-later).

## [0.85.0] - 2026-12-08

### Added

- No booking is hidden (S080). A flight or train known only by its day (a boarding
  pass KDE Itinerary scanned on its own) now joins its trip on that day: its card shows
  `--:--`, its detail "Day · time not known", and the calendar gets an all-day event.
  A booking with no date at all is listed under a **Without a date** card at the end of
  **My trips**, where its detail gives it a date or deletes it.

## [0.84.1] - 2026-12-08

### Fixed

- A boarding pass that KDE Itinerary scanned on its own, exported to `.itinerary`, did
  not give the flight its ticket: it had only the flight's day, no time, and the name in
  capitals, so Escale took it for another booking and saved it apart, with no time and
  so in no trip (S079). It now updates the flight when the reference, flight number,
  traveller (case ignored) and day (a day apart at most) match; the flight keeps its
  time and stays in its trip. A copy an earlier import saved this way is removed, and
  the message says so.

## [0.84.0] - 2026-12-07

### Added

- Add a ticket's barcode from a picture or a PDF (S026a): **Add barcode…** on a
  booking's detail, while it has no code, reads a screenshot or a boarding pass PDF on
  your computer, without network, and keeps the code (QR, Aztec, PDF417, Code 128) as
  KDE Itinerary does. Several codes in one file: you pick the ticket's. On a phone, the
  file goes to the Inbox for Escale on Linux. Needs the new `barcodes` extra of
  `escale-core` (`zxing-cpp`, Pillow), and `pdftoppm` for a PDF.

## [0.83.0] - 2026-12-07

### Added

- A newer file updates a booking Escale already has (S079): for example a KDE Itinerary
  export made after scanning a boarding pass there now gives the flight its ticket. The
  file's non-empty values win; one it leaves empty keeps Escale's. Before confirming,
  the booking's card says "Gets its ticket", "Updated" or "Nothing new", and the button
  "Update" when nothing is new. Once confirmed, a toast says how many bookings were
  added or updated, or that nothing was new.

## [0.82.1] - 2026-12-07

### Fixed

- The import sheet said "Add to: New trip" for a booking that makes a new outing, such
  as a concert on its own (S032, #136). It now says "New outing", and its button
  "Add to outing" when every booking goes to an outing.

## [0.82.0] - 2026-12-07

### Added

- The Inbox (S025c): a ticket PDF or an e-mail shared to Escale on a phone, which only
  Escale on Linux can read, waits in the Inbox and goes to `Escale/inbox/` in your
  Nextcloud files. On Linux, the Inbox card at the top of My trips lists those files;
  **Import** shows what the file holds, and once the booking is added the file leaves
  the Inbox everywhere. A file Escale cannot read stays, to open by hand. The bin
  asks before removing a file from the Inbox and your Nextcloud.

## [0.81.0] - 2026-12-07

### Added

- What a newer boarding pass changed (S045b): the gate, terminal, seat, boarding or
  departure time it moved shows old → new on the booking's card and in its detail,
  with "Updated by" the issuer and the time of the update, until you open the detail.

## [0.80.0] - 2026-12-07

### Added

- Pass updates (S045a): a new online service, off by default. Escale asks the issuer
  of each updatable boarding pass (Apple Wallet's web service) for its newer version,
  on "Refresh" and every 15 minutes during the trip. A newer version updates the
  booking, keeps your own changes, and reaches the calendar at the next sync. The
  booking's "Live data" row says whether its pass is followed, or why the last ask
  failed.

## [0.79.1] - 2026-12-06

### Changed

- On a phone (under 450 px), the actions of the import and shared-place sheets are
  stacked, each as wide as the sheet: the main action on top, "Cancel" at the bottom.
  "Use for a booking…" is an outlined button (S075b).
- The actions of these sheets stay at the bottom, in view, when a long import scrolls
  above them; "Add a booking" is a filled button where nothing is recognised (S075b).

## [0.79.0] - 2026-12-05

### Changed

- Boarding passes imported before 0.78.0 move to their pass id at start-up (S076b):
  `passes/<type>/<serial>.pkpass` instead of `documents/<sha256>/`, and their bookings
  follow. The server gets them under `Escale/passes/`; the old folder stays there.
- KDE Itinerary files carry booking passes (S076b): an export writes them under
  `passes/<type>/<serial>.pkpass`, and an import reads the passes its bookings name.
  Passes that no booking names are still left out, and named.

## [0.78.0] - 2026-12-05

### Changed

- A booking's Apple Wallet pass is kept by its type and serial (S076a), as KDE
  Itinerary keeps it: `pkpass://<type>/<serial>`, stored as
  `passes/<type>/<serial>.pkpass` on the device and in `Escale/passes/` on Nextcloud.
  Importing a newer version of the pass replaces it, and the booking takes the new
  values but keeps what the user corrected. Passes imported before stay as they are
  until S076b moves them.

## [0.77.0] - 2026-12-04

### Added

- A shared place given to a booking (S075b): the "Place found" sheet offers **Use for a
  booking…** when the trip on screen has an event, a table or a stay without
  coordinates; the booking picked gets the place's coordinates, and its name, street
  and town where it had none.

## [0.76.0] - 2026-12-03

### Changed

- Addresses name their country (S077): "Senegal", not "SN", in a stay's address,
  OpenStreetMap's candidates and a shared place's sheet. The bookings keep the code
  they have; the editors still show and take it.

## [0.75.0] - 2026-12-03

### Added

- An event's or a restaurant table's place found in OpenStreetMap (S075a): **Find in
  OpenStreetMap…** on their detail, and a search button next to the venue's (or the
  restaurant's) name in their editors, when the source "Places from OpenStreetMap" is
  on and the place has no coordinates. Any kind of place is searched (S023a keeps to
  lodgings); the one picked fills the place's empty fields only, and links it to
  openstreetmap.org.
- **Open in a map app** on an event's and a table's detail, when their place has
  coordinates or an address.

## [0.74.1] - 2026-12-03

### Fixed

- On Android, sharing to Escale crashed with "[resolve error] on_shared: tuple index
  out of range" instead of opening what was shared (S025b).

## [0.74.0] - 2026-12-03

### Added

- **New trip…**: a name, a first and a last day make a planned trip before any ticket;
  the bookings of those days join it, and it keeps its name. Empty, it shows one card
  with a suitcase; from the first booking on, only the bookings. It syncs as an event
  over those days, as a planned outing does (S074).

### Changed

- The "Add" menu follows the page: in a trip, Import a file…, Scan or paste…, Add a
  booking…; on Current with no trip, the same plus New trip…; in My trips and Statistics,
  Import a file…, New trip…, New outing…. A trip opened from My trips now has "Add" next
  to "My trips" (S074).
- "Add manually…" is now **Add a booking…**, and the import and place sheets' button
  **Add a booking**. "Search a train…", never enabled, is gone until S044 (S074).

## [0.73.0] - 2026-12-02

### Added

- On Android, Escale is in the share sheet: a place shared from Google Maps or CoMaps
  opens the place sheet (S019), an `.itinerary` export its import, a wallet pass with
  no trip its card; a PDF ticket or an e-mail is said to need the Linux app (S025c will
  send it there). Escale's own Flet extension, `escale-share`, wraps
  `receive_sharing_intent` (ADR-0009) (S025b).

### Changed

- On a phone, a `.pkpass` with no trip is read without the extractor (S055c).

## [0.72.1] - 2026-12-02

### Changed

- Pasting a shared place is now Add → **Scan or paste…**, instead of a separate "From a
  shared place…" entry; scanning a barcode will join it (S026). Android's share sheet
  comes next (S025b) (S019).

## [0.72.0] - 2026-12-02

### Added

- Add → From a shared place…: paste a place shared from a maps app to make it a stay.
  A CoMaps `geo:` place, a full Google Maps link, or a name and address are read
  without the network; a Google Maps short link (what the Android app shares) is read
  only with the new "Google Maps links" source on, off by default: one request to
  Google, its redirect not followed. With "Places from OpenStreetMap" on, a place
  without coordinates gets them. "Add as a stay" opens the stay editor pre-filled
  (S019).

## [0.71.0] - 2026-12-02

### Added

- With "Live trains from Transitous" on, the timeline shows a late train's booked time
  struck through and its expected time in red, a changed platform in red, and a train
  the operator cancelled as a red Cancelled card; the NEXT band counts down to the
  expected departure. While the app is open, a train leaving within three hours or
  under way is asked again every two minutes (S040b).

## [0.70.0] - 2026-12-02

### Added

- Each train, bus and flight says in its detail whether it is followed live ("Live")
  or why not: flights are not followed yet, live trains are off, Transitous does not
  know this train, or no network. A trip's header bar gains **Refresh**, greyed out
  with its reason when there is nothing to ask (S038).

## [0.69.0] - 2026-12-02

### Added

- A new online service, off by default: "Live trains from Transitous". It finds a
  train or bus booking in Transitous (its departure stop, then the departure at the
  booked time and train number) and reads its live departure, arrival, platforms,
  cancellation and whether the data is real time. A refresh asks one request per
  train. The timeline shows it in the next versions (S038, S040b) (S040a).

## [0.68.0] - 2026-12-02

### Added

- A wallet pass that belongs to no trip (a museum's annual pass, a loyalty card) is
  imported as a card: Escale reads the `.pkpass` itself when the extractor finds no
  booking in it, keeps the file, and lists the pass in Passes & programs with its
  barcode, description, holder and validity. It syncs with the rail cards (S055c).

## [0.67.1] - 2026-12-02

### Fixed

- Weather follows MET Norway's revised terms (2026-11-05): a forecast kept for an hour
  is then checked again with `If-Modified-Since` (nothing is downloaded when unchanged),
  a longer `Expires` is honoured, a deprecated product (203) is logged, and the credit
  under the source links the CC BY 4.0 licence (S051, ADR-0011 accepted).

### Changed

- ADR-0011 (weather from MET Norway) and ADR-0012 (rail cards on Nextcloud) accepted;
  S055c (wallet passes with no trip) moved to todo.

## [0.67.0] - 2026-12-01

### Added

- Add a flight by hand: **Add manually… → Flight** opens the flight editor empty. Each
  airport is typed as its IATA code (`CDG`), its name shown under the field, and the
  times are entered in each airport's own time zone. The airport table (about 8,900
  airports) ships with the app: airports from Wikidata (CC0), time zones computed from
  OpenStreetMap data (ODbL), credited in About (S029b, investigation #52).

### Changed

- The flight editor's airports can be changed by their IATA code; a new airport reads
  the flight's times in its time zone.

## [0.66.0] - 2026-12-01

### Added

- Rail cards follow you: each sync puts them in the `Escale/programs` folder of your
  Nextcloud, one file each, and brings in those added on your other devices; a card
  removed on one device is removed everywhere, and when two devices changed the same
  card the server's version wins (S055b, ADR-0012 proposed).

## [0.65.0] - 2026-12-01

### Added

- Passes & programs, in the main menu: rail cards and other program memberships,
  imported like a ticket or from a KDE Itinerary export, listed with their member,
  number and validity (an expired one dimmed, last). A card opens its barcode on white,
  and can be removed. The same card imported again replaces the old one. Cards are kept
  on the device; their Nextcloud copy is S055b (S055a).

## [0.64.0] - 2026-12-01

### Added

- "Show on a map…" in a trip's menu writes the trip's places as a KML file: a pin for
  each place with coordinates and a line through them in time order. On a phone it goes
  to your maps app through the share sheet; on a computer it is saved where you choose
  (S054).

## [0.63.0] - 2026-11-30

### Added

- Under the Travellers field, the names already on your bookings are suggested as you
  type; a click completes the name. Case does not matter: "jane doe" is "Jane Doe", a
  name typed twice is kept once, and a trip counts each traveller once (S073).

## [0.62.0] - 2026-11-30

### Changed

- A stay is now its card at check-in and a "Check-out" element at check-out. During a
  stay, NEXT moves to the bookings of the stay's days, then to the check-out, instead of
  staying on the hotel; the band says "check-in in" and "check-out in" (S072).

## [0.61.3] - 2026-11-30

### Changed

- The editors' "Under the name of" field is now "Travellers", and says under it that
  several names are separated with commas (S012).

## [0.61.2] - 2026-11-30

### Fixed

- On a phone, "Booking document" no longer fails with "FileUriExposedException": the
  file is handed over through the share sheet, where Android lets you pick the app that
  opens it (S009b).

## [0.61.1] - 2026-11-30

### Fixed

- Importing a KDE Itinerary file whose bookings mix times with and without a time zone
  no longer fails with "can't compare offset-naive and offset-aware datetimes": a time
  without zone is read as local time (S028).

## [0.61.0] - 2026-11-30

### Added

- The border card gives an approximate exchange rate next to the currency, from the one
  left: "Currency: XOF · 1 EUR ≈ 656 XOF". The rates ship with Escale (the euro's fixed
  parities and the ECB's reference rates of the build); nothing is asked online (S049b).

## [0.60.1] - 2026-11-30

### Fixed

- The weather (and OpenStreetMap) now use the same HTTP client as the Nextcloud sync,
  which works on Android, where Python's own could not check certificates. Preferences
  says under "Weather from MET Norway" how the last forecasts went (S051).

## [0.60.0] - 2026-11-30

### Added

- The weather of a trip's places on their cards, for the next nine days or so: the
  day's lowest and highest temperature and an icon. It comes from MET Norway, a new
  online service that stays off until you turn it on; only the places' coordinates are
  sent (S051, ADR-0011 proposed).

## [0.59.0] - 2026-11-30

### Added

- On Linux, a watched folder (Preferences › Watched folder, off by default, your
  Downloads folder unless you choose another): a ticket, pass or e-mail saved there
  raises a notice with Import, once per file. Nothing is imported without you (S053).

## [0.58.0] - 2026-11-30

### Added

- A welcome page on the first launch: connect Nextcloud, or use Escale without sync,
  with the online services listed and all off. It never comes back once answered, and
  an install with an account or trips never sees it (S059).

## [0.57.0] - 2026-11-30

### Changed

- Online services are declared in the core with what each sends and to whom, and the
  OpenStreetMap adapter itself refuses to send anything while its source is off. A test
  fails if a core module can reach the network without being declared (S039).

## [0.56.0] - 2026-11-30

### Added

- A card where a trip enters another country: "Entering United Kingdom", with the
  currency, the plugs that need an adapter and the side traffic drives on, when they
  differ from the country left. The facts come from a table built from Wikidata and
  shipped with Escale; nothing is fetched (S049a).

## [0.55.2] - 2026-11-30

### Fixed

- The "NEXT" band counts a long wait in days ("starts in 11 days", not "275 h 00"),
  and only a journey "leaves": a stay, an event or a table "starts" (S020).

## [0.55.1] - 2026-11-30

### Fixed

- An opened outing is in the outings' purple, as on its "My trips" card: the next card's
  band and border, the card jumped to, and an "Outing" badge under its name. Trips stay
  blue (S032).

## [0.55.0] - 2026-11-30

### Added
- S033: **Add → New outing…** plans an evening or a day out before any ticket, with a
  name and a day. It shows "planned, all day", and the bookings of that day join it
  afterwards. It syncs to the calendar as an all-day event.

## [0.54.0] - 2026-11-30

### Changed
- S032: outings follow your evenings. Bookings with no journey and no stay stay one
  outing while the next starts within 4 hours, the same day, in the same town. A museum
  in the morning and a dinner at night are now two outings, and so are a concert on
  Saturday and a museum on Sunday, which used to make one "trip".

## [0.53.1] - 2026-11-30

### Added
- Project website on GitHub Pages, <https://jaegerbobomb.github.io/escale/>
  (`site/`, assembled by `tools/build_site.py`). It shows the icon, the fonts,
  screenshots of five views in light and dark, and the progress of each epic, counted
  from the stories. The `pages` workflow deploys it on every push to `main`; it needs
  Settings → Pages → Source: "GitHub Actions", once.

## [0.53.0] - 2026-11-30

### Added
- S050: the timeline says when the clock changes. After a journey into another time
  zone, it shows for example "London time: 1 h behind". When the clocks go forward or
  back during a trip, it shows "Clocks go back 1 h · Sun 25 Oct, 03:00" where it falls.
  The summer time line needs the place's time zone: from the booking, or from a country
  that has only one.

## [0.52.1] - 2026-11-30

### Fixed
- S004: the import sheet no longer says "Add to: New trip" for a booking that joins a
  trip you already have: it names that trip (with the name you gave it), and says "New
  trip" only for a booking that starts one.

## [0.52.0] - 2026-11-30

### Added
- S036e: **Delete Booking…** in a booking's menu (⋮ in its detail) deletes that booking
  alone, after a confirmation that names it: here at once, and from the calendar at the
  next sync. The rest of its trip stays.

## [0.51.1] - 2026-11-30

### Fixed
- S009a: a ticket file sent to a folder that does not exist yet no longer stops with
  "The server refused a change. (PUT boarding-pass.pdf: 409)". Some Nextcloud servers
  answer 409 Conflict there, as WebDAV says they must (others answer 404): Escale now
  makes the folders and sends the file again in both cases.

## [0.51.0] - 2026-11-30

### Added
- S037: the **Statistics** tab, empty until now, sums up a year of travel, or every year:
  trips, distance and an estimate of the CO₂ by mode (flight, train, bus, ferry, rental
  car), nights in a stay and countries. It is computed on the device, with KDE
  Itinerary's emission factors; see `docs/explanation/how-statistics-are-computed.md`.
  This completes the `browse` epic.

## [0.50.0] - 2026-11-30

### Added
- S036d: **Delete this trip…** in the main menu deletes a trip's bookings after a
  confirmation: here at once, and from the calendar at the next sync (so on your other
  devices too). A trip changed on another device in the meantime comes back, as for any
  conflict. Ticket files stay in Nextcloud.

### Changed
- The local database moves to schema 7 (the events waiting to be deleted); it is
  migrated on start.

## [0.49.0] - 2026-11-30

### Added
- S036c: **Move to Another Trip…** in a booking's menu (⋮ in its header bar) moves a
  misplaced booking to the trip it belongs to. The rest of its trip stays as it is, and
  the move syncs to your other devices like a merge.
- S036 has one more part: deleting a trip (S036d), which needs the calendar sync to
  delete events, comes next.

## [0.48.0] - 2026-11-30

### Added
- S036b: **Merge with previous trip**, **Merge with next trip** and **Split trip…** in
  the main menu fix a trip Escale grouped wrong. The choice wins over Escale's grouping,
  bookings added later join the part they fall in, and it travels with the trip's
  calendar events (`X-ESCALE-TRIP;X-ESCALE-ID=…`), so your other Escale devices group
  them the same way. On a phone the split window is a bottom sheet.

### Changed
- The local database moves to schema 6 (a `trip_id` column); it is migrated on start.

## [0.47.0] - 2026-11-30

### Added
- S036a: **Rename this trip…** in the main menu gives a trip your own name ("Wedding"
  rather than "Lyon"). The name is kept on this device and travels with the trip's
  calendar events (`X-ESCALE-TRIP`), so your other Escale devices show it too; KDE
  Itinerary ignores it. On a phone the dialog is a bottom sheet.
- S036 is split: merging and splitting trips (S036b) and deleting a trip or moving a
  booking (S036c) come next.

### Changed
- The local database moves to schema 5 (a `trip_name` column); it is migrated on start.

## [0.46.0] - 2026-11-30

### Added
- S067: a booking added while a trip is shown starts on that trip's first day (or today
  when the trip is under way), so it joins the trip once saved. If its dates put it in
  another trip, a toast says which one.

## [0.45.0] - 2026-11-30

### Changed
- S068: a day or two without bookings no longer cuts a trip in two. Bookings in the
  town the trip is in join it whatever the gap; bookings elsewhere join it after up to
  three days; a trip lasts 20 days at most, as in KDE Itinerary. See
  `docs/explanation/how-trips-are-grouped.md`.

## [0.44.1] - 2026-11-30

### Fixed
- S061: menus look like GNOME's popover menus instead of Material's default: they open
  under their button, rounded, with a margin and a light shadow, on the card colour;
  items are in regular weight, and disabled ones stay dimmed.

## [0.44.0] - 2026-11-30

### Added
- S052: **Export this trip…** and **Export all trips…** in the main menu save an
  `.itinerary` file, laid out as KDE Itinerary writes one (reservations and their
  ticket documents), so that KDE Itinerary, or Escale on another device, imports it.
  On Android it goes through the system's save dialog (not yet tried on a phone).

## [0.43.1] - 2026-11-30

### Fixed
- S008a: a change the server refuses (an event, a ticket file) no longer stops the whole
  sync with "No Nextcloud answers at this address": the other changes still go, the
  refused one waits for the next sync, and Preferences › Calendar says which request
  failed and why ("The server refused a change. (PUT … : 400 …)").

### Changed
- S058a: releases are marked "latest", so that
  <https://github.com/jaegerbobomb/escale/releases/latest> always opens the newest
  (0.43.0 went out as a pre-release, which that link leaves out). The notes still say
  the APK is a test build.

## [0.43.0] - 2026-11-29

### Added
- S069: on a phone, the Nextcloud app password is kept in Android's secure storage
  (encrypted with a key of the Android Keystore): the account stays connected when the
  app starts again. Android's automatic backup is off for Escale.
- S070: **About Escale**, last in the main menu: the version (with the commit and the
  CI build on a test APK), the licence, and links to the project and its issues.
- S071: Android's back button goes back one step in Escale (a ticket, a booking's
  detail, a trip opened from My trips, another tab) before it closes the app.
- S058a: every version gets a GitHub release with its APK:
  <https://github.com/jaegerbobomb/escale/releases/latest>. Pre-releases for now, the
  APK being signed with the public test key.

### Changed
- The APK's build number is the number of commits, so that a release installs over
  the test builds of pull requests.

## [0.42.0] - 2026-11-29

### Added
- S013: an Android test build. Every pull request builds an APK (arm64, signed with a
  public test key so that each build installs over the previous one); on a phone the
  data and the settings stay in the app's private storage. See "Install the Android
  test build".
- S066: Preferences › Calendar says when the calendar last synced, or why the sync
  failed, in words that can be copied into a bug report.
- S028: a KDE Itinerary export (`.itinerary`) can be imported on a phone.
- App icon: an original suitcase drawn to the GNOME app icon guidelines, with a
  symbolic variant; SVG for the desktop entry, `assets/icon.png` for `flet build`.

### Fixed
- S008a: choosing another calendar no longer removes every trip from the device; the
  trips are written in the chosen calendar, and choosing a calendar reads all of it
  again, so that trips removed by this bug come back.
- S009a: uploading a real PDF no longer stops the sync ("UnicodeDecodeError ... byte
  0xe2"): documents go to Nextcloud as bytes.
- S006b: connecting again to the same account keeps its calendar and syncs at once (on
  a phone, where the app password is not kept yet, this happens at each start).
- Bottom sheets and the window's content stay above Android's navigation bar.

### Changed
- README: current state, and Escale described as compatible with KDE Itinerary, with
  what is shared and what is still being checked.
- Commits are checked when made and in CI: the maintainer is the author and signs off,
  GitHub verifies the signature.

## [0.41.0] - 2026-11-29

### Changed
- S065: changing **Reminders in the calendar** writes every event to the calendar
  again at once, so that existing events lose or gain Escale's reminder (before, only
  the events written afterwards followed the switch).

## [0.40.0] - 2026-11-29

### Added
- S031b: a rental car shows a pick-up card and a drop-off card in the timeline, at
  their times, as KDE Itinerary does; its detail gives the pick-up, the drop-off, the
  vehicle and the company. Rental cars now join trips and the calendar (they had no
  date Escale read before).

## [0.39.0] - 2026-11-29

### Added
- S065: the events Escale writes to the calendar carry a reminder: 30 minutes before a
  train, flight, coach or ferry, an hour before an event or a table, none for a stay.
  Reminders the user added in a calendar app are kept when Escale writes the event
  again. Preferences › **Reminders in the calendar** turns them off for the events
  written from then on.

## [0.38.0] - 2026-11-29

### Added
- S031a: events and restaurant tables can be added by hand (**Add manually… → Event /
  Restaurant**) and corrected from their detail, with KDE Itinerary's fields (event:
  name, entrance, start, end, website, venue and its address; restaurant: name,
  address, contact, start, end) plus the party size of a table.

### Changed
- S031 is split into S031a and S031b (rental car pick-up and drop-off cards, proposed).

## [0.37.0] - 2026-11-29

### Added
- S023b: with **Places from OpenStreetMap** on, **Add manually… → Stay** first searches
  the places to stay near the trip's destination (or any place typed): Nominatim
  locates it, Overpass lists the lodgings within 2 km (**Search wider**, up to 16 km),
  nearest first, with kind, stars and distance. Picking one opens the stay editor
  pre-filled; **Enter by hand** opens it empty.

## [0.36.0] - 2026-11-29

### Added
- S023a: a stay can be completed from OpenStreetMap. Preferences get an **Online
  services** group with **Places from OpenStreetMap**, off by default; on, a stay with
  a name and a town but missing its street, coordinates or contact offers **Complete
  from OpenStreetMap**, which searches Nominatim and fills only the empty fields of the
  place chosen. One request per second at most, results kept for the session.
- S065 (reminders in the calendar events) proposed and validated; investigation #60
  (a link from a calendar event back to Escale).

### Changed
- S023 is split into S023a and S023b (search stays nearby).

## [0.35.0] - 2026-11-28

### Added
- S010c: segment cards in three densities. A booking that is over becomes one compact
  line; a cancelled booking gets a red "CANCELLED" card with **Manage booking on …**
  (when the ticket links to the seller) and **Ticket**, and is never the "next" one.
  "See alternatives" comes with S042.

### Changed
- S031 (event, restaurant and rental car editors) validated.

## [0.34.0] - 2026-11-28

### Added
- S022: a stay's detail has **Open in a map app** when the stay has coordinates or an
  address. Escale hands a `geo:` URI to the system, which opens the user's map app;
  when no app takes `geo:`, the place opens on openstreetmap.org. Escale makes no
  network call for it.

## [0.33.0] - 2026-11-28

### Added
- S012: a train can be corrected from its detail (**Edit**) and added by hand
  (**Add → Add manually… → Train**), with the fields of KDE Itinerary's train editor:
  the train number, each station's date, time, name, platform and address, the coach,
  seat and class, the booking reference and name. The ticket's other data (its barcode)
  is kept; the change goes to the calendar at the next sync.

### Changed
- The bus editor's number field is shared with the train editor (`number`).

## [0.32.0] - 2026-11-28

### Added
- S064: after an import that found nothing, the booking added with **Add manually**
  keeps the imported file, as an imported booking does: copied on the device, sent at
  the next sync, opened from **Show Ticket** (transport) or **Booking document** (stay).
  The editor says which file it keeps; cancelling keeps nothing.

### Fixed
- "Import a ticket" no longer says that **Add manually** is inactive.

## [0.31.0] - 2026-11-28

### Added
- S030: coach and ferry trips can be added by hand (**Add → Add manually… → Bus** or
  **Ferry**) and corrected from their detail. The fields are KDE Itinerary's: the bus
  number, each stop's date, time, name, platform (bus) and address with coordinates,
  the seat (bus), the booking reference and name; both stop names and the departure are
  required, and the arrival must be after the departure.

## [0.30.0] - 2026-11-28

### Added
- S018: a stay can be added by hand. **Add → Add manually…** (and **Add manually** on an
  import that found nothing) lists the kinds of booking; **Stay** opens the stay editor,
  empty. The saved stay joins its trip and is sent to the calendar like an imported one.
  Times of a booking added by hand are in the device's time zone.

## [0.29.0] - 2026-11-28

### Added
- S029a: a flight can be corrected by hand: **Edit** on its detail opens an editor with
  the flight number, the departure's date, time, boarding time, terminal and gate, the
  arrival's date, time and terminal, the seat and the booking reference, in each
  airport's local time, with KDE Itinerary's rules. S029 is split into S029a and S029b
  (adding a flight, after choosing an airport table: issue #52).
- Dates and times in the flight and stay editors can be chosen with a date picker and a
  24-hour time picker, from a button at the end of the field; typing still works.

## [0.28.0] - 2026-11-28

### Added
- S025a: "Open with Escale" on Linux. `escale FILE` opens the import confirmation for
  that file, and `packaging/linux/` holds a desktop entry with the file types Escale
  imports, and the `.itinerary` type; see "Open files with Escale" to install them.
- ADR-0009 (incoming shares through Escale's own Flet extension) and ADR-0010
  (application ID `io.github.jaegerbobomb.Escale`). S025 is split into S025a (Linux)
  and S025b (Android, after the APK builds of S058).

## [0.27.0] - 2026-11-28

### Added
- S028: a KDE Itinerary export (`.itinerary`) imports its reservations and documents,
  without the ticket extractor; the confirmation says how many documents come with them
  and what is not imported (passes, program memberships, health certificates, settings).

### Fixed
- The import confirmation scrolls, so that its buttons can be reached when it holds
  more than fits.
- Readability in dark: bottom sheets stand out from the window (the header bar's
  colour), the import confirmation's cards from the sheet, and secondary text uses the
  theme's dimmed colour instead of transparency.

## [0.26.0] - 2026-11-28

### Added
- S035: "My trips" lists trips and outings as cards, upcoming first then past ones by
  year, with an All / Trips / Outings filter and a search on names, places and booking
  references. A card opens its trip as a page of its own, with "‹ My trips" to go back.

## [0.25.0] - 2026-11-28

### Added
- S009c: when the local copies of ticket documents take more than 500 MB, those of past
  trips are removed from the device after a sync, oldest trip first. They stay in your
  Nextcloud and download again when opened. Documents of current and coming trips, and
  documents not on the server yet, are never removed.

## [0.24.0] - 2026-11-27

### Added
- S009b: a ticket's document that is not on this device yet downloads from your
  Nextcloud when you open it, and the documents of the current trip download after each
  sync, so that they open offline. A download whose content does not match the
  document's id is not kept. Offline, a toast says the document is not on this device
  yet.

## [0.23.0] - 2026-11-27

### Added
- S009a: the PDF or image of each imported ticket is uploaded to the `Escale` folder of
  your Nextcloud (`Escale/documents/<id>/`, as KDE Itinerary lays it out), before the
  reservation's event, and only once; the event names it in schema.org `subjectOf`.

### Changed
- The local database moves to schema 4 (which documents are on the server); 0.22.0
  databases are migrated at start, and their reservations are sent once more to add
  their documents to the events.

## [0.22.0] - 2026-11-27

### Added
- S008c: when a reservation changed here was also changed (or deleted) on another
  device before the change reached the server, the server's version is kept and a
  toast says so.

### Changed
- Notices ("Link copied", the one above) are floating toasts, as in GNOME.

## [0.21.0] - 2026-11-27

### Added
- S008b: Escale takes in what changed on the calendar: reservations added or edited on
  another device or by KDE Itinerary appear, deleted ones disappear, without
  overwriting a local change that waits to be sent. A batch of several reservations
  (one booking, two travellers) is written back whole.

### Changed
- The local database moves to schema 3 (sync state on each reservation; a booking for
  two travellers is two reservations); 0.20.0 databases are migrated at start.
- A server that limits requests (HTTP 429) is reported as "try again later".

## [0.20.0] - 2026-11-27

### Added
- S008a: reservations are written to the Nextcloud calendar chosen in the preferences,
  as KDE Itinerary-compatible events: after an import or an edit, once a calendar is
  chosen, at start and every 10 minutes. Without network, changes wait on the device.

### Changed
- S008 split into S008a (send), S008b (receive) and S008c (conflicts); S063 (use the
  Nextcloud account of GNOME Online Accounts) proposed, investigation in #42.

## [0.19.0] - 2026-11-26

### Added
- S007: the core writes reservations as calendar events in KDE Itinerary's format
  (`X-KDE-KITINERARY-RESERVATION`, `KIT-` uid, title, times with their time zone,
  place) and reads them back, including events written by KDE Itinerary. No sync yet:
  that is S008.

## [0.18.0] - 2026-11-26

### Added
- S006b: Preferences, from a new main menu (☰) in the header bar: connect Escale to a
  Nextcloud with its address, a login and an app password, see the account as
  connected, choose the calendar for the trips or create a "Trips" calendar, and
  disconnect. The app password goes to the system keyring, the rest to a settings file;
  nothing is saved when the server refuses the credentials.

## [0.17.0] - 2026-11-26

### Added
- S006a: the core connects to a Nextcloud account (CalDAV and WebDAV through
  `caldav`): checks the app password, lists the calendars, creates the "Trips" calendar
  on request and the "Escale" folder, and says why a connection failed (refused,
  unreachable, not a Nextcloud). Tested against a real Nextcloud in a CI job. No screen
  yet: the preferences come with S006b.

### Changed
- S006 split into S006a (core) and S006b (preferences); S007 no longer waits for S005
  (one event per reservation until batches exist); S025, S028, S029, S030 and S035
  validated.

## [0.16.0] - 2026-11-26

### Changed
- S062: a train's or a flight's detail looks like the mockup: number and kind, a card
  with departure and arrival times large, stations or airports, platform or terminal,
  the duration, the time zones when they differ; seat and class as chips; "Show
  Ticket" wide at the bottom.

## [0.15.0] - 2026-11-26

### Changed
- S061 (ADR-0008): a booking's detail and the stay editor follow the GNOME HIG. Back
  ("‹ trip") is at the left of the header bar and Edit (a pencil) at its right; a
  detail has one main button ("Ticket" or "Manage booking on …"), the other actions are
  rows. The stay editor is a dialog with Cancel, then Save; Return saves, Esc cancels;
  on a phone it is a bottom sheet. "Add" moves to the left of the header bar; header
  bar buttons are flat.

## [0.14.0] - 2026-11-25

### Added
- S017b: "Edit" on a stay's detail opens its editor (name, address, coordinates,
  check-in and check-out, room, contact, booking reference, names). "Save" stays
  disabled while the name or the times are missing, or the check-out is not after the
  check-in. Saved stays keep their place's time zone.

## [0.13.0] - 2026-11-25

### Added
- S017a: a stay's detail shows its full address, room, contact (telephone, e-mail and
  website open in the system's apps), booking status, and "Manage booking on <site>"
  when the confirmation gives a link (Booking.com, Airbnb, …).

### Changed
- S017 split into S017a (stay detail) and S017b (stay editor).

## [0.12.0] - 2026-11-25

### Added
- S016: "Share flight" in a flight's detail shares a Flightradar24 link to follow it
  live (share sheet on phones, copied elsewhere). The airline's ICAO code comes from a
  table built from Wikidata (CC0); no link when the airline is not known for sure.

### Changed
- The segment detail's actions ("Ticket", "Share flight") sit on a row under the title.

## [0.11.1] - 2026-11-25

### Fixed
- S015: hotels and restaurants no longer show "Ticket" just because their booking file
  was kept; a ticket is a barcode, or the kept document of a transport or an event.
  Their detail offers "Booking document" instead.
- S020: an outing's row no longer repeats the place name under the title; it shows the
  venue when it differs from the title, and the street.

## [0.11.0] - 2026-11-24

### Added
- S011: jump index and segment detail. A "Jump to" panel left of the timeline (a menu
  on a medium window, a bottom sheet on a narrow one) scrolls to a booking and
  highlights it. Clicking a booking opens its detail; "‹ <trip>" goes back to the same
  place with the card highlighted. On a narrow window the detail hides the bottom bar.

## [0.10.0] - 2026-11-24

### Changed
- S020: "Current" looks like the mockup: accented "next" card with a "NEXT" band, other
  bookings in a boxed list, large departure and arrival times, pill badges (platform,
  seat, nights, "Confirmed"), connection rows between legs, avatars and traveller count
  in the header.

## [0.9.0] - 2026-11-24

### Added
- S021: "Ticket" in the header bar, on every tab, opens the active trip's next ticket
  full screen, when it has one (an icon next to "+" on a narrow window).

## [0.8.0] - 2026-11-24

### Added
- S015: "Ticket" on a timeline card opens the ticket full screen: number, route, date,
  coach and seat, travellers, the barcode on white (QR, Aztec, PDF417, Code 128, drawn
  on the device, no network) and the ticket number; screen brightness up where the
  platform allows. Without a barcode, it opens the original document.
- Story S020: the current trip as in the mockup (after S015).

## [0.7.0] - 2026-11-24

### Added
- S010b: "Current" shows the active trip: name, dates, travellers, and a timeline of
  cards (train or flight with times, stations, platform, seat and duration; hotel with
  nights and check-in/out; events with time and place). The next segment is outlined
  with "Next · leaves in …". It reloads after an import.

## [0.6.0] - 2026-11-24

### Added
- S010a: reservations are grouped into trips and outings (core): a trip goes on while
  bookings follow within a day or until the way back; an outing is one day with no
  lodging and no long-distance transport. The active trip is the one in progress, else
  the next.
- Stories S010a, S010b, S010c (S010 split) and S016 ready.

### Changed
- "Add" is a split button as in the mockup (7 px radius, no shadow, 1 px separator), and
  its menu has the mockup's six entries; only "Import a file…" works yet.

## [0.5.0] - 2026-11-24

### Added
- S014: imports are kept on the device, in SQLite under `~/.local/share/escale`, with a
  copy of each ticket file (`documents/<sha256>/`, KDE Itinerary's layout). Importing
  the same booking twice saves it once.
- Stories S015 (full-screen offline ticket) and S016 (share a flight on Flightradar24).

### Changed
- Roadmap: the `timeline` epic (trips, tickets) comes before `sync`. S005 deferred.
- CI uses `actions/checkout@v7` (Node 24).

## [0.4.0] - 2026-11-24

### Added
- S004: import with confirmation. "Add" and "Add → Import a file…" open the file
  chooser; a bottom sheet shows what was found (train or flight number, route, date,
  travellers, "New trip") and saves only on "Add to trip". Nothing recognised or an
  unreadable file offers "Add manually" (disabled until manual entry exists). On
  Android and iOS the entry explains that tickets are read on Linux.
- `ReservationStore` port in the core, with an in-memory store (persistence: S014).
- Story S014 (local store in SQLite), proposed.
- Demo mode for screenshots of the import sheets (`ESCALE_DEMO=1`).

## [0.3.0] - 2026-11-24

### Added
- S003: ticket extraction in the core through `kitinerary-extractor` (subprocess with a
  timeout, found on `PATH`, at a configured path or where Linux distributions install
  it); reservations keep their raw JSON-LD and link the file by its SHA-256. A missing
  extractor or an unreadable file is an error result, not a crash.

### Changed
- CI installs `kitinerary-extractor` and requires the adapter tests to run against it.

## [0.2.0] - 2026-11-24

### Added
- S002: adaptive shell with three views (Current, My trips, Statistics); tabs in the
  header from 550 px, in a bottom bar below; "Add" split button; Adwaita-like theme,
  light and dark following the system, state colours as tokens; Adwaita Sans font.
- `escale` command (`python -m escale_flet`), `--web` to serve the app locally.
- Screenshot tool for visual review (`tools/screenshots.py`), run by CI as an artifact;
  `visual-review` module enabled.

### Changed
- The quality check runs `uv run mypy`, which also checks `tools/`.

## [0.1.0] - 2026-11-24

### Added
- S001: `uv` workspace with `escale-core` and `escale-flet`; a boundary test that fails
  and names the module when the core imports Flet; ruff, mypy (strict on the core),
  pytest and pytest-bdd; a `Quality` CI workflow on every pull request.
- Project plan: vision, roadmap, project spec (`SPEC.md`), ADRs 0001–0007, design notes.
- First thirteen stories (S001–S013), status `proposed`.
- StorySpec kit (vendored from jaegerbobomb/story-spec@8f0ae8d) with the `adr`,
  `story-lint`, `release-versioning`, `claude-code` and `docs-diataxis` modules.
- Licence: GPL-3.0-or-later, App Store notice, contribution terms.

[Unreleased]: https://github.com/jaegerbobomb/escale/compare/v0.119.2...HEAD
[0.119.2]: https://github.com/jaegerbobomb/escale/compare/v0.119.1...v0.119.2
[0.119.1]: https://github.com/jaegerbobomb/escale/compare/v0.119.0...v0.119.1
[0.119.0]: https://github.com/jaegerbobomb/escale/compare/v0.118.0...v0.119.0
[0.118.0]: https://github.com/jaegerbobomb/escale/compare/v0.117.0...v0.118.0
[0.117.0]: https://github.com/jaegerbobomb/escale/compare/v0.116.4...v0.117.0
[0.116.4]: https://github.com/jaegerbobomb/escale/compare/v0.116.3...v0.116.4
[0.116.3]: https://github.com/jaegerbobomb/escale/compare/v0.116.2...v0.116.3
[0.116.2]: https://github.com/jaegerbobomb/escale/compare/v0.116.1...v0.116.2
[0.116.1]: https://github.com/jaegerbobomb/escale/compare/v0.116.0...v0.116.1
[0.116.0]: https://github.com/jaegerbobomb/escale/compare/v0.115.0...v0.116.0
[0.115.0]: https://github.com/jaegerbobomb/escale/compare/v0.114.0...v0.115.0
[0.114.0]: https://github.com/jaegerbobomb/escale/compare/v0.113.0...v0.114.0
[0.113.0]: https://github.com/jaegerbobomb/escale/compare/v0.112.0...v0.113.0
[0.112.0]: https://github.com/jaegerbobomb/escale/compare/v0.111.0...v0.112.0
[0.111.0]: https://github.com/jaegerbobomb/escale/compare/v0.110.0...v0.111.0
[0.110.0]: https://github.com/jaegerbobomb/escale/compare/v0.109.3...v0.110.0
[0.109.3]: https://github.com/jaegerbobomb/escale/compare/v0.109.2...v0.109.3
[0.109.2]: https://github.com/jaegerbobomb/escale/compare/v0.109.1...v0.109.2
[0.109.1]: https://github.com/jaegerbobomb/escale/compare/v0.109.0...v0.109.1
[0.109.0]: https://github.com/jaegerbobomb/escale/compare/v0.108.0...v0.109.0
[0.108.0]: https://github.com/jaegerbobomb/escale/compare/v0.107.0...v0.108.0
[0.107.0]: https://github.com/jaegerbobomb/escale/compare/v0.106.0...v0.107.0
[0.106.0]: https://github.com/jaegerbobomb/escale/compare/v0.105.0...v0.106.0
[0.105.0]: https://github.com/jaegerbobomb/escale/compare/v0.104.0...v0.105.0
[0.104.0]: https://github.com/jaegerbobomb/escale/compare/v0.103.3...v0.104.0
[0.103.3]: https://github.com/jaegerbobomb/escale/compare/v0.103.2...v0.103.3
[0.103.2]: https://github.com/jaegerbobomb/escale/compare/v0.103.1...v0.103.2
[0.103.1]: https://github.com/jaegerbobomb/escale/compare/v0.103.0...v0.103.1
[0.103.0]: https://github.com/jaegerbobomb/escale/compare/v0.102.1...v0.103.0
[0.102.1]: https://github.com/jaegerbobomb/escale/compare/v0.102.0...v0.102.1
[0.102.0]: https://github.com/jaegerbobomb/escale/compare/v0.101.0...v0.102.0
[0.101.0]: https://github.com/jaegerbobomb/escale/compare/v0.100.0...v0.101.0
[0.100.0]: https://github.com/jaegerbobomb/escale/compare/v0.99.1...v0.100.0
[0.99.1]: https://github.com/jaegerbobomb/escale/compare/v0.99.0...v0.99.1
[0.99.0]: https://github.com/jaegerbobomb/escale/compare/v0.98.0...v0.99.0
[0.98.0]: https://github.com/jaegerbobomb/escale/compare/v0.97.1...v0.98.0
[0.97.1]: https://github.com/jaegerbobomb/escale/compare/v0.97.0...v0.97.1
[0.97.0]: https://github.com/jaegerbobomb/escale/compare/v0.96.0...v0.97.0
[0.96.0]: https://github.com/jaegerbobomb/escale/compare/v0.95.0...v0.96.0
[0.95.0]: https://github.com/jaegerbobomb/escale/compare/v0.94.0...v0.95.0
[0.94.0]: https://github.com/jaegerbobomb/escale/compare/v0.93.0...v0.94.0
[0.93.0]: https://github.com/jaegerbobomb/escale/compare/v0.92.0...v0.93.0
[0.92.0]: https://github.com/jaegerbobomb/escale/compare/v0.91.0...v0.92.0
[0.91.0]: https://github.com/jaegerbobomb/escale/compare/v0.90.0...v0.91.0
[0.90.0]: https://github.com/jaegerbobomb/escale/compare/v0.89.0...v0.90.0
[0.89.0]: https://github.com/jaegerbobomb/escale/compare/v0.88.0...v0.89.0
[0.88.0]: https://github.com/jaegerbobomb/escale/compare/v0.87.0...v0.88.0
[0.87.0]: https://github.com/jaegerbobomb/escale/compare/v0.86.0...v0.87.0
[0.86.0]: https://github.com/jaegerbobomb/escale/compare/v0.85.0...v0.86.0
[0.85.0]: https://github.com/jaegerbobomb/escale/compare/v0.84.1...v0.85.0
[0.84.1]: https://github.com/jaegerbobomb/escale/compare/v0.84.0...v0.84.1
[0.84.0]: https://github.com/jaegerbobomb/escale/compare/v0.83.0...v0.84.0
[0.83.0]: https://github.com/jaegerbobomb/escale/compare/v0.82.1...v0.83.0
[0.82.1]: https://github.com/jaegerbobomb/escale/compare/v0.82.0...v0.82.1
[0.82.0]: https://github.com/jaegerbobomb/escale/compare/v0.81.0...v0.82.0
[0.81.0]: https://github.com/jaegerbobomb/escale/compare/v0.80.0...v0.81.0
[0.80.0]: https://github.com/jaegerbobomb/escale/compare/v0.79.1...v0.80.0
[0.79.1]: https://github.com/jaegerbobomb/escale/compare/v0.79.0...v0.79.1
[0.79.0]: https://github.com/jaegerbobomb/escale/compare/v0.78.0...v0.79.0
[0.78.0]: https://github.com/jaegerbobomb/escale/compare/v0.77.0...v0.78.0
[0.77.0]: https://github.com/jaegerbobomb/escale/compare/v0.76.0...v0.77.0
[0.76.0]: https://github.com/jaegerbobomb/escale/compare/v0.75.0...v0.76.0
[0.75.0]: https://github.com/jaegerbobomb/escale/compare/v0.74.1...v0.75.0
[0.74.1]: https://github.com/jaegerbobomb/escale/compare/v0.74.0...v0.74.1
[0.74.0]: https://github.com/jaegerbobomb/escale/compare/v0.73.0...v0.74.0
[0.73.0]: https://github.com/jaegerbobomb/escale/compare/v0.72.1...v0.73.0
[0.72.1]: https://github.com/jaegerbobomb/escale/compare/v0.72.0...v0.72.1
[0.72.0]: https://github.com/jaegerbobomb/escale/compare/v0.71.0...v0.72.0
[0.71.0]: https://github.com/jaegerbobomb/escale/compare/v0.70.0...v0.71.0
[0.70.0]: https://github.com/jaegerbobomb/escale/compare/v0.69.0...v0.70.0
[0.69.0]: https://github.com/jaegerbobomb/escale/compare/v0.68.0...v0.69.0
[0.68.0]: https://github.com/jaegerbobomb/escale/compare/v0.67.1...v0.68.0
[0.67.1]: https://github.com/jaegerbobomb/escale/compare/v0.67.0...v0.67.1
[0.67.0]: https://github.com/jaegerbobomb/escale/compare/v0.66.0...v0.67.0
[0.66.0]: https://github.com/jaegerbobomb/escale/compare/v0.65.0...v0.66.0
[0.65.0]: https://github.com/jaegerbobomb/escale/compare/v0.64.0...v0.65.0
[0.64.0]: https://github.com/jaegerbobomb/escale/compare/v0.63.0...v0.64.0
[0.63.0]: https://github.com/jaegerbobomb/escale/compare/v0.62.0...v0.63.0
[0.62.0]: https://github.com/jaegerbobomb/escale/compare/v0.61.3...v0.62.0
[0.61.3]: https://github.com/jaegerbobomb/escale/compare/v0.61.2...v0.61.3
[0.61.2]: https://github.com/jaegerbobomb/escale/compare/v0.61.1...v0.61.2
[0.61.1]: https://github.com/jaegerbobomb/escale/compare/v0.61.0...v0.61.1
[0.61.0]: https://github.com/jaegerbobomb/escale/compare/v0.60.1...v0.61.0
[0.60.1]: https://github.com/jaegerbobomb/escale/compare/v0.60.0...v0.60.1
[0.60.0]: https://github.com/jaegerbobomb/escale/compare/v0.59.0...v0.60.0
[0.59.0]: https://github.com/jaegerbobomb/escale/compare/v0.58.0...v0.59.0
[0.58.0]: https://github.com/jaegerbobomb/escale/compare/v0.57.0...v0.58.0
[0.57.0]: https://github.com/jaegerbobomb/escale/compare/v0.56.0...v0.57.0
[0.56.0]: https://github.com/jaegerbobomb/escale/compare/v0.55.2...v0.56.0
[0.55.2]: https://github.com/jaegerbobomb/escale/compare/v0.55.1...v0.55.2
[0.55.1]: https://github.com/jaegerbobomb/escale/compare/v0.55.0...v0.55.1
[0.55.0]: https://github.com/jaegerbobomb/escale/compare/v0.54.0...v0.55.0
[0.54.0]: https://github.com/jaegerbobomb/escale/compare/v0.53.1...v0.54.0
[0.53.1]: https://github.com/jaegerbobomb/escale/compare/v0.53.0...v0.53.1
[0.53.0]: https://github.com/jaegerbobomb/escale/compare/v0.52.1...v0.53.0
[0.52.1]: https://github.com/jaegerbobomb/escale/compare/v0.52.0...v0.52.1
[0.52.0]: https://github.com/jaegerbobomb/escale/compare/v0.51.1...v0.52.0
[0.51.1]: https://github.com/jaegerbobomb/escale/compare/v0.51.0...v0.51.1
[0.51.0]: https://github.com/jaegerbobomb/escale/compare/v0.50.0...v0.51.0
[0.50.0]: https://github.com/jaegerbobomb/escale/compare/v0.49.0...v0.50.0
[0.49.0]: https://github.com/jaegerbobomb/escale/compare/v0.48.0...v0.49.0
[0.48.0]: https://github.com/jaegerbobomb/escale/compare/v0.47.0...v0.48.0
[0.47.0]: https://github.com/jaegerbobomb/escale/compare/v0.46.0...v0.47.0
[0.46.0]: https://github.com/jaegerbobomb/escale/compare/v0.45.0...v0.46.0
[0.45.0]: https://github.com/jaegerbobomb/escale/compare/v0.44.1...v0.45.0
[0.44.1]: https://github.com/jaegerbobomb/escale/compare/v0.44.0...v0.44.1
[0.44.0]: https://github.com/jaegerbobomb/escale/compare/v0.43.1...v0.44.0
[0.43.1]: https://github.com/jaegerbobomb/escale/compare/v0.43.0...v0.43.1
[0.43.0]: https://github.com/jaegerbobomb/escale/compare/v0.42.0...v0.43.0
[0.42.0]: https://github.com/jaegerbobomb/escale/compare/v0.41.0...v0.42.0
[0.41.0]: https://github.com/jaegerbobomb/escale/compare/v0.40.0...v0.41.0
[0.40.0]: https://github.com/jaegerbobomb/escale/compare/v0.39.0...v0.40.0
[0.39.0]: https://github.com/jaegerbobomb/escale/compare/v0.38.0...v0.39.0
[0.38.0]: https://github.com/jaegerbobomb/escale/compare/v0.37.0...v0.38.0
[0.37.0]: https://github.com/jaegerbobomb/escale/compare/v0.36.0...v0.37.0
[0.36.0]: https://github.com/jaegerbobomb/escale/compare/v0.35.0...v0.36.0
[0.35.0]: https://github.com/jaegerbobomb/escale/compare/v0.34.0...v0.35.0
[0.34.0]: https://github.com/jaegerbobomb/escale/compare/v0.33.0...v0.34.0
[0.33.0]: https://github.com/jaegerbobomb/escale/compare/v0.32.0...v0.33.0
[0.32.0]: https://github.com/jaegerbobomb/escale/compare/v0.31.0...v0.32.0
[0.31.0]: https://github.com/jaegerbobomb/escale/compare/v0.30.0...v0.31.0
[0.30.0]: https://github.com/jaegerbobomb/escale/compare/v0.29.0...v0.30.0
[0.29.0]: https://github.com/jaegerbobomb/escale/compare/v0.28.0...v0.29.0
[0.28.0]: https://github.com/jaegerbobomb/escale/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/jaegerbobomb/escale/compare/v0.26.0...v0.27.0
[0.26.0]: https://github.com/jaegerbobomb/escale/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/jaegerbobomb/escale/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/jaegerbobomb/escale/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/jaegerbobomb/escale/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/jaegerbobomb/escale/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/jaegerbobomb/escale/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/jaegerbobomb/escale/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/jaegerbobomb/escale/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/jaegerbobomb/escale/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/jaegerbobomb/escale/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/jaegerbobomb/escale/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/jaegerbobomb/escale/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/jaegerbobomb/escale/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/jaegerbobomb/escale/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/jaegerbobomb/escale/compare/v0.11.1...v0.12.0
[0.11.1]: https://github.com/jaegerbobomb/escale/compare/v0.11.0...v0.11.1
[0.11.0]: https://github.com/jaegerbobomb/escale/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/jaegerbobomb/escale/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/jaegerbobomb/escale/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/jaegerbobomb/escale/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/jaegerbobomb/escale/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/jaegerbobomb/escale/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/jaegerbobomb/escale/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/jaegerbobomb/escale/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/jaegerbobomb/escale/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/jaegerbobomb/escale/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/jaegerbobomb/escale/releases/tag/v0.1.0
