"""Escale's translation catalogue (S094b, ADR-0017).

    python tools/catalogue.py extract   # writes escale_core/locale/escale.pot
    python tools/catalogue.py compile   # writes each <lang>/LC_MESSAGES/escale.mo
    python tools/catalogue.py check     # fails when either is out of date
    python tools/catalogue.py pseudo DIR  # a "xx" catalogue in DIR: every text in [ ]

The template lists every text of both packages marked with ``tr``, ``ngettext``,
``pgettext`` or ``N_``; it carries no date, so that it only changes with the texts.
"""

from __future__ import annotations

import io
import sys
from datetime import UTC, datetime
from pathlib import Path

from babel.messages.catalog import Catalog
from babel.messages.extract import extract_from_dir
from babel.messages.mofile import write_mo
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


def compiled(po: Path) -> bytes:
    with po.open("rb") as f:
        catalog = read_po(f)
    out = io.BytesIO()
    write_mo(out, catalog)
    return out.getvalue()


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
    write_mo(data, out)
    (target / "escale.mo").write_bytes(data.getvalue())
    return folder


def main(command: str) -> int:
    stale = []
    pot = template()
    if command == "extract":
        TEMPLATE.write_bytes(pot)
    elif not TEMPLATE.is_file() or TEMPLATE.read_bytes() != pot:
        stale.append(str(TEMPLATE.relative_to(ROOT)))
    for po in sorted(LOCALES.glob("*/LC_MESSAGES/escale.po")):
        mo = po.with_suffix(".mo")
        if command == "compile":
            mo.write_bytes(compiled(po))
        elif command == "check" and (not mo.is_file() or mo.read_bytes() != compiled(po)):
            stale.append(str(mo.relative_to(ROOT)))
    if command == "check" and stale:
        print("Out of date (run tools/catalogue.py extract / compile):", *stale, sep="\n  ")
        return 1
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "pseudo":
        print(pseudo(Path(sys.argv[2])))
        sys.exit(0)
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "check"))
