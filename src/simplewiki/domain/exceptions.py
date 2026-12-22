from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .page_id import PageId


class WikiDomainError(Exception):
    """A problem with a page or its ID."""


class InvalidTitleError(WikiDomainError):
    """The title cannot be used to name a page."""


class InvalidPageIdError(WikiDomainError):
    """The page ID does not have the required format."""


class PageNotFoundError(WikiDomainError):
    def __init__(self, page_id: PageId) -> None:
        self.page_id = page_id
        super().__init__(f'No page with the ID "{page_id}" was found.')


class DuplicatePageError(WikiDomainError):
    def __init__(self, page_id: PageId) -> None:
        self.page_id = page_id
        super().__init__(
            f'A page with the ID "{page_id}" already exists. Choose a different title.'
        )
