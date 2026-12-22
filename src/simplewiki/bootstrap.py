import os
import secrets
import sys
from pathlib import Path
from typing import TYPE_CHECKING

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

if TYPE_CHECKING:
    from flask import Flask


def main() -> None:
    wiki_home = resolve_wiki_home(os.environ, Path.home())
    service = WikiService(
        FilesystemPageRepository(wiki_home / "pages", wiki_home / "trash"),
        SystemClock(),
    )

    def prepare_wiki() -> None:
        if ensure_wiki_home(wiki_home):
            typer.echo(f"Created a new wiki at {wiki_home}", err=True)

    def create_web_app() -> "Flask":
        # Imported here so that other commands start without loading Flask.
        from simplewiki.presentation.web.app import create_app

        # A new key on each start: forms opened before a restart must be reloaded.
        return create_app(service, secrets.token_hex(32))

    create_cli(
        service,
        wiki_home=wiki_home,
        prepare_wiki=prepare_wiki,
        find_editor=lambda: find_editor_command(os.environ, sys.platform == "win32"),
        run_editor=edit_text,
        rescue_copy=save_rescue_copy,
        create_web_app=create_web_app,
    )()
