import pytest

from simplewiki.domain.exceptions import InvalidTitleError
from simplewiki.domain.slug import generate_slug, is_valid_slug


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Flowers and Trees", "flowers-and-trees"),
        ("  Café & Crème!  ", "cafe-creme"),
        ("ESP32 Display -- v2", "esp32-display-v2"),
        ("?...A _  -- B09!?", "a-b09"),
        ("123", "123"),
    ],
)
def test_generate_slug(title: str, expected: str) -> None:
    assert generate_slug(title) == expected


@pytest.mark.parametrize("title", ["日本語", "!!!", "   "])
def test_invalid_title(title: str) -> None:
    with pytest.raises(InvalidTitleError, match="letter a-z or digit 0-9"):
        generate_slug(title)


@pytest.mark.parametrize(
    ("slug", "expected"),
    [
        ("a", True),
        ("a-b", True),
        ("-a", False),
        ("a--b", False),
        ("A", False),
        ("", False),
        ("a\n", False),
    ],
)
def test_validate_slug(slug: str, expected: bool) -> None:
    assert is_valid_slug(slug) is expected
