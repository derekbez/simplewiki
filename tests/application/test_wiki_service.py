from datetime import timedelta

import pytest
from conftest import FakeClock, FakePageRepository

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
    page = repository.get(page_id)
    assert (page.meta.created, page.meta.updated) == (clock.time, clock.time)
    assert page.body == "Notes"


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
