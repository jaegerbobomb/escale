"""Menus look like libadwaita's popover menus (ADR-0008): under their button, rounded,
with a margin, on the card colour; seen ugly on the maintainer's phone (Material's
default: square, over the button)."""

from __future__ import annotations

import flet as ft
import pytest

from escale_flet.theme import DARK, LIGHT, Tokens, build_theme


@pytest.mark.parametrize("tokens", [LIGHT, DARK])
def test_every_menu_is_a_popover(tokens: Tokens) -> None:
    menus = build_theme(tokens).popup_menu_theme
    assert menus is not None
    assert menus.menu_position == ft.PopupMenuPosition.UNDER
    assert isinstance(menus.shape, ft.RoundedRectangleBorder) and menus.shape.radius == 12
    assert menus.menu_padding is not None
    assert menus.color == tokens.card_bg


def test_items_are_regular_weight_and_keep_the_disabled_dimming() -> None:
    from escale_flet.theme import FONT_FAMILY, menu_label

    label = menu_label("Preferences")
    assert label.font_family == FONT_FAMILY and label.color is None
