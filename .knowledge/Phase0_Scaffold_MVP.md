# Phase 0: Scaffold MVP — Foundations for the CLI

This document defines the Phase 0 work required before Phase 1 (Command Line MVP) can begin. Phase 0 delivers a thin, end-to-end vertical slice: a runnable `wiki` CLI entry point wired through the Application layer to a real filesystem-backed repository, plus the tooling, testing, and documentation skeleton needed to keep every later phase honest to the architecture.

**Exit criteria for Phase 0 (definition of done):**

1. `wiki` is installable (`pip install -e .`) and exposes a working console entry point.
2. `wiki add`, `wiki list`, `wiki view`, `wiki edit`, `wiki search` all exist as *stubs* that traverse the real layer stack (CLI → Service → Repository → filesystem) and produce correct output for the happy path.
3. Domain rules (slug generation, frontmatter validation) are implemented and unit tested in isolation.
4. Dependency direction is enforced: Domain imports only the standard library; Application depends on Domain; Infrastructure implements Application ports and may use Domain types; Presentation depends on Application; only the composition root wires concrete adapters.
5. The test suite runs with a single command and passes.

---

## Guiding Decisions (locked for Phase 0)

These decisions must be made now so later phases don't require rework. They follow the workflow prescribed in `ARCHITECTURE.md`: **Domain → Ports → Infrastructure adapters → Application services → Presentation**.

| Concern | Decision | Rationale |
| :--- | :--- | :--- |
| Package manager | `uv` (with `pyproject.toml`, PEP 621) | Fast, locks the environment, standard layout |
| Python | 3.12+ | Matches the specification |
| CLI framework | Typer | Spec preference; thin presentation layer |
| Frontmatter | python-frontmatter with PyYAML | Parses Markdown frontmatter and the wiki YAML configuration |
| Storage layout | `wiki/pages/*.md` + `wiki/config.yaml` per the spec | Files are the source of truth; no database |
| Page identity | Slug derived from title, stored in frontmatter and as the filename | Spec: `flowers-and-trees.md` |
| Repository port | Owned by Application; one port covers page operations and search | Storage is a capability required by use cases; a second search adapter is unnecessary for the filesystem MVP |
| Page listing | Return `PageSummary(title, slug)`, not page bodies | The CLI and web navigation need identifiers and labels, not every body |
| Slugs | NFKD-normalize, fold to lowercase ASCII, collapse non-alphanumeric runs to `-`; reject an empty result | Predictable filenames and URLs; no automatic collision suffixes |
| Duplicate slugs | Raise `DuplicatePageError`; ask the user to choose another title | Do not silently change page identity |
| Page entity | Immutable; body replacement returns a new entity with a fresh UTC `updated` timestamp | Object immutability does not imply creating another file |
| New-page metadata | `author: ""`, `tags: []`, `summary: ""`, `status: draft`; `created` and `updated` are UTC timestamps | Deterministic defaults; tags metadata is reserved now but managed in Phase 2 |
| CLI page identifier | Commands accept the canonical slug; lookup is case-insensitive and normalizes to lowercase | Avoids ambiguity between titles and filenames |
| CLI add content | `wiki add <title> [--content TEXT]`; omitted content means an empty body | Scriptable and non-interactive |
| CLI edit | Open the complete Markdown file, including frontmatter, in the configured editor | On save, retain the original canonical metadata, take the edited body, refresh `updated`, and rewrite valid frontmatter |
| CLI view | Print the complete Markdown source, including frontmatter | Makes the filesystem representation inspectable |

---

## Target Directory Layout

Everything below lives under the repository root (`D:\dev\simplewiki`). Note the deliberate `src/` layout: it makes accidental imports of inner layers much harder.

```text
simplewiki/
├── pyproject.toml
├── README.md                          (already exists; update setup section)
├── .gitignore                          (add: .venv/, __pycache__/, *.egg-info/, dist/, .pytest_cache/, .ruff_cache/)
├── src/
│   └── simplewiki/
│       ├── __init__.py                  (package version)
│       ├── cli/                         # Presentation layer
│       │   ├── __init__.py
│       │   └── main.py                    # Typer app + command stubs
│       ├── application/                   # Application layer (use cases and ports)
│       │   ├── __init__.py
│       │   ├── wiki_service.py             # WikiService
│       │   ├── ports.py                    # PageRepository Protocol
│       │   ├── dtos.py                     # PageSummary and search results
│       ├── domain/                        # Domain layer (pure Python, zero deps)
│       │   ├── __init__.py
│       │   ├── entities.py                  # WikiPage entity + invariants
│       │   ├── value_objects.py             # Slug, PageMeta
│       │   ├── exceptions.py                # PageNotFoundError, DuplicatePageError, ...
│       │   ├── slug.py                      # Pure slug-generation function
│       ├── infrastructure/                  # Infrastructure layer (plumbing)
│           ├── __init__.py
│           ├── filesystem_repository.py     # FilesystemPageRepository (implements the port)
│           └── config.py                    # wiki/config.yaml bootstrap + paths
│       └── bootstrap.py                     # Composition root; wires adapters and use cases
└── tests/
    ├── conftest.py                         # tmp wiki root fixture, fake repository
    ├── domain/
    │   └── test_slug.py
    │   └── test_entities.py
    ├── application/
    │   └── test_wiki_service.py
    └── infrastructure/
        └── test_filesystem_repository.py
```

---

## Step-by-Step Order of Work

Each step is ordered so that it depends only on work completed in earlier steps. Steps 1–3 are mechanical; Steps 4–8 are the architectural core; Steps 9–11 close the loop.

### Step 1 — Project bootstrap and tooling

**Goal:** An installable package with a test runner, before any business code exists.

1. Create `pyproject.toml` with:
   - `[project]`: name `simplewiki`, `requires-python = ">=3.12"`, dependencies `typer`, `python-frontmatter`, and `PyYAML`.
   - `[project.scripts]`: `wiki = "simplewiki.bootstrap:main"`.
   - `[build-system]`: hatchling with the `src/` layout configured.
   - `[dependency-groups]` dev: `pytest`, `pytest-cov`, and `ruff`.
2. Add `.gitignore` for Python artifacts (`.venv/`, `__pycache__/`, `*.egg-info/`, `.pytest_cache/`, `.ruff_cache/`, `dist/`).
3. Run `uv sync --group dev`, commit the generated `uv.lock`, and verify `wiki --help` executes. With pip, install the package and test tools separately: `python -m pip install -e . pytest pytest-cov ruff`.
4. Verify `python -m pytest` runs (zero tests collected is acceptable at this point).

**Checkpoint:** `uv run wiki --help` works; `uv run pytest`, `uv run ruff check .`, and `uv run ruff format --check .` exit cleanly.

### Step 2 — Domain layer: value objects and slug rule

**Goal:** The most protected layer, pure Python, zero external imports. This is Step 1 of the workflow in `ARCHITECTURE.md` ("Define the Domain").

1. Create `src/simplewiki/domain/slug.py`:
   - `generate_slug(title: str) -> str` — trim, normalize with Unicode NFKD, discard non-ASCII code points, lowercase, replace each run of non-ASCII-alphanumeric characters with one `-`, and strip leading/trailing hyphens.
   - Raise `InvalidPageError` when the title is empty or normalization produces an empty slug. This is ASCII folding, not transliteration; titles written only in scripts that do not fold to ASCII are rejected.
   - Duplicate slugs are detected by the repository and reported as `DuplicatePageError`; never add an automatic suffix.
2. Create `src/simplewiki/domain/value_objects.py`:
   - `PageMeta`: frozen dataclass holding `title`, `slug`, `author`, `created`, `updated`, `tags`, `summary`, and `status`. Use an immutable tuple for tags in the domain model and serialize it as a YAML list.
   - `PageMeta.default(title: str) -> PageMeta` trims and stores the title, generates the slug from it, sets `author` and `summary` to empty strings, `tags` to empty, `status` to `draft`, and stamps `created`/`updated` with timezone-aware UTC timestamps.
3. Create `src/simplewiki/domain/exceptions.py`:
   - `WikiDomainError` base; `PageNotFoundError`, `DuplicatePageError`, `InvalidPageError`. These are raised by the domain and translated to friendly messages only at the CLI edge.

**Rule:** `domain/` must not import anything from `application/`, `infrastructure/`, `cli/`, or third-party packages. The only allowed external dependency in the entire domain package is the standard library (`datetime`, `dataclasses`, `unicodedata`, `re`).

### Step 3 — Domain layer: entity and invariants

1. Create `src/simplewiki/domain/entities.py`:
   - `WikiPage` entity composing `PageMeta` + `body: str`.
   - Enforce invariants at construction time: title must be non-empty after trimming; slug must match the canonical lowercase ASCII slug pattern.
   - Make `WikiPage` immutable. `replace_body(new_body) -> WikiPage` returns a new in-memory entity with unchanged metadata except a refreshed UTC `updated` value. The repository persists it to the same `<slug>.md` path.
2. Write `tests/domain/test_slug.py` covering: simple title, punctuation, repeated separators, accented Unicode folding, Unicode-only title rejection, empty title rejection, and case.
3. Write `tests/domain/test_entities.py` covering: default construction stamps timestamps and slug; empty title rejected; body change refreshes `updated`.

**Checkpoint:** Domain layer is complete and 100% unit-testable without touching the filesystem. This is the layer Phase 2–6 will reuse unchanged.

### Step 4 — Application layer: repository port and DTOs

**Goal:** Define the contract required by the Application use cases. The port belongs to Application because page storage and search are capabilities those use cases require; Domain remains unaware of persistence.

1. Create `src/simplewiki/application/ports.py`:
   - Use `typing.Protocol` (structural typing) so infrastructure doesn't need to import a base class:
     - `PageRepository` provides `add(page: WikiPage) -> None`, `get(slug: str) -> WikiPage`, `update(page: WikiPage) -> None`, `list_pages() -> list[PageSummary]`, and `search(query: str) -> list[PageSummary]`.
     - Do not add a delete method until a delete use case is in scope.
   - Define immutable `PageSummary(title, slug)` in `application/dtos.py`. Search returns the same lightweight shape; snippets and ranking are out of scope.
2. Search is part of the same repository port and adapter for the MVP. There is no separate `SearchIndex` port or adapter.

### Step 5 — Infrastructure layer: storage bootstrap

**Goal:** The filesystem plumbing, isolated behind a small config surface.

1. Create `src/simplewiki/infrastructure/config.py`:
   - Resolve the wiki root directory in this Infrastructure module (default `./wiki/` relative to the current working directory; allow override via the `SIMPLEWIKI_HOME` environment variable). Application use cases do not read environment variables or paths.
   - Ensure `wiki/pages/` exists on first use and write a minimal `wiki/config.yaml` if absent. Create `trash/` and `templates/` only when a later feature needs them. Use `pathlib.Path.mkdir(parents=True, exist_ok=True)`.
   - Keep `config.yaml` empty until a configuration feature needs fields; use PyYAML for parsing when it does.
2. Keep this module dependency-light: Infrastructure may use PyYAML; Domain may not import it.

### Step 6 — Infrastructure layer: filesystem repository (the Adapter)

1. Create `src/simplewiki/infrastructure/filesystem_repository.py`:
   - `FilesystemPageRepository` implementing the Application-owned `PageRepository` port structurally (no inheritance required thanks to Protocol).
   - `add`: check for duplicate slug → raise `DuplicatePageError` (domain exception — Infrastructure raising a domain exception is fine and keeps the application layer simple); serialize page frontmatter with python-frontmatter; write `<slug>.md`; write atomically (write to temp file, then `os.replace`) to avoid half-written pages.
   - `get`: read the file, deserialize; if missing raise `PageNotFoundError`. If the file exists but frontmatter is malformed, raise `InvalidPageError` with the filename — files are the source of truth, so a hand-edited file must produce a clear error, never a crash traceback.
   - `list_pages`: read only page metadata and return title/slug summaries without loading page bodies. Ordering is determined by the Application use case.
   - `search`: case-insensitive literal substring scan across title and Markdown body (not other frontmatter fields); return each matching page once. The Application validates and trims queries before calling the repository. No snippets, ranking, or database index.
2. Write `tests/infrastructure/test_filesystem_repository.py` using pytest `tmp_path` fixtures: round-trip add/get/update, duplicate detection, not-found error, malformed-file error, list summaries, and search hit/miss. These tests prove the adapter satisfies the port without booting anything else.

**Checkpoint:** Infrastructure is independently verifiable against the port. The classic hexagonal test — swap the repository implementation and nothing else changes.

### Step 7 — Application layer: the orchestrator

**Goal:** `WikiService` — the only place where "what happens" is defined. Per the workflow, this comes after Domain and Infrastructure exist.

1. Create `src/simplewiki/application/dtos.py` with immutable `PageSummary(title, slug)`.
2. Create `src/simplewiki/application/wiki_service.py`:
   - `WikiService(repository: PageRepository)` receives its port by constructor injection. It must not import Infrastructure or Presentation.
   - Implement `add_page(title, content="")`, `list_pages()`, `get_page(slug)`, `update_page_body(slug, body)`, and `search_pages(query)`.
   - Sort list/search summaries by `title.casefold()`, with slug as a stable tie-breaker, so every presentation adapter observes the same ordering.
   - Trim and reject empty/whitespace-only search queries before calling the repository.
   - Keep `print`, `sys.exit`, editor launching, and file paths out of the service. It applies the workflow, delegates business invariants to Domain, and persists through the port.
   - Editing a body creates a replacement immutable `WikiPage` and updates the same slug/file. The Application retains metadata from the existing page and refreshes `updated`.
3. Write `tests/application/test_wiki_service.py` using an in-memory fake repository: add/list/get/update/search happy paths, blank-query validation, duplicate/not-found/error propagation, metadata preservation, and alphabetical order. These tests must pass with no filesystem.

### Step 8 — Presentation layer: CLI stubs (the vertical slice closes)

**Goal:** Thin commands that wire everything together and delegate. Keep this layer as thin as `ARCHITECTURE.md` demands.

1. Create `src/simplewiki/cli/main.py`:
   - Typer app with commands `add`, `list`, `view`, `edit`, and `search`; command handlers receive Application use cases and contain no persistence logic.
   - `src/simplewiki/bootstrap.py` is the composition root. It constructs `FilesystemPageRepository`, `WikiService`, and the CLI runner. This is the only module that imports concrete Infrastructure adapters.
   - `add` accepts a title and optional `--content`; `view` accepts a slug and prints full Markdown source. `edit` exists as a stub that loads the page and clearly reports that editing is implemented in Phase 1.
   - Translate domain/application errors into clear user-facing messages and non-zero exit codes. Do not catch unrelated exceptions broadly.
2. Smoke-test the whole stack manually (this is the Phase 0 acceptance rehearsal):
   ```powershell
   uv run wiki add "Flowers and Trees" --content "Notes about flowers."
   uv run wiki list
   uv run wiki view flowers-and-trees
   uv run wiki search flowers
   ```
   Verify `wiki/pages/flowers-and-trees.md` exists with correct frontmatter, and that the Phase 1 acceptance criteria for *discoverability* already hold (add → list).
3. Do **not** implement editor launching for `edit` or any tag command/management. `edit` only verifies that the page exists and reports that full editing arrives in Phase 1.

### Step 9 — Documentation and roadmap updates

1. Update the root [README.md](/d:/dev/simplewiki/README.md) "Getting Started" section: Python 3.12+, `uv sync --group dev` (or `python -m pip install -e . pytest pytest-cov ruff`), `uv run wiki --help`, `uv run pytest`, Ruff commands, and a pointer to `.knowledge/` docs.
2. Add `Phase 0` as a completed checkbox in the roadmap list in README.md, and create a matching one-line entry in the roadmap ordering so the phased approach stays visible.
3. Add a short `.knowledge/PHASE0_STATUS.md` or extend this document with a completion log (which steps are done, dates) — optional but useful for the "progressive complexity" tracking.

### Step 10 — CI hygiene (minimal, not gold-plated)

1. Add `.github/workflows/ci.yml`: single job on `ubuntu-latest` + `windows-latest`, Python 3.12, runs `uv sync --locked --group dev`, `uv run pytest`, `uv run ruff check .`, and `uv run ruff format --check .`. Keep it under 40 lines; it exists only to enforce the test suite, style checks, and reproducible dependency install.
2. Add an automated architecture test that checks the allowed import directions: Domain imports only stdlib/Domain; Application imports only Domain/Application; Infrastructure imports only Application/Domain/Infrastructure; Presentation imports only Application/Presentation. The composition root is the sole exception and is tested separately.

### Step 11 — Verify locked page and CLI contracts

The following are decisions, not implementation choices: commands use lowercase canonical slugs; lookups normalize case; duplicate slugs fail without suffixing; all Markdown files are UTF-8. `wiki edit` opens a temporary copy of the complete source in the configured editor. On successful exit, SimpleWiki ignores all edited frontmatter values, extracts the edited body, preserves the original page metadata, refreshes `updated`, and writes freshly serialized frontmatter back to the same page. If the editor exits unsuccessfully or the user cancels, the stored page remains unchanged. If no complete leading frontmatter block is present after editing, treat the edited text as the body and regenerate frontmatter.

---

## Dependency Rules (enforced from Step 2 onward)

```text
presentation/ → application/
application/  → domain/
infrastructure/ → application/ and domain/
domain/       → stdlib and domain only
bootstrap.py  → presentation, application, infrastructure, and domain
```

The Step 10 architecture test enforces these rules. Infrastructure implements Application-owned ports; neither Application nor Domain imports Infrastructure.

## What Phase 0 Deliberately Excludes

To keep the scaffold honest and small: no web UI or `wiki serve`, no editor-based editing, no tag command or tag management (only the empty `tags` metadata field), no delete/trash behavior, no attachments, no AI, no search ranking/index, no configuration UI, and no PyPI publishing. The CLI composition root is Phase 0; the HTTP server is Phase 2 because only the web presentation needs it.