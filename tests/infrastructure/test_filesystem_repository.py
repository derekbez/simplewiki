import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier

import pytest

from simplewiki.application.dtos import PageProblem, UnopenableFile
from simplewiki.domain.exceptions import DuplicatePageError, PageNotFoundError
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.infrastructure.filesystem_repository import FilesystemPageRepository
from simplewiki.infrastructure.page_file_format import page_to_text

NOW = datetime(2026, 12, 4, 12, tzinfo=UTC)


def test_add_and_get_a_section_page(tmp_path: Path) -> None:
    repository = FilesystemPageRepository(tmp_path)
    page = WikiPage.new("Composting", "Café waste.", NOW, "nature")
    repository.add(page)
    path = tmp_path / "nature" / "composting.md"
    loaded = repository.get(page.page_id)
    assert loaded.page == page
    assert loaded.problems == ()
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
    assert repository.get(original.page_id).page == original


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
    winner = repository.get(PageId("flowers")).page.body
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


def test_list_pages_ignores_non_pages_and_reports_unopenable_files(
    tmp_path: Path,
) -> None:
    pages = tmp_path / "pages"
    repository = FilesystemPageRepository(pages, tmp_path / "trash")
    repository.add(WikiPage.new("Flowers and Trees", "Notes", NOW))
    repository.add(WikiPage.new("Composting", "Notes", NOW, "nature"))

    # Ignored files and folders
    (pages / "notes.txt").write_text("not markdown", encoding="utf-8")
    (pages / "nature" / "_section.yaml").write_text("title: Nature\n", encoding="utf-8")
    (pages / "_private.md").write_text("ignored", encoding="utf-8")
    (pages / ".hidden").mkdir()
    (pages / ".hidden" / "page.md").write_text("ignored", encoding="utf-8")
    (pages / "_drafts").mkdir()
    (pages / "_drafts" / "page.md").write_text("ignored", encoding="utf-8")

    # Problem page that can still be opened
    (pages / "nature" / "garden-ideas.md").write_text("Plain text\n", encoding="utf-8")

    # Unopenable files
    (pages / "My Notes.md").write_text("Notes", encoding="utf-8")
    (pages / "!!!.md").write_text("Symbols", encoding="utf-8")
    (pages / "Projects").mkdir()
    (pages / "Projects" / "plan.md").write_text("Plan", encoding="utf-8")
    (pages / "a" / "b").mkdir(parents=True)
    (pages / "a" / "b" / "page.md").write_text("Too deep", encoding="utf-8")

    listing = repository.list_pages()
    summaries = {str(summary.page_id): summary for summary in listing.pages}
    assert set(summaries) == {
        "flowers-and-trees",
        "nature/composting",
        "nature/garden-ideas",
    }
    assert summaries["nature/garden-ideas"].title == "Garden ideas"
    assert summaries["nature/garden-ideas"].problems == (PageProblem("no-frontmatter"),)

    assert set(listing.unopenable) == {
        UnopenableFile("My Notes.md", "invalid-name", 'Rename it to "my-notes.md".'),
        UnopenableFile(
            "!!!.md",
            "invalid-name",
            "Rename it using only the letters a-z, digits 0-9 and hyphens.",
        ),
        UnopenableFile(
            "Projects/plan.md", "invalid-name", 'Rename it to "projects/plan.md".'
        ),
        UnopenableFile(
            "a/b/page.md",
            "too-deep",
            "Pages can only be one folder deep. "
            'Move it into "pages" or a section folder.',
        ),
    }


def test_search_checks_title_and_body_only_and_skips_unopenable(
    tmp_path: Path,
) -> None:
    pages = tmp_path / "pages"
    repository = FilesystemPageRepository(pages, tmp_path / "trash")
    page_with_tags = WikiPage.new("Flowers", "Sunlight and water", NOW)
    page_with_tags = replace(
        page_with_tags,
        meta=replace(page_with_tags.meta, tags=("secret-tag",), summary="secret-tag"),
    )
    repository.add(page_with_tags)
    repository.add(WikiPage.new("Compost Guide", "Contains secret-tag in body", NOW))
    (pages / "garden-ideas.md").write_text("No frontmatter here.\n", encoding="utf-8")
    (pages / "My Notes.md").write_text("Contains secret-tag too", encoding="utf-8")

    matches = repository.search("SECRET-TAG")
    assert [str(item.page_id) for item in matches] == ["compost-guide"]

    fallback_matches = repository.search("garden ideas")
    assert [str(item.page_id) for item in fallback_matches] == ["garden-ideas"]


def test_files_that_are_not_utf8_are_reported_and_skipped_by_search(
    tmp_path: Path,
) -> None:
    pages = tmp_path / "pages"
    repository = FilesystemPageRepository(pages, tmp_path / "trash")
    repository.add(WikiPage.new("Flowers", "Sunlight", NOW))
    repository.add(WikiPage.new("Composting", "Sunlight", NOW, "nature"))
    (pages / "bad.md").write_bytes(b"\xff\xfeSunlight")
    (pages / "nature" / "worse.md").write_bytes(b"Sunlight \xe9")

    listing = repository.list_pages()
    assert {str(summary.page_id) for summary in listing.pages} == {
        "flowers",
        "nature/composting",
    }
    suggestion = (
        "The file is not valid UTF-8. Open it in a text editor and save it as UTF-8."
    )
    assert set(listing.unopenable) == {
        UnopenableFile("bad.md", "not-utf8", suggestion),
        UnopenableFile("nature/worse.md", "not-utf8", suggestion),
    }

    matches = repository.search("sunlight")
    assert {str(item.page_id) for item in matches} == {"flowers", "nature/composting"}


def test_update_keeps_unknown_fields_and_repairs_problem_pages(
    tmp_path: Path,
) -> None:
    pages = tmp_path / "pages"
    pages.mkdir()
    repository = FilesystemPageRepository(pages, tmp_path / "trash")

    page = WikiPage.new("Flowers", "Original body", NOW)
    path = pages / "flowers.md"
    path.write_text(
        page_to_text(page, {"custom_key": "keep me", "rating": 5}), encoding="utf-8"
    )
    later = NOW + timedelta(hours=1)
    repository.update(page.with_body("Updated body", later))
    saved_text = path.read_text(encoding="utf-8")
    assert "custom_key: keep me\nrating: 5\n---\nUpdated body\n" in saved_text

    # Repair a file that had no frontmatter
    broken = pages / "garden-ideas.md"
    broken.write_text("Just notes.\n", encoding="utf-8")
    loaded = repository.get(PageId("garden-ideas"))
    assert loaded.problems == (PageProblem("no-frontmatter"),)
    repository.update(loaded.page.with_body("Just notes.", later))
    repaired = repository.get(PageId("garden-ideas"))
    assert repaired.problems == ()
    assert repaired.page.body == "Just notes."

    with pytest.raises(PageNotFoundError):
        repository.update(WikiPage.new("Missing", "Body", NOW))


def test_move_preserves_unknown_fields_and_never_overwrites(tmp_path: Path) -> None:
    pages = tmp_path / "pages"
    (pages / "nature").mkdir(parents=True)
    repository = FilesystemPageRepository(pages, tmp_path / "trash")

    original = WikiPage.new("Composting", "Body", NOW, "nature")
    original = replace(original, meta=replace(original.meta, tags=("soil", "garden")))
    old_path = pages / "nature" / "composting.md"
    old_path.write_text(
        page_to_text(original, {"custom": "preserved"}), encoding="utf-8"
    )

    later = NOW + timedelta(hours=1)
    renamed = original.renamed("Home Composting", later)
    repository.move(original.page_id, renamed)

    assert not old_path.exists()
    new_path = pages / "nature" / "home-composting.md"
    assert new_path.exists()
    assert "custom: preserved\n" in new_path.read_text(encoding="utf-8")
    loaded = repository.get(renamed.page_id)
    assert loaded.page.meta.created == NOW
    assert loaded.page.meta.tags == ("soil", "garden")

    # Never overwrite an existing page
    repository.add(WikiPage.new("Existing", "Keep me", NOW, "nature"))
    with pytest.raises(DuplicatePageError):
        repository.move(renamed.page_id, renamed.renamed("Existing", later))
    assert repository.get(PageId("existing", "nature")).page.body == "Keep me"
    assert new_path.exists()


def test_move_to_trash_handles_sections_problem_pages_and_same_slug_twice(
    tmp_path: Path,
) -> None:
    pages = tmp_path / "pages"
    trash = tmp_path / "trash"
    repository = FilesystemPageRepository(pages, trash)

    page = WikiPage.new("Composting", "First version", NOW, "nature")
    repository.add(page)
    first_trash = repository.move_to_trash(page.page_id, NOW)
    assert first_trash == trash / "nature" / "composting--20261204T120000Z.md"
    assert first_trash.exists()
    assert repository.list_pages().pages == ()

    # Deleting the same slug again at the same second produces a distinct file
    repository.add(WikiPage.new("Composting", "Second version", NOW, "nature"))
    second_trash = repository.move_to_trash(page.page_id, NOW)
    assert second_trash != first_trash
    assert first_trash.exists() and second_trash.exists()
    assert "First version" in first_trash.read_text(encoding="utf-8")
    assert "Second version" in second_trash.read_text(encoding="utf-8")

    # Deleting a problem page works
    broken = pages / "broken-note.md"
    broken.write_text("---\ntitle: [\n---\nUnsaved text", encoding="utf-8")
    broken_trash = repository.move_to_trash(PageId("broken-note"), NOW)
    assert broken_trash == trash / "broken-note--20261204T120000Z.md"
    assert (
        broken_trash.read_text(encoding="utf-8") == "---\ntitle: [\n---\nUnsaved text"
    )
    assert not broken.exists()

    with pytest.raises(PageNotFoundError):
        repository.move_to_trash(PageId("missing"), NOW)
