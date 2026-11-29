# Install the Android test build

Every pull request builds an Android app (job `android`). It is for testing: it is
not signed with a release key, and it runs on 64-bit ARM phones only (`arm64-v8a`,
which covers phones from the last several years).

1. Open the pull request's **Checks** tab, then the **Quality** run, and download the
   `escale-apk` artifact (a zip that holds the `.apk`; downloading needs a GitHub
   account).
2. Copy the `.apk` to the phone and open it. Android asks to allow installing apps
   from the file manager or the browser you used: allow it for that app only.
3. Open Escale and connect your Nextcloud (see
   [Connect your Nextcloud](connect-your-nextcloud.md)). The trips synced from your
   other devices appear after the first sync. If they do not, Preferences › Calendar
   says why the sync failed: copy that line into the issue.

## Updating it

Each build updates the previous one when the repository has the test signing key (see
below); the trips on the phone are kept. If Android says the package "conflicts with an
existing package", the two builds were signed with different keys: uninstall Escale
first. Uninstalling deletes what is only on the phone (bookings not yet synced).

### The test signing key (maintainer, once)

On your computer, with a JDK (`keytool`):

```bash
keytool -genkeypair -keystore escale-test.jks -alias escale-test \
  -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=Escale test build"
base64 -w0 escale-test.jks > escale-test.jks.b64
```

`keytool` asks for a password. In the repository's **Settings › Secrets and variables ›
Actions**, add two repository secrets: `ANDROID_TEST_KEYSTORE` (the content of
`escale-test.jks.b64`) and `ANDROID_TEST_KEYSTORE_PASSWORD`. Keep `escale-test.jks` out
of the repository. It signs test builds only; the release key comes with packaging.

## What differs from Linux

- The app password is kept in memory only: each time the app starts, connect again in
  Preferences (the trips already synced stay). Android's keystore is not used yet.
- Importing a ticket file does not work yet: the ticket extractor (KItinerary) is not
  on Android. Bookings come from the calendar sync, or are added by hand.
- Escale's data stays in the app's private storage; uninstalling the app removes it.

## Build it yourself

```bash
uv sync --all-packages
uv run --with "flet-cli==<the flet version of uv.lock>" flet build apk packaging/android \
  --arch arm64-v8a --build-version "$(cat VERSION)" --output build/apk --yes
```

`flet build` downloads Flutter and the Android tools on its first run (several GB).
