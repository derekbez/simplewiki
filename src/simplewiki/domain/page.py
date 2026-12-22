from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

from .exceptions import InvalidTitleError
from .page_id import PageId
from .slug import generate_slug


@dataclass(frozen=True)
class PageMeta:
    title: str
    author: str
    created: datetime
    updated: datetime
    tags: tuple[str, ...]
    summary: str
    status: str

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise InvalidTitleError("The page title cannot be blank.")
        if self.created.utcoffset() is None or self.updated.utcoffset() is None:
            raise ValueError("Page timestamps must have a time zone.")
        if self.status not in {"draft", "published"}:
            raise ValueError('The page status must be "draft" or "published".')

    def with_details(
        self, *, tags: tuple[str, ...], summary: str, author: str, status: str
    ) -> PageMeta:
        return replace(self, tags=tags, summary=summary, author=author, status=status)


@dataclass(frozen=True)
class WikiPage:
    page_id: PageId
    meta: PageMeta
    body: str

    @classmethod
    def new(
        cls,
        title: str,
        body: str,
        now: datetime,
        section: str | None = None,
        tags: tuple[str, ...] = (),
    ) -> WikiPage:
        page_id = PageId(generate_slug(title), section)
        timestamp = now.replace(microsecond=0)
        meta = PageMeta(title.strip(), "", timestamp, timestamp, tags, "", "draft")
        return cls(page_id, meta, body)

    def with_body(self, body: str, now: datetime) -> WikiPage:
        return self.edited(body, self.meta, now)

    def edited(self, body: str, meta: PageMeta, now: datetime) -> WikiPage:
        """Return a copy with a new body and metadata, saved at ``now``."""
        meta = replace(meta, updated=now.replace(microsecond=0))
        return replace(self, meta=meta, body=body)

    def renamed(self, new_title: str, now: datetime) -> WikiPage:
        page_id = PageId(generate_slug(new_title), self.page_id.section)
        meta = replace(
            self.meta, title=new_title.strip(), updated=now.replace(microsecond=0)
        )
        return replace(self, page_id=page_id, meta=meta)
