from pathlib import Path

import pytest

from simplewiki.infrastructure.wiki_home import ensure_wiki_home, resolve_wiki_home


def test_uses_configured_folder(tmp_path: Path) -> None:
    configured = tmp_path / "My Wiki"
    assert (
        resolve_wiki_home({"SIMPLEWIKI_HOME": str(configured)}, tmp_path) == configured
    )


@pytest.mark.parametrize("configured", [None, "", "   "])
def test_defaults_when_no_folder_is_configured(
    tmp_path: Path, configured: str | None
) -> None:
    environ = {} if configured is None else {"SIMPLEWIKI_HOME": configured}
    assert resolve_wiki_home(environ, tmp_path) == tmp_path / "SimpleWiki"


def test_creates_wiki_and_keeps_existing_config(tmp_path: Path) -> None:
    wiki = tmp_path / "nested" / "wiki"
    assert ensure_wiki_home(wiki) is True
    assert (wiki / "pages").is_dir()
    config = wiki / "config.yaml"
    assert config.read_bytes() == b""
    config.write_text("# Keep this setting\n", encoding="utf-8")
    assert ensure_wiki_home(wiki) is False
    assert config.read_text(encoding="utf-8") == "# Keep this setting\n"
