import sys
from pathlib import Path

import pytest

from simplewiki.presentation.cli.editor import (
    EditorError,
    edit_text,
    find_editor_command,
    save_rescue_copy,
)


@pytest.mark.parametrize(
    ("environ", "is_windows", "expected"),
    [
        ({"VISUAL": "vim", "EDITOR": "nano"}, False, ["vim"]),
        ({"VISUAL": "  ", "EDITOR": "nano"}, False, ["nano"]),
        ({"EDITOR": "code --wait"}, False, ["code", "--wait"]),
        ({"EDITOR": "code --wait"}, True, ["code", "--wait"]),
        (
            {"EDITOR": '"C:\\Program Files\\Notepad++\\notepad++.exe" -multiInst'},
            True,
            ["C:\\Program Files\\Notepad++\\notepad++.exe", "-multiInst"],
        ),
        ({}, True, ["notepad"]),
        ({}, False, None),
        ({"VISUAL": "", "EDITOR": "   "}, False, None),
        ({"VISUAL": "", "EDITOR": "   "}, True, ["notepad"]),
    ],
)
def test_find_editor_command(
    environ: dict[str, str], is_windows: bool, expected: list[str] | None
) -> None:
    assert find_editor_command(environ, is_windows) == expected


def test_find_editor_command_rejects_unclosed_quote() -> None:
    with pytest.raises(EditorError, match="could not be read"):
        find_editor_command({"EDITOR": '"unclosed'}, False)


def test_edit_text_returns_edited_text_and_cleans_up_temp_file(
    tmp_path: Path,
) -> None:
    recorded = tmp_path / "temp_path.txt"
    script = (
        "import pathlib, sys; "
        "p = pathlib.Path(sys.argv[1]); "
        f"pathlib.Path({str(recorded)!r}).write_text(str(p), encoding='utf-8'); "
        "p.write_text(p.read_text(encoding='utf-8') + ' edited', encoding='utf-8')"
    )
    edited = edit_text("Original", [sys.executable, "-c", script])
    assert edited == "Original edited"
    temp_path = Path(recorded.read_text(encoding="utf-8"))
    assert temp_path.suffix == ".md"
    assert not temp_path.exists()


def test_edit_text_returns_none_on_nonzero_exit_and_cleans_up_temp_file(
    tmp_path: Path,
) -> None:
    recorded = tmp_path / "temp_path.txt"
    script = (
        "import pathlib, sys; "
        f"pathlib.Path({str(recorded)!r}).write_text(sys.argv[1], encoding='utf-8'); "
        "sys.exit(1)"
    )
    assert edit_text("Original", [sys.executable, "-c", script]) is None
    temp_path = Path(recorded.read_text(encoding="utf-8"))
    assert not temp_path.exists()


def test_edit_text_raises_when_program_is_not_found() -> None:
    with pytest.raises(EditorError, match="not-a-real-editor-xyz"):
        edit_text("Text", ["not-a-real-editor-xyz"])


def test_edit_text_preserves_single_line_breaks_for_crlf_input() -> None:
    edited = edit_text("Line 1\r\nLine 2\r\n", [sys.executable, "-c", "pass"])
    assert edited == "Line 1\nLine 2\n"


def test_save_rescue_copy_writes_utf8_file() -> None:
    rescue_path = save_rescue_copy("Café rescue text")
    try:
        assert rescue_path.exists()
        assert rescue_path.read_text(encoding="utf-8") == "Café rescue text"
    finally:
        rescue_path.unlink(missing_ok=True)
