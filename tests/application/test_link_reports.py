from conftest import FakeClock, FakePageRepository

from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.links import LinkStatus
from simplewiki.domain.page import WikiPage


def test_get_backlinks_finds_title_and_page_id_links(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Flowers", "", clock.time))
    repository.add(WikiPage.new("Garden", "See [[Flowers]].", clock.time))
    repository.add(
        WikiPage.new("Notes", "See [[flowers]] and [[Flowers]].", clock.time)
    )
    repository.add(WikiPage.new("Other", "See [[Missing]].", clock.time))

    backlinks = service.get_backlinks("flowers")
    assert [(page.title, str(page.page_id)) for page in backlinks] == [
        ("Garden", "garden"),
        ("Notes", "notes"),
    ]


def test_get_backlinks_finds_page_id_links(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    notes = WikiPage.new("Notes", "See [[nature/composting]].", clock.time)
    repository.add(notes)

    assert [page.page_id for page in service.get_backlinks("nature/composting")] == [
        notes.page_id
    ]


def test_get_backlinks_excludes_self_links(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Flowers", "See [[Flowers]].", clock.time))
    assert service.get_backlinks("flowers") == ()


def test_get_backlinks_sorted_by_title_then_page_id(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Flowers", "", clock.time))
    repository.add(WikiPage.new("beta", "[[Flowers]]", clock.time))
    repository.add(WikiPage.new("Alpha", "[[Flowers]]", clock.time))

    assert [page.title for page in service.get_backlinks("flowers")] == [
        "Alpha",
        "beta",
    ]


def test_get_backlinks_empty_when_nothing_links_to_page(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Flowers", "No links.", clock.time))
    assert service.get_backlinks("flowers") == ()


def test_find_dead_links_lists_dead_and_ambiguous_in_body_order(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))
    repository.add(
        WikiPage.new(
            "Notes", "See [[Composting]], [[Missing]] and [[Notes]].", clock.time
        )
    )
    repository.add(WikiPage.new("Flowers", "See [[Flowers]].", clock.time))

    entries = service.find_dead_links()
    assert len(entries) == 1
    assert entries[0].source.title == "Notes"
    assert [(link.target, link.status) for link in entries[0].links] == [
        ("Composting", LinkStatus.AMBIGUOUS),
        ("Missing", LinkStatus.DEAD),
    ]


def test_find_dead_links_includes_invalid_page_id_links(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Notes", "See [[CI/CD]].", clock.time))

    entries = service.find_dead_links()
    assert [(link.target, link.status) for link in entries[0].links] == [
        ("CI/CD", LinkStatus.DEAD)
    ]


def test_find_dead_links_empty_when_all_links_resolve(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Flowers", "", clock.time))
    repository.add(WikiPage.new("Notes", "See [[Flowers]].", clock.time))
    assert service.find_dead_links() == ()
