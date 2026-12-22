import shlex
import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path
from tempfile import NamedTemporaryFile


class EditorError(Exception):
    """The configured text editor cannot be started."""


def find_editor_command(
    environ: Mapping[str, str], is_windows: bool
) -> list[str] | None:
    configured = _first_non_blank(environ.get("VISUAL"), environ.get("EDITOR"))
    if configured is None:
        return ["notepad"] if is_windows else None
    try:
        raw_parts = shlex.split(configured, posix=not is_windows)
    except ValueError as error:
        raise EditorError(
            f'The editor command "{configured}" could not be read: {error}.'
        ) from None
    parts = [_strip_quotes(part) for part in raw_parts]
    if not parts or not parts[0].strip():
        return None
    return parts


def edit_text(text: str, command: list[str]) -> str | None:
    if not command:
        raise EditorError("No text editor command was provided.")
    executable = shutil.which(command[0])
    if executable is None:
        raise EditorError(f'Could not find the text editor "{command[0]}".')
    temporary_path: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".md", delete=False
        ) as file:
            temporary_path = Path(file.name)
            file.write(text.replace("\r\n", "\n").replace("\r", "\n"))
        result = subprocess.run([executable, *command[1:], str(temporary_path)])
        if result.returncode != 0:
            return None
        return temporary_path.read_text(encoding="utf-8")
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def save_rescue_copy(text: str) -> Path:
    with NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        prefix="simplewiki-rescue-",
        suffix=".md",
        delete=False,
    ) as file:
        file.write(text.replace("\r\n", "\n").replace("\r", "\n"))
        return Path(file.name)


def _first_non_blank(*values: str | None) -> str | None:
    for value in values:
        if value is not None and value.strip():
            return value
    return None


def _strip_quotes(part: str) -> str:
    if len(part) >= 2 and part[0] == part[-1] and part[0] in {'"', "'"}:
        return part[1:-1]
    return part
