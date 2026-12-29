from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from simplewiki.domain.exceptions import PageNotFoundError
from simplewiki.domain.links import LinkStatus, LinkTarget
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.domain.tags import normalise_tags

from .dtos import DeadLinkEntry, LoadedPage, PageListing, PageSummary, SaveResult
from .errors import EmptySearchError, PageChangedError
from .links import resolve_body_links
from .ports import Clock, PageRepository


class WikiService:
    def __init__(self, repository: PageRepository, clock: Clock) -> None:
        self._repository = repository
        self._clock = clock

    def add_page(
        self, title: str, content: str = "", tags: Iterable[str] = ()
    ) -> PageId:
        page = WikiPage.new(
            title, content, self._clock.now(), tags=normalise_tags(tags)
        )
        self._repository.add(page)
        return page.page_id

    def get_page(self, page_id: str) -> LoadedPage:
        return self._repository.get(PageId.parse(page_id))

    def get_page_source(self, page_id: str) -> str:
        return self._repository.read_source(PageId.parse(page_id))

    def list_pages(self) -> PageListing:
        listing = self._repository.list_pages()
        pages = _sort_summaries(listing.pages)
        unopenable = tuple(sorted(listing.unopenable, key=lambda item: item.path))
        return PageListing(pages=pages, unopenable=unopenable)

    def search_pages(self, query: str) -> tuple[PageSummary, ...]:
        cleaned = query.strip()
        if not cleaned:
            raise EmptySearchError()
        return _sort_summaries(self._repository.search(cleaned))

    def update_page(
        self,
        page_id: str,
        body: str,
        expected_updated: datetime,
        *,
        tags: Iterable[str] | None = None,
        summary: str | None = None,
        author: str | None = None,
        status: str | None = None,
    ) -> SaveResult:
        """Save a page's body and, optionally, its metadata.

        Metadata arguments that are not passed keep their current values.
        """
        parsed_id = PageId.parse(page_id)
        loaded = self._repository.get(parsed_id)
        current = loaded.page.meta
        if current.updated != expected_updated:
            raise PageChangedError(parsed_id)
        new_meta = current.with_details(
            tags=current.tags if tags is None else normalise_tags(tags),
            summary=current.summary if summary is None else summary,
            author=current.author if author is None else author,
            status=current.status if status is None else status,
        )
        # Editors often add a final newline, which is not a real change.
        same_body = body.rstrip("\n") == loaded.page.body.rstrip("\n")
        if same_body and new_meta == current and not loaded.problems:
            return SaveResult.UNCHANGED
        updated_page = loaded.page.edited(body, new_meta, self._clock.now())
        self._repository.update(updated_page)
        return SaveResult.SAVED

    def rename_page(self, page_id: str, new_title: str) -> PageId:
        old_id = PageId.parse(page_id)
        loaded = self._repository.get(old_id)
        renamed = loaded.page.renamed(new_title, self._clock.now())
        if renamed.page_id == old_id:
            self._repository.update(renamed)
        else:
            self._repository.move(old_id, renamed)
        return renamed.page_id

    def delete_page(self, page_id: str) -> Path:
        return self._repository.move_to_trash(PageId.parse(page_id), self._clock.now())

    def resolve_links(self, page_id: str) -> tuple[LinkTarget, ...]:
        """Resolve every wiki link in a page against all current titles."""
        parsed_id = PageId.parse(page_id)
        loaded = self._repository.get(parsed_id)
        candidates = tuple(
            (summary.page_id, summary.title) for summary in self.list_pages().pages
        )
        return resolve_body_links(loaded.page.body, parsed_id, candidates)

    def get_backlinks(self, page_id: str) -> tuple[PageSummary, ...]:
        """Return every page with a found link to ``page_id``, in page order.

        Self-links are not backlinks: they resolve as ``self``, not
        ``found``. A page appears once, however many links it has.
        """
        target = PageId.parse(page_id)
        listing = self.list_pages()
        candidates = tuple(
            (summary.page_id, summary.title) for summary in listing.pages
        )
        backlinks: list[PageSummary] = []
        for summary in listing.pages:
            try:
                loaded = self._repository.get(summary.page_id)
            except PageNotFoundError:
                continue
            resolved = resolve_body_links(loaded.page.body, summary.page_id, candidates)
            if any(
                result.status is LinkStatus.FOUND and result.page_id == target
                for result in resolved
            ):
                backlinks.append(summary)
        return _sort_summaries(tuple(backlinks))

    def find_dead_links(self) -> tuple[DeadLinkEntry, ...]:
        """Return every page with dead or ambiguous links, in page order.

        Self-links and found links are left out. Each entry keeps its
        links in the order they appear in the page body.
        """
        listing = self.list_pages()
        candidates = tuple(
            (summary.page_id, summary.title) for summary in listing.pages
        )
        entries: list[DeadLinkEntry] = []
        for summary in listing.pages:
            try:
                loaded = self._repository.get(summary.page_id)
            except PageNotFoundError:
                continue
            resolved = resolve_body_links(loaded.page.body, summary.page_id, candidates)
            broken = tuple(
                result
                for result in resolved
                if result.status in (LinkStatus.DEAD, LinkStatus.AMBIGUOUS)
            )
            if broken:
                entries.append(DeadLinkEntry(summary, broken))
        return tuple(entries)


def _sort_summaries(pages: tuple[PageSummary, ...]) -> tuple[PageSummary, ...]:
    return tuple(
        sorted(pages, key=lambda page: (page.title.casefold(), str(page.page_id)))
    )
