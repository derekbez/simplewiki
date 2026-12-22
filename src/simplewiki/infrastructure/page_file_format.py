import re
from collections.abc import Mapping
from datetime import UTC, date, datetime, time

from frontmatter.default_handlers import YAMLHandler
from yaml import YAMLError

from simplewiki.application.dtos import LoadedPage, PageProblem
from simplewiki.domain.page import PageMeta, WikiPage
from simplewiki.domain.page_id import PageId

# The default handler consumes blank lines after the closing delimiter.
YAML = YAMLHandler(fm_boundary=re.compile(r"^---[ \t]*(?:\r?\n|\Z)", re.MULTILINE))
_KNOWN_FIELDS = frozenset(
    {"title", "slug", "author", "created", "updated", "tags", "summary", "status"}
)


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


def read_page_text(text: str, page_id: PageId, modified: datetime) -> LoadedPage:
    fallback_time = _normalise_modified(modified)
    parsed = _parse_frontmatter(text)
    if parsed is None:
        problem_code = (
            "unreadable-frontmatter" if YAML.detect(text) else "no-frontmatter"
        )
        normalised_body = text.replace("\r\n", "\n").replace("\r", "\n")
        page = WikiPage(
            page_id, _fallback_meta(page_id, fallback_time), normalised_body
        )
        return LoadedPage(page, (PageProblem(problem_code),))

    fields, body = parsed
    missing: list[str] = []

    raw_title = fields.get("title")
    if isinstance(raw_title, str) and raw_title.strip():
        title = raw_title
    else:
        title = _fallback_title(page_id)
        missing.append("title")

    raw_author = fields.get("author")
    if isinstance(raw_author, str):
        author = raw_author
    else:
        author = ""
        missing.append("author")

    created = _try_read_timestamp(fields.get("created"))
    if created is None:
        created = fallback_time
        missing.append("created")

    updated = _try_read_timestamp(fields.get("updated"))
    if updated is None:
        updated = fallback_time
        missing.append("updated")

    raw_tags = fields.get("tags")
    if isinstance(raw_tags, list) and all(isinstance(tag, str) for tag in raw_tags):
        tags = tuple(raw_tags)
    else:
        tags = ()
        missing.append("tags")

    raw_summary = fields.get("summary")
    if isinstance(raw_summary, str):
        summary = raw_summary
    else:
        summary = ""
        missing.append("summary")

    raw_status = fields.get("status")
    if isinstance(raw_status, str) and raw_status in {"draft", "published"}:
        status = raw_status
    else:
        status = "draft"
        missing.append("status")

    problems: list[PageProblem] = []
    if missing:
        problems.append(PageProblem("missing-fields", ", ".join(missing)))
    if fields.get("slug") != page_id.slug:
        problems.append(PageProblem("slug-mismatch"))

    body = body.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n")

    meta = PageMeta(
        title=title,
        author=author,
        created=created,
        updated=updated,
        tags=tags,
        summary=summary,
        status=status,
    )
    return LoadedPage(WikiPage(page_id, meta, body), tuple(problems))


def read_extra_fields(text: str) -> dict[str, object]:
    parsed = _parse_frontmatter(text)
    if parsed is None:
        return {}
    fields, _ = parsed
    return {name: value for name, value in fields.items() if name not in _KNOWN_FIELDS}


def _parse_frontmatter(text: str) -> tuple[dict[str, object], str] | None:
    if not YAML.detect(text):
        return None
    try:
        frontmatter, body = YAML.split(text)
    except ValueError:
        return None
    try:
        fields: object = YAML.load(frontmatter)
    except YAMLError:
        return None
    if not isinstance(fields, dict) or not all(isinstance(key, str) for key in fields):
        return None
    return fields, body


def _fallback_title(page_id: PageId) -> str:
    return page_id.slug.replace("-", " ").capitalize()


def _fallback_meta(page_id: PageId, modified: datetime) -> PageMeta:
    return PageMeta(
        title=_fallback_title(page_id),
        author="",
        created=modified,
        updated=modified,
        tags=(),
        summary="",
        status="draft",
    )


def _normalise_modified(value: datetime) -> datetime:
    if value.utcoffset() is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).replace(microsecond=0)


def _format_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _try_read_timestamp(value: object) -> datetime | None:
    if isinstance(value, datetime):
        timestamp = value
    elif isinstance(value, date):
        timestamp = datetime.combine(value, time())
    elif isinstance(value, str):
        try:
            timestamp = datetime.fromisoformat(value)
        except ValueError:
            return None
    else:
        return None
    if timestamp.utcoffset() is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return timestamp.astimezone(UTC)
