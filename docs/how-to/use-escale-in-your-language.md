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

Escale is translated on [Weblate](https://hosted.weblate.org/projects/escale): sign in, pick a language (or ask for a new
one), and translate in the browser. Each change comes back to this repository as a pull
request, checked like any other: a placeholder such as `{name}` must stay as it is in
the English text, or the check refuses it. The French translation is a first draft;
corrections are welcome there too.
