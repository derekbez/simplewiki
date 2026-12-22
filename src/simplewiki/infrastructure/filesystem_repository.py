import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from simplewiki.domain.exceptions import DuplicatePageError, PageNotFoundError
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId

from .page_file_format import page_to_text, text_to_page


class FilesystemPageRepository:
    def __init__(self, pages_folder: Path) -> None:
        self._pages_folder = pages_folder

    def _path(self, page_id: PageId) -> Path:
        folder = self._pages_folder
        if page_id.section is not None:
            folder = folder / page_id.section
        return folder / f"{page_id.slug}.md"

    def add(self, page: WikiPage) -> None:
        path = self._path(page.page_id)
        if os.path.lexists(path):
            raise DuplicatePageError(page.page_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        text = page_to_text(page)
        temporary_path: Path | None = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
            ) as file:
                temporary_path = Path(file.name)
                file.write(text)
            # Unlike os.replace, a hard link cannot overwrite a concurrent add.
            try:
                os.link(temporary_path, path)
            except FileExistsError:
                raise DuplicatePageError(page.page_id) from None
        finally:
            if temporary_path is not None:
                temporary_path.unlink()

    def get(self, page_id: PageId) -> WikiPage:
        return text_to_page(self.read_source(page_id), page_id)

    def read_source(self, page_id: PageId) -> str:
        try:
            with self._path(page_id).open(encoding="utf-8", newline="") as file:
                return file.read()
        except FileNotFoundError:
            raise PageNotFoundError(page_id) from None
