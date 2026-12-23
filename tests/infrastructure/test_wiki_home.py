from pathlib import Path

import pytest

from simplewiki.infrastructure.wiki_home import (
    ensure_wiki_home,
    read_saved_home,
    resolve_wiki_home,
    saved_home_file,
    write_saved_home,
)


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


def test_saved_home_is_used_when_no_env_var_is_set(tmp_path: Path) -> None:
    saved = tmp_path / "my-wiki"
    write_saved_home(tmp_path, saved)
    assert read_saved_home(tmp_path) == saved
    assert resolve_wiki_home({}, tmp_path) == saved


def test_env_var_overrides_saved_home(tmp_path: Path) -> None:
    write_saved_home(tmp_path, tmp_path / "saved-wiki")
    configured = tmp_path / "env-wiki"
    assert (
        resolve_wiki_home({"SIMPLEWIKI_HOME": str(configured)}, tmp_path) == configured
    )


def test_blank_saved_home_falls_back_to_default(tmp_path: Path) -> None:
    saved_home_file(tmp_path).parent.mkdir(parents=True)
    saved_home_file(tmp_path).write_text("   \n", encoding="utf-8")
    assert read_saved_home(tmp_path) is None
    assert resolve_wiki_home({}, tmp_path) == tmp_path / "SimpleWiki"


def test_write_saved_home_creates_parent_folder(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "wiki"
    write_saved_home(tmp_path, target)
    assert saved_home_file(tmp_path).read_text(encoding="utf-8") == str(target) + "\n"


def test_creates_wiki_and_keeps_existing_config(tmp_path: Path) -> None:
    wiki = tmp_path / "nested" / "wiki"
    assert ensure_wiki_home(wiki) is True
    assert (wiki / "pages").is_dir()
    config = wiki / "config.yaml"
    assert config.read_bytes() == b""
    config.write_text("# Keep this setting\n", encoding="utf-8")
    assert ensure_wiki_home(wiki) is False
    assert config.read_text(encoding="utf-8") == "# Keep this setting\n"
