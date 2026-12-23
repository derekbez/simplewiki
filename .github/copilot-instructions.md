# Copilot Instructions for SimpleWiki

SimpleWiki is a small, local, file-based wiki and a learning project for
contributors with limited software development experience. Keep code simple,
explicit and well tested.

## Communication

Always use [plain British English](instructions/plain-english.instructions.md)
in chat, documentation, comments and text shown to users.

## Read before changing code

- [`.knowledge/ARCHITECTURE.md`](../.knowledge/ARCHITECTURE.md): layers,
  folder layout and import rules. Follow it exactly.
- [`.knowledge/specification.md`](../.knowledge/specification.md): product
  rules, the wiki folder, the file format, page IDs, page problems and
  search.
- [`.knowledge/TECH_STACK.md`](../.knowledge/TECH_STACK.md): the locked tools
  and libraries, and the required safety settings.
- The phase documents (`.knowledge/Phase1_Scaffold.md`,
  `Phase2_CLI.md`, `Phase3_Web_UI.md`): work in the slice order they give,
  and meet each slice's "Done when" checks.
- The Phase 4–7 documents (`Phase4_Links_Attachments.md`,
  `Phase5_Sections.md`, `Phase6_Local_AI.md`, `Phase7_Views.md`) are
  drafts. Do not implement from them until they have been reviewed and their
  open questions settled.
- Follow the [Python coding practices](instructions/python.instructions.md)
  when writing or reviewing Python.

## Working in slices

- Check the [README](../README.md) and the files that exist before assuming
  a command, test or feature is available.
- Work on one slice at a time. Use its "Done when" checks to guide tests.
  Report which checks passed, failed or could not run.
- Use the specification for product behaviour and the phase plans for work
  order. Review drafts against what has already been built. Flag open
  decisions rather than treating proposals as requirements. Write separate,
  testable checks for distinct outcomes, such as renaming and deleting a page.

## Architecture rules

- One bounded context, **Wiki**, with four layers plus a composition root.
- **Domain** imports only the standard library. It never reads the clock;
  pass `now` in.
- **Application** (`WikiService` and its ports) imports only Domain. Ports
  are `typing.Protocol` classes owned by Application.
- **Infrastructure** implements the ports and must not import Presentation.
- **Presentation** (CLI and web) imports Application, plus Domain types and
  exceptions. It never imports Infrastructure and never reads or writes wiki
  files.
- **`bootstrap.py`** is the only module that wires concrete adapters.
- `tests/test_architecture.py` enforces these rules.

## Product rules that are easy to get wrong

- Page identity is a `PageId` with an optional section:
  `slug` or `section/slug`. Sections are folders, one level deep, supported
  from Phase 1.
- The filename decides the slug and the folder decides the section; the
  frontmatter `slug` is only a copy.
- Never crash on a hand-edited file. Report page problems as warnings, keep
  all text, and repair the file when the page is saved.
- Write files atomically, keep unknown frontmatter fields, and never
  overwrite another page.
- The web server listens on `127.0.0.1` by default. LAN access only with
  `--lan`. Debug mode and the reloader are always off.
- Render Markdown with
  `mistune.create_markdown(escape=True, plugins=["table"])`, never
  `mistune.html`. The `"table"` plugin is needed for Markdown tables.
- Markdown files are the only store of content. Do not add a database.

## Commands

```text
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

Add dependencies only with `uv add` or `uv add --dev`, only when a slice
needs them, and update `TECH_STACK.md` in the same change.

## Testing

Test Domain directly, Application with the fakes in `tests/conftest.py`,
Infrastructure with pytest's `tmp_path`, the CLI with Typer's `CliRunner`,
and the web with Flask's test client. Never start a real server in tests.

Use an isolated wiki folder for tests and manual checks. Use pytest's
`tmp_path` in tests and point `SIMPLEWIKI_HOME` at a temporary folder for
manual CLI checks. Never use personal notes as test data or run checks
that write to the default wiki folder.
