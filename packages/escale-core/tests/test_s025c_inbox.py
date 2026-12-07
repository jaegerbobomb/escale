"""S025c — the inbox: files a phone cannot read, kept on the device and in
``Escale/inbox/`` on the Nextcloud until a Linux Escale imports them."""

from __future__ import annotations

import asyncio
from pathlib import Path

from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.inbox import FOLDER, Inbox


def ticket(folder: Path, name: str = "ticket.pdf", content: bytes = b"%PDF-1.7 a") -> Path:
    path = folder / name
    path.write_bytes(content)
    return path


def sync(inbox: Inbox, server: FakeNextcloud) -> int:
    return asyncio.run(inbox.sync(server))


def test_a_file_added_is_listed_not_sent(tmp_path: Path) -> None:
    inbox = Inbox(tmp_path / "inbox")
    inbox.add(ticket(tmp_path))
    [item] = inbox.items()
    assert item.name == "ticket.pdf" and not item.sent
    assert item.path is not None and item.path.read_bytes() == b"%PDF-1.7 a"


def test_the_same_file_twice_is_kept_once(tmp_path: Path) -> None:
    inbox = Inbox(tmp_path / "inbox")
    inbox.add(ticket(tmp_path))
    inbox.add(ticket(tmp_path, "copy.pdf"))
    assert [i.name for i in inbox.items()] == ["ticket.pdf"]


def test_another_file_with_the_same_name_gets_a_number(tmp_path: Path) -> None:
    inbox = Inbox(tmp_path / "inbox")
    inbox.add(ticket(tmp_path))
    (tmp_path / "other").mkdir()
    inbox.add(ticket(tmp_path / "other", content=b"%PDF-1.7 b"))
    assert [i.name for i in inbox.items()] == ["ticket (2).pdf", "ticket.pdf"]


def test_a_sync_puts_the_file_on_the_server(tmp_path: Path) -> None:
    inbox, server = Inbox(tmp_path / "inbox"), FakeNextcloud()
    inbox.add(ticket(tmp_path))
    assert sync(inbox, server) == 1
    assert server.files[f"{FOLDER}/ticket.pdf"] == b"%PDF-1.7 a"
    assert [i.sent for i in inbox.items()] == [True]


def test_the_list_outlives_the_app(tmp_path: Path) -> None:
    inbox, server = Inbox(tmp_path / "inbox"), FakeNextcloud()
    inbox.add(ticket(tmp_path))
    sync(inbox, server)
    assert [(i.name, i.sent) for i in Inbox(tmp_path / "inbox").items()] == [("ticket.pdf", True)]


def test_a_name_taken_on_the_server_gets_a_number(tmp_path: Path) -> None:
    server = FakeNextcloud()
    server.files[f"{FOLDER}/ticket.pdf"] = b"from another phone"
    inbox = Inbox(tmp_path / "inbox")
    inbox.add(ticket(tmp_path))
    sync(inbox, server)
    assert server.files[f"{FOLDER}/ticket (2).pdf"] == b"%PDF-1.7 a"
    assert server.files[f"{FOLDER}/ticket.pdf"] == b"from another phone"
    assert sorted(i.name for i in inbox.items()) == ["ticket (2).pdf", "ticket.pdf"]


def test_files_on_the_server_are_listed_without_a_copy(tmp_path: Path) -> None:
    server = FakeNextcloud()
    server.files[f"{FOLDER}/ticket.pdf"] = b"%PDF-1.7 a"
    inbox = Inbox(tmp_path / "inbox")
    sync(inbox, server)
    [item] = inbox.items()
    assert item.name == "ticket.pdf" and item.sent and item.path is None


def test_fetch_keeps_a_copy_of_a_server_file(tmp_path: Path) -> None:
    server = FakeNextcloud()
    server.files[f"{FOLDER}/ticket.pdf"] = b"%PDF-1.7 a"
    inbox = Inbox(tmp_path / "inbox")
    sync(inbox, server)
    path = asyncio.run(inbox.fetch("ticket.pdf", server))
    assert path is not None and path.read_bytes() == b"%PDF-1.7 a"


def test_a_file_gone_from_the_server_leaves_the_inbox(tmp_path: Path) -> None:
    inbox, server = Inbox(tmp_path / "inbox"), FakeNextcloud()
    copy = inbox.add(ticket(tmp_path)).path
    sync(inbox, server)
    del server.files[f"{FOLDER}/ticket.pdf"]
    sync(inbox, server)
    assert inbox.items() == []
    assert copy is not None and not copy.exists()


def test_a_removed_file_leaves_the_server_at_the_next_sync(tmp_path: Path) -> None:
    inbox, server = Inbox(tmp_path / "inbox"), FakeNextcloud()
    inbox.add(ticket(tmp_path))
    sync(inbox, server)
    inbox.remove("ticket.pdf")
    assert inbox.items() == []
    sync(inbox, server)
    assert f"{FOLDER}/ticket.pdf" not in server.files
    assert inbox.items() == []


def test_a_file_removed_before_it_was_sent_never_reaches_the_server(tmp_path: Path) -> None:
    inbox, server = Inbox(tmp_path / "inbox"), FakeNextcloud()
    inbox.add(ticket(tmp_path))
    inbox.remove("ticket.pdf")
    sync(inbox, server)
    assert server.files == {}


def test_a_refused_upload_waits_for_the_next_sync(tmp_path: Path) -> None:
    inbox, server = Inbox(tmp_path / "inbox"), FakeNextcloud()
    server.refused.add("inbox")
    inbox.add(ticket(tmp_path))
    sync(inbox, server)
    assert [i.sent for i in inbox.items()] == [False]
    server.refused.clear()
    sync(inbox, server)
    assert [i.sent for i in inbox.items()] == [True]


def test_a_server_name_that_is_not_a_plain_file_name_is_ignored(tmp_path: Path) -> None:
    server = FakeNextcloud()
    server.files[f"{FOLDER}/.hidden"] = b"x"
    server.files[f"{FOLDER}/a..b.pdf"] = b"x"
    inbox = Inbox(tmp_path / "inbox")
    sync(inbox, server)
    assert [i.name for i in inbox.items()] == ["a..b.pdf"]
    assert asyncio.run(inbox.fetch("../escape.pdf", server)) is None
