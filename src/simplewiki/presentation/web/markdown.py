"""Turn page bodies written in Markdown into safe HTML."""

from collections.abc import Iterable
from html import escape
from re import Match
from urllib.parse import quote_plus

import mistune
from mistune import HTMLRenderer, InlineParser, InlineState, Markdown

from simplewiki.application.links import resolve_raw_wiki_link
from simplewiki.domain.page_id import PageId

# escape=True turns raw HTML typed into a page into visible text. Never use
# the ready-made mistune.html object: it is created with escape=False, so a
# <script> tag in a page would run in the browser.
# The "table" plugin is needed for Markdown tables: without it, a table is
# shown as plain text with pipe characters instead of a table.
_markdown = mistune.create_markdown(escape=True, plugins=["table"])


def render_markdown(
    text: str,
    source_page_id: PageId | None = None,
    pages: Iterable[tuple[PageId, str]] = (),
) -> str:
    """Render ``text`` as HTML, turning wiki links into links.

    When ``source_page_id`` is given, ``[[...]]`` links are resolved
    against ``pages`` (pairs of page ID and title). Without it, wiki
    links stay as literal text.
    """
    if source_page_id is None:
        html = _markdown(text)
    else:
        markdown = mistune.create_markdown(
            escape=True,
            plugins=["table", _WikiLinkPlugin(source_page_id, tuple(pages))],
        )
        html = markdown(text)
    if not isinstance(html, str):
        raise TypeError("The Markdown renderer did not return HTML text.")
    return html


class _WikiLinkPlugin:
    """A Mistune plugin that turns ``[[...]]`` into resolved links."""

    def __init__(
        self, source_page_id: PageId, pages: tuple[tuple[PageId, str], ...]
    ) -> None:
        self._source_page_id = source_page_id
        self._pages = pages

    def __call__(self, md: Markdown) -> None:
        source_page_id = self._source_page_id
        pages = self._pages

        def parse_wiki_link(
            inline: InlineParser, match: Match[str], state: InlineState
        ) -> int | None:
            close = state.src.find("]]", match.end())
            if close == -1:
                return None
            inner = state.src[match.end() : close]
            if "\n" in inner:
                return None
            resolved = resolve_raw_wiki_link(inner, source_page_id, pages)
            if resolved is None:
                return None
            display = resolved.label or resolved.target
            titles = dict(pages)
            attrs: dict[str, object]
            if resolved.status == "found" and resolved.page_id is not None:
                attrs = {
                    "status": "found",
                    "text": display,
                    "href": f"/page/{resolved.page_id}",
                    "choices": (),
                }
            elif resolved.status == "dead":
                attrs = {
                    "status": "dead",
                    "text": display,
                    "href": f"/new?title={quote_plus(resolved.target)}",
                    "choices": (),
                }
            elif resolved.status == "ambiguous":
                attrs = {
                    "status": "ambiguous",
                    "text": display,
                    "href": "",
                    "choices": tuple(
                        (f"/page/{page_id}", titles.get(page_id, str(page_id)))
                        for page_id in resolved.page_ids
                    ),
                }
            else:
                attrs = {"status": "self", "text": display, "href": "", "choices": ()}
            state.append_token({"type": "wiki_link", "attrs": attrs})
            return close + 2

        md.inline.register("wiki_link", r"\[\[", parse_wiki_link, before="link")
        if md.renderer is not None and md.renderer.NAME == "html":
            md.renderer.register("wiki_link", _render_wiki_link)


def _render_wiki_link(
    renderer: HTMLRenderer,
    *,
    status: str,
    text: str,
    href: str = "",
    choices: tuple[tuple[str, str], ...] = (),
) -> str:
    if status == "found" or status == "dead":
        css_class = ' class="dead-link"' if status == "dead" else ""
        return f'<a{css_class} href="{href}">{escape(text, quote=False)}</a>'
    if status == "ambiguous":
        items = "".join(
            f'<li><a href="{choice_href}">{escape(choice_title, quote=False)}</a></li>'
            for choice_href, choice_title in choices
        )
        return (
            f'<details class="ambiguous-link"><summary>'
            f"{escape(text, quote=False)}</summary><ul>{items}</ul></details>"
        )
    return escape(text, quote=False)
