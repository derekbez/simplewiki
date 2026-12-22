import os
import sys
from pathlib import Path

import typer

from simplewiki.application.wiki_service import WikiService
from simplewiki.infrastructure.filesystem_repository import FilesystemPageRepository
from simplewiki.infrastructure.system_clock import SystemClock
from simplewiki.infrastructure.wiki_home import ensure_wiki_home, resolve_wiki_home
from simplewiki.presentation.cli.app import create_cli
from simplewiki.presentation.cli.editor import (
    edit_text,
    find_editor_command,
    save_rescue_copy,
)


def main() -> None:
    wiki_home = resolve_wiki_home(os.environ, Path.home())
    service = WikiService(
        FilesystemPageRepository(wiki_home / "pages", wiki_home / "trash"),
        SystemClock(),
    )

    def prepare_wiki() -> None:
        if ensure_wiki_home(wiki_home):
            typer.echo(f"Created a new wiki at {wiki_home}", err=True)

    create_cli(
        service,
        wiki_home=wiki_home,
        prepare_wiki=prepare_wiki,
        find_editor=lambda: find_editor_command(os.environ, sys.platform == "win32"),
        run_editor=edit_text,
        rescue_copy=save_rescue_copy,
    )()
