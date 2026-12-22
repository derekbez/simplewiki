from datetime import UTC, datetime

import pytest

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

    def add(self, page: WikiPage) -> None:
        if page.page_id in self._pages:
            raise DuplicatePageError(page.page_id)
        self._pages[page.page_id] = page

    def get(self, page_id: PageId) -> WikiPage:
        try:
            return self._pages[page_id]
        except KeyError:
            raise PageNotFoundError(page_id) from None

    def read_source(self, page_id: PageId) -> str:
        page = self.get(page_id)
        return f"{page.meta.title}\n{page.body}\n"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def repository() -> FakePageRepository:
    return FakePageRepository()


@pytest.fixture
def service(repository: FakePageRepository, clock: FakeClock) -> WikiService:
    return WikiService(repository, clock)
