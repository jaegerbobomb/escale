# Mark texts for translation

Escale's texts go through gettext's catalogue (ADR-0017). This page is for anyone who
adds or changes a text the user reads; translating itself comes with Weblate (S094d).

## Mark a text

Import the functions from `escale_core.i18n`:

```python
from escale_core.i18n import N_, ngettext, pgettext, tr

ft.Text(tr("Trips merged."))
tr("Platform {platform}").format(platform=found.platform)
ngettext("{n} night", "{n} nights", nights).format(n=nights)
pgettext("a stay's room", "Room")
```

- Write whole sentences, with named placeholders: `tr("Delete {name}?")`, never
  `"Delete " + name + "?"`; translators reorder words.
- A count goes through `ngettext`, even when it is never 1 in English: other languages
  have more forms (French has three in CLDR).
- A text defined at import (a module constant, a table of labels, a parameter's default)
  is marked `N_("…")` and translated where it is shown, `tr(CONSTANT)`: the language is
  chosen after the modules are imported.
- The function is `tr`, not gettext's `_`, which the UI uses for its event arguments.
- Data is not translated: names, stations, booking references, and the summaries of
  calendar events, which KDE Itinerary reads.

## Update the catalogue

```sh
uv run python tools/catalogue.py extract   # escale_core/locale/escale.pot
uv run python tools/catalogue.py update    # each language's .po, brought to the template
```

`tests/test_catalogue.py` fails when the template is out of date, or when a translation
would break Escale (a `.po` that cannot be read, a placeholder the English text does not
have). Escale reads the `.po` files themselves, compiled in memory when the language is
chosen: no `.mo` is kept, so a translation made on Weblate needs nothing else. Weblate
picks up a new text once `update` has written it into the `.po` files.

## See what is left in English

A pseudo-translation wraps every catalogued text in brackets:

```sh
uv run python tools/catalogue.py pseudo /tmp/xx
ESCALE_LOCALES=/tmp/xx ESCALE_LANGUAGE=xx uv run python tools/screenshots.py --views trip preferences
```

Bare English words on those captures did not go through the catalogue.
`packages/escale-flet/tests/test_s094b_pseudo.py` checks the main screens, the
preferences and the import sheet this way.
