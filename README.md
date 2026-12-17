# SimpleWiki

SimpleWiki is an experimental, lightweight, file-based wiki for personal
knowledge management. Pages are human-readable Markdown files with YAML
frontmatter, so they remain accessible with ordinary text editors.

## Project status

The architecture, technology stack, and implementation plans for Phases 0-2
are documented. **The application itself has not been implemented yet**: there
is currently no installable `wiki` command or runnable web UI. Phase 0 is the
next milestone.

## Core principles

- **Markdown first:** Store content in readable Markdown.
- **Files are the source of truth:** The filesystem is authoritative; no
  database is planned for the MVP.
- **Simple to contribute to:** Use a small Python stack and clear boundaries
  between business rules, use cases, storage, and user interfaces.
- **Build incrementally:** Each phase adds usable value without rewriting the
  earlier layers.
- **Local by design:** The future web server is for a local machine or trusted
  LAN only; it will not include accounts or authentication and must not be
  exposed to the public internet.

## Project documentation

- [Architecture](./.knowledge/ARCHITECTURE.md) - bounded context, layer
  responsibilities, and dependency rules.
- [Technology stack](./.knowledge/TECH_STACK.md) - locked tools, dependencies,
  source control, and contributor commands.
- [Specification](./.knowledge/specification.md) - product behavior and
  functional requirements.
- [Phase 0: Scaffold MVP](./.knowledge/Phase0_Scaffold_MVP.md) - package,
  tests, filesystem adapter, and CLI foundation.
- [Phase 1: CLI MVP](./.knowledge/Phase1_CLI_MVP.md) - add, list, view, edit,
  and search behavior.
- [Phase 2: Web UI MVP](./.knowledge/Phase2_UI_MVP.md) - Flask server,
  browser interface, forms, and local/LAN constraints.
- [User journeys](./.knowledge/user_journeys.md) - expected flows across
  phases.

## Roadmap

- [ ] **Phase 0:** Scaffold MVP (installable package, architecture, filesystem
  storage, tests, and CLI vertical slice)
- [ ] **Phase 1:** CLI MVP (Add, List, View, Edit, Search)
- [ ] **Phase 2:** Web UI MVP (Flask-based local/LAN server)
- [ ] **Phase 3:** Wiki features (links, backlinks, attachments)
- [ ] **Phase 4:** Sections and hierarchy
- [ ] **Phase 5:** AI assistance
- [ ] **Phase 6:** Alternative knowledge views (Graph and Tags)

**Current next step:** Implement Phase 0. Its plan is documented; implementation
and acceptance checks remain.

## Getting started

There is no implementation to install or run yet. The intended development
tools and commands are documented in the [technology stack](./.knowledge/TECH_STACK.md)
and [Phase 0 plan](./.knowledge/Phase0_Scaffold_MVP.md). Once Phase 0 is
implemented, the planned workflow is:

```text
uv sync --group dev
uv run wiki --help
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The application source will be managed with Git and hosted on GitHub. Personal
wiki data will remain in its configured filesystem location; publishing or
backing it up through Git is a separate choice.
