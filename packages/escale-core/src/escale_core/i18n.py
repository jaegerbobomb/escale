"""Texts and dates in the user's language (ADR-0017): S094a, S094b.

Texts go through ``tr()`` (one string), ``ngettext()`` (a count) and ``pgettext()`` (a
word whose meaning depends on its context), on gettext's catalogues in
``escale_core/locale``; ``N_()`` marks a constant to translate where it is shown. The
function is ``tr``, not gettext's usual ``_``: Escale's UI names its event arguments
``_`` everywhere, which would hide it.

Every date the user reads is written here, with Babel's CLDR data (BSD-3-Clause): the
names of days and months, their order and abbreviations. British English for now; S094c
chooses the system's language. Times stay ``13:00`` (24-hour, as English and French
write them); the texts around the dates come with S094b.

A date with its year and a range are put together here rather than taken whole from
CLDR, whose British forms differ slightly ("Wed, 8 Jul 2026", "8 – 10 Jul 2026") from
what Escale showed before; English and French read the same either way.
"""

from __future__ import annotations

import gettext
import io
import os
import pickle
import zipfile
from collections.abc import Iterable
from datetime import date, datetime
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

import babel
from babel import Locale, UnknownLocaleError
from babel.dates import format_date, format_skeleton
from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po


def _babel_outside_a_zip() -> None:
    """Babel's CLDR data where Babel can read it. ``flet build`` may leave the Python
    packages in a zip archive (``sitepackages.zip``, seen in the F-Droid trial build,
    S101); Babel lists and opens its ``.dat`` files as plain files, which fails inside
    one. They are then copied beside the archive, those not there yet, and Babel
    pointed at them."""
    from babel import core, localedata

    if os.path.isdir(localedata._dirname):
        return
    package = Path(babel.__file__).parent
    archive = next((p for p in package.parents if p.is_file() and zipfile.is_zipfile(p)), None)
    if archive is None:
        return
    inside = package.relative_to(archive).as_posix() + "/"
    target = archive.parent / f"babel-data-{babel.__version__}"
    done = target / "global.dat"
    with zipfile.ZipFile(archive) as z:
        names = [n for n in z.namelist() if n.startswith(inside) and n.endswith(".dat")]
        # every file there, not only the marker: a copy found on a phone lacked some
        # (2026-12-30, "unknown locale 'de'"); those missing are copied again
        missing = [n for n in names if not (target / n.removeprefix(inside)).is_file()]
        missing.sort(key=lambda n: n.endswith("/global.dat"))  # the marker last
        for name in missing:
            path = target / name.removeprefix(inside)
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_name(path.name + ".part")
            part.write_bytes(z.read(name))
            part.replace(path)
    localedata._dirname = str(target / "locale-data")
    localedata.locale_identifiers.cache_clear()
    localedata.exists.cache_clear()
    with done.open("rb") as f:
        core._global_data = pickle.load(f)


_babel_outside_a_zip()

LANGUAGE = "en_GB"
"""The language dates are written in, until S094c reads the system's."""
DOMAIN = "escale"
LOCALES: Traversable = resources.files("escale_core") / "locale"
"""``<language>/LC_MESSAGES/escale.po``, and the template ``escale.pot``. The ``.po`` is
read as it is, compiled in memory (S094d): a translation made on Weblate needs nothing
more than its ``.po``. Read through ``importlib.resources``, as the package may be run
from a zip archive (Android, S101)."""
_catalogue: gettext.NullTranslations = gettext.NullTranslations()


def use(language: str | None) -> None:
    """Write texts and dates in ``language`` from now on; English when ``None`` or when
    there is no catalogue for it."""
    global _catalogue, LANGUAGE
    if language is None or language.split("_")[0] == "en":
        _catalogue, LANGUAGE = gettext.NullTranslations(), "en_GB"
        return
    _catalogue = _read(language) or _read(language.split("_")[0]) or gettext.NullTranslations()
    try:  # dates in that language when CLDR knows it, else as in English
        Locale.parse(language)
        LANGUAGE = language
    except (UnknownLocaleError, ValueError):
        LANGUAGE = "en_GB"


def _read(language: str) -> gettext.GNUTranslations | None:
    """``language``'s catalogue, its ``.po`` compiled in memory; ``None`` without one."""
    po = LOCALES / language / "LC_MESSAGES" / f"{DOMAIN}.po"
    if not po.is_file():
        return None
    with po.open("rb") as f:
        catalog = read_po(f, locale=language)
    compiled = io.BytesIO()
    write_mo(compiled, catalog)
    compiled.seek(0)
    return gettext.GNUTranslations(compiled)


def languages() -> list[str]:
    """The languages Escale has a catalogue for, English first (it needs none)."""
    found = sorted(
        d.name
        for d in LOCALES.iterdir()
        if d.is_dir() and (d / "LC_MESSAGES" / f"{DOMAIN}.po").is_file()
    )
    return ["en", *found]


def pick(preferred: Iterable[str]) -> str | None:
    """The first of the system's ``preferred`` languages (``fr_FR``, ``fr-BE``, ``de``…)
    that Escale speaks; ``None`` (English) when none (S094c)."""
    have = set(languages())
    for code in preferred:
        language = code.replace("-", "_").split("_")[0].lower()
        if language in have:
            return None if language == "en" else language
    return None


def tr(message: str) -> str:
    """``message`` in the user's language; an empty one stays empty (gettext would give
    the catalogue's header)."""
    return _catalogue.gettext(message) if message else message


def ngettext(singular: str, plural: str, n: int) -> str:
    """The form for ``n``: ``ngettext("{n} night", "{n} nights", n).format(n=n)``."""
    return _catalogue.ngettext(singular, plural, n)


def pgettext(context: str, message: str) -> str:
    """``message`` in the user's language, ``context`` telling translators which sense."""
    return _catalogue.pgettext(context, message)


def N_(message: str) -> str:
    """Marks ``message`` for the catalogue; it is translated where it is shown."""
    return message


def _skeleton(pattern: str, moment: date, language: str | None) -> str:
    return format_skeleton(pattern, moment, locale=language or LANGUAGE)


def day(moment: date, language: str | None = None) -> str:
    """``Wed 8 Jul``; ``mer. 8 juil.`` in French."""
    return _skeleton("MMMEd", moment, language)


def long_day(moment: date, language: str | None = None) -> str:
    """``Wed 8 Jul 2026``."""
    return f"{day(moment, language)} {moment.year}"


def day_long_month(moment: date, language: str | None = None) -> str:
    """``Wed 8 July``: a stay's arrival and departure."""
    return _skeleton("MMMMEd", moment, language)


def day_month(moment: date, language: str | None = None) -> str:
    """``8 Jul``."""
    return _skeleton("MMMd", moment, language)


def full_date(moment: date, language: str | None = None) -> str:
    """``8 Jul 2026``."""
    return _skeleton("yMMMd", moment, language)


def day_in_full(moment: date, language: str | None = None) -> str:
    """``Saturday, 18 July 2026``; ``samedi 18 juillet 2026`` (S103): CLDR's full date."""
    return format_date(moment, "full", locale=language or LANGUAGE)


def date_range(start: date, end: date, language: str | None = None) -> str:
    """``8–10 Jul 2026``, ``30 Jun – 2 Jul 2026``, ``8 Jul 2026``."""
    first = start.date() if isinstance(start, datetime) else start
    last = end.date() if isinstance(end, datetime) else end
    if first == last:
        return full_date(start, language)
    if (first.month, first.year) == (last.month, last.year):
        return f"{first.day}–{full_date(end, language)}"
    return f"{day_month(start, language)} – {full_date(end, language)}"
