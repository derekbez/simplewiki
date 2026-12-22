from collections.abc import Iterable


def normalise_tags(tags: Iterable[str]) -> tuple[str, ...]:
    """Trim tags and drop blanks and case-insensitive duplicates.

    The first spelling of each tag and the original order are kept.
    """
    seen: set[str] = set()
    result: list[str] = []
    for tag in tags:
        cleaned = tag.strip()
        key = cleaned.casefold()
        if cleaned and key not in seen:
            seen.add(key)
            result.append(cleaned)
    return tuple(result)
