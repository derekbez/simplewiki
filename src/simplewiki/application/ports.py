from datetime import datetime
from pathlib import Path
from typing import Protocol

from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId

from .dtos import LoadedPage, PageListing, PageSummary


class Clock(Protocol):
    def now(self) -> datetime:
        """Return the current UTC time."""
        ...


class PageRepository(Protocol):
    def add(self, page: WikiPage) -> None:
        """Store a new page or raise DuplicatePageError."""
        ...

    def get(self, page_id: PageId) -> LoadedPage:
        """Load a page and any problems, or raise PageNotFoundError."""
        ...

    def read_source(self, page_id: PageId) -> str:
        """Return the complete file text or raise PageNotFoundError."""
        ...

    def list_pages(self) -> PageListing:
        """List every readable page and every unopenable Markdown file."""
        ...

    def search(self, text: str) -> tuple[PageSummary, ...]:
        """Return pages whose title or body contains the given text."""
        ...

    def update(self, page: WikiPage) -> None:
        """Save changes to an existing page or raise PageNotFoundError."""
        ...

    def move(self, old_id: PageId, page: WikiPage) -> None:
        """Move a page to a new ID without overwriting an existing page."""
        ...

    def move_to_trash(self, page_id: PageId, now: datetime) -> Path:
        """Move a page to the trash folder and return its new path."""
        ...
