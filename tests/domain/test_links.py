import pytest

from simplewiki.domain.links import (
    LinkStatus,
    LinkTarget,
    WikiLink,
    find_wiki_links,
    resolve_link,
)
from simplewiki.domain.page_id import PageId


def test_find_title_page_id_and_label_forms() -> None:
    assert find_wiki_links(
        "See [[Composting]], [[nature/composting]] and [[Composting|see composting]]."
    ) == (
        WikiLink("Composting", None, False),
        WikiLink("nature/composting", None, True),
        WikiLink("Composting", "see composting", False),
    )


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            "[[  Composting  |  see composting  ]]",
            WikiLink("Composting", "see composting", False),
        ),
        ("[[Composting|]]", WikiLink("Composting", None, False)),
        ("[[Composting|   ]]", WikiLink("Composting", None, False)),
        ("[[nature\\composting]]", WikiLink("nature/composting", None, True)),
        ("[[CI/CD]]", WikiLink("CI/CD", None, True)),
        ("[[Composting|a|b]]", WikiLink("Composting", "a|b", False)),
        ("[[Composting]] and [[Flowers]]", None),
    ],
)
def test_find_trims_and_normalises(body: str, expected: WikiLink | None) -> None:
    found = find_wiki_links(body)
    if expected is None:
        assert found == (
            WikiLink("Composting", None, False),
            WikiLink("Flowers", None, False),
        )
    else:
        assert found == (expected,)


@pytest.mark.parametrize(
    "body", ["[[]]", "[[   ]]", "[[|label]]", "[[  |  label  ]]", "[[Composting]"]
)
def test_empty_or_unclosed_targets_are_literal_text(body: str) -> None:
    assert find_wiki_links(body) == ()


def test_find_ignores_links_in_inline_code() -> None:
    assert find_wiki_links("Use `[[Composting]]` and ``[[Flowers]]`` here.") == ()
    assert find_wiki_links("Use `[[Composting]]`, then [[Flowers]].") == (
        WikiLink("Flowers", None, False),
    )
    # An unmatched backtick is literal text, so a later link still counts.
    assert find_wiki_links("A `tick, then [[Flowers]].") == (
        WikiLink("Flowers", None, False),
    )


@pytest.mark.parametrize(
    ("opening", "closing"),
    [("```", "```"), ("~~~", "~~~"), ("```markdown", "```"), ("~~~text", "~~~")],
)
def test_find_ignores_links_in_fenced_code_blocks(opening: str, closing: str) -> None:
    body = (
        f"Before [[Flowers]].\n{opening}\n[[Composting]]\n{closing}\nAfter [[Trees]]."
    )
    assert find_wiki_links(body) == (
        WikiLink("Flowers", None, False),
        WikiLink("Trees", None, False),
    )


def test_find_finds_links_in_headings_tables_and_quotes() -> None:
    body = (
        "# About [[Composting]]\n\n"
        "| Page | Note |\n| --- | --- |\n| [[Flowers]] | Nice |\n\n"
        "> See [[Trees]].\n\n"
        "- [[Rocks]]"
    )
    assert [link.target for link in find_wiki_links(body)] == [
        "Composting",
        "Flowers",
        "Trees",
        "Rocks",
    ]


def test_find_keeps_order_and_allows_repeated_links() -> None:
    assert find_wiki_links("[[B]] [[A]] [[B]]") == (
        WikiLink("B", None, False),
        WikiLink("A", None, False),
        WikiLink("B", None, False),
    )


PAGES = (
    (PageId("composting", "nature"), "Composting"),
    (PageId("composting", "projects"), "composting"),
    (PageId("flowers"), "Flowers"),
)


def resolve(
    target: str,
    source: PageId,
    pages: tuple[tuple[PageId, str], ...] = PAGES,
) -> LinkTarget:
    link = find_wiki_links(f"[[{target}]]")[0]
    return resolve_link(link, source, pages)


def test_resolve_title_matches_case_insensitively() -> None:
    result = resolve("FLOWERS", PageId("composting", "nature"))
    assert result.status == LinkStatus.FOUND
    assert result.status.value == "found"
    assert result.page_ids == (PageId("flowers"),)
    assert result.page_id == PageId("flowers")


def test_resolve_title_prefers_same_section() -> None:
    result = resolve("Composting", PageId("other", "projects"))
    assert result.status == LinkStatus.FOUND
    assert result.page_id == PageId("composting", "projects")


def test_resolve_title_unique_global_match() -> None:
    result = resolve("Flowers", PageId("composting", "nature"))
    assert (result.status, result.page_ids) == (LinkStatus.FOUND, (PageId("flowers"),))


def test_resolve_missing_title_is_dead() -> None:
    result = resolve("Missing", PageId("flowers"))
    assert (result.status, result.page_ids, result.page_id) == (
        LinkStatus.DEAD,
        (),
        None,
    )


def test_resolve_ambiguous_title_lists_matches_sorted() -> None:
    result = resolve("composting", PageId("flowers"))
    assert result.status == LinkStatus.AMBIGUOUS
    assert result.page_ids == (
        PageId("composting", "nature"),
        PageId("composting", "projects"),
    )
    assert result.page_id is None


def test_resolve_multiple_matches_in_same_section_are_ambiguous() -> None:
    pages = (
        (PageId("a", "nature"), "Same"),
        (PageId("b", "nature"), "same"),
        (PageId("c", "other"), "Same"),
    )
    result = resolve_link(
        WikiLink("Same", None, False), PageId("source", "nature"), pages
    )
    assert result.status == LinkStatus.AMBIGUOUS
    assert result.page_ids == (
        PageId("a", "nature"),
        PageId("b", "nature"),
        PageId("c", "other"),
    )


def test_resolve_page_id_matches_case_insensitively_and_with_backslashes() -> None:
    assert resolve("NATURE\\COMPOSTING", PageId("flowers")).page_id == PageId(
        "composting", "nature"
    )
    assert resolve("Nature/Composting", PageId("flowers")).status == LinkStatus.FOUND


@pytest.mark.parametrize("target", ["CI/CD", "a/b/c", "nature/", "/composting"])
def test_resolve_invalid_page_ids_are_dead_not_errors(target: str) -> None:
    result = resolve(target, PageId("flowers"))
    assert (result.status, result.page_ids) == (LinkStatus.DEAD, ())


def test_resolve_missing_page_id_is_dead() -> None:
    assert resolve("nature/missing", PageId("flowers")).status == LinkStatus.DEAD


def test_resolve_self_links_by_title_and_page_id() -> None:
    by_title = resolve("Flowers", PageId("flowers"))
    assert (by_title.status, by_title.page_ids) == (
        LinkStatus.SELF,
        (PageId("flowers"),),
    )
    by_id = resolve("flowers", PageId("flowers"))
    assert by_id.status == LinkStatus.SELF
    other = resolve("flowers", PageId("composting", "nature"))
    assert other.status == LinkStatus.FOUND


def test_resolve_uses_given_titles_for_problem_pages() -> None:
    # Problem pages are represented by their fallback title in the pairs
    # passed in, so resolution does not need to know about problems.
    pages = ((PageId("broken"), "Broken Title"),)
    assert resolve("broken title", PageId("flowers"), pages).page_id == PageId("broken")
