from simplewiki.domain.page_id import PageId
from simplewiki.presentation.web.markdown import render_markdown

PAGES = (
    (PageId("composting", "nature"), "Composting"),
    (PageId("composting", "projects"), "Composting"),
    (PageId("flowers"), "Flowers"),
    (PageId("notes"), "Notes"),
)


def render(text: str, source: str = "notes") -> str:
    return render_markdown(text, PageId.parse(source), PAGES)


def test_found_link_uses_page_address() -> None:
    assert '<a href="/page/flowers">Flowers</a>' in render("See [[Flowers]].")


def test_found_link_uses_label_as_display_text() -> None:
    assert '<a href="/page/flowers">my flowers</a>' in render(
        "See [[Flowers|my flowers]]."
    )


def test_page_id_link_uses_page_address() -> None:
    assert '<a href="/page/nature/composting">nature/composting</a>' in render(
        "See [[nature/composting]]."
    )


def test_dead_link_links_to_new_page_with_prefilled_title() -> None:
    html = render("See [[Missing Page]].")
    assert (
        '<a class="dead-link" href="/new?title=Missing+Page">Missing Page</a>' in html
    )


def test_dead_link_uses_label_as_display_text() -> None:
    html = render("See [[Missing|the missing page]].")
    assert '<a class="dead-link" href="/new?title=Missing">the missing page</a>' in html


def test_ambiguous_link_shows_inline_choices() -> None:
    html = render("See [[Composting]].")
    assert '<details class="ambiguous-link">' in html
    assert "<summary>Composting</summary>" in html
    assert '<a href="/page/nature/composting">Composting</a>' in html
    assert '<a href="/page/projects/composting">Composting</a>' in html


def test_self_link_renders_as_plain_text() -> None:
    html = render("See [[Notes|about this page]].", source="notes")
    assert "about this page" in html
    assert '<a href="/page/notes"' not in html


def test_self_link_by_page_id_renders_as_plain_text() -> None:
    html = render("See [[notes]].")
    assert "notes" in html
    assert "<a " not in html


def test_link_target_and_label_with_html_are_shown_as_text() -> None:
    html = render("See [[<b>Bold</b>|<script>alert(1)</script>]].")
    assert "<b>Bold</b>" not in html
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    html = render("See [[Missing <Page>]].")
    assert "<Page>" not in html
    assert "Missing &lt;Page&gt;" in html


def test_links_inside_inline_code_stay_literal() -> None:
    html = render("Use `[[Flowers]]` and ``[[Flowers]]`` here.")
    assert "[[Flowers]]" in html
    assert '<a href="/page/flowers"' not in html


def test_links_inside_fenced_code_blocks_stay_literal() -> None:
    html = render("```\n[[Flowers]]\n```\n\nSee [[Flowers]].")
    assert "<pre><code>[[Flowers]]\n</code></pre>" in html
    assert '<a href="/page/flowers">Flowers</a>' in html


def test_links_in_headings_lists_blockquotes_and_tables_render() -> None:
    body = (
        "# About [[Flowers]]\n\n"
        "- See [[Flowers]]\n\n"
        "> See [[Flowers]]\n\n"
        "| Page |\n|---|\n| [[Flowers]] |\n"
    )
    html = render(body)
    assert '<h1>About <a href="/page/flowers">Flowers</a></h1>' in html
    assert html.count('<a href="/page/flowers">Flowers</a>') == 4
    assert '<td><a href="/page/flowers">Flowers</a></td>' in html


def test_empty_targets_stay_literal() -> None:
    html = render("[[]] [[   ]] [[|label]]")
    assert "[[|label]]" in html
    assert "<a " not in html


def test_without_a_source_page_wiki_links_stay_literal() -> None:
    assert "[[Flowers]]" in render_markdown("See [[Flowers]].", None, PAGES)


def test_raw_html_stays_escaped_with_wiki_links() -> None:
    html = render("Hello <script>alert(1)</script> [[Flowers]]")
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert '<a href="/page/flowers">Flowers</a>' in html


def test_javascript_links_stay_blocked_with_wiki_links() -> None:
    html = render("[click me](javascript:alert(1)) [[Flowers]]")
    assert "click me" in html
    assert 'href="javascript:' not in html.lower()
