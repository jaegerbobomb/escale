"""Escale's translation catalogue (S094b, ADR-0017).

    python tools/catalogue.py extract   # writes escale_core/locale/escale.pot
    python tools/catalogue.py update    # brings each <lang>/LC_MESSAGES/escale.po to it
    python tools/catalogue.py check     # fails on a stale template or a broken translation
    python tools/catalogue.py pseudo DIR  # a "xx" catalogue in DIR: every text in [ ]

The template lists every text of both packages marked with ``tr``, ``ngettext``,
``pgettext`` or ``N_``; it carries no date, so that it only changes with the texts.
The ``.po`` files are what Escale reads (compiled in memory, S094d) and what Weblate
edits; no ``.mo`` is kept.
"""

from __future__ import annotations

import io
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from babel.messages.catalog import Catalog
from babel.messages.extract import extract_from_dir
from babel.messages.pofile import read_po, write_po

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (ROOT / "packages/escale-core/src", ROOT / "packages/escale-flet/src")
LOCALES = ROOT / "packages/escale-core/src/escale_core/locale"
TEMPLATE = LOCALES / "escale.pot"
KEYWORDS = {"tr": None, "ngettext": (1, 2), "pgettext": ((1, "c"), 2), "N_": None}
_FIXED = datetime(2026, 12, 27, tzinfo=UTC)


def template() -> bytes:
    catalog = Catalog(
        project="Escale",
        copyright_holder="Escale's contributors",
        msgid_bugs_address="https://github.com/jaegerbobomb/escale/issues",
        creation_date=_FIXED,
        fuzzy=False,
    )
    for source in SOURCES:
        found = extract_from_dir(
            source,
            method_map=[("**.py", "python")],
            keywords=KEYWORDS,
            comment_tags=("TRANSLATORS:",),
        )
        for filename, lineno, message, comments, context in found:
            where = (str((source / filename).relative_to(ROOT)), lineno)
            catalog.add(message, locations=[where], auto_comments=comments, context=context)
    out = io.BytesIO()
    # no line numbers: the template changes with the texts, not with the code around them
    write_po(out, catalog, width=88, sort_by_file=True, include_lineno=False)
    return out.getvalue()


_PLACEHOLDER = re.compile(r"\{([^{}]*)\}")


def _names(texts: object) -> set[str]:
    found: set[str] = set()
    for text in texts if isinstance(texts, tuple | list) else (texts,):
        if isinstance(text, str):
            found |= set(_PLACEHOLDER.findall(text))
    return found


def problems() -> list[str]:
    """What would break Escale in the catalogues (S094d): a ``.po`` that cannot be read,
    or a translation with a placeholder its English text does not have."""
    found: list[str] = []
    for po in sorted(LOCALES.glob("*/LC_MESSAGES/escale.po")):
        name = str(po.relative_to(LOCALES))
        try:
            with po.open("rb") as f:
                catalog = read_po(f, abort_invalid=True)
        except Exception as error:
            found.append(f"{name}: cannot be read ({error})")
            continue
        for message in catalog:
            if not message.id or not message.string:
                continue
            extra = _names(message.string) - _names(message.id)
            if extra:
                wrong = ", ".join(f"{{{e}}}" for e in sorted(extra))
                english = message.id if isinstance(message.id, str) else message.id[0]
                found.append(f"{name}: {wrong} is not in {english!r}")
    return found


def update() -> None:
    """Each catalogue brought to the template: new texts added, gone ones dropped."""
    template_catalog = read_po(io.BytesIO(template()))
    for po in sorted(LOCALES.glob("*/LC_MESSAGES/escale.po")):
        with po.open("rb") as f:
            catalog = read_po(f)
        catalog.update(template_catalog, no_fuzzy_matching=True)
        out = io.BytesIO()
        write_po(out, catalog, width=88, no_location=True, ignore_obsolete=True)
        po.write_bytes(out.getvalue())


def pseudo(folder: Path) -> Path:
    """A catalogue for the language "xx" that wraps every text in [ ], to see what is
    left untranslated (``ESCALE_LOCALES=DIR ESCALE_LANGUAGE=xx``)."""
    source = read_po(io.BytesIO(template()))
    out = Catalog(locale="de")  # two plural forms, as English
    for message in source:
        if not message.id:
            continue
        if isinstance(message.id, tuple):
            out.add(message.id, tuple(f"[{m}]" for m in message.id), context=message.context)
        else:
            out.add(message.id, f"[{message.id}]", context=message.context)
    target = folder / "xx" / "LC_MESSAGES"
    target.mkdir(parents=True, exist_ok=True)
    data = io.BytesIO()
    write_po(data, out)
    (target / "escale.po").write_bytes(data.getvalue())
    return folder


def main(command: str) -> int:
    pot = template()
    if command == "extract":
        TEMPLATE.write_bytes(pot)
        return 0
    if command == "update":
        update()
        return 0
    stale = [] if TEMPLATE.is_file() and TEMPLATE.read_bytes() == pot else [TEMPLATE]
    broken = problems()
    if stale:
        print(f"Out of date: {TEMPLATE.relative_to(ROOT)} (run tools/catalogue.py extract)")
    if broken:
        print("Translations that would break Escale:", *broken, sep="\n  ")
    return 1 if stale or broken else 0


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "pseudo":
        print(pseudo(Path(sys.argv[2])))
        sys.exit(0)
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "check"))
