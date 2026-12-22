import re
from pathlib import Path

from simplewiki.application.wiki_service import WikiService
from simplewiki.infrastructure.filesystem_repository import FilesystemPageRepository
from simplewiki.infrastructure.system_clock import SystemClock
from simplewiki.presentation.web.app import create_app


def test_web_edit_keeps_fields_not_on_the_form(tmp_path: Path) -> None:
    pages = tmp_path / "pages"
    pages.mkdir()
    page = pages / "notes.md"
    page.write_text(
        "---\n"
        "title: Notes\n"
        "slug: notes\n"
        "author: ''\n"
        "created: '2026-12-04T12:00:00Z'\n"
        "updated: '2026-12-04T12:00:00Z'\n"
        "tags: []\n"
        "summary: ''\n"
        "status: draft\n"
        "colour: green\n"
        "---\n"
        "Old text\n",
        encoding="utf-8",
    )
    service = WikiService(
        FilesystemPageRepository(pages, tmp_path / "trash"), SystemClock()
    )
    app = create_app(service, "test-secret")
    app.config["WTF_CSRF_ENABLED"] = False
    client = app.test_client()

    html = client.get("/edit/notes").get_data(as_text=True)
    expected = re.search(r'name="expected_updated" type="hidden" value="([^"]+)"', html)
    assert expected is not None
    response = client.post(
        "/edit/notes",
        data={
            "expected_updated": expected.group(1),
            "body": "New text\r\n",
            "tags": "Garden",
            "status": "published",
        },
    )
    assert response.status_code == 303

    saved = page.read_text(encoding="utf-8")
    assert "title: Notes\n" in saved
    assert "created: '2026-12-04T12:00:00Z'\n" in saved
    assert "colour: green\n" in saved
    assert "- Garden\n" in saved
    assert "status: published\n" in saved
    assert saved.endswith("---\nNew text\n")


def test_web_non_utf8_page_returns_friendly_422(tmp_path: Path) -> None:
    pages = tmp_path / "pages"
    pages.mkdir()
    (pages / "broken.md").write_bytes(b"\xff\xfe invalid utf-8")
    service = WikiService(
        FilesystemPageRepository(pages, tmp_path / "trash"), SystemClock()
    )
    app = create_app(service, "test-secret")
    app.config["WTF_CSRF_ENABLED"] = False
    client = app.test_client()

    for url in ["/page/broken", "/edit/broken", "/rename/broken", "/delete/broken"]:
        response = client.get(url)
        assert response.status_code == 422
        html = response.get_data(as_text=True)
        assert "Page cannot be opened" in html
        assert "not valid UTF-8" in html
        assert "Traceback" not in html
