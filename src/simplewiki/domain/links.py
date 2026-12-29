"""Find and resolve wiki links such as ``[[Composting]]``.

This module holds pure rules only. It never reads files or the clock.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from .exceptions import InvalidPageIdError
from .page_id import PageId


@dataclass(frozen=True)
class WikiLink:
    """One wiki link found in a page body.

    ``target`` is trimmed, and ``\\`` is normalised to ``/`` when the
    target is a page ID. ``label`` is ``None`` when no label was given
    or when the label was empty.
    """

    target: str
    label: str | None
    is_page_id: bool


class LinkStatus(StrEnum):
    """How a wiki link resolved."""

    FOUND = "found"
    DEAD = "dead"
    AMBIGUOUS = "ambiguous"
    SELF = "self"


@dataclass(frozen=True)
class LinkTarget:
    """The result of resolving one wiki link."""

    link: WikiLink
    status: LinkStatus
    page_ids: tuple[PageId, ...] = ()

    @property
    def target(self) -> str:
        return self.link.target

    @property
    def label(self) -> str | None:
        return self.link.label

    @property
    def is_page_id(self) -> bool:
        return self.link.is_page_id

    @property
    def page_id(self) -> PageId | None:
        """The single matched page, for ``found`` and ``self`` links."""
        if (
            self.status in (LinkStatus.FOUND, LinkStatus.SELF)
            and len(self.page_ids) == 1
        ):
            return self.page_ids[0]
        return None


def find_wiki_links(body: str) -> tuple[WikiLink, ...]:
    """Return every wiki link in ``body``, in the order they appear.

    Links inside inline code and fenced code blocks are ignored, and
    empty targets are left as literal text.
    """
    links: list[WikiLink] = []
    index = 0
    at_line_start = True
    fence_char = ""
    fence_length = 0
    while index < len(body):
        if at_line_start:
            line_end = body.find("\n", index)
            if line_end == -1:
                line_end = len(body)
            if fence_char:
                if _is_fence_close(body[index:line_end], fence_char, fence_length):
                    fence_char = ""
                    fence_length = 0
                index = line_end + 1 if line_end < len(body) else line_end
                continue
            opening = _fence_opening(body[index:line_end])
            if opening is not None:
                fence_char, fence_length = opening
                index = line_end + 1 if line_end < len(body) else line_end
                continue
        character = body[index]
        if character == "\n":
            at_line_start = True
            index += 1
            continue
        at_line_start = False
        if character == "`":
            run = _backtick_run(body, index)
            closing = _find_closing_backticks(body, index + run, run)
            index = closing if closing != -1 else index + run
            continue
        if body.startswith("[[", index):
            close = body.find("]]", index + 2)
            if close == -1:
                break
            inner = body[index + 2 : close]
            if "\n" not in inner:
                link = parse_wiki_link(inner)
                if link is not None:
                    links.append(link)
            index = close + 2
            continue
        index += 1
    return tuple(links)


def resolve_link(
    link: WikiLink,
    source_page_id: PageId,
    pages: Iterable[tuple[PageId, str]],
) -> LinkTarget:
    """Resolve ``link`` against ``(page_id, title)`` pairs.

    Title links prefer a match in the linking page's section, then a
    unique match anywhere. Page ID links match case-insensitively
    after ``PageId.parse()`` normalisation. Invalid page IDs and
    targets with no match are dead, never an error.
    """
    candidates = _dedupe_pages(pages)
    if link.is_page_id:
        return _resolve_page_id_link(link, source_page_id, candidates)
    return _resolve_title_link(link, source_page_id, candidates)


def _dedupe_pages(
    pages: Iterable[tuple[PageId, str]],
) -> tuple[tuple[PageId, str], ...]:
    seen: set[PageId] = set()
    unique: list[tuple[PageId, str]] = []
    for page_id, title in pages:
        if page_id not in seen:
            seen.add(page_id)
            unique.append((page_id, title))
    return tuple(unique)


def _resolve_page_id_link(
    link: WikiLink,
    source_page_id: PageId,
    pages: tuple[tuple[PageId, str], ...],
) -> LinkTarget:
    try:
        wanted = PageId.parse(link.target)
    except InvalidPageIdError:
        return LinkTarget(link, LinkStatus.DEAD)
    for page_id, _title in pages:
        if str(page_id).casefold() == str(wanted).casefold():
            if page_id == source_page_id:
                return LinkTarget(link, LinkStatus.SELF, (page_id,))
            return LinkTarget(link, LinkStatus.FOUND, (page_id,))
    return LinkTarget(link, LinkStatus.DEAD)


def _resolve_title_link(
    link: WikiLink,
    source_page_id: PageId,
    pages: tuple[tuple[PageId, str], ...],
) -> LinkTarget:
    needle = link.target.casefold()
    matches = tuple(
        (page_id, title) for page_id, title in pages if title.casefold() == needle
    )
    if not matches:
        return LinkTarget(link, LinkStatus.DEAD)
    same_section = tuple(
        match for match in matches if match[0].section == source_page_id.section
    )
    if len(same_section) == 1:
        chosen = same_section[0]
    elif len(matches) == 1:
        chosen = matches[0]
    else:
        ordered = tuple(
            sorted(matches, key=lambda match: (match[1].casefold(), str(match[0])))
        )
        return LinkTarget(
            link, LinkStatus.AMBIGUOUS, tuple(page_id for page_id, _ in ordered)
        )
    if chosen[0] == source_page_id:
        return LinkTarget(link, LinkStatus.SELF, (chosen[0],))
    return LinkTarget(link, LinkStatus.FOUND, (chosen[0],))


def parse_wiki_link(inner: str) -> WikiLink | None:
    """Parse the text between ``[[`` and ``]]`` into a ``WikiLink``.

    Returns ``None`` when the target is empty, so the text stays literal.
    """
    target_part, separator, label_part = inner.partition("|")
    target = target_part.strip()
    if not target:
        return None
    label: str | None = None
    if separator:
        cleaned_label = label_part.strip()
        if cleaned_label:
            label = cleaned_label
    is_page_id = "/" in target or "\\" in target
    if is_page_id:
        target = target.replace("\\", "/")
    return WikiLink(target, label, is_page_id)


def _backtick_run(text: str, index: int) -> int:
    run = 0
    while index + run < len(text) and text[index + run] == "`":
        run += 1
    return run


def _find_closing_backticks(text: str, start: int, run: int) -> int:
    """Return the index just past a backtick run of exactly ``run`` length."""
    index = start
    while index < len(text):
        if text[index] == "`":
            found = _backtick_run(text, index)
            if found == run:
                return index + found
            index += found
        else:
            index += 1
    return -1


def _fence_opening(line: str) -> tuple[str, int] | None:
    indent = len(line) - len(line.lstrip(" "))
    if indent > 3 or not line[indent:].startswith(("```", "~~~")):
        return None
    char = line[indent]
    return char, _run_of(line, indent, char)


def _is_fence_close(line: str, char: str, minimum: int) -> bool:
    indent = len(line) - len(line.lstrip(" "))
    if indent > 3 or not line[indent:].startswith(char):
        return False
    run = _run_of(line, indent, char)
    return run >= minimum and line[indent + run :].strip() == ""


def _run_of(line: str, index: int, char: str) -> int:
    run = 0
    while index + run < len(line) and line[index + run] == char:
        run += 1
    return run
