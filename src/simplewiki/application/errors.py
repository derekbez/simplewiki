from simplewiki.domain.page_id import PageId


class WikiApplicationError(Exception):
    """A problem while carrying out a wiki action."""


class EmptySearchError(WikiApplicationError):
    """The search text is empty."""

    def __init__(self) -> None:
        super().__init__("Type some text to search for.")


class PageChangedError(WikiApplicationError):
    """The page was changed by something else while it was being edited."""

    def __init__(self, page_id: PageId) -> None:
        self.page_id = page_id
        super().__init__(
            f'The page "{page_id}" was changed by something else '
            "while you were editing."
        )
