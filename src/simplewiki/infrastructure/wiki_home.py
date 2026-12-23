from collections.abc import Mapping
from pathlib import Path


def resolve_wiki_home(environ: Mapping[str, str], home: Path) -> Path:
    configured = environ.get("SIMPLEWIKI_HOME")
    if configured is not None and configured.strip():
        return Path(configured)
    saved = read_saved_home(home)
    if saved is not None:
        return saved
    return home / "SimpleWiki"


def saved_home_file(home: Path) -> Path:
    return home / ".simplewiki" / "home"


def read_saved_home(home: Path) -> Path | None:
    try:
        saved = saved_home_file(home).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not saved:
        return None
    return Path(saved).expanduser()


def write_saved_home(home: Path, target: Path) -> None:
    path = saved_home_file(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(target) + "\n", encoding="utf-8")


def ensure_wiki_home(path: Path) -> bool:
    try:
        path.mkdir(parents=True)
    except FileExistsError:
        if not path.is_dir():
            raise
        created = False
    else:
        created = True
    (path / "pages").mkdir(exist_ok=True)
    try:
        with (path / "config.yaml").open("x", encoding="utf-8"):
            pass
    except FileExistsError:
        if not (path / "config.yaml").is_file():
            raise
    return created
