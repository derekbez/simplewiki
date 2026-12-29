"""Data returned by wiki use cases."""

from dataclasses import dataclass
from enum import Enum

from simplewiki.domain.links import LinkTarget
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId

_PROBLEM_MESSAGES = {
    "no-frontmatter": "This page has no frontmatter, so default values are shown.",
    "unreadable-frontmatter": (
        "The frontmatter could not be read, so the whole file is shown as page text."
    ),
    "slug-mismatch": (
        "The slug in the frontmatter does not match the file name. "
        "The file name is used."
    ),
}


@dataclass(frozen=True)
class PageProblem:
    code: str
    detail: str = ""

    def __post_init__(self) -> None:
        if self.code != "missing-fields" and self.code not in _PROBLEM_MESSAGES:
            raise ValueError(f"Unknown problem code: {self.code!r}")

    @property
    def message(self) -> str:
        if self.code == "missing-fields":
            return (
                f"Some frontmatter fields are missing or invalid: {self.detail}. "
                "Default values are shown."
            )
        return _PROBLEM_MESSAGES[self.code]


@dataclass(frozen=True)
class UnopenableFile:
    path: str
    code: str
    suggestion: str


@dataclass(frozen=True)
class PageSummary:
    page_id: PageId
    title: str
    problems: tuple[PageProblem, ...] = ()


@dataclass(frozen=True)
class PageListing:
    pages: tuple[PageSummary, ...]
    unopenable: tuple[UnopenableFile, ...] = ()


@dataclass(frozen=True)
class LoadedPage:
    page: WikiPage
    problems: tuple[PageProblem, ...] = ()


@dataclass(frozen=True)
class DeadLinkEntry:
    """One page with dead or ambiguous links, in body order."""

    source: PageSummary
    links: tuple[LinkTarget, ...]


class SaveResult(Enum):
    SAVED = "saved"
    UNCHANGED = "unchanged"
