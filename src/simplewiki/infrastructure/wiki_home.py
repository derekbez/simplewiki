from collections.abc import Mapping
from pathlib import Path


def resolve_wiki_home(environ: Mapping[str, str], home: Path) -> Path:
    configured = environ.get("SIMPLEWIKI_HOME")
    if configured is not None and configured.strip():
        return Path(configured)
    return home / "SimpleWiki"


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
