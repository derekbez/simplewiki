from datetime import UTC, datetime
from pathlib import Path

import pytest

from simplewiki.application.dtos import (
    LoadedPage,
    PageListing,
    PageProblem,
    PageSummary,
    UnopenableFile,
)
from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.exceptions import DuplicatePageError, PageNotFoundError
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId


class FakeClock:
    def __init__(self) -> None:
        self.time = datetime(2026, 12, 4, 12, tzinfo=UTC)

    def now(self) -> datetime:
        return self.time


class FakePageRepository:
    def __init__(self) -> None:
        self._pages: dict[PageId, WikiPage] = {}
        self._problems: dict[PageId, tuple[PageProblem, ...]] = {}
        self.unopenable: list[UnopenableFile] = []
        self.trashed: dict[Path, WikiPage] = {}

    def add(self, page: WikiPage) -> None:
        if page.page_id in self._pages:
            raise DuplicatePageError(page.page_id)
        self._pages[page.page_id] = page

    def set_problems(self, page_id: PageId, problems: tuple[PageProblem, ...]) -> None:
        self._problems[page_id] = problems

    def get(self, page_id: PageId) -> LoadedPage:
        try:
            page = self._pages[page_id]
        except KeyError:
            raise PageNotFoundError(page_id) from None
        return LoadedPage(page, self._problems.get(page_id, ()))

    def read_source(self, page_id: PageId) -> str:
        page = self.get(page_id).page
        return f"{page.meta.title}\n{page.body}\n"

    def list_pages(self) -> PageListing:
        summaries = tuple(
            PageSummary(
                page.page_id, page.meta.title, self._problems.get(page.page_id, ())
            )
            for page in self._pages.values()
        )
        return PageListing(summaries, tuple(self.unopenable))

    def search(self, text: str) -> tuple[PageSummary, ...]:
        needle = text.casefold()
        return tuple(
            PageSummary(
                page.page_id, page.meta.title, self._problems.get(page.page_id, ())
            )
            for page in self._pages.values()
            if needle in page.meta.title.casefold() or needle in page.body.casefold()
        )

    def update(self, page: WikiPage) -> None:
        if page.page_id not in self._pages:
            raise PageNotFoundError(page.page_id)
        self._pages[page.page_id] = page
        self._problems.pop(page.page_id, None)

    def move(self, old_id: PageId, page: WikiPage) -> None:
        if old_id not in self._pages:
            raise PageNotFoundError(old_id)
        if page.page_id != old_id and page.page_id in self._pages:
            raise DuplicatePageError(page.page_id)
        self._pages.pop(old_id)
        self._problems.pop(old_id, None)
        self._pages[page.page_id] = page
        self._problems.pop(page.page_id, None)

    def move_to_trash(self, page_id: PageId, now: datetime) -> Path:
        try:
            page = self._pages.pop(page_id)
        except KeyError:
            raise PageNotFoundError(page_id) from None
        self._problems.pop(page_id, None)
        stamp = now.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
        folder = Path("trash")
        if page_id.section is not None:
            folder = folder / page_id.section
        attempt = 1
        while True:
            suffix = "" if attempt == 1 else f"-{attempt}"
            destination = folder / f"{page_id.slug}--{stamp}{suffix}.md"
            if destination not in self.trashed:
                self.trashed[destination] = page
                return destination
            attempt += 1


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def repository() -> FakePageRepository:
    return FakePageRepository()


@pytest.fixture
def service(repository: FakePageRepository, clock: FakeClock) -> WikiService:
    return WikiService(repository, clock)
