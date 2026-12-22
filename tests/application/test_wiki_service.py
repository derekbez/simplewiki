from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from conftest import FakeClock, FakePageRepository

from simplewiki.application.dtos import (
    PageProblem,
    PageSummary,
    SaveResult,
    UnopenableFile,
)
from simplewiki.application.errors import EmptySearchError, PageChangedError
from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.exceptions import (
    DuplicatePageError,
    InvalidTitleError,
    PageNotFoundError,
)
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId


def test_add_uses_clock_and_stores_page(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    clock.time += timedelta(days=1)
    page_id = service.add_page("Flowers and Trees", "Notes")
    assert page_id == PageId("flowers-and-trees")
    loaded = repository.get(page_id)
    assert loaded.problems == ()
    assert (loaded.page.meta.created, loaded.page.meta.updated) == (
        clock.time,
        clock.time,
    )
    assert loaded.page.body == "Notes"


def test_add_normalises_tags(
    service: WikiService, repository: FakePageRepository
) -> None:
    page_id = service.add_page("Notes", tags=["Garden", " garden", "", "Trees"])
    assert repository.get(page_id).page.meta.tags == ("Garden", "Trees")


def test_duplicate_leaves_first_page_unchanged(
    service: WikiService, repository: FakePageRepository
) -> None:
    page_id = service.add_page("Garden Plan", "Original")
    original = repository.get(page_id)
    with pytest.raises(DuplicatePageError) as error:
        service.add_page("Garden-Plan", "Replacement")
    assert error.value.page_id == page_id
    assert repository.get(page_id) == original


def test_add_rejects_invalid_title(service: WikiService) -> None:
    with pytest.raises(InvalidTitleError):
        service.add_page("!!!")


def test_get_source_normalises_section_and_slug(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "Notes", clock.time, "nature"))
    assert service.get_page_source(" Nature\\COMPOSTING ") == "Composting\nNotes\n"


def test_get_source_reports_missing_page(service: WikiService) -> None:
    with pytest.raises(PageNotFoundError) as error:
        service.get_page_source("Unknown")
    assert error.value.page_id == PageId("unknown")


def test_list_pages_sorts_by_casefolded_title_then_page_id(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("zebra", "", clock.time))
    repository.add(WikiPage.new("Composting", "", clock.time, "projects"))
    repository.add(WikiPage.new("composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("Apple", "", clock.time))
    repository.unopenable.extend(
        [
            UnopenableFile("a/b/page.md", "too-deep", "Move it."),
            UnopenableFile(
                "My Notes.md", "invalid-name", 'Rename it to "my-notes.md".'
            ),
        ]
    )

    listing = service.list_pages()
    assert [(p.title, str(p.page_id)) for p in listing.pages] == [
        ("Apple", "apple"),
        ("composting", "nature/composting"),
        ("Composting", "projects/composting"),
        ("zebra", "zebra"),
    ]
    assert [item.path for item in listing.unopenable] == [
        "My Notes.md",
        "a/b/page.md",
    ]


def test_search_matches_title_and_body_without_duplicates_or_metadata(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_with_meta = WikiPage.new("Garden", "Watering schedule", clock.time)
    page_with_meta = replace(
        page_with_meta,
        meta=replace(
            page_with_meta.meta, tags=("orchard",), summary="Notes about orchard trees"
        ),
    )
    repository.add(page_with_meta)
    repository.add(WikiPage.new("Orchard Plan", "Visit the orchard soon", clock.time))
    repository.add(
        WikiPage.new("Pattern .* Test", "Regex characters .* appear here", clock.time)
    )

    matches = service.search_pages("  ORCHARD  ")
    assert matches == (PageSummary(PageId("orchard-plan"), "Orchard Plan"),)

    literal_matches = service.search_pages(".*")
    assert literal_matches == (PageSummary(PageId("pattern-test"), "Pattern .* Test"),)


@pytest.mark.parametrize("query", ["", "   \t\n  "])
def test_search_rejects_empty_query(service: WikiService, query: str) -> None:
    with pytest.raises(EmptySearchError):
        service.search_pages(query)


def test_update_page_saves_changes_and_updates_timestamp(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original")
    created = clock.time
    clock.time += timedelta(hours=1)

    result = service.update_page("notes", "Updated", created)
    assert result is SaveResult.SAVED
    loaded = repository.get(page_id)
    assert loaded.page.body == "Updated"
    assert loaded.page.meta.created == created
    assert loaded.page.meta.updated == clock.time


def test_update_page_returns_unchanged_for_clean_page_with_same_body(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original")
    created = clock.time
    clock.time += timedelta(hours=1)

    result = service.update_page("notes", "Original", created)
    assert result is SaveResult.UNCHANGED
    assert repository.get(page_id).page.meta.updated == created


def test_update_page_ignores_a_trailing_newline_added_by_the_editor(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original")
    created = clock.time
    clock.time += timedelta(hours=1)

    result = service.update_page("notes", "Original\n", created)
    assert result is SaveResult.UNCHANGED
    assert repository.get(page_id).page.meta.updated == created


def test_update_page_repairs_problem_page_even_when_body_is_unchanged(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original")
    repository.set_problems(page_id, (PageProblem("no-frontmatter"),))
    created = clock.time
    clock.time += timedelta(hours=1)

    result = service.update_page("notes", "Original", created)
    assert result is SaveResult.SAVED
    loaded = repository.get(page_id)
    assert loaded.problems == ()
    assert loaded.page.meta.updated == clock.time


def test_update_page_changes_metadata_and_keeps_other_fields(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original", tags=["Old"])
    created = clock.time
    clock.time += timedelta(hours=1)

    result = service.update_page(
        "notes",
        "Original",
        created,
        tags=[" Garden", "GARDEN", "Trees"],
        summary="About notes",
        author="Sam",
        status="published",
    )
    assert result is SaveResult.SAVED
    meta = repository.get(page_id).page.meta
    assert (meta.tags, meta.summary, meta.author, meta.status) == (
        ("Garden", "Trees"),
        "About notes",
        "Sam",
        "published",
    )
    assert (meta.title, meta.created, meta.updated) == ("Notes", created, clock.time)


@pytest.mark.parametrize(
    "change",
    [
        {"tags": ["New"]},
        {"summary": "New"},
        {"author": "New"},
        {"status": "published"},
    ],
)
def test_update_page_saves_when_only_one_metadata_field_changes(
    service: WikiService, clock: FakeClock, change: dict[str, Any]
) -> None:
    service.add_page("Notes", "Original")
    assert service.update_page("notes", "Original", clock.time, **change) is (
        SaveResult.SAVED
    )


def test_update_page_keeps_metadata_that_is_not_passed(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original", tags=["Garden"])
    service.update_page("notes", "Original", clock.time, author="Sam")
    clock.time += timedelta(hours=1)
    updated = repository.get(page_id).page.meta.updated

    result = service.update_page("notes", "Changed", updated)
    assert result is SaveResult.SAVED
    meta = repository.get(page_id).page.meta
    assert (meta.tags, meta.author) == (("Garden",), "Sam")


def test_update_page_with_identical_metadata_is_unchanged(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original", tags=["Garden"])
    created = clock.time
    clock.time += timedelta(hours=1)

    result = service.update_page(
        "notes",
        "Original",
        created,
        tags=["Garden ", ""],
        summary="",
        author="",
        status="draft",
    )
    assert result is SaveResult.UNCHANGED
    assert repository.get(page_id).page.meta.updated == created


def test_update_page_raises_when_page_changed_elsewhere(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Notes", "Original")
    opened_at = clock.time
    clock.time += timedelta(minutes=5)
    repository.update(repository.get(page_id).page.with_body("Other edit", clock.time))

    with pytest.raises(PageChangedError) as error:
        service.update_page("notes", "My edit", opened_at)
    assert error.value.page_id == page_id
    assert repository.get(page_id).page.body == "Other edit"


def test_rename_page_moves_and_keeps_section_and_created_time(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    created = clock.time
    repository.add(WikiPage.new("Composting", "Body", created, "nature"))
    clock.time += timedelta(hours=2)

    new_id = service.rename_page("nature/composting", "Home Composting")
    assert new_id == PageId("home-composting", "nature")
    with pytest.raises(PageNotFoundError):
        repository.get(PageId("composting", "nature"))
    renamed = repository.get(new_id).page
    assert renamed.meta.title == "Home Composting"
    assert renamed.meta.created == created
    assert renamed.meta.updated == clock.time
    assert renamed.body == "Body"


def test_rename_page_with_same_slug_updates_in_place(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("flowers and trees", "Body")
    clock.time += timedelta(hours=1)

    new_id = service.rename_page("flowers-and-trees", "Flowers and Trees")
    assert new_id == page_id
    assert repository.get(page_id).page.meta.title == "Flowers and Trees"
    assert repository.get(page_id).page.meta.updated == clock.time


def test_rename_page_to_existing_slug_leaves_both_unchanged(
    service: WikiService, repository: FakePageRepository
) -> None:
    first_id = service.add_page("First", "Body 1")
    second_id = service.add_page("Second", "Body 2")

    with pytest.raises(DuplicatePageError):
        service.rename_page("first", "Second")
    assert repository.get(first_id).page.body == "Body 1"
    assert repository.get(second_id).page.body == "Body 2"


def test_delete_page_moves_page_to_trash(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = service.add_page("Temporary Note", "Body")
    trash_path = service.delete_page("temporary-note")

    assert trash_path == Path("trash/temporary-note--20261204T120000Z.md")
    with pytest.raises(PageNotFoundError):
        repository.get(page_id)
    assert trash_path in repository.trashed
