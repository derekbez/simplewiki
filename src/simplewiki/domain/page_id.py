from __future__ import annotations

from dataclasses import dataclass

from .exceptions import InvalidPageIdError
from .slug import is_valid_slug


@dataclass(frozen=True)
class PageId:
    slug: str
    section: str | None = None

    def __post_init__(self) -> None:
        if not is_valid_slug(self.slug) or (
            self.section is not None and not is_valid_slug(self.section)
        ):
            raise InvalidPageIdError(self._error_message(str(self)))

    @classmethod
    def parse(cls, text: str) -> PageId:
        parts = text.strip().lower().replace("\\", "/").split("/")
        try:
            match parts:
                case [slug]:
                    return cls(slug)
                case [section, slug]:
                    return cls(slug, section)
        except InvalidPageIdError:
            raise InvalidPageIdError(cls._error_message(text)) from None
        raise InvalidPageIdError(cls._error_message(text))

    @staticmethod
    def _error_message(text: str) -> str:
        return (
            f'"{text}" is not a valid page ID. '
            'Page IDs look like "flowers-and-trees" or "nature/composting".'
        )

    def __str__(self) -> str:
        if self.section is None:
            return self.slug
        return f"{self.section}/{self.slug}"
