import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

import pytest

from simplewiki.domain.exceptions import DuplicatePageError, PageNotFoundError
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.infrastructure.filesystem_repository import FilesystemPageRepository

NOW = datetime(2026, 12, 4, 12, tzinfo=UTC)


def test_add_and_get_a_section_page(tmp_path: Path) -> None:
    repository = FilesystemPageRepository(tmp_path)
    page = WikiPage.new("Composting", "Café waste.", NOW, "nature")
    repository.add(page)
    path = tmp_path / "nature" / "composting.md"
    assert repository.get(page.page_id) == page
    assert repository.read_source(page.page_id).encode("utf-8") == path.read_bytes()
    assert path.read_bytes().endswith("Café waste.\n".encode())
    assert b"\r" not in path.read_bytes()
    assert list(path.parent.iterdir()) == [path]


def test_duplicate_leaves_original_file_unchanged(tmp_path: Path) -> None:
    repository = FilesystemPageRepository(tmp_path)
    original = WikiPage.new("Flowers and Trees", "Original", NOW)
    repository.add(original)
    with pytest.raises(DuplicatePageError):
        repository.add(WikiPage.new("Flowers and Trees", "Replacement", NOW))
    assert repository.get(original.page_id) == original


def test_concurrent_adds_do_not_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = FilesystemPageRepository(tmp_path)
    ready = Barrier(2, timeout=5)
    link = os.link

    def simultaneous_link(source: Path, destination: Path) -> None:
        ready.wait()
        link(source, destination)

    def add(body: str) -> str | None:
        try:
            repository.add(WikiPage.new("Flowers", body, NOW))
        except DuplicatePageError:
            return None
        return body

    monkeypatch.setattr(os, "link", simultaneous_link)
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(add, ("First", "Second")))
    winner = repository.get(PageId("flowers")).body
    assert results.count(None) == 1
    assert winner in results
    assert list(tmp_path.iterdir()) == [tmp_path / "flowers.md"]


def test_missing_page(tmp_path: Path) -> None:
    repository = FilesystemPageRepository(tmp_path)
    page_id = PageId("missing", "nature")
    with pytest.raises(PageNotFoundError):
        repository.get(page_id)
    with pytest.raises(PageNotFoundError):
        repository.read_source(page_id)


def test_read_source_keeps_hand_edited_line_endings(tmp_path: Path) -> None:
    (tmp_path / "flowers.md").write_bytes(b"First line\r\nSecond line")
    repository = FilesystemPageRepository(tmp_path)
    assert repository.read_source(PageId("flowers")) == "First line\r\nSecond line"
