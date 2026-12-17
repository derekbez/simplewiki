# SimpleWiki Technology Stack

**Status: Locked for the MVP.** This document is the authoritative list of
technology choices. New dependencies should be added only when a planned
feature needs them; do not introduce alternatives to the choices below
without updating this document.

## Design goals

- Keep the number of tools and concepts small for contributors who are new to
  software development.
- Prefer Python libraries and server-rendered pages over separate services,
  databases, or frontend build systems.
- Keep the wiki usable on a local machine or trusted LAN without external
  services.
- Keep Markdown files with YAML frontmatter as the source of truth.

## Runtime and application

| Area | Locked choice | How it is used |
| --- | --- | --- |
| Language | Python 3.12+ | Application, CLI, web server, and tests |
| Web framework | Flask | Phase 2 web presentation adapter; it uses the same Application use cases as the CLI |
| CLI | Typer | The `wiki` command and subcommands |
| Templates | Jinja2, included with Flask | Server-rendered HTML; do not add a separate template engine |
| Markdown rendering | Mistune | Convert page bodies to HTML in Reader Mode; use its default escaped renderer so raw HTML and unsafe URL schemes are not trusted |
| Frontmatter | `python-frontmatter` | Read and write Markdown YAML frontmatter |
| YAML | PyYAML | Parse the wiki's YAML configuration and support frontmatter handling |
| Forms and CSRF | Flask-WTF | Phase 2 HTML forms and CSRF protection; no login or user-account system |
| Page storage | UTF-8 Markdown files with YAML frontmatter | Stored under the configured wiki directory; no database or ORM |

Flask's built-in server is the only server required for this personal project.
It is for local-machine or trusted-LAN use, not public internet hosting. The
server has no authentication or HTTPS. Do not add a production deployment
stack, reverse proxy, container platform, or external service for the MVP.

## User interface

- Use ordinary HTML forms, Jinja templates, and a small amount of plain CSS.
- Do not add Bootstrap, PicoCSS, HTMX, React, Vue, Node.js, npm, or a frontend
  build pipeline for the MVP.
- Prefer full-page form submissions and navigation. Add client-side JavaScript
  only if a concrete requirement cannot be met simply with HTML and Flask.
- Keep the layout responsive using CSS in the application; do not add a UI
  framework solely for responsive behavior.

## Packaging and development tools

| Area | Locked choice | Standard workflow |
| --- | --- | --- |
| Project metadata | `pyproject.toml` using PEP 621 | Runtime and development dependencies live in one project manifest |
| Package/dependency manager | `uv` | `uv sync --group dev` installs the locked development environment |
| Lock file | `uv.lock` | Commit it to GitHub and use locked installs in CI |
| Build backend | Hatchling | Build the Python package from the `src/` layout |
| Tests | pytest and pytest-cov | `uv run pytest`; use coverage reporting when useful, without requiring a coverage threshold for the MVP |
| Lint and formatting | Ruff | `uv run ruff check .` and `uv run ruff format --check .` |
| Logging | Python standard-library `logging` | No third-party logging service |

Use `uv add <package>` for a runtime dependency and `uv add --dev <package>`
for a development dependency. Do not install dependencies manually into the
project environment; update `pyproject.toml` and `uv.lock` together.

The target directory layout is `src/simplewiki/` with separate Domain,
Application, Infrastructure, and Presentation modules, plus an isolated
composition root. See [ARCHITECTURE.md](./ARCHITECTURE.md) for dependency
rules.

## Source control and CI

- Use Git for local version control and GitHub as the hosted source
  repository.
- Commit application source, documentation, tests, `pyproject.toml`, and
  `uv.lock`. Use short-lived branches and pull requests for changes.
- Use GitHub Actions for continuous integration. Run tests and Ruff checks on
  Windows and Ubuntu with Python 3.12.
- Do not commit virtual environments, caches, secrets, or generated build
  output.
- GitHub source control for the application does not automatically mean that
  personal wiki content is published to GitHub. Wiki data remains in its
  configured filesystem location; decide separately if a user wants to
  version or back up that data with Git.

## Phase-by-phase dependencies

### Phase 0 and Phase 1

Runtime dependencies:

- Typer
- `python-frontmatter`
- PyYAML

Development dependencies:

- pytest
- pytest-cov
- Ruff

### Phase 2

Add only the components needed for the browser UI:

- Flask
- Mistune
- Flask-WTF

Jinja2 is already included with Flask. No JavaScript, CSS framework, database,
or additional web server is required.

## Commands contributors should know

```text
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run wiki --help
```

In Phase 2, `uv run wiki serve` starts the local/LAN web UI. The server is
unauthenticated and must not be exposed to the public internet.
