import pytest

from simplewiki.domain.tags import normalise_tags


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        (["Garden", " garden", "", "Trees"], ("Garden", "Trees")),
        (["  ", "\t"], ()),
        (["b", "A", "a", "B"], ("b", "A")),
        ((), ()),
    ],
)
def test_normalise_tags(tags: list[str], expected: tuple[str, ...]) -> None:
    assert normalise_tags(tags) == expected
