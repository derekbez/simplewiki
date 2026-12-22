import errno
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from simplewiki.application.dtos import (
    LoadedPage,
    PageListing,
    PageSummary,
    UnopenableFile,
)
from simplewiki.domain.exceptions import (
    DuplicatePageError,
    InvalidTitleError,
    PageNotFoundError,
)
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.domain.slug import generate_slug, is_valid_slug

from .page_file_format import page_to_text, read_extra_fields, read_page_text

_TOO_DEEP_SUGGESTION = (
    'Pages can only be one folder deep. Move it into "pages" or a section folder.'
)
_NOT_UTF8_SUGGESTION = (
    "The file is not valid UTF-8. Open it in a text editor and save it as UTF-8."
)


class FilesystemPageRepository:
    def __init__(self, pages_folder: Path, trash_folder: Path | None = None) -> None:
        self._pages_folder = pages_folder
        self._trash_folder = (
            trash_folder if trash_folder is not None else pages_folder.parent / "trash"
        )

    def _path(self, page_id: PageId) -> Path:
        folder = self._pages_folder
        if page_id.section is not None:
            folder = folder / page_id.section
        return folder / f"{page_id.slug}.md"

    def add(self, page: WikiPage) -> None:
        self._write_new(self._path(page.page_id), page_to_text(page), page.page_id)

    def get(self, page_id: PageId) -> LoadedPage:
        return self._read_page(self._path(page_id), page_id)

    def read_source(self, page_id: PageId) -> str:
        try:
            with self._path(page_id).open(encoding="utf-8", newline="") as file:
                return file.read()
        except FileNotFoundError:
            raise PageNotFoundError(page_id) from None

    def list_pages(self) -> PageListing:
        pages: list[PageSummary] = []
        unopenable: list[UnopenableFile] = []
        for path in self._iter_markdown_files():
            classified = self._classify_path(path)
            if isinstance(classified, UnopenableFile):
                unopenable.append(classified)
                continue
            try:
                loaded = self._read_page(path, classified)
            except UnicodeDecodeError:
                unopenable.append(self._not_utf8(path))
                continue
            pages.append(
                PageSummary(
                    loaded.page.page_id, loaded.page.meta.title, loaded.problems
                )
            )
        return PageListing(tuple(pages), tuple(unopenable))

    def search(self, text: str) -> tuple[PageSummary, ...]:
        needle = text.casefold()
        matches: list[PageSummary] = []
        for path in self._iter_markdown_files():
            classified = self._classify_path(path)
            if isinstance(classified, UnopenableFile):
                continue
            try:
                loaded = self._read_page(path, classified)
            except UnicodeDecodeError:
                continue
            page = loaded.page
            if needle in page.meta.title.casefold() or needle in page.body.casefold():
                matches.append(
                    PageSummary(page.page_id, page.meta.title, loaded.problems)
                )
        return tuple(matches)

    def update(self, page: WikiPage) -> None:
        existing_text = self.read_source(page.page_id)
        extra_fields = read_extra_fields(existing_text)
        self._replace_file(self._path(page.page_id), page_to_text(page, extra_fields))

    def move(self, old_id: PageId, page: WikiPage) -> None:
        old_path = self._path(old_id)
        new_path = self._path(page.page_id)
        existing_text = self.read_source(old_id)
        extra_fields = read_extra_fields(existing_text)
        text = page_to_text(page, extra_fields)
        if new_path == old_path:
            self._replace_file(old_path, text)
            return
        self._write_new(new_path, text, page.page_id)
        old_path.unlink()

    def move_to_trash(self, page_id: PageId, now: datetime) -> Path:
        source = self._path(page_id)
        if not os.path.lexists(source):
            raise PageNotFoundError(page_id)
        folder = self._trash_folder
        if page_id.section is not None:
            folder = folder / page_id.section
        folder.mkdir(parents=True, exist_ok=True)
        stamp = now.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
        attempt = 1
        while True:
            suffix = "" if attempt == 1 else f"-{attempt}"
            destination = folder / f"{page_id.slug}--{stamp}{suffix}.md"
            try:
                os.link(source, destination)
            except FileExistsError:
                attempt += 1
                continue
            except FileNotFoundError:
                raise PageNotFoundError(page_id) from None
            except OSError as error:
                if error.errno != errno.EXDEV:
                    raise
                if self._copy_without_overwrite(source, destination):
                    break
                attempt += 1
                continue
            else:
                break
        source.unlink()
        return destination

    def _read_page(self, path: Path, page_id: PageId) -> LoadedPage:
        try:
            with path.open(encoding="utf-8", newline="") as file:
                modified = datetime.fromtimestamp(os.fstat(file.fileno()).st_mtime, UTC)
                text = file.read()
        except FileNotFoundError:
            raise PageNotFoundError(page_id) from None
        return read_page_text(text, page_id, modified)

    def _not_utf8(self, path: Path) -> UnopenableFile:
        relative_text = "/".join(path.relative_to(self._pages_folder).parts)
        return UnopenableFile(relative_text, "not-utf8", _NOT_UTF8_SUGGESTION)

    def _iter_markdown_files(self) -> Iterator[Path]:
        if not self._pages_folder.is_dir():
            return
        stack = [self._pages_folder]
        while stack:
            folder = stack.pop()
            for entry in sorted(folder.iterdir(), key=lambda item: item.name):
                if entry.name.startswith((".", "_")):
                    continue
                if entry.is_dir():
                    stack.append(entry)
                elif entry.is_file() and entry.suffix == ".md":
                    yield entry

    def _classify_path(self, path: Path) -> PageId | UnopenableFile:
        relative = path.relative_to(self._pages_folder)
        parts = relative.parts
        relative_text = "/".join(parts)
        if len(parts) > 2:
            return UnopenableFile(relative_text, "too-deep", _TOO_DEEP_SUGGESTION)
        if len(parts) == 1:
            stem = parts[0].removesuffix(".md")
            if is_valid_slug(stem):
                return PageId(stem)
            return UnopenableFile(
                relative_text, "invalid-name", _suggest_rename(None, stem)
            )
        section, filename = parts
        stem = filename.removesuffix(".md")
        if is_valid_slug(section) and is_valid_slug(stem):
            return PageId(stem, section)
        return UnopenableFile(
            relative_text, "invalid-name", _suggest_rename(section, stem)
        )

    def _write_new(self, path: Path, text: str, page_id: PageId) -> None:
        if os.path.lexists(path):
            raise DuplicatePageError(page_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
            ) as file:
                temporary_path = Path(file.name)
                file.write(text)
            # Unlike os.replace, a hard link cannot overwrite a concurrent write.
            try:
                os.link(temporary_path, path)
            except FileExistsError:
                raise DuplicatePageError(page_id) from None
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def _replace_file(self, path: Path, text: str) -> None:
        temporary_path: Path | None = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
            ) as file:
                temporary_path = Path(file.name)
                file.write(text)
            os.replace(temporary_path, path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def _copy_without_overwrite(self, source: Path, destination: Path) -> bool:
        temporary_path: Path | None = None
        try:
            with NamedTemporaryFile(
                mode="wb", dir=destination.parent, delete=False
            ) as file:
                temporary_path = Path(file.name)
                file.write(source.read_bytes())
            try:
                os.link(temporary_path, destination)
            except FileExistsError:
                return False
            return True
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)


def _suggest_rename(section: str | None, stem: str) -> str:
    try:
        suggested_slug = generate_slug(stem)
        if section is None:
            return f'Rename it to "{suggested_slug}.md".'
        suggested_section = generate_slug(section)
        return f'Rename it to "{suggested_section}/{suggested_slug}.md".'
    except InvalidTitleError:
        return "Rename it using only the letters a-z, digits 0-9 and hyphens."
