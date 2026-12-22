import re
from collections.abc import Mapping
from datetime import UTC, date, datetime, time

from frontmatter.default_handlers import YAMLHandler
from yaml import YAMLError

from simplewiki.domain.exceptions import InvalidTitleError
from simplewiki.domain.page import PageMeta, WikiPage
from simplewiki.domain.page_id import PageId

# The default handler consumes blank lines after the closing delimiter.
YAML = YAMLHandler(fm_boundary=re.compile(r"^---[ \t]*(?:\r?\n|\Z)", re.MULTILINE))


def page_to_text(
    page: WikiPage, extra_fields: Mapping[str, object] | None = None
) -> str:
    meta = page.meta
    fields: dict[str, object] = {
        "title": meta.title,
        "slug": page.page_id.slug,
        "author": meta.author,
        "created": _format_timestamp(meta.created),
        "updated": _format_timestamp(meta.updated),
        "tags": list(meta.tags),
        "summary": meta.summary,
        "status": meta.status,
    }
    if extra_fields is not None:
        for name, value in extra_fields.items():
            fields.setdefault(name, value)
    frontmatter = YAML.export(fields, sort_keys=False)
    body = page.body.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    separator = "\n" if body else ""
    return f"---\n{frontmatter}\n---{separator}{body}\n"


def text_to_page(text: str, page_id: PageId) -> WikiPage:
    try:
        if not YAML.detect(text):
            raise ValueError("the YAML frontmatter is missing")
        try:
            frontmatter, body = YAML.split(text)
        except ValueError:
            raise ValueError("the YAML frontmatter has no closing delimiter") from None
        fields: object = YAML.load(frontmatter)
        if not isinstance(fields, dict):
            raise ValueError("the YAML frontmatter must contain named fields")
        _text_field(fields, "slug")
        raw_tags: object = fields.get("tags")
        if not isinstance(raw_tags, list) or not all(
            isinstance(tag, str) for tag in raw_tags
        ):
            raise ValueError('"tags" must be a list of text values')
        meta = PageMeta(
            title=_text_field(fields, "title"),
            author=_text_field(fields, "author"),
            created=_read_timestamp(fields.get("created"), "created"),
            updated=_read_timestamp(fields.get("updated"), "updated"),
            tags=tuple(raw_tags),
            summary=_text_field(fields, "summary"),
            status=_text_field(fields, "status"),
        )
    except (ValueError, YAMLError, InvalidTitleError) as error:
        raise ValueError(f'Cannot read page "{page_id}": {error}') from error
    if body.endswith("\r\n"):
        body = body[:-2]
    else:
        body = body.removesuffix("\n")
    return WikiPage(page_id, meta, body)


def _text_field(fields: Mapping[str, object], name: str) -> str:
    value = fields.get(name)
    if not isinstance(value, str):
        raise ValueError(f'"{name}" must be text')
    return value


def _format_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _read_timestamp(value: object, name: str) -> datetime:
    if isinstance(value, datetime):
        timestamp = value
    elif isinstance(value, date):
        timestamp = datetime.combine(value, time())
    elif isinstance(value, str):
        try:
            timestamp = datetime.fromisoformat(value)
        except ValueError:
            raise ValueError(f'"{name}" must be a valid timestamp') from None
    else:
        raise ValueError(f'"{name}" must be a timestamp')
    if timestamp.utcoffset() is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return timestamp.astimezone(UTC)
