"""S053 — the watched folder: new tickets are offered once, never imported silently."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.settings import SettingsFile
from escale_core.watched import FolderWatch, WatchedFolder

scenarios("S053.feature")

T0 = 1_800_000_000.0


def save(folder: Path, name: str, at: float, data: bytes = b"%PDF-1.4 ticket") -> Path:
    path = folder / name
    path.write_bytes(data)
    os.utime(path, (at, at))
    return path


def settled(watch: FolderWatch) -> list[Path]:
    """Two looks: a file is taken once its size held still between them."""
    return watch.scan() + watch.scan()


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    folder = tmp_path / "Downloads"
    folder.mkdir()
    settings = SettingsFile(tmp_path / "settings.json")
    return {"folder": folder, "settings": settings}


@given("the watched folder is on")
def on(world: dict[str, Any]) -> None:
    world["settings"].save_watched(WatchedFolder(True, str(world["folder"]), T0))


@given("the watched folder is off")
def off(world: dict[str, Any]) -> None:
    world["settings"].save_watched(WatchedFolder(False, str(world["folder"]), T0))


@given("a ticket PDF Escale already offered")
def offered(world: dict[str, Any]) -> None:
    on(world)
    save(world["folder"], "ticket.pdf", T0 + 60)
    assert [p.name for p in settled(FolderWatch(world["settings"]))] == ["ticket.pdf"]


@when("a ticket PDF is saved in it")
def saved(world: dict[str, Any]) -> None:
    save(world["folder"], "ticket.pdf", T0 + 60)
    world["found"] = settled(FolderWatch(world["settings"]))


@when("Escale looks at the folder again, after a restart")
def again(world: dict[str, Any]) -> None:
    world["found"] = settled(FolderWatch(world["settings"]))


@then("Escale offers to import it")
def offers(world: dict[str, Any]) -> None:
    assert [p.name for p in world["found"]] == ["ticket.pdf"]


@then("it is not offered again")
@then("nothing is offered")
def nothing(world: dict[str, Any]) -> None:
    assert world["found"] == []


# --- details ---


def test_files_there_before_the_switch_are_not_offered(world: dict[str, Any]) -> None:
    save(world["folder"], "old.pdf", T0 - 3600)
    on(world)
    assert settled(FolderWatch(world["settings"])) == []


def test_only_tickets_and_not_hidden_ones(world: dict[str, Any]) -> None:
    on(world)
    for name in ("a.pdf", "b.PKPASS", "c.eml", "d.jpg", ".e.pdf", "f.pdf.part", "g.crdownload"):
        save(world["folder"], name, T0 + 60)
    assert sorted(p.name for p in settled(FolderWatch(world["settings"]))) == [
        "a.pdf",
        "b.PKPASS",
        "c.eml",
    ]


def test_a_file_still_growing_waits(world: dict[str, Any]) -> None:
    on(world)
    watch = FolderWatch(world["settings"])
    path = save(world["folder"], "big.pdf", T0 + 60, b"%PDF")
    assert watch.scan() == []
    save(world["folder"], "big.pdf", T0 + 61, b"%PDF-1.4 more bytes")
    assert watch.scan() == []  # it grew since the last look
    assert watch.scan() == [path]


def test_the_default_folder_is_downloads(tmp_path: Path) -> None:
    saved = SettingsFile(tmp_path / "s.json").watched()
    assert not saved.on and saved.folder == str(Path.home() / "Downloads")


def test_a_missing_folder_offers_nothing(world: dict[str, Any]) -> None:
    world["settings"].save_watched(WatchedFolder(True, str(world["folder"] / "gone"), T0))
    assert settled(FolderWatch(world["settings"])) == []


def test_turning_it_on_starts_from_now(world: dict[str, Any]) -> None:
    settings = world["settings"]
    settings.save_watched(WatchedFolder(False, str(world["folder"]), 0.0))
    turned = WatchedFolder.turned(settings.watched(), True, now=T0)
    assert turned.on and turned.since == T0
