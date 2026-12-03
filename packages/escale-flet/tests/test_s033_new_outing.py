"""S033 — "Add → New outing…" asks for a name and a day, then shows the outing."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, button, click, tagged, texts


class World:
    def __init__(self, folder: Path, width: float = 1000) -> None:
        self.page = FakePage(width=width)
        self.store = InMemoryReservationStore()
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=self.store,
            account=account,
            clock=lambda: datetime.fromisoformat("2027-03-01T09:00:00+01:00"),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def open(self) -> Any:
        self.shell.select(Tab.TRIPS)  # S074: "New outing…" is in My trips' menu
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.leading, "add_menu")
        [item] = [i for i in menu.items if i.content.value == "New outing…"]
        assert not item.disabled
        click(item)
        return self.page.dialog


def test_create_an_outing_and_see_it(tmp_path: Path) -> None:
    world = World(tmp_path)
    dialog = world.open()
    assert tagged(dialog, "field", "outing_day").value == "2027-03-01"  # today
    create = button(dialog, "Create")
    assert create.disabled  # no name yet
    name = tagged(dialog, "field", "outing_name")
    name.value = "Birthday"
    name.on_change(None)
    tagged(dialog, "field", "outing_day").value = "2027-03-12"
    assert not create.disabled
    click(create)
    assert world.shell.selected == Tab.TRIPS
    assert world.shell.browsed is not None
    assert (world.shell.browsed.name, world.shell.browsed.kind) == ("Birthday", "outing")
    assert "Fri 12 Mar · planned, all day" in texts(world.shell.body)
    assert any("Planned Birthday" in t for t in texts(world.page.dialog))


def test_a_wrong_day_is_refused(tmp_path: Path) -> None:
    world = World(tmp_path)
    dialog = world.open()
    name = tagged(dialog, "field", "outing_name")
    name.value = "Birthday"
    day = tagged(dialog, "field", "outing_day")
    day.value = "12/03/2027"
    day.on_change(None)
    assert button(dialog, "Create").disabled
    assert any("YYYY-MM-DD" in t for t in texts(dialog))


def test_on_a_phone_it_is_a_sheet(tmp_path: Path) -> None:
    world = World(tmp_path, width=400)
    world.shell.select(Tab.TRIPS)
    assert world.page.appbar is not None
    menu: Any = world.page.appbar.leading
    [item] = [i for i in menu.items if i.content.value == "New outing…"]
    click(item)
    assert isinstance(world.page.dialog, ft.BottomSheet)


def test_the_planned_outing_is_never_the_next_step(tmp_path: Path) -> None:
    from datetime import date
    from zoneinfo import ZoneInfo

    from escale_core.outings import create_outing
    from escale_core.trips import group
    from escale_flet.timeline import next_segment, trip_view

    store = InMemoryReservationStore()
    asyncio.run(create_outing(store, "Birthday", date(2027, 3, 12), ZoneInfo("Europe/Paris")))
    [outing] = group(asyncio.run(store.reservations()), asyncio.run(store.trip_names()))
    now = datetime.fromisoformat("2027-03-01T09:00:00+01:00")
    assert next_segment(outing, now) is None
    view = trip_view(outing, now)
    assert not [c for c in _walk(view) if isinstance(c.data, dict) and c.data.get("next")]


def _walk(control: Any) -> list[Any]:
    from escale_flet.testing import walk

    return list(walk(control))
