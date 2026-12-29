"""Resolve wiki links in a page body.

Presentation uses this helper instead of importing ``domain/links.py``
directly, so the import rules in ``tests/test_architecture.py`` stay
satisfied.
"""

from collections.abc import Iterable

from simplewiki.domain.links import (
    LinkTarget,
    find_wiki_links,
    parse_wiki_link,
    resolve_link,
)
from simplewiki.domain.page_id import PageId


def resolve_body_links(
    body: str,
    source_page_id: PageId,
    pages: Iterable[tuple[PageId, str]],
) -> tuple[LinkTarget, ...]:
    """Return every wiki link in ``body``, resolved against ``pages``.

    ``pages`` is a list of ``(page_id, title)`` pairs for every page in
    the wiki, using fallback titles for problem pages.
    """
    candidates = tuple(pages)
    return tuple(
        resolve_link(link, source_page_id, candidates) for link in find_wiki_links(body)
    )


def resolve_raw_wiki_link(
    inner: str,
    source_page_id: PageId,
    pages: Iterable[tuple[PageId, str]],
) -> LinkTarget | None:
    """Resolve the text between ``[[`` and ``]]`` against ``pages``.

    Returns ``None`` when the text is not a usable link (for example an
    empty target), so the caller can leave it as literal text.
    """
    link = parse_wiki_link(inner)
    if link is None:
        return None
    return resolve_link(link, source_page_id, tuple(pages))
