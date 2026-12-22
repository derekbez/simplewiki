from datetime import UTC, datetime, timedelta, timezone

import pytest

from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.infrastructure.page_file_format import page_to_text, text_to_page

NOW = datetime(2026, 12, 4, 12, tzinfo=UTC)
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
    assert text_to_page(EXAMPLE, page.page_id) == page


@pytest.mark.parametrize("body", ["", "\n\n  Café notes.  \n---\nAnother line  "])
def test_round_trip_preserves_the_body_and_uses_the_file_id(body: str) -> None:
    page = WikiPage.new("Café", body, NOW, "nature")
    text = page_to_text(page, {"source": "Café", "slug": "not-the-file-slug"})
    assert "title: Café\n" in text
    assert "\nstatus: draft\nsource: Café\n---\n" in text
    assert "\nslug: cafe\n" in text
    text = text.replace("slug: cafe", "slug: different")
    assert text_to_page(text, page.page_id) == page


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
    page = text_to_page(text, PageId("flowers-and-trees"))
    assert (page.meta.created, page.meta.updated) == (expected, expected)
    assert page.meta.created.tzinfo is UTC


def test_writes_utc_seconds_and_one_final_newline() -> None:
    local = NOW.astimezone(timezone(timedelta(hours=2)))
    page = WikiPage.new("Flowers and Trees", "Notes about flowers.\r\n\n", local)
    assert page_to_text(page) == EXAMPLE


@pytest.mark.parametrize("text", ["No frontmatter", "---\ntitle: [\n---\n"])
def test_invalid_frontmatter_has_a_clear_error(text: str) -> None:
    with pytest.raises(ValueError, match='Cannot read page "flowers-and-trees"'):
        text_to_page(text, PageId("flowers-and-trees"))
