import os
from pathlib import Path

import typer

from simplewiki.application.wiki_service import WikiService
from simplewiki.infrastructure.filesystem_repository import FilesystemPageRepository
from simplewiki.infrastructure.system_clock import SystemClock
from simplewiki.infrastructure.wiki_home import ensure_wiki_home, resolve_wiki_home
from simplewiki.presentation.cli.app import create_cli


def main() -> None:
    wiki_home = resolve_wiki_home(os.environ, Path.home())
    service = WikiService(FilesystemPageRepository(wiki_home / "pages"), SystemClock())

    def prepare_wiki() -> None:
        if ensure_wiki_home(wiki_home):
            typer.echo(f"Created a new wiki at {wiki_home}", err=True)

    create_cli(service, prepare_wiki=prepare_wiki)()
