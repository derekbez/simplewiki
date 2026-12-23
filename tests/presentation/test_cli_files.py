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
    viewed_problem = run("view", "flowers-and-trees")
    assert viewed_problem.returncode == 0
    assert viewed_problem.stdout == page.read_bytes()
    assert (
        b"Warning: This page has no frontmatter, so default values are shown."
        in viewed_problem.stderr
    )

    home = run("home")
    assert home.returncode == 0
    assert home.stdout.decode().strip() == str(wiki_home)

    listed = run("list")
    assert listed.returncode == 0
    assert b"Flowers and trees  (flowers-and-trees)" in listed.stdout
    assert b"1 page has problems." in listed.stdout

    searched = run("search", "Last line")
    assert searched.returncode == 0
    assert searched.stdout.decode().splitlines() == [
        "Flowers and trees  (flowers-and-trees)"
    ]

    renamed = run("rename", "flowers-and-trees", "Garden Notes")
    assert renamed.returncode == 0
    assert not page.exists()
    assert (wiki_home / "pages" / "garden-notes.md").exists()

    deleted = run("delete", "garden-notes", "--yes")
    assert deleted.returncode == 0
    assert not (wiki_home / "pages" / "garden-notes.md").exists()
    assert len(list((wiki_home / "trash").glob("garden-notes--*.md"))) == 1


def test_home_option_creates_wiki_in_chosen_folder(tmp_path: Path) -> None:
    env_wiki = tmp_path / "env-wiki"
    chosen = tmp_path / "Wiki" / "my-wiki"
    environ = {**os.environ, "SIMPLEWIKI_HOME": str(env_wiki)}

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

    added = run(
        "--home",
        str(chosen),
        "add",
        "Flowers and Trees",
        "--content",
        "Notes about flowers.",
    )
    assert added.returncode == 0, added.stderr
    assert added.stdout.splitlines() == [
        b'Added "Flowers and Trees" (flowers-and-trees).'
    ]
    assert added.stderr.decode().splitlines() == [f"Created a new wiki at {chosen}"]
    assert (chosen / "pages" / "flowers-and-trees.md").is_file()
    assert not env_wiki.exists()

    home = run("--home", str(chosen), "home")
    assert home.returncode == 0
    assert home.stdout.decode().strip() == str(chosen)

    listed = run("--home", str(chosen), "list")
    assert listed.returncode == 0
    assert b"Flowers and Trees  (flowers-and-trees)" in listed.stdout


def _isolated_environ(tmp_path: Path, **extra: str) -> dict[str, str]:
    # Point Path.home() at a temporary folder so the saved setting is isolated.
    environ = {
        **os.environ,
        "HOME": str(tmp_path / "home"),
        "USERPROFILE": str(tmp_path / "home"),
    }
    environ.pop("SIMPLEWIKI_HOME", None)
    environ.update(extra)
    return environ


def _run_main(
    environ: dict[str, str], *args: str
) -> subprocess.CompletedProcess[bytes]:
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


def test_home_set_persists_for_future_runs(tmp_path: Path) -> None:
    chosen = tmp_path / "Wiki" / "my-wiki"
    environ = _isolated_environ(tmp_path)

    set_result = _run_main(environ, "home", "--set", str(chosen))
    assert set_result.returncode == 0, set_result.stderr
    assert set_result.stdout.decode().splitlines() == [f"Wiki folder set to {chosen}."]
    assert set_result.stderr.decode().splitlines() == [
        f"Created a new wiki at {chosen}"
    ]
    assert (chosen / "pages").is_dir()
    assert (tmp_path / "home" / ".simplewiki" / "home").read_text(
        encoding="utf-8"
    ) == str(chosen) + "\n"

    home = _run_main(environ, "home")
    assert home.returncode == 0
    assert home.stdout.decode().strip() == str(chosen)

    added = _run_main(environ, "add", "Flowers", "--content", "Notes")
    assert added.returncode == 0, added.stderr
    assert (chosen / "pages" / "flowers.md").is_file()


def test_home_set_warns_when_env_var_still_overrides_it(tmp_path: Path) -> None:
    env_wiki = tmp_path / "env-wiki"
    chosen = tmp_path / "my-wiki"
    environ = _isolated_environ(tmp_path, SIMPLEWIKI_HOME=str(env_wiki))

    set_result = _run_main(environ, "home", "--set", str(chosen))
    assert set_result.returncode == 0, set_result.stderr
    assert "Note: SIMPLEWIKI_HOME is set" in set_result.stderr.decode()
    assert (tmp_path / "home" / ".simplewiki" / "home").read_text(
        encoding="utf-8"
    ) == str(chosen) + "\n"

    home = _run_main(environ, "home")
    assert home.stdout.decode().strip() == str(env_wiki)
