import pytest
from conftest import FakeClock, FakePageRepository

from simplewiki.application.links import resolve_body_links
from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.exceptions import PageNotFoundError
from simplewiki.domain.links import LinkStatus, LinkTarget, WikiLink
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId


def test_resolve_body_links_uses_all_pages_and_skips_code() -> None:
    pages = (
        (PageId("flowers"), "Flowers"),
        (PageId("composting", "nature"), "Composting"),
    )
    results = resolve_body_links(
        "[[Flowers]] `[[Composting]]` [[Missing]]",
        PageId("notes"),
        pages,
    )
    assert [(result.target, result.status) for result in results] == [
        ("Flowers", LinkStatus.FOUND),
        ("Missing", LinkStatus.DEAD),
    ]
    assert results[0].page_id == PageId("flowers")


def test_resolve_body_links_accepts_a_generator_of_pages() -> None:
    results = resolve_body_links(
        "[[Flowers]]",
        PageId("notes"),
        ((page_id, title) for page_id, title in [(PageId("flowers"), "Flowers")]),
    )
    assert results[0].status == LinkStatus.FOUND


def test_service_resolve_links_reports_found_dead_ambiguous_and_self(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))
    repository.add(
        WikiPage.new(
            "Flowers",
            "See [[nature/composting]], [[Flowers]], [[Missing]].",
            clock.time,
        )
    )

    results = service.resolve_links("flowers")
    assert [(result.target, result.status) for result in results] == [
        ("nature/composting", LinkStatus.FOUND),
        ("Flowers", LinkStatus.SELF),
        ("Missing", LinkStatus.DEAD),
    ]


def test_service_resolve_links_uses_titles_from_list_pages(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Other", "[[Composting]]", clock.time, "projects"))
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))

    # The linking page is in "projects", so the projects copy wins.
    results = service.resolve_links("projects/other")
    assert results[0].page_id == PageId("composting", "projects")


def test_service_resolve_links_reports_missing_page(service: WikiService) -> None:
    with pytest.raises(PageNotFoundError):
        service.resolve_links("missing")


def test_service_resolve_links_ignores_ambiguous_title_with_no_unique_match(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))
    repository.add(WikiPage.new("Notes", "[[Composting]]", clock.time))

    assert service.resolve_links("notes")[0].status == LinkStatus.AMBIGUOUS


def test_link_target_exposes_link_details() -> None:
    link = WikiLink("nature/composting", "see it", True)
    target = LinkTarget(link, LinkStatus.FOUND, (PageId("composting", "nature"),))
    assert (target.target, target.label, target.is_page_id) == (
        "nature/composting",
        "see it",
        True,
    )
