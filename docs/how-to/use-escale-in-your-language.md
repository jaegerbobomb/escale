# Use Escale in your language

Escale speaks English and French. It follows your system's language: set your desktop
or your phone in French, and Escale opens in French, its dates written the French way
("mer. 8 juil."). A language Escale does not speak yet falls back to English.

- **Linux**: the desktop's language (GNOME's Settings › System › Region & Language), or
  the `LANGUAGE` / `LANG` environment variables.
- **Android**: Settings › System › Languages. Escale follows a change while it is open.

To force a language, for a screenshot or a test, start Escale with
`ESCALE_LANGUAGE=fr` (or `en`).

## Help translate

The French translation is a first draft; corrections are welcome. Translations will be
made on Weblate (S094d); until then, a pull request on
`packages/escale-core/src/escale_core/locale/fr/LC_MESSAGES/escale.po` is the way, see
[Mark texts for translation](mark-texts-for-translation.md).
