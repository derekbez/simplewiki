import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Never

import typer

from simplewiki.application.dtos import SaveResult
from simplewiki.application.errors import EmptySearchError, PageChangedError
from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.exceptions import (
    DuplicatePageError,
    InvalidPageIdError,
    InvalidTitleError,
    PageNotFoundError,
)

from ..web.server import (
    PortInUseError,
    PortPermissionError,
    find_network_address,
    run_server,
)
from .editor import EditorError, edit_text, find_editor_command, save_rescue_copy

if TYPE_CHECKING:
    from flask import Flask

ServerRunner = Callable[["Flask", str, int, bool, Callable[[], None]], None]

_NO_EDITOR_MESSAGE = (
    "No text editor is set up. Set the EDITOR environment variable, for example:\n"
    '    PowerShell:  $env:EDITOR = "code --wait"\n'
    "    macOS/Linux: export EDITOR=nano"
)
_LAN_WARNING = (
    "WARNING: Anyone on your network can read and change this wiki. "
    "There is no password.\n"
    "Only use --lan on a network you trust, such as your home network.\n"
    "Never forward this port to the internet."
)


def create_cli(
    service: WikiService,
    *,
    wiki_home: Path | None = None,
    prepare_wiki: Callable[[], None] | None = None,
    set_home: Callable[[Path], None] | None = None,
    service_for_home: Callable[[Path], WikiService] | None = None,
    prepare_wiki_for_home: Callable[[Path], None] | None = None,
    find_editor: Callable[[], list[str] | None] | None = None,
    run_editor: Callable[[str, list[str]], str | None] | None = None,
    rescue_copy: Callable[[str], Path] | None = None,
    create_web_app: Callable[[], "Flask"] | None = None,
    create_web_app_for_home: Callable[[Path], "Flask"] | None = None,
    run_web_server: ServerRunner = run_server,
    find_lan_address: Callable[[], str | None] = find_network_address,
) -> typer.Typer:
    app = typer.Typer(no_args_is_help=True)
    resolve_editor = (
        find_editor
        if find_editor is not None
        else lambda: find_editor_command(os.environ, sys.platform == "win32")
    )
    open_editor = run_editor if run_editor is not None else edit_text
    save_rescue = rescue_copy if rescue_copy is not None else save_rescue_copy

    chosen_home: Path | None = None

    def _prepare() -> None:
        if chosen_home is not None:
            if prepare_wiki_for_home is not None:
                prepare_wiki_for_home(chosen_home)
            return
        if prepare_wiki is not None:
            prepare_wiki()

    def _active_service() -> WikiService:
        if chosen_home is not None:
            if service_for_home is None:
                _fail("The --home option is not configured.")
            return service_for_home(chosen_home)
        return service

    @app.callback()
    def cli(
        home: Annotated[
            str | None,
            typer.Option(
                "--home",
                help="Use this wiki folder for this run, instead of the "
                "default folder or the SIMPLEWIKI_HOME folder.",
            ),
        ] = None,
    ) -> None:
        """Keep personal notes in a local wiki."""
        nonlocal chosen_home
        chosen_home = None
        if home is not None:
            if not home.strip():
                _fail("The --home folder must not be empty.")
            chosen_home = Path(home).expanduser()

    @app.command()
    def add(
        title: Annotated[str, typer.Argument(help="The title of the new page.")],
        content: Annotated[str, typer.Option(help="The Markdown body.")] = "",
    ) -> None:
        """Create a page."""
        try:
            _prepare()
            page_id = _active_service().add_page(title, content)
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
            _prepare()
            active = _active_service()
            source = active.get_page_source(page_id)
            loaded = active.get_page(page_id)
        except (InvalidPageIdError, PageNotFoundError) as error:
            _fail(str(error))
        except UnicodeDecodeError:
            _fail(f'Could not read page "{page_id}": the file is not valid UTF-8.')
        except OSError as error:
            _fail(f"Could not read the page: {error}")
        # Binary output preserves the file's line endings on Windows.
        typer.echo(source.encode("utf-8"), nl=False)
        for problem in loaded.problems:
            typer.echo(f"Warning: {problem.message}", err=True)

    @app.command("list")
    def list_pages() -> None:
        """List all pages, with warnings for problem files."""
        try:
            _prepare()
            listing = _active_service().list_pages()
        except UnicodeDecodeError as error:
            _fail(f"Could not list pages: a file is not valid UTF-8 ({error}).")
        except OSError as error:
            _fail(f"Could not list pages: {error}")

        if not listing.pages and not listing.unopenable:
            typer.echo("No pages found.")
            return

        if not listing.pages:
            typer.echo("No pages found.")
        else:
            for page in listing.pages:
                typer.echo(f"{page.title}  ({page.page_id})")
                for problem in page.problems:
                    typer.echo(f"    Warning: {problem.message}")

        if listing.unopenable:
            typer.echo("")
            typer.echo("Files that cannot be opened:")
            for item in listing.unopenable:
                typer.echo(f"    {item.path}: {item.suggestion}")

        problem_count = sum(1 for page in listing.pages if page.problems)
        if problem_count == 1:
            typer.echo("")
            typer.echo(
                '1 page has problems. To fix it, run "wiki edit <page-id>" and save it.'
            )
        elif problem_count > 1:
            typer.echo("")
            typer.echo(
                f"{problem_count} pages have problems. "
                'To fix one, run "wiki edit <page-id>" and save it.'
            )

    @app.command()
    def search(
        query: Annotated[str, typer.Argument(help="Text to search for.")],
    ) -> None:
        """Find pages by title or body text."""
        try:
            _prepare()
            matches = _active_service().search_pages(query)
        except EmptySearchError as error:
            _fail(str(error))
        except UnicodeDecodeError as error:
            _fail(f"Could not search pages: a file is not valid UTF-8 ({error}).")
        except OSError as error:
            _fail(f"Could not search pages: {error}")

        if not matches:
            typer.echo(f'No pages match "{query.strip()}".')
            return
        for page in matches:
            typer.echo(f"{page.title}  ({page.page_id})")

    @app.command()
    def links(
        page_id: Annotated[
            str | None, typer.Argument(help="The ID of the page.")
        ] = None,
        dead: Annotated[
            bool,
            typer.Option(
                "--dead",
                help="List every dead or ambiguous link in the wiki.",
            ),
        ] = False,
    ) -> None:
        """Show a page's outgoing links and backlinks, or every dead link."""
        if dead and page_id is not None:
            _fail("Use either a page ID or --dead, not both.")
        if not dead and page_id is None:
            _fail("Give a page ID, or use --dead to list dead links.")
        try:
            _prepare()
            active = _active_service()
            if dead:
                entries = active.find_dead_links()
                if not entries:
                    typer.echo("No dead or ambiguous links.")
                    return
                typer.echo("Dead and ambiguous links:")
                for entry in entries:
                    typer.echo(f"  {entry.source.title} ({entry.source.page_id}):")
                    for result in entry.links:
                        typer.echo(f"    {_describe_link(result)}")
                return
            loaded = active.get_page(page_id or "")
            outgoing = active.resolve_links(str(loaded.page.page_id))
            backlinks = active.get_backlinks(str(loaded.page.page_id))
        except (InvalidPageIdError, PageNotFoundError) as error:
            _fail(str(error))
        except UnicodeDecodeError:
            _fail(f'Could not read page "{page_id}": the file is not valid UTF-8.')
        except OSError as error:
            _fail(f"Could not show links: {error}")

        typer.echo(f'Links from "{loaded.page.meta.title}" ({loaded.page.page_id}):')
        if not outgoing:
            typer.echo("  No outgoing links.")
        for result in outgoing:
            typer.echo(f"  {_describe_link(result)}")
        typer.echo(f'Backlinks to "{loaded.page.meta.title}" ({loaded.page.page_id}):')
        if not backlinks:
            typer.echo("  No backlinks.")
        for page in backlinks:
            typer.echo(f"  {page.title}  ({page.page_id})")

    @app.command()
    def home(
        new_home: Annotated[
            str | None,
            typer.Option(
                "--set",
                help="Save this folder as the wiki folder for future runs.",
            ),
        ] = None,
    ) -> None:
        """Show where the wiki folder is, or save a new wiki folder."""
        if new_home is not None:
            if not new_home.strip():
                _fail("The --set folder must not be empty.")
            if set_home is None:
                _fail("Setting the wiki folder is not configured.")
            target = Path(os.path.abspath(Path(new_home).expanduser()))
            try:
                set_home(target)
            except OSError as error:
                _fail(f"Could not set the wiki folder: {error}")
            typer.echo(f"Wiki folder set to {target}.")
            return
        effective_home = chosen_home if chosen_home is not None else wiki_home
        if effective_home is None:
            _fail("The wiki folder location is not configured.")
        typer.echo(os.path.abspath(effective_home))

    @app.command()
    def edit(
        page_id: Annotated[str, typer.Argument(help="The ID of the page to edit.")],
    ) -> None:
        """Edit a page's body in your text editor."""
        try:
            _prepare()
            active = _active_service()
            loaded = active.get_page(page_id)
        except (InvalidPageIdError, PageNotFoundError) as error:
            _fail(str(error))
        except UnicodeDecodeError:
            _fail(f'Could not read page "{page_id}": the file is not valid UTF-8.')
        except OSError as error:
            _fail(f"Could not read the page: {error}")

        try:
            command = resolve_editor()
        except EditorError as error:
            _fail(str(error))
        if command is None:
            _fail(_NO_EDITOR_MESSAGE)

        try:
            edited = open_editor(loaded.page.body, command)
        except (EditorError, OSError) as error:
            _fail(str(error))
        if edited is None:
            _fail("The editor closed with an error, so the page was not changed.")

        try:
            result = active.update_page(
                str(loaded.page.page_id), edited, loaded.page.meta.updated
            )
        except PageChangedError:
            rescue_path = save_rescue(edited)
            _fail(
                "The page was changed by something else while you were editing, "
                f"so your changes were not saved. Your text is in {rescue_path}."
            )
        except (PageNotFoundError, OSError) as error:
            rescue_path = save_rescue(edited)
            _fail(f"Could not save the page: {error}. Your text is in {rescue_path}.")

        if result is SaveResult.UNCHANGED:
            typer.echo("No changes made.")
        else:
            typer.echo(f'Saved "{loaded.page.meta.title}" ({loaded.page.page_id}).')

    @app.command()
    def rename(
        page_id: Annotated[str, typer.Argument(help="The ID of the page to rename.")],
        new_title: Annotated[str, typer.Argument(help="The new title for the page.")],
    ) -> None:
        """Change a page's title, slug and filename."""
        try:
            _prepare()
            active = _active_service()
            loaded = active.get_page(page_id)
            new_id = active.rename_page(str(loaded.page.page_id), new_title)
        except (
            InvalidPageIdError,
            InvalidTitleError,
            DuplicatePageError,
            PageNotFoundError,
        ) as error:
            _fail(str(error))
        except UnicodeDecodeError:
            _fail(f'Could not read page "{page_id}": the file is not valid UTF-8.')
        except OSError as error:
            _fail(f"Could not rename the page: {error}")

        typer.echo(
            f'Renamed "{loaded.page.meta.title}" ({loaded.page.page_id}) '
            f'to "{new_title.strip()}" ({new_id}).'
        )

    @app.command()
    def delete(
        page_id: Annotated[str, typer.Argument(help="The ID of the page to delete.")],
        yes: Annotated[
            bool,
            typer.Option("--yes", help="Move the page to the trash without asking."),
        ] = False,
    ) -> None:
        """Move a page to the trash folder."""
        try:
            _prepare()
            active = _active_service()
            loaded = active.get_page(page_id)
        except (InvalidPageIdError, PageNotFoundError) as error:
            _fail(str(error))
        except UnicodeDecodeError:
            _fail(f'Could not read page "{page_id}": the file is not valid UTF-8.')
        except OSError as error:
            _fail(f"Could not read the page: {error}")

        if not yes:
            typer.echo(
                f'Move "{loaded.page.meta.title}" ({loaded.page.page_id}) '
                "to the trash? [y/N] ",
                nl=False,
            )
            answer = sys.stdin.readline().strip().casefold()
            if answer not in {"y", "yes"}:
                typer.echo("Nothing was deleted.")
                return

        try:
            trash_path = active.delete_page(str(loaded.page.page_id))
        except PageNotFoundError as error:
            _fail(str(error))
        except OSError as error:
            _fail(f"Could not delete the page: {error}")

        typer.echo(
            f'Moved "{loaded.page.meta.title}" ({loaded.page.page_id}) '
            f"to {trash_path}. To restore it, move the file back into the pages folder."
        )

    @app.command()
    def serve(
        lan: Annotated[
            bool,
            typer.Option(
                "--lan", help="Let other devices on your network use the wiki."
            ),
        ] = False,
        port: Annotated[
            int, typer.Option(min=1, max=65535, help="The port to listen on.")
        ] = 5000,
        no_browser: Annotated[
            bool,
            typer.Option("--no-browser", help="Do not open a web browser."),
        ] = False,
    ) -> None:
        """Start the web interface."""
        if chosen_home is not None:
            if create_web_app_for_home is None:
                _fail("The --home option is not configured.")
        elif create_web_app is None:
            _fail("The web interface is not configured.")
        try:
            _prepare()
        except OSError as error:
            _fail(f"Could not open the wiki folder: {error}")

        host = "0.0.0.0" if lan else "127.0.0.1"

        def announce() -> None:
            lines = [
                "SimpleWiki is running.",
                "",
                f"    On this computer: http://127.0.0.1:{port}",
            ]
            if lan:
                address = find_lan_address()
                where = f"http://{address}:{port}" if address else "address not found"
                lines += [f"    On your network:  {where}", "", _LAN_WARNING]
            lines += ["", "Press Ctrl+C to stop the server."]
            typer.echo("\n".join(lines))

        try:
            if chosen_home is not None and create_web_app_for_home is not None:
                web_app = create_web_app_for_home(chosen_home)
            elif create_web_app is not None:
                web_app = create_web_app()
            else:
                _fail("The web interface is not configured.")
            run_web_server(web_app, host, port, not no_browser, announce)
        except PortInUseError:
            if port < 65535:
                _fail(
                    f"Port {port} is already in use. Try: wiki serve --port {port + 1}"
                )
            _fail(
                f"Port {port} is already in use. "
                "Try another port, for example: wiki serve --port 5000"
            )
        except PortPermissionError:
            _fail(
                f"Permission denied for port {port}. "
                "Try a port above 1023, for example: wiki serve --port 5000"
            )
        except OSError as error:
            _fail(f"Could not start the server on port {port}: {error}")
        except KeyboardInterrupt:
            pass
        typer.echo("Server stopped.")

    return app


def _describe_link(result: Any) -> str:
    """Show one resolved link, for example ``[[Flowers]] -> (self)``."""
    text = f"[[{result.target}"
    if result.label:
        text += f"|{result.label}"
    text += "]]"
    status = result.status.value
    if status == "self":
        return f"{text} -> (self)"
    if status == "found" and result.page_id is not None:
        return f"{text} -> found ({result.page_id})"
    if status == "ambiguous":
        choices = ", ".join(str(page_id) for page_id in result.page_ids)
        return f"{text} -> ambiguous ({choices})"
    return f"{text} -> dead"


def _fail(message: str) -> Never:
    typer.echo(message, err=True)
    raise typer.Exit(1)
