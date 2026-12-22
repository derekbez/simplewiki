from collections.abc import Callable
from typing import Annotated, Never

import typer

from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.exceptions import (
    DuplicatePageError,
    InvalidPageIdError,
    InvalidTitleError,
    PageNotFoundError,
)


def create_cli(
    service: WikiService, *, prepare_wiki: Callable[[], None] | None = None
) -> typer.Typer:
    app = typer.Typer(no_args_is_help=True)

    @app.callback()
    def cli() -> None:
        """Keep personal notes in a local wiki."""

    @app.command()
    def add(
        title: Annotated[str, typer.Argument(help="The title of the new page.")],
        content: Annotated[str, typer.Option(help="The Markdown body.")] = "",
    ) -> None:
        """Create a page."""
        try:
            if prepare_wiki is not None:
                prepare_wiki()
            page_id = service.add_page(title, content)
        except (InvalidTitleError, DuplicatePageError) as error:
            _fail(str(error))
        except OSError as error:
            _fail(f"Could not add the page: {error}")
        typer.echo(f'Added "{title.strip()}" ({page_id}).')

    @app.command()
    def view(
        page_id: Annotated[str, typer.Argument(help="The ID of the page.")],
    ) -> None:
        """Print the complete source of a page."""
        try:
            if prepare_wiki is not None:
                prepare_wiki()
            source = service.get_page_source(page_id)
        except (InvalidPageIdError, PageNotFoundError) as error:
            _fail(str(error))
        except UnicodeDecodeError:
            _fail(f'Could not read page "{page_id}": the file is not valid UTF-8.')
        except OSError as error:
            _fail(f"Could not read the page: {error}")
        # Binary output preserves the file's line endings on Windows.
        typer.echo(source.encode("utf-8"), nl=False)

    return app


def _fail(message: str) -> Never:
    typer.echo(message, err=True)
    raise typer.Exit(1)
