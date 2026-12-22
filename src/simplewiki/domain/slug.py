import re
import unicodedata

from .exceptions import InvalidTitleError


def generate_slug(title: str) -> str:
    normalised = unicodedata.normalize("NFKD", title.strip())
    ascii_title = normalised.encode("ascii", errors="ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
    if not slug:
        raise InvalidTitleError(
            f'The title "{title}" cannot be used: '
            "it must contain at least one letter a-z or digit 0-9."
        )
    return slug


def is_valid_slug(text: str) -> bool:
    return re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", text) is not None
