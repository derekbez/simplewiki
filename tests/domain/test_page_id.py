import pytest

from simplewiki.domain.exceptions import InvalidPageIdError
from simplewiki.domain.page_id import PageId


@pytest.mark.parametrize(
    ("text", "slug", "section", "normalised"),
    [
        ("flowers-and-trees", "flowers-and-trees", None, "flowers-and-trees"),
        ("nature/composting", "composting", "nature", "nature/composting"),
        ("  Nature\\Composting  ", "composting", "nature", "nature/composting"),
    ],
)
def test_parse_page_id(
    text: str, slug: str, section: str | None, normalised: str
) -> None:
    page_id = PageId.parse(text)
    assert (page_id.slug, page_id.section) == (slug, section)
    assert str(page_id) == normalised


@pytest.mark.parametrize("text", ["", "a/b/c", "/a", "a/", "My Notes", "../a"])
def test_invalid_page_id(text: str) -> None:
    with pytest.raises(InvalidPageIdError):
        PageId.parse(text)


def test_constructor_rejects_an_invalid_section() -> None:
    with pytest.raises(InvalidPageIdError):
        PageId("composting", "Nature")
