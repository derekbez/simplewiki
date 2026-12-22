# Phase 1: Scaffold

## What this phase delivers

By the end of Phase 1:

- the project can be installed with one command, and every check (tests,
  linting, formatting and type checking) runs locally and in CI;
- the four layers and the composition root exist, and an automated test
  enforces the import rules;
- **one thin feature works end to end**: `wiki add` creates a page file and
  `wiki view` prints it.

Phase 1 deliberately does **not** include `list`, `search`, `edit`,
`rename`, `delete`, problem warnings or the web interface. Those are in
Phases 2 and 3.

## Before you start

Read these documents first:

1. [specification.md](./specification.md), sections 3 to 5: the wiki folder,
   pages, slugs, sections and page IDs.
2. [ARCHITECTURE.md](./ARCHITECTURE.md): layers and import rules.
3. [TECH_STACK.md](./TECH_STACK.md): tools and commands.
4. [GLOSSARY.md](./GLOSSARY.md), whenever you meet an unfamiliar term.

## How to work through the slices

- Do the slices in order. Each one depends only on earlier slices.
- Create a GitHub issue for each slice, copying its "Done when" list.
- Use one branch and one pull request per slice.
- Before opening a pull request, run all four checks:

  ```text
  uv run pytest
  uv run ruff check .
  uv run ruff format --check .
  uv run mypy
  ```

- Write tests in the same pull request as the code they test.

## Command-line output rules (used from Slice 1.11)

| Situation | Output stream | Exit code |
| --- | --- | --- |
| Success | Standard output (stdout) | 0 |
| An expected problem, such as a duplicate page, unknown page or invalid title | Standard error (stderr) | 1 |
| Wrong command usage, such as a missing argument | Standard error (Typer handles this) | 2 |

Never show a Python traceback for an expected problem.

---

## Slice 1.1 – Create the project skeleton

**Goal:** An installable, empty Python package with a working `wiki` command
and all tools configured.

**Steps:**

1. Create `pyproject.toml`:
   - `[project]`: `name = "simplewiki"`, `requires-python = ">=3.12"`,
     `dependencies = ["typer", "python-frontmatter", "pyyaml"]`. Use
     `uv add` to add these, so `uv.lock` is created.
   - `[project.scripts]`: `wiki = "simplewiki.bootstrap:main"`.
   - `[build-system]`: Hatchling. Configure it to build the package from
     `src/simplewiki`.
   - `[dependency-groups]`: `dev = ["pytest", "pytest-cov", "ruff", "mypy",
     "types-pyyaml"]`. Use `uv add --dev`.
   - `[tool.pytest.ini_options]`: `testpaths = ["tests"]`.
   - `[tool.ruff]`: `line-length = 88`, `target-version = "py312"`. Under
     `[tool.ruff.lint]`, select at least `E`, `F`, `I` (import order), `B`
     (common bugs) and `UP` (modern Python syntax).
   - `[tool.mypy]`: `strict = true`, `files = ["src", "tests"]`.
2. Create `.python-version` containing `3.12`.
3. Create `.gitignore` and `.gitattributes` with the contents listed in
   [TECH_STACK.md section 5](./TECH_STACK.md#5-repository-files).
4. Create `LICENSE`. The repository owner chooses the licence.
5. Create `src/simplewiki/__init__.py` with `__version__ = "0.1.0"`.
6. Create `src/simplewiki/bootstrap.py` with a Typer app and a `main()`
   function that runs it. Add an `@app.callback()` function. Without it,
   Typer treats an app with only one command as a single command rather than
   a group of subcommands, and `wiki add` would not work later.
7. Create `tests/test_smoke.py` with one test that imports `simplewiki` and
   checks that `__version__` is a non-empty string. pytest treats "no tests
   found" as a failure (exit code 5), so the suite needs at least one test.
8. Run `uv sync --group dev`.

**Done when:**

- [ ] `uv run wiki --help` prints a help message.
- [ ] All four checks pass.
- [ ] `uv.lock` is committed.

## Slice 1.2 – Set up the editor and continuous integration

**Goal:** VS Code is ready to use, and GitHub checks every pull request.

**Steps:**

1. Create `.vscode/extensions.json` recommending `ms-python.python`,
   `ms-python.vscode-pylance` and `charliermarsh.ruff`.
2. Create `.vscode/settings.json`:
   - use `${workspaceFolder}/.venv` as the Python interpreter;
   - format Python files with Ruff on save;
   - turn on pytest in the Testing panel.
3. Create `.github/workflows/ci.yml`. Run it on every push and pull request,
   using a matrix of `ubuntu-latest` and `windows-latest` with Python `3.12`
   and `3.14`. Install uv with `astral-sh/setup-uv`, then run the commands
   listed in [TECH_STACK.md section 6](./TECH_STACK.md#6-source-control-and-continuous-integration).
   Keep the file short.
4. Create `.github/dependabot.yml` with weekly updates for the `uv` and
   `github-actions` package ecosystems.
5. In the GitHub repository settings, protect the `main` branch: require a
   pull request and require the CI checks to pass.

**Done when:**

- [ ] A pull request shows four passing CI jobs (2 operating systems × 2
      Python versions).
- [ ] `main` cannot be changed without a pull request with passing checks.

## Slice 1.3 – Create the layers and the architecture test

**Goal:** The four layer packages exist, and a test enforces the import rules
from the very start.

**Steps:**

1. Create empty `__init__.py` files in `src/simplewiki/domain/`,
   `application/`, `infrastructure/`, `presentation/` and
   `presentation/cli/`.
2. Create `tests/test_architecture.py`. For each `.py` file under
   `src/simplewiki`:
   - read it with Python's `ast` module and collect every `import` and
     `from ... import` (including relative imports, turned into full module
     names);
   - work out which layer the file is in from its folder;
   - check each import against the table in
     [ARCHITECTURE.md section 5](./ARCHITECTURE.md#5-import-rules).
   For Domain and Application, any import that is not from `simplewiki` must
   be in `sys.stdlib_module_names`.
3. Make the failure message name the file, the forbidden import and the rule
   it breaks, so a beginner knows what to fix.
4. Add one test that proves the checker works: give the checking function a
   small piece of example source text containing a forbidden import (for
   example a Domain file importing `simplewiki.infrastructure`) and check
   that it is reported.

**Done when:**

- [ ] The architecture test passes on the real code.
- [ ] The example forbidden import is reported with a clear message.

## Slice 1.4 – Domain: slugs

**Goal:** Turn titles into slugs, exactly as the specification describes.

**Files:** `domain/exceptions.py`, `domain/slug.py`,
`tests/domain/test_slug.py`.

**Steps:**

1. In `exceptions.py`, create `WikiDomainError(Exception)` and
   `InvalidTitleError(WikiDomainError)`. Later slices add more exceptions
   here.
2. In `slug.py`, create:
   - `generate_slug(title: str) -> str`, following the seven steps in
     [specification section 4.3](./specification.md#43-slugs). Raise
     `InvalidTitleError` with a helpful message when the result is empty.
   - `is_valid_slug(text: str) -> bool`, using the pattern
     `^[a-z0-9]+(-[a-z0-9]+)*$`.

**Tests:** every example in the specification's slug table, plus: repeated
separators, leading and trailing punctuation, a title that is only spaces,
upper-case letters, digits, and `is_valid_slug` for valid and invalid inputs
(`"a"`, `"a-b"`, `"-a"`, `"a--b"`, `"A"`, `""`).

**Done when:**

- [ ] All slug examples in the specification pass as tests.
- [ ] Invalid titles raise `InvalidTitleError` with a message a user would
      understand.

## Slice 1.5 – Domain: page IDs

**Goal:** A `PageId` type that represents a page's location, including an
optional section, from the start.

**Files:** `domain/page_id.py`, `tests/domain/test_page_id.py`.

**Steps:**

1. Add `InvalidPageIdError(WikiDomainError)` to `exceptions.py`.
2. Create a frozen dataclass `PageId` with `slug: str` and
   `section: str | None = None`. In `__post_init__`, check that `slug`, and
   `section` when present, are valid slugs; otherwise raise
   `InvalidPageIdError`.
3. Add `PageId.parse(text: str) -> PageId`: trim spaces, lower-case, replace
   `\` with `/`, then split on `/`. One part means no section; two parts
   mean section and slug; anything else is invalid.
4. Add `__str__`, returning `slug` or `section/slug`.

**Tests:** `parse` for `flowers-and-trees`, `nature/composting`,
`  Nature\Composting  `, and invalid inputs (`""`, `a/b/c`, `/a`, `a/`,
`My Notes`). Also check that `str(PageId.parse(x))` gives the normalised
text.

**Done when:**

- [ ] Valid IDs, with and without a section, parse and print correctly.
- [ ] Invalid IDs raise `InvalidPageIdError`.

## Slice 1.6 – Domain: pages

**Goal:** The page model: metadata plus body, with its rules.

**Files:** `domain/page.py`, `tests/domain/test_page.py`.

**Steps:**

1. Add `PageNotFoundError` and `DuplicatePageError` to `exceptions.py`.
   Both store the `PageId` concerned.
2. Create a frozen dataclass `PageMeta` with `title`, `author`, `created`,
   `updated`, `tags` (a `tuple[str, ...]`), `summary` and `status`. Check in
   `__post_init__` that:
   - `title` is not blank;
   - `created` and `updated` are timezone-aware datetimes;
   - `status` is `"draft"` or `"published"`.
3. Create a frozen dataclass `WikiPage` with `page_id: PageId`,
   `meta: PageMeta` and `body: str`.
4. Add `WikiPage.new(title: str, body: str, now: datetime, section: str |
   None = None) -> WikiPage`. It trims the title, generates the slug, sets
   the defaults from
   [specification section 4.2](./specification.md#42-frontmatter-fields), and
   sets `created` and `updated` to `now` with fractions of a second removed.
5. Add `WikiPage.with_body(body: str, now: datetime) -> WikiPage`. It returns
   a new page with the new body and `updated` set to `now`. All other values
   stay the same.

The Domain never reads the clock itself; `now` is always passed in.

**Tests:** creating a page sets every default and the slug; a blank title
raises `InvalidTitleError`; `with_body` changes only the body and `updated`;
the original page object is unchanged; microseconds are removed.

**Done when:**

- [ ] `WikiPage.new` produces the exact defaults in the specification.
- [ ] `with_body` returns a new object and leaves the old one unchanged.

## Slice 1.7 – Application: ports and the first use cases

**Goal:** Define what the use cases need (ports), and implement adding and
viewing a page, tested without any real files.

**Files:** `application/ports.py`, `application/dtos.py`,
`application/wiki_service.py`, `tests/conftest.py`,
`tests/application/test_wiki_service.py`.

**Steps:**

1. In `ports.py`, create two `typing.Protocol` classes:
   - `Clock` with `now() -> datetime`.
   - `PageRepository` with:
     - `add(page: WikiPage) -> None`: raises `DuplicatePageError` if the
       page ID exists.
     - `get(page_id: PageId) -> WikiPage`: raises `PageNotFoundError`.
     - `read_source(page_id: PageId) -> str`: the complete file text. Raises
       `PageNotFoundError`.

     Phase 2 adds more methods. Do not add methods before a slice needs them.
2. Create `dtos.py`, empty apart from a short module docstring. Phase 2 adds
   the first DTOs.
3. In `wiki_service.py`, create `WikiService(repository: PageRepository,
   clock: Clock)` with:
   - `add_page(title: str, content: str = "") -> PageId`
   - `get_page_source(page_id: str) -> str`: parses the text with
     `PageId.parse`, then calls `read_source`.
4. In `tests/conftest.py`, create:
   - `FakeClock`, which returns a fixed time that tests can change;
   - `FakePageRepository`, which stores pages in a dictionary. For
     `read_source` it can return simple text such as the title and body.
   - pytest fixtures that create these and a `WikiService`.

**Tests:** adding a page stores it with the clock's time; adding a duplicate
raises `DuplicatePageError` and leaves the first page unchanged; an invalid
title raises `InvalidTitleError`; `get_page_source` with mixed-case input
finds the page; an unknown ID raises `PageNotFoundError`.

**Done when:**

- [ ] The use cases pass their tests using only fakes.
- [ ] mypy confirms that the fakes match the ports.

## Slice 1.8 – Infrastructure: wiki folder and clock

**Goal:** Find or create the wiki folder, and provide the real clock.

**Files:** `infrastructure/wiki_home.py`, `infrastructure/system_clock.py`,
`tests/infrastructure/test_wiki_home.py`.

**Steps:**

1. In `wiki_home.py`, create
   `resolve_wiki_home(environ: Mapping[str, str], home: Path) -> Path`. It
   returns `Path(environ["SIMPLEWIKI_HOME"])` if that is set and not blank;
   otherwise `home / "SimpleWiki"`. Passing `environ` and `home` in (instead
   of reading them inside the function) makes it easy to test.
2. Create `ensure_wiki_home(path: Path) -> bool`. It creates `path`,
   `path / "pages"` and an empty `path / "config.yaml"` if they are missing.
   It returns `True` if it created the wiki folder, so the caller can print
   the "Created a new wiki" message. It must not change existing files.
3. In `system_clock.py`, create `SystemClock` with
   `now()` returning `datetime.now(UTC)`.

**Tests:** the environment variable is used when set; the default is used
when it is missing or blank; `ensure_wiki_home` creates the folders the
first time, returns `False` the second time, and does not overwrite an
existing `config.yaml`.

**Done when:**

- [ ] The wiki folder is found and created exactly as the specification
      describes.

## Slice 1.9 – Infrastructure: page file format

**Goal:** Convert a `WikiPage` to file text and back, following the file
format rules exactly.

**Files:** `infrastructure/page_file_format.py`,
`tests/infrastructure/test_page_file_format.py`.

**Steps:**

1. Create `page_to_text(page: WikiPage, extra_fields: Mapping[str, object]
   | None = None) -> str`. It writes the frontmatter fields in the order in
   [specification section 4.2](./specification.md#42-frontmatter-fields),
   with `slug` taken from the page ID and timestamps written as
   `YYYY-MM-DDTHH:MM:SSZ` text. Then it adds any `extra_fields`, then the
   body, and makes sure the text ends with one newline. When using
   `python-frontmatter`, pass `sort_keys=False` so YAML keeps the field
   order.
2. Create `text_to_page(text: str, page_id: PageId) -> WikiPage` for **valid**
   files only. It reads timestamps written as text or as YAML dates, and
   treats timestamps without a time zone as UTC. For now, raise a clear
   error if the file is not valid; Phase 2 replaces this with problem
   reporting and fallback values.

**Tests:** a page survives a round trip (`text_to_page(page_to_text(p))`
equals `p`); field order is exactly as specified; timestamps use the `Z`
format; non-ASCII text such as `Café` is written as readable UTF-8, not
escape codes; a timestamp parsed by YAML as a date is accepted.

**Done when:**

- [ ] The written text matches the specification's example exactly.
- [ ] Round trips lose no information.

## Slice 1.10 – Infrastructure: filesystem repository

**Goal:** Store pages as files in the wiki folder.

**Files:** `infrastructure/filesystem_repository.py`,
`tests/infrastructure/test_filesystem_repository.py`.

**Steps:**

1. Create `FilesystemPageRepository(pages_folder: Path)`.
2. Add a private method that turns a `PageId` into a path:
   `pages/<slug>.md` or `pages/<section>/<slug>.md`.
3. `add(page)`: if the file exists, raise `DuplicatePageError`. Create the
   section folder if needed. Write the text **atomically**: write to a
   temporary file in the same folder, then publish it with `os.link`. This
   requires a filesystem that supports hard links, such as NTFS. Unlike
   `os.replace`, `os.link` refuses to overwrite a file created by another
   command. Remove the temporary file after publishing or if writing fails.
   Open files for writing with `encoding="utf-8"` and `newline="\n"`.
4. `get(page_id)`: read the file with `text_to_page`. Raise
   `PageNotFoundError` if it does not exist.
5. `read_source(page_id)`: return the file text exactly. Raise
   `PageNotFoundError` if it does not exist.

**Tests (using `tmp_path`):** add then get; add then read source; add a
duplicate (the original file is unchanged); get and read source for a
missing page; add into a section (the folder is created); no temporary files
remain after a successful add.

**Done when:**

- [ ] Pages are written to the right path, with the exact file format.
- [ ] A duplicate never changes the existing file.

## Slice 1.11 – Presentation and composition root: `wiki add` and `wiki view`

**Goal:** The first complete feature, from command line to file and back.

**Files:** `presentation/cli/app.py`, `bootstrap.py`,
`tests/presentation/test_cli.py`.

**Steps:**

1. In `presentation/cli/app.py`, create a function
   `create_cli(service: WikiService) -> typer.Typer` that defines:
   - `wiki add <title> [--content TEXT]`. On success, print
     `Added "<title>" (<page-id>).`
   - `wiki view <page-id>`. Print the page's complete source text exactly,
     without adding an extra newline.
2. Translate errors into messages on standard error and exit code 1:

   | Error | Message |
   | --- | --- |
   | `InvalidTitleError` | `The title "<title>" cannot be used: it must contain at least one letter a-z or digit 0-9.` |
   | `DuplicatePageError` | `A page with the ID "<page-id>" already exists. Choose a different title.` |
   | `InvalidPageIdError` | `"<text>" is not a valid page ID. Page IDs look like "flowers-and-trees" or "nature/composting".` |
   | `PageNotFoundError` | `No page with the ID "<page-id>" was found.` |

3. In `bootstrap.py`, make `main()` do what
   [ARCHITECTURE.md section 4.5](./ARCHITECTURE.md#45-composition-root)
   describes. If `ensure_wiki_home` returns `True`, print
   `Created a new wiki at <path>` to standard error.
4. Try it by hand, using a temporary wiki folder so you do not touch your
   real notes:

   ```powershell
   $env:SIMPLEWIKI_HOME = "$env:TEMP\wiki-try"
   uv run wiki add "Flowers and Trees" --content "Notes about flowers."
   uv run wiki view flowers-and-trees
   uv run wiki view FLOWERS-AND-TREES
   uv run wiki add "Flowers-and-Trees"
   ```

   The last command must fail, because its slug is a duplicate.

**Tests:** use Typer's `CliRunner` with a `WikiService` built on fakes. Check
stdout, stderr and the exit code for each row of the table above, and for a
successful add and view.

**Done when:**

- [ ] `wiki add` creates `pages/flowers-and-trees.md` with the exact file
      format, and `wiki view` prints it.
- [ ] Every error in the table gives the right message, stream and exit code.
- [ ] The architecture test still passes: only `bootstrap.py` imports
      Infrastructure.

## Slice 1.12 – Update the documentation

**Goal:** The README matches what now exists.

**Steps:**

1. Update [README.md](../README.md): mark Phase 1 as done in the roadmap,
   update "Project status", and check that the "Getting started" commands
   work exactly as written.
2. Note anything you learned that should change a later phase plan, and
   update that plan.

**Done when:**

- [ ] A new contributor can follow the README from a fresh clone to a
      working `wiki add` without asking for help.

---

## Phase 1 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI on Windows and Ubuntu.
3. `wiki add` and `wiki view` work against a real wiki folder.
4. The architecture test enforces the import rules.
