from datetime import datetime
from typing import Protocol

from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId


class Clock(Protocol):
    def now(self) -> datetime:
        """Return the current UTC time."""
        ...


class PageRepository(Protocol):
    def add(self, page: WikiPage) -> None:
        """Store a new page or raise DuplicatePageError."""
        ...

    def get(self, page_id: PageId) -> WikiPage:
        """Load a page or raise PageNotFoundError."""
        ...

    def read_source(self, page_id: PageId) -> str:
        """Return the complete file text or raise PageNotFoundError."""
        ...
