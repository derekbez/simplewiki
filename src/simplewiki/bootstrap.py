import os
import secrets
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import typer

from simplewiki.application.wiki_service import WikiService
from simplewiki.infrastructure.filesystem_repository import FilesystemPageRepository
from simplewiki.infrastructure.system_clock import SystemClock
from simplewiki.infrastructure.wiki_home import (
    ensure_wiki_home,
    resolve_wiki_home,
    write_saved_home,
)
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

    def make_service(home: Path) -> WikiService:
        return WikiService(
            FilesystemPageRepository(home / "pages", home / "trash"),
            SystemClock(),
        )

    def prepare_home(home: Path) -> None:
        if ensure_wiki_home(home):
            typer.echo(f"Created a new wiki at {home}", err=True)

    def set_home(target: Path) -> None:
        if ensure_wiki_home(target):
            typer.echo(f"Created a new wiki at {target}", err=True)
        write_saved_home(Path.home(), target)
        if os.environ.get("SIMPLEWIKI_HOME", "").strip():
            typer.echo(
                "Note: SIMPLEWIKI_HOME is set, so it will still be used "
                "until you unset it.",
                err=True,
            )

    def create_web_app_for_home(home: Path) -> "Flask":
        # Imported here so that other commands start without loading Flask.
        from simplewiki.presentation.web.app import create_app

        # A new key on each start: forms opened before a restart must be reloaded.
        return create_app(make_service(home), secrets.token_hex(32))

    create_cli(
        make_service(wiki_home),
        wiki_home=wiki_home,
        prepare_wiki=lambda: prepare_home(wiki_home),
        set_home=set_home,
        service_for_home=make_service,
        prepare_wiki_for_home=prepare_home,
        find_editor=lambda: find_editor_command(os.environ, sys.platform == "win32"),
        run_editor=edit_text,
        rescue_copy=save_rescue_copy,
        create_web_app=lambda: create_web_app_for_home(wiki_home),
        create_web_app_for_home=create_web_app_for_home,
    )()
