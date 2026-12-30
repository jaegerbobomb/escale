"""S097 — countries by their names in the user's language, kept as ISO codes."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from importlib import resources

import pytest

from escale_core import i18n
from escale_core.countries import (
    countries,
    country_code,
    country_matches,
    country_name,
    entering,
)


@pytest.fixture(autouse=True)
def english_after() -> Iterator[None]:
    yield
    i18n.use(None)


def test_a_code_reads_as_the_country_s_name_in_the_user_s_language() -> None:
    assert country_name("SN") == "Senegal"
    i18n.use("fr")
    assert country_name("SN") == "Sénégal"
    assert country_name("gb") == "Royaume-Uni"
    assert country_name("Lusitania") == "Lusitania"


def test_english_keeps_the_table_s_names() -> None:
    """CLDR's British names ("Hong Kong SAR China", "St Lucia") read worse than the
    table's; English keeps the table's."""
    assert country_name("HK") == "Hong Kong"
    assert country_name("LC") == "Saint Lucia"


def test_a_name_in_either_language_or_a_code_gives_the_code() -> None:
    i18n.use("fr")
    assert country_code("Sénégal") == "SN"
    assert country_code("senegal") == "SN"  # without its accent
    assert country_code("Senegal") == "SN"  # the English name still works
    assert country_code(" sn ") == "SN"
    assert country_code("Lusitania") is None
    assert country_code("") is None


def test_typed_letters_suggest_countries_by_name() -> None:
    i18n.use("fr")
    assert country_matches("Sén")[0] == ("SN", "Sénégal")
    assert ("SN", "Sénégal") in country_matches("sene")
    assert ("ZA", "Afrique du Sud") in country_matches("sud")  # a word of the name
    assert len(country_matches("a")) <= 6
    assert country_matches("") == []
    assert country_matches("Sénégal") == []  # nothing left to complete


def test_the_home_country_list_is_sorted_by_its_names_in_the_language() -> None:
    i18n.use("fr")
    names = [country_name(c.code) for c in countries()]
    assert names.index("Danemark") < names.index("Égypte") < names.index("Espagne")


def test_entering_a_country_with_its_french_preposition() -> None:
    assert entering("SN") == "Entering Senegal"
    i18n.use("fr")
    assert entering("SN") == "Entrée au Sénégal"
    assert entering("FR") == "Entrée en France"
    assert entering("NL") == "Entrée aux Pays-Bas"
    assert entering("CU") == "Entrée à Cuba"
    assert entering("IM") == "Entrée à l\u2019île de Man"
    assert entering("CK") == "Entrée aux îles Cook"


def test_every_country_has_its_french_preposition() -> None:
    data = resources.files("escale_core").joinpath("data")

    def codes(name: str) -> set[str]:
        text = data.joinpath(name).read_text()
        rows = csv.DictReader(line for line in text.splitlines() if not line.startswith("#"))
        return {row["country"] for row in rows}

    assert codes("fr_country_prepositions.csv") == codes("countries.csv")


def test_a_name_in_a_language_other_than_the_user_s_is_known() -> None:
    """A booking written in German, Spanish or Italian names the country in that
    language; Escale still knows it, whatever language it speaks (2026-12-29)."""
    from escale_core import i18n

    i18n.use(None)
    assert [country_code(n) for n in ("Sénégal", "Deutschland", "Alemania", "Svizzera")] == [
        "SN",
        "DE",
        "DE",
        "CH",
    ]
    assert country_code("Atlantis") is None


def test_a_seller_s_language_babel_lacks_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    """A booking language Babel cannot load is left out, not a crash (2026-12-30: the
    statistics stopped on "unknown locale 'de'")."""
    from escale_core import countries

    i18n.use(None)
    monkeypatch.setattr(countries, "BOOKING_LANGUAGES", ("xx", "de"))
    countries._codes.cache_clear()
    try:
        assert country_code("Deutschland") == "DE"
    finally:
        countries._codes.cache_clear()
