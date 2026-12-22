import os
import subprocess
import sys
from pathlib import Path


def test_entry_point_creates_and_prints_real_pages(tmp_path: Path) -> None:
    wiki_home = tmp_path / "wiki"
    environ = {**os.environ, "SIMPLEWIKI_HOME": str(wiki_home)}

    def run(*args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [
                sys.executable,
                "-c",
                "from simplewiki.bootstrap import main; main()",
                *args,
            ],
            env=environ,
            capture_output=True,
            check=False,
            timeout=15,
        )

    assert run("--help").returncode == 0
    assert not wiki_home.exists()

    added = run("add", "Flowers and Trees", "--content", "Notes about flowers.")
    assert added.returncode == 0, added.stderr
    assert added.stdout.splitlines() == [
        b'Added "Flowers and Trees" (flowers-and-trees).'
    ]
    assert added.stderr.decode().splitlines() == [f"Created a new wiki at {wiki_home}"]

    page = wiki_home / "pages" / "flowers-and-trees.md"
    original = page.read_bytes()
    assert original.endswith(b"---\nNotes about flowers.\n")
    viewed = run("view", "FLOWERS-AND-TREES")
    assert (viewed.returncode, viewed.stdout, viewed.stderr) == (0, original, b"")

    duplicate = run("add", "Flowers-and-Trees", "--content", "Replacement")
    assert duplicate.returncode == 1
    assert page.read_bytes() == original

    page.write_bytes(b"First line\r\nLast line without a newline")
    assert run("view", "flowers-and-trees").stdout == page.read_bytes()
