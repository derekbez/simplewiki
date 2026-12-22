from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from simplewiki.domain.exceptions import InvalidTitleError
from simplewiki.domain.page import PageMeta, WikiPage
from simplewiki.domain.page_id import PageId

NOW = datetime(2026, 12, 4, 12, 0, 0, 321, tzinfo=UTC)


def test_new_page_defaults() -> None:
    timestamp = NOW.replace(microsecond=0)
    assert WikiPage.new("  Flowers and Trees  ", "Notes", NOW) == WikiPage(
        PageId("flowers-and-trees"),
        PageMeta("Flowers and Trees", "", timestamp, timestamp, (), "", "draft"),
        "Notes",
    )


def test_blank_title_is_invalid() -> None:
    with pytest.raises(InvalidTitleError):
        WikiPage.new(" ", "", NOW)


def test_with_body_keeps_original_page() -> None:
    page = WikiPage.new("Composting", "Old notes", NOW, "nature")
    later = NOW + timedelta(hours=1)
    updated = page.with_body("New notes", later)
    assert updated == WikiPage(
        PageId("composting", "nature"),
        replace(page.meta, updated=later.replace(microsecond=0)),
        "New notes",
    )
    assert page.body == "Old notes"
    assert page.meta.updated == NOW.replace(microsecond=0)


def test_metadata_requires_timezone_and_valid_status() -> None:
    meta = WikiPage.new("Flowers", "", NOW).meta
    with pytest.raises(ValueError, match="time zone"):
        replace(meta, created=NOW.replace(tzinfo=None))
    with pytest.raises(ValueError, match="status"):
        replace(meta, status="archived")


def test_renamed_updates_title_slug_and_updated_time() -> None:
    page = WikiPage.new("Old Title", "Body", NOW, "nature")
    later = NOW + timedelta(hours=2)
    renamed = page.renamed("  New Title  ", later)
    assert renamed == WikiPage(
        PageId("new-title", "nature"),
        replace(page.meta, title="New Title", updated=later.replace(microsecond=0)),
        "Body",
    )
    assert page.page_id == PageId("old-title", "nature")
    assert page.meta.title == "Old Title"


def test_renamed_rejects_invalid_title() -> None:
    page = WikiPage.new("Old Title", "Body", NOW)
    with pytest.raises(InvalidTitleError):
        page.renamed("!!!", NOW)
