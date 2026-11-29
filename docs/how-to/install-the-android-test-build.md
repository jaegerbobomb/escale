# Install the Android test build

Escale for Android is a test build for now: it is signed with a public test key, not a
release key, and it runs on 64-bit ARM phones only (`arm64-v8a`, which covers phones
from the last several years).

1. On the phone, open the project's latest release,
   <https://github.com/jaegerbobomb/escale/releases/latest>, and download
   `escale-<version>.apk`. Every version has its release, made by CI when it reaches
   `main`. To try a pull request before it is merged, download instead the
   `escale-apk` artifact of its **Quality** run (a zip that holds the `.apk`;
   downloading it needs a GitHub account).
2. Copy the `.apk` to the phone and open it. Android asks to allow installing apps
   from the file manager or the browser you used: allow it for that app only.
3. Open Escale and connect your Nextcloud (see
   [Connect your Nextcloud](connect-your-nextcloud.md)). The trips synced from your
   other devices appear after the first sync. If they do not, Preferences › Calendar
   says why the sync failed: copy that line into the issue.

## Which build is installed

Main menu › **About Escale** shows the version and, on a test build, the commit and the
CI build it comes from, for example `Version 0.42.0 (fe21498, build 135)`. Compare it
with the run you downloaded the APK from. After an update, Android's launcher may keep
the previous icon for a while; restarting the phone refreshes it.

## Updating it

Every test build is signed with the same public test key
(`packaging/android-test-key/`), so a new one installs over the previous one and the
trips on the phone are kept. Builds made before that key (pull request #67's first
ones) were signed with another key: Android says the package "conflicts with an
existing package". Uninstall Escale once, then install the new build. Uninstalling
deletes what is only on the phone (bookings not synced yet).

## Coming from KDE Itinerary

Bring your trips with an export: in KDE Itinerary, export everything to an
`.itinerary` file, then **Import** it in Escale (on the phone or on Linux). Escale
then writes them to your calendar.

Do not rely on KDE Itinerary's "add to calendar" on Android: it writes to the phone's
calendar, and the sync app that sends it to Nextcloud (DAVx5, for one) keeps the title,
times and description but drops the booking itself (`X-KDE-KITINERARY-RESERVATION`).
Escale sees those events as ordinary ones and leaves them out. After importing the
export, you can delete those older `KIT-…` events so that your agenda does not show
each trip twice.

## What differs from Linux

- Android's back button (or gesture) goes back one step in Escale: it closes a ticket,
  a booking's detail or a trip opened from **My trips**, then goes back to
  **Current**; from there it leaves the app.

- The app password is kept in Android's secure storage (encrypted with a key of the
  Android Keystore): the account stays connected when the app starts again. Android's
  automatic backup is off for Escale, as a restored backup could not decrypt it; your
  trips are in Nextcloud anyway.
- Importing a ticket file does not work yet: the ticket extractor (KItinerary) is not
  on Android. Bookings come from the calendar sync, from a KDE Itinerary export
  (`.itinerary`, which **Import** reads on the phone too), or are added by hand.
- Escale's data stays in the app's private storage; uninstalling the app removes it.

## Build it yourself

```bash
uv sync --all-packages
uv run --with "flet-cli==<the flet version of uv.lock>" flet build apk packaging/android \
  --arch arm64-v8a --build-version "$(cat VERSION)" --output build/apk --yes
```

`flet build` downloads Flutter and the Android tools on its first run (several GB).
