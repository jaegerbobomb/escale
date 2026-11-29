# Test signing key for the Android build (S013)

`escale-test.jks` signs the test APK that CI builds on every pull request, so that each
APK updates the previous one on a phone (Android refuses an update signed with another
key). It plays the part of Android's debug key, and like it, **it is public on
purpose**: alias `escale-test`, store and key password `escale-test`.

Never use it for a release: a public key lets anyone sign an APK that replaces this
one. The release key is private and comes with the `packaging` epic.

It sits outside `packaging/android/` because `flet build` packages that whole folder
into the APK.
