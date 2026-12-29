import logging
import re
from datetime import timedelta

import pytest
from conftest import FakeClock, FakePageRepository
from flask import Flask
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from simplewiki.application.dtos import PageProblem, UnopenableFile
from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.presentation.web.app import create_app
from simplewiki.presentation.web.routes import CONFLICT_MESSAGE


@pytest.fixture
def app(service: WikiService) -> Flask:
    app = create_app(service, "test-secret")
    app.config["WTF_CSRF_ENABLED"] = False
    return app


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def csrf_client(service: WikiService) -> FlaskClient:
    return create_app(service, "test-secret").test_client()


def text(response: TestResponse) -> str:
    return response.get_data(as_text=True)


def nav(html: str) -> str:
    match = re.search(r'<nav id="pages".*?</nav>', html, re.DOTALL)
    assert match is not None
    return match.group(0)


def csrf_token(client: FlaskClient, url: str) -> str:
    match = re.search(r'name="csrf_token" value="([^"]+)"', text(client.get(url)))
    assert match is not None
    return match.group(1)


def add_problem_page(repository: FakePageRepository, clock: FakeClock) -> PageId:
    page = WikiPage.new("Broken", "Text", clock.time)
    repository.add(page)
    repository.set_problems(page.page_id, (PageProblem("no-frontmatter"),))
    return page.page_id


# Slice 3.1: the app and the home page


def test_home_lists_pages_in_the_standard_order(
    client: FlaskClient, service: WikiService
) -> None:
    for title in ["beta", "Alpha", "gamma"]:
        service.add_page(title)
    html = text(client.get("/"))
    content = html.split('<nav id="pages"')[0]
    titles = re.findall(r'href="/page/[^"]+">([^<]+)</a>', content)
    assert titles == [page.title for page in service.list_pages().pages]
    assert titles == ["Alpha", "beta", "gamma"]


def test_home_shows_welcome_message_when_wiki_is_empty(client: FlaskClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Your wiki has no pages yet" in text(response)
    assert 'href="/new"' in text(response)


def test_home_lists_files_that_cannot_be_opened(
    client: FlaskClient, repository: FakePageRepository
) -> None:
    repository.unopenable.append(
        UnopenableFile("My Notes.md", "invalid-name", "Rename to my-notes.md")
    )
    html = text(client.get("/"))
    assert "Files that cannot be opened" in html
    assert "My Notes.md" in html
    assert "Rename to my-notes.md" in html


# Slice 3.3: layout and navigation


@pytest.mark.parametrize(
    "url", ["/", "/page/notes", "/new", "/edit/notes", "/search?q=x", "/missing"]
)
def test_navigation_panel_appears_on_every_page(
    client: FlaskClient, service: WikiService, url: str
) -> None:
    service.add_page("Notes")
    panel = nav(text(client.get(url)))
    assert '<a href="/page/notes"' in panel
    assert ">Notes</a>" in panel


def test_navigation_marks_problem_pages_and_the_current_page(
    client: FlaskClient,
    service: WikiService,
    repository: FakePageRepository,
    clock: FakeClock,
) -> None:
    service.add_page("Notes")
    add_problem_page(repository, clock)
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    panel = nav(text(client.get("/page/notes")))
    assert re.search(r"Broken</a>\s*<span[^>]*>\(needs fixing\)", panel)
    assert re.search(r'href="/page/notes"\s*aria-current="page"', panel)
    assert 'href="/page/nature/composting"' in panel
    assert panel.count("(needs fixing)") == 1
    assert panel.count('aria-current="page"') == 1


# Slice 3.4: Reader Mode


def test_page_renders_markdown_and_metadata(
    client: FlaskClient, service: WikiService, clock: FakeClock
) -> None:
    body = "# Heading\n\n- one\n- two\n"
    service.add_page("Notes", body, tags=["Garden"])
    created = clock.time
    clock.time += timedelta(hours=1, minutes=5)
    service.update_page("notes", body, created, author="Sam", summary="About notes")
    html = text(client.get("/page/notes"))
    assert "<h1>Heading</h1>" in html
    assert "<li>one</li>" in html
    assert "<dd>Garden</dd>" in html
    assert "<dd>About notes</dd>" in html
    assert "<dd>Sam</dd>" in html
    assert "<dd>Draft</dd>" in html
    assert "<dd>4 Dec 2026, 12:00 UTC</dd>" in html
    assert "<dd>4 Dec 2026, 13:05 UTC</dd>" in html
    for url in ["/edit/notes", "/rename/notes", "/delete/notes"]:
        assert f'href="{url}"' in html


def test_page_renders_markdown_table(client: FlaskClient, service: WikiService) -> None:
    body = (
        "| Provider | Model | Total parameters | Active parameters | Relative tier |\n"
        "|---|---|---:|---:|---|\n"
        "| **DeepSeek** | V4 Pro | 1.6T | 49B | XL |\n"
        "|  | V4.1 Flash | Not verified | Not verified | Medium |\n"
    )
    service.add_page("Notes", body)
    html = text(client.get("/page/notes"))
    assert "<table>" in html
    assert "<th>Provider</th>" in html
    assert '<th style="text-align:right">Total parameters</th>' in html
    assert "<td><strong>DeepSeek</strong></td>" in html
    assert '<td style="text-align:right">1.6T</td>' in html
    assert "<td></td>" in html
    assert "<td>V4.1 Flash</td>" in html
    assert "| Provider |" not in html


def test_page_table_escapes_raw_html(client: FlaskClient, service: WikiService) -> None:
    service.add_page("Notes", "| A |\n|---|\n| <script>alert(1)</script> |\n")
    html = text(client.get("/page/notes"))
    assert "<table>" in html
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_page_escapes_raw_html(client: FlaskClient, service: WikiService) -> None:
    service.add_page("Notes", "Hello <script>alert(1)</script>")
    html = text(client.get("/page/notes"))
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_page_does_not_render_javascript_links(
    client: FlaskClient, service: WikiService
) -> None:
    service.add_page("Notes", "[click me](javascript:alert(1))")
    html = text(client.get("/page/notes"))
    assert "click me" in html
    assert 'href="javascript:' not in html.lower()


@pytest.mark.parametrize(
    ("url", "location"),
    [
        ("/page/Notes", "/page/notes"),
        ("/page/Nature/Composting", "/page/nature/composting"),
    ],
)
def test_page_address_in_mixed_case_redirects(
    client: FlaskClient,
    service: WikiService,
    repository: FakePageRepository,
    clock: FakeClock,
    url: str,
    location: str,
) -> None:
    service.add_page("Notes")
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    response = client.get(url)
    assert response.status_code == 302
    assert response.location == location


@pytest.mark.parametrize("url", ["/page/missing", "/page/Bad Id!", "/page/a/b/c"])
def test_unknown_or_invalid_page_returns_friendly_404(
    client: FlaskClient, url: str
) -> None:
    response = client.get(url)
    assert response.status_code == 404
    assert "Page not found" in text(response)
    assert 'name="q"' in text(response)
    assert 'href="/"' in text(response)


def test_problem_page_shows_warnings_and_edit_link(
    client: FlaskClient, repository: FakePageRepository, clock: FakeClock
) -> None:
    add_problem_page(repository, clock)
    html = text(client.get("/page/broken"))
    assert "This page has no frontmatter, so default values are shown." in html
    assert '<a href="/edit/broken">Edit to fix</a>' in html


# Slice 3.5: search


def test_search_shows_results_in_the_same_order_as_the_service(
    client: FlaskClient, service: WikiService
) -> None:
    service.add_page("Zebra notes")
    service.add_page("apple notes")
    service.add_page("Other", "about notes")
    service.add_page("Unrelated")
    html = text(client.get("/search?q=NOTES"))
    content = html.split('<nav id="pages"')[0]
    titles = re.findall(r'href="/page/[^"]+">([^<]+)</a>', content)
    assert titles == [page.title for page in service.search_pages("NOTES")]
    assert titles == ["apple notes", "Other", "Zebra notes"]
    assert 'name="q" value="NOTES"' in html


def test_search_without_results(client: FlaskClient, service: WikiService) -> None:
    service.add_page("Notes")
    response = client.get("/search?q=+missing+")
    assert response.status_code == 200
    assert "No pages match &#34;missing&#34;." in text(response)


@pytest.mark.parametrize("url", ["/search", "/search?q=", "/search?q=+++"])
def test_empty_search_returns_400(client: FlaskClient, url: str) -> None:
    response = client.get(url)
    assert response.status_code == 400
    assert "Type some text to search for." in text(response)


# Slice 3.6: add a page


def test_add_page_with_tags(
    client: FlaskClient, repository: FakePageRepository
) -> None:
    response = client.post(
        "/new",
        data={
            "title": " Flowers and Trees ",
            "body": "Line one\r\nLine two",
            "tags": "Garden, garden, ,Trees",
        },
    )
    assert response.status_code == 303
    assert response.location == "/page/flowers-and-trees"
    page = repository.get(PageId("flowers-and-trees")).page
    assert page.meta.title == "Flowers and Trees"
    assert page.body == "Line one\nLine two"
    assert page.meta.tags == ("Garden", "Trees")
    followed = client.get(response.location)
    assert "Added &#34;Flowers and Trees&#34;." in text(followed)


def test_add_page_with_invalid_title_keeps_input(
    client: FlaskClient, service: WikiService
) -> None:
    response = client.post("/new", data={"title": "!!!", "body": "My text"})
    assert response.status_code == 400
    html = text(response)
    assert (
        "The title &#34;!!!&#34; cannot be used: "
        "it must contain at least one letter a-z or digit 0-9." in html
    )
    assert "My text</textarea>" in html
    assert service.list_pages().pages == ()


def test_add_page_without_title_is_refused(
    client: FlaskClient, service: WikiService
) -> None:
    response = client.post("/new", data={"body": "My text"})
    assert response.status_code == 400
    html = text(response)
    assert (
        "The title &#34;&#34; cannot be used: "
        "it must contain at least one letter a-z or digit 0-9." in html
    )
    assert "My text</textarea>" in html
    assert service.list_pages().pages == ()


def test_add_duplicate_page_leaves_original_unchanged(
    client: FlaskClient, service: WikiService, repository: FakePageRepository
) -> None:
    page_id = service.add_page("Notes", "Original")
    original = repository.get(page_id)
    response = client.post("/new", data={"title": "NOTES", "body": "Replacement"})
    assert response.status_code == 409
    assert (
        "A page with the ID &#34;notes&#34; already exists. Choose a different title."
        in text(response)
    )
    assert "Replacement</textarea>" in text(response)
    assert repository.get(page_id) == original


def test_add_page_without_csrf_token_creates_nothing(
    csrf_client: FlaskClient, service: WikiService
) -> None:
    response = csrf_client.post("/new", data={"title": "Notes"})
    assert response.status_code == 400
    assert "This form has expired. Go back, reload the page and try again." in text(
        response
    )
    assert service.list_pages().pages == ()


def test_add_page_with_csrf_token(
    csrf_client: FlaskClient, service: WikiService
) -> None:
    token = csrf_token(csrf_client, "/new")
    response = csrf_client.post("/new", data={"title": "Notes", "csrf_token": token})
    assert response.status_code == 303
    assert [page.title for page in service.list_pages().pages] == ["Notes"]


# Slice 3.7: edit a page


def edit_form(client: FlaskClient, page_id: str) -> dict[str, str]:
    html = text(client.get(f"/edit/{page_id}"))
    expected = re.search(r'name="expected_updated" type="hidden" value="([^"]+)"', html)
    assert expected is not None
    return {"expected_updated": expected.group(1)}


def test_edit_form_is_filled_in(client: FlaskClient, service: WikiService) -> None:
    service.add_page("Notes", "My text", tags=["Garden", "Trees"])
    html = text(client.get("/edit/notes"))
    assert "My text</textarea>" in html
    assert 'value="Garden, Trees"' in html
    assert '<option selected value="draft">' in html
    assert 'value="2026-12-04T12:00:00+00:00"' in html


def test_edit_changes_every_field_and_keeps_the_rest(
    client: FlaskClient,
    service: WikiService,
    repository: FakePageRepository,
    clock: FakeClock,
) -> None:
    page_id = service.add_page("Notes", "Old text", tags=["Old"])
    created = clock.time
    form = edit_form(client, "notes")
    clock.time += timedelta(hours=1)

    response = client.post(
        "/edit/notes",
        data={
            **form,
            "body": "New text\r\n",
            "tags": "Garden, Trees",
            "summary": "  About notes ",
            "author": " Sam ",
            "status": "published",
        },
    )
    assert response.status_code == 303
    assert response.location == "/page/notes"
    assert "Saved." in text(client.get(response.location))
    page = repository.get(page_id).page
    assert page.body == "New text\n"
    meta = page.meta
    assert (meta.tags, meta.summary, meta.author, meta.status) == (
        ("Garden", "Trees"),
        "About notes",
        "Sam",
        "published",
    )
    assert (meta.title, meta.created, meta.updated) == ("Notes", created, clock.time)


def test_edit_without_changes_does_not_save(
    client: FlaskClient,
    service: WikiService,
    repository: FakePageRepository,
    clock: FakeClock,
) -> None:
    page_id = service.add_page("Notes", "Line one\nLine two", tags=["Garden"])
    form = edit_form(client, "notes")
    clock.time += timedelta(hours=1)
    response = client.post(
        "/edit/notes",
        data={
            **form,
            "body": "Line one\r\nLine two",
            "tags": "Garden",
            "summary": "",
            "author": "",
            "status": "draft",
        },
    )
    assert response.status_code == 303
    assert "No changes made." in text(client.get(response.location))
    assert repository.get(page_id).page.meta.updated != clock.time


def test_edit_conflict_keeps_users_text_and_changes_nothing(
    client: FlaskClient,
    service: WikiService,
    repository: FakePageRepository,
    clock: FakeClock,
) -> None:
    page_id = service.add_page("Notes", "Original")
    form = edit_form(client, "notes")
    clock.time += timedelta(minutes=5)
    repository.update(repository.get(page_id).page.with_body("Other tab", clock.time))
    other_tab = repository.get(page_id)

    response = client.post(
        "/edit/notes", data={**form, "body": "My edit", "status": "draft"}
    )
    assert response.status_code == 409
    html = text(response)
    assert CONFLICT_MESSAGE in html
    assert "My edit</textarea>" in html
    assert repository.get(page_id) == other_tab


def test_edit_repairs_problem_page(
    client: FlaskClient, repository: FakePageRepository, clock: FakeClock
) -> None:
    page_id = add_problem_page(repository, clock)
    html = text(client.get("/edit/broken"))
    assert "This page has no frontmatter, so default values are shown." in html
    assert "Saving this page will fix these problems." in html

    form = edit_form(client, "broken")
    response = client.post(
        "/edit/broken", data={**form, "body": "Text", "status": "draft"}
    )
    assert response.status_code == 303
    assert repository.get(page_id).problems == ()


def test_edit_rejects_unknown_status(
    client: FlaskClient, service: WikiService, repository: FakePageRepository
) -> None:
    page_id = service.add_page("Notes")
    original = repository.get(page_id)
    form = edit_form(client, "notes")
    response = client.post("/edit/notes", data={**form, "status": "secret"})
    assert response.status_code == 400
    assert repository.get(page_id) == original


@pytest.mark.parametrize("method", ["get", "post"])
def test_edit_unknown_page_returns_404(client: FlaskClient, method: str) -> None:
    response = getattr(client, method)("/edit/missing")
    assert response.status_code == 404


def test_edit_requires_csrf_token(
    csrf_client: FlaskClient, service: WikiService, repository: FakePageRepository
) -> None:
    page_id = service.add_page("Notes", "Original")
    form = edit_form(csrf_client, "notes")
    response = csrf_client.post(
        "/edit/notes", data={**form, "body": "Changed", "status": "draft"}
    )
    assert response.status_code == 400
    assert repository.get(page_id).page.body == "Original"


# Slice 3.8: rename and delete


def test_rename_page(
    client: FlaskClient, service: WikiService, repository: FakePageRepository
) -> None:
    service.add_page("Notes")
    assert 'value="Notes"' in text(client.get("/rename/notes"))
    response = client.post("/rename/notes", data={"title": "Garden Notes"})
    assert response.status_code == 303
    assert response.location == "/page/garden-notes"
    assert "Renamed &#34;Notes&#34; to &#34;Garden Notes&#34;." in text(
        client.get(response.location)
    )
    assert repository.get(PageId("garden-notes")).page.meta.title == "Garden Notes"


def test_rename_to_existing_page_leaves_both_unchanged(
    client: FlaskClient, service: WikiService, repository: FakePageRepository
) -> None:
    first = service.add_page("Notes")
    second = service.add_page("Garden")
    before = (repository.get(first), repository.get(second))
    response = client.post("/rename/notes", data={"title": "GARDEN"})
    assert response.status_code == 409
    assert "A page with the ID &#34;garden&#34; already exists." in text(response)
    assert (repository.get(first), repository.get(second)) == before


@pytest.mark.parametrize("bad_title", ["", "!!!"])
def test_rename_with_invalid_title_shows_error(
    client: FlaskClient, service: WikiService, bad_title: str
) -> None:
    service.add_page("Notes")
    response = client.post("/rename/notes", data={"title": bad_title})
    assert response.status_code == 400
    assert f"The title &#34;{bad_title}&#34; cannot be used" in text(response)


def test_delete_asks_first_and_get_never_deletes(
    client: FlaskClient, service: WikiService, repository: FakePageRepository
) -> None:
    service.add_page("Notes")
    response = client.get("/delete/notes")
    assert response.status_code == 200
    html = text(response)
    assert "Move “Notes” to the trash?" in html
    assert 'action="/delete/notes"' in html
    assert 'href="/page/notes">Cancel' in html
    assert repository.trashed == {}


def test_delete_moves_page_to_trash(
    client: FlaskClient, service: WikiService, repository: FakePageRepository
) -> None:
    service.add_page("Notes")
    response = client.post("/delete/notes")
    assert response.status_code == 303
    assert response.location == "/"
    assert list(repository.trashed) != []
    assert service.list_pages().pages == ()
    assert "Moved &#34;Notes&#34; to the trash." in text(client.get("/"))


def test_delete_unknown_page_returns_404(client: FlaskClient) -> None:
    assert client.post("/delete/missing").status_code == 404


@pytest.mark.parametrize(
    ("url", "data"), [("/rename/notes", {"title": "Other"}), ("/delete/notes", {})]
)
def test_rename_and_delete_require_csrf_token(
    csrf_client: FlaskClient,
    service: WikiService,
    repository: FakePageRepository,
    url: str,
    data: dict[str, str],
) -> None:
    page_id = service.add_page("Notes")
    original = repository.get(page_id)
    response = csrf_client.post(url, data=data)
    assert response.status_code == 400
    assert repository.get(page_id) == original


# Slice 3.9: error pages


def test_bad_request_shows_non_csrf_400_page(
    client: FlaskClient, service: WikiService
) -> None:
    service.add_page("Notes")
    response = client.post(
        "/edit/notes",
        data={
            "expected_updated": "not-a-timestamp",
            "body": "Changed",
            "status": "draft",
        },
    )
    assert response.status_code == 400
    html = text(response)
    assert "Bad request" in html
    assert "That request could not be understood." in html
    assert "This form has expired" not in html


def test_unknown_address_returns_friendly_404(client: FlaskClient) -> None:
    response = client.get("/no/such/address")
    assert response.status_code == 404
    assert "Page not found" in text(response)


def test_too_large_submission_returns_413(
    client: FlaskClient, service: WikiService
) -> None:
    response = client.post(
        "/new", data={"title": "Big", "body": "x" * (1024 * 1024 + 1)}
    )
    assert response.status_code == 413
    assert "That submission is too large." in text(response)
    assert service.list_pages().pages == ()


# Slice 4.3: wiki links in Reader Mode


def test_page_renders_found_and_dead_wiki_links(
    client: FlaskClient, service: WikiService
) -> None:
    service.add_page("Flowers")
    service.add_page("Notes", "See [[Flowers]] and [[Missing Page]].")
    html = text(client.get("/page/notes"))
    assert '<a href="/page/flowers">Flowers</a>' in html
    assert (
        '<a class="dead-link" href="/new?title=Missing+Page">Missing Page</a>' in html
    )


def test_page_renders_ambiguous_wiki_link_choices(
    client: FlaskClient, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))
    repository.add(WikiPage.new("Notes", "See [[Composting]].", clock.time))
    html = text(client.get("/page/notes"))
    assert '<details class="ambiguous-link">' in html
    assert '<a href="/page/nature/composting">Composting</a>' in html
    assert '<a href="/page/projects/composting">composting</a>' in html


def test_page_renders_self_wiki_link_as_plain_text(
    client: FlaskClient, service: WikiService
) -> None:
    service.add_page("Flowers", "See [[Flowers|this page]].")
    html = text(client.get("/page/flowers"))
    assert "this page" in html
    assert '<a href="/page/flowers">this page</a>' not in html


def test_new_page_prefills_title_from_query_parameter(client: FlaskClient) -> None:
    html = text(client.get("/new?title=Missing+Page"))
    assert 'name="title"' in html
    assert 'value="Missing Page"' in html


def test_new_page_without_title_parameter_starts_blank(client: FlaskClient) -> None:
    html = text(client.get("/new"))
    assert 'name="title"' in html
    assert 'value=""' in html


# Slice 4.4: backlinks


def test_page_shows_backlinks(client: FlaskClient, service: WikiService) -> None:
    service.add_page("Flowers")
    service.add_page("Garden", "See [[Flowers]].")
    service.add_page("Notes", "See [[flowers]].")
    html = text(client.get("/page/flowers"))
    assert "<h2>Backlinks</h2>" in html
    assert '<a href="/page/garden">Garden</a>' in html
    assert '<a href="/page/notes">Notes</a>' in html


def test_page_shows_no_backlinks_message(
    client: FlaskClient, service: WikiService
) -> None:
    service.add_page("Flowers", "See [[Flowers]].")
    html = text(client.get("/page/flowers"))
    assert "<h2>Backlinks</h2>" in html
    assert "No pages link to this page." in html


# Slice 4.5: dead link report


def test_dead_links_page_lists_dead_and_ambiguous(
    client: FlaskClient, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))
    repository.add(
        WikiPage.new(
            "Notes", "See [[Composting]], [[Missing]] and [[Notes]].", clock.time
        )
    )
    response = client.get("/links/dead")
    assert response.status_code == 200
    html = text(response)
    assert "<h2>" in html and "Notes" in html
    assert "[[Composting]]" in html
    assert "(ambiguous)" in html
    assert '<a href="/page/nature/composting">nature/composting</a>' in html
    assert "[[Missing]]" in html
    assert "(dead)" in html
    assert 'href="/new?title=Missing"' in html
    assert "[[Notes]]" not in html


def test_dead_links_page_empty_wiki(client: FlaskClient) -> None:
    html = text(client.get("/links/dead"))
    assert "There are no dead or ambiguous links." in html


def test_dead_links_linked_from_header_and_home(
    client: FlaskClient, service: WikiService
) -> None:
    service.add_page("Notes")
    assert 'href="/links/dead"' in text(client.get("/"))
    assert 'href="/links/dead"' in text(client.get("/page/notes"))
    assert "Dead links" in text(client.get("/page/notes"))
    assert "Dead and ambiguous links" in text(client.get("/"))


def test_unexpected_error_shows_friendly_500_and_logs_details(
    client: FlaskClient,
    service: WikiService,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def fail() -> None:
        raise RuntimeError("secret detail")

    monkeypatch.setattr(service, "list_pages", fail)
    with caplog.at_level(logging.ERROR):
        response = client.get("/")
    assert response.status_code == 500
    html = text(response)
    assert "Something went wrong. The details have been written to the terminal" in html
    assert "Traceback" not in html
    assert "secret detail" not in html
    assert "secret detail" in caplog.text
