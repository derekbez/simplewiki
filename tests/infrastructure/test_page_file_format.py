from datetime import UTC, datetime, timedelta, timezone

import pytest

from simplewiki.application.dtos import LoadedPage, PageProblem
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.infrastructure.page_file_format import (
    page_to_text,
    read_extra_fields,
    read_page_text,
)

NOW = datetime(2026, 12, 4, 12, tzinfo=UTC)
MODIFIED = datetime(2026, 12, 5, 8, 30, 15, 987654, tzinfo=UTC)
EXAMPLE = """\
---
title: Flowers and Trees
slug: flowers-and-trees
author: ''
created: '2026-12-04T12:00:00Z'
updated: '2026-12-04T12:00:00Z'
tags: []
summary: ''
status: draft
---
Notes about flowers.
"""


def test_file_matches_the_specification_example() -> None:
    page = WikiPage.new("Flowers and Trees", "Notes about flowers.", NOW)
    assert page_to_text(page) == EXAMPLE
    assert read_page_text(EXAMPLE, page.page_id, MODIFIED) == LoadedPage(page, ())


@pytest.mark.parametrize("body", ["", "\n\n  Café notes.  \n---\nAnother line  "])
def test_round_trip_preserves_the_body_and_reports_slug_mismatch(body: str) -> None:
    page = WikiPage.new("Café", body, NOW, "nature")
    text = page_to_text(page, {"source": "Café", "slug": "not-the-file-slug"})
    assert "title: Café\n" in text
    assert "\nstatus: draft\nsource: Café\n---\n" in text
    assert "\nslug: cafe\n" in text
    assert read_extra_fields(text) == {"source": "Café"}

    mismatched = text.replace("slug: cafe", "slug: different")
    loaded = read_page_text(mismatched, page.page_id, MODIFIED)
    assert loaded.page == page
    assert loaded.problems == (PageProblem("slug-mismatch"),)


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [
        ("2026-12-04T12:00:00Z", NOW),
        ("2026-12-04 12:00:00", NOW),
        ("2026-12-04", NOW.replace(hour=0)),
        ("'2026-12-04T14:00:00+02:00'", NOW),
    ],
)
def test_reads_yaml_dates_and_timestamps(timestamp: str, expected: datetime) -> None:
    text = EXAMPLE.replace("'2026-12-04T12:00:00Z'", timestamp)
    loaded = read_page_text(text, PageId("flowers-and-trees"), MODIFIED)
    assert loaded.problems == ()
    assert (loaded.page.meta.created, loaded.page.meta.updated) == (expected, expected)
    assert loaded.page.meta.created.tzinfo is UTC


def test_writes_utc_seconds_and_one_final_newline() -> None:
    local = NOW.astimezone(timezone(timedelta(hours=2)))
    page = WikiPage.new("Flowers and Trees", "Notes about flowers.\r\n\n", local)
    assert page_to_text(page) == EXAMPLE


def test_no_frontmatter_uses_fallbacks_and_keeps_all_text() -> None:
    text = "Just plain notes.\nSecond line.\n"
    loaded = read_page_text(text, PageId("garden-ideas", "nature"), MODIFIED)
    assert loaded.problems == (PageProblem("no-frontmatter"),)
    assert (
        loaded.problems[0].message
        == "This page has no frontmatter, so default values are shown."
    )
    assert loaded.page.meta.title == "Garden ideas"
    assert loaded.page.meta.created == MODIFIED.replace(microsecond=0)
    assert loaded.page.meta.updated == MODIFIED.replace(microsecond=0)
    assert loaded.page.meta.tags == ()
    assert loaded.page.meta.status == "draft"
    assert loaded.page.body == text


@pytest.mark.parametrize(
    "text",
    [
        "---\ntitle: [\n---\nBody text.\n",
        "---\n- item one\n- item two\n---\nBody text.\n",
        "---\ntitle: Unclosed frontmatter\nBody text.\n",
    ],
)
def test_unreadable_frontmatter_keeps_the_whole_file_as_body(text: str) -> None:
    loaded = read_page_text(text, PageId("broken-page"), MODIFIED)
    assert loaded.problems == (PageProblem("unreadable-frontmatter"),)
    assert loaded.problems[0].message == (
        "The frontmatter could not be read, so the whole file is shown as page text."
    )
    assert loaded.page.meta.title == "Broken page"
    assert loaded.page.body == text
    assert read_extra_fields(text) == {}


def test_missing_and_invalid_fields_report_field_names_and_use_fallbacks() -> None:
    text = """\
---
slug: garden-ideas
created: not-a-date
tags: not-a-list
status: archived
---
Body line.
"""
    loaded = read_page_text(text, PageId("garden-ideas"), MODIFIED)
    assert loaded.problems == (
        PageProblem(
            "missing-fields", "title, author, created, updated, tags, summary, status"
        ),
    )
    assert loaded.problems[0].message == (
        "Some frontmatter fields are missing or invalid: "
        "title, author, created, updated, tags, summary, status. "
        "Default values are shown."
    )
    assert loaded.page.meta.title == "Garden ideas"
    assert loaded.page.meta.created == MODIFIED.replace(microsecond=0)
    assert loaded.page.meta.updated == MODIFIED.replace(microsecond=0)
    assert loaded.page.meta.tags == ()
    assert loaded.page.meta.status == "draft"
    assert loaded.page.body == "Body line."


def test_missing_slug_reports_slug_mismatch() -> None:
    text = EXAMPLE.replace("slug: flowers-and-trees\n", "")
    loaded = read_page_text(text, PageId("flowers-and-trees"), MODIFIED)
    assert loaded.problems == (PageProblem("slug-mismatch"),)
    assert loaded.problems[0].message == (
        "The slug in the frontmatter does not match the file name. "
        "The file name is used."
    )
