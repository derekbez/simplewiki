from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId

from .ports import Clock, PageRepository


class WikiService:
    def __init__(self, repository: PageRepository, clock: Clock) -> None:
        self._repository = repository
        self._clock = clock

    def add_page(self, title: str, content: str = "") -> PageId:
        page = WikiPage.new(title, content, self._clock.now())
        self._repository.add(page)
        return page.page_id

    def get_page_source(self, page_id: str) -> str:
        return self._repository.read_source(PageId.parse(page_id))
