# SimpleWiki Technology Stack

**Status: locked.** This is the authoritative list of tools and libraries.
Add a new dependency only when a planned slice needs it, and update this
document in the same pull request. Do not swap a listed choice for an
alternative without first changing this document.

Terms in *italics* are explained in the [glossary](./GLOSSARY.md).

## 1. Design goals

- Keep the number of tools and ideas small, for contributors with limited
  software development experience.
- Use Python and server-rendered web pages. Avoid separate services,
  databases and JavaScript build tools.
- Work fully offline on one computer. The only optional network use is a
  local AI server in Phase 6.
- Keep Markdown files with YAML frontmatter as the only store of content.

## 2. Runtime libraries

| Area | Choice | How it is used | From phase |
| --- | --- | --- | --- |
| Language | Python 3.12 or newer | Everything | 1 |
| Command line | Typer | The `wiki` command and its subcommands | 1 |
| Frontmatter | `python-frontmatter` | Splits a page file into frontmatter and body, and joins them again | 1 |
| YAML | PyYAML | Used by `python-frontmatter`; also reads `config.yaml` and `_section.yaml` | 1 |
| Web framework | Flask | The web interface | 3 |
| Templates | Jinja2 (comes with Flask) | HTML pages. Do not add another template engine. | 3 |
| Markdown to HTML | Mistune 3 | Renders page bodies in Reader Mode | 3 |
| Forms and CSRF | Flask-WTF | Web forms and *CSRF* protection. No login or accounts. | 3 |
| AI client | `openai` Python package | Talks to a local OpenAI-compatible server such as Ollama, using a custom `base_url` | 6 |
| Logging | Python's built-in `logging` | Diagnostic messages. No logging service. | 1 |

### 2.1 Required settings for safety

These settings are **required**. Each has a test.

**Mistune must escape raw HTML.** Create the renderer like this:

```python
import mistune

render_markdown = mistune.create_markdown(escape=True, plugins=["table"])
```

The `"table"` plugin is required for Markdown tables. Without it, a table
is shown as plain text with pipe characters instead of a table.

Do **not** use the ready-made `mistune.html` object. In Mistune 3 it is
created with `escape=False`, which means HTML typed into a page (for example
a `<script>` tag) would run in the browser. Mistune's HTML renderer also
blocks dangerous link types such as `javascript:` links; keep a test for
this, including after Phase 4 adds inline wiki link and `attachment:` handling.

**The Flask server must be safe by default:**

- Listen on `127.0.0.1` (this computer only) unless the user passes `--lan`.
- Never turn on debug mode. Flask's debugger lets anyone who can reach the
  server run code on the computer.
- Turn off the automatic reloader (`use_reloader=False`). It is not needed,
  and it would open the browser twice.
- Set `SECRET_KEY` to a new random value each time the server starts, using
  `secrets.token_hex(32)`. Flask-WTF uses it to sign CSRF tokens. A new key
  on each start means forms that were open before a restart must be
  reloaded; that is acceptable.
- Set `MAX_CONTENT_LENGTH` and `MAX_FORM_MEMORY_SIZE` to limit the size of form
  submissions and, from Phase 4, uploads. Phase 3 sets both to 1 MB so a long
  page body is not rejected by Flask's smaller default form limit. Phase 4
  raises both to 10 MB to match the per-file attachment upload limit.

**How the forms use Flask-WTF.** Flask-WTF has no type information, and a
form class based on its `FlaskForm` would fail strict mypy. So the web layer
uses `CSRFProtect(app)` from Flask-WTF to protect every POST request, and
plain `wtforms.Form` classes (which are typed) for the fields. Each form
template adds the token with `csrf_token()`. A missing or expired token
gives a 400 page that asks the user to reload and try again.

Flask's built-in server is the only web server. Do not add a production web
server, reverse proxy, containers or cloud hosting.

## 3. User interface rules

- Use ordinary HTML forms, Jinja templates and one small plain CSS file.
- Do not add Bootstrap, PicoCSS, HTMX, React, Vue, Node.js, npm or any
  frontend build step.
- Use full-page form submissions and links. Add JavaScript only when a
  requirement cannot reasonably be met with HTML and CSS. On phones, Phase 3
  shows the page content first and the page list below it, with a "Pages"
  link in the header, so it needs no JavaScript.
- Make the layout responsive with plain CSS.

## 4. Development tools

| Area | Choice | Command |
| --- | --- | --- |
| Project settings | `pyproject.toml` (PEP 621 format) | — |
| Package and environment manager | uv | `uv sync --group dev` |
| Lock file | `uv.lock`, committed to Git | `uv lock` (run automatically by `uv add`) |
| Build backend | Hatchling, using the `src/` layout | — |
| Tests | pytest and pytest-cov | `uv run pytest` |
| Linter | Ruff | `uv run ruff check .` |
| Formatter | Ruff | `uv run ruff format .` (to fix), `uv run ruff format --check .` (to check) |
| Type checker | mypy, in strict mode | `uv run mypy` |
| YAML type information | `types-PyYAML` | Used by mypy only |
| WTForms type information | `types-WTForms` | Used by mypy only (from Phase 3) |

Notes:

- **Adding a dependency.** Use `uv add <package>` for a runtime library and
  `uv add --dev <package>` for a development tool. Never install packages
  into the project environment by hand with `pip`. Commit `pyproject.toml`
  and `uv.lock` together.
- **Why a type checker.** The Application's ports are `typing.Protocol`
  classes. Python itself never checks that an adapter really matches its
  port; mypy does. Configure mypy in `pyproject.toml` with `strict = true`
  and `files = ["src", "tests"]`. If mypy reports that a library has no type
  information, first look for a `types-<name>` package; otherwise add a
  narrow `ignore_missing_imports` override for that one library and note it
  here. Flask-WTF has such an override (`flask_wtf`), because it has no
  type information and no `types-` package.
- **Coverage.** Use `uv run pytest --cov=simplewiki` when it is useful.
  There is no required coverage percentage.

### 4.1 Python versions

- The minimum supported version is Python 3.12 (`requires-python = ">=3.12"`).
- `.python-version` contains `3.12`, so `uv` uses Python 3.12 for local
  development. If Python 3.12 is not installed, `uv` downloads it.
- CI tests both Python 3.12 and the newest stable Python (3.14 at the time of
  writing). This catches problems with both old and new versions.

## 5. Repository files

These files are created in Phase 1 and kept up to date:

| File | Purpose |
| --- | --- |
| `pyproject.toml` | Project details, dependencies, and settings for pytest, Ruff and mypy |
| `uv.lock` | Exact versions of every dependency |
| `.python-version` | The Python version uv uses locally |
| `.gitignore` | Files Git must not track: `.venv/`, `__pycache__/`, `*.egg-info/`, `dist/`, `build/`, `.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/`, `.coverage`, `htmlcov/`, and `/wiki/` and `/SimpleWiki/` as a safety net against committing personal notes |
| `.gitattributes` | `* text=auto eol=lf`, so files have the same line endings on Windows and Linux and formatting checks agree |
| `LICENSE` | The licence under which the code is shared. The repository owner chooses it (MIT is a common choice for learning projects). |
| `.vscode/extensions.json` | Recommends the Python, Pylance and Ruff extensions |
| `.vscode/settings.json` | Format on save with Ruff; use the pytest test explorer; use `.venv` as the interpreter |
| `.github/workflows/ci.yml` | Runs the checks on every push and pull request |
| `.github/dependabot.yml` | Weekly update proposals for the `uv` and `github-actions` ecosystems |

Do not commit virtual environments, caches, secrets, build output or wiki
content.

## 6. Source control and continuous integration

- Use Git locally and GitHub to host the code
  (`https://github.com/derekbez/simplewiki`).
- **Branches and pull requests.** Work in slices and keep each change easy
  to review. Use either one branch and pull request per slice (for example
  `phase1/slice-1.3-slug`) or one branch and pull request per phase with
  focused commits (for example `phase3/web-ui`). Track each slice's "done
  when" checks as you go.
- **CI** (*continuous integration*) runs on GitHub Actions for every push and
  pull request. It runs on `ubuntu-latest` and `windows-latest`, with Python
  3.12 and the newest stable Python. Each run does the following:

  ```text
  uv sync --locked --group dev
  uv run ruff check .
  uv run ruff format --check .
  uv run mypy
  uv run pytest
  ```

  Use the official `astral-sh/setup-uv` action to install uv.
- **Branch protection.** In the GitHub repository settings, protect `main`:
  require a pull request and require the CI checks to pass before merging.
- **Wiki content is separate.** Hosting the code on GitHub does not publish
  anyone's wiki. Wiki content lives in the user's wiki folder (see the
  [specification](./specification.md#3-the-wiki-folder)).

## 7. Dependencies by phase

| Phase | Runtime libraries added | Development tools added |
| --- | --- | --- |
| 1 | Typer, `python-frontmatter`, PyYAML | pytest, pytest-cov, Ruff, mypy, `types-PyYAML` |
| 2 | — | — |
| 3 | Flask, Mistune, Flask-WTF | `types-WTForms` |
| 4 | — (uploads use Flask) | — |
| 5 | — | — |
| 6 | `openai` | — |
| 7 | To be decided at the start of the phase (possibly a small JavaScript graph library) | — |

## 8. Commands contributors need

### 8.1 First-time setup

1. Install Git and Visual Studio Code.
2. Install uv. On Windows, run this in PowerShell:

   ```powershell
   winget install --id=astral-sh.uv -e
   ```

   On macOS or Linux, follow the instructions at
   <https://docs.astral.sh/uv/getting-started/installation/>.
3. Clone the repository and open the folder in VS Code. Accept the
   recommended extensions.
4. Install the project and its development tools:

   ```text
   uv sync --group dev
   ```

### 8.2 Every day

```text
uv run wiki --help            Show the wiki commands.
uv run pytest                 Run the tests.
uv run ruff format .          Fix formatting.
uv run ruff check .           Find common mistakes.
uv run mypy                   Check types.
uv run wiki serve             Start the web interface (from Phase 3).
```

Run all four checks (`pytest`, `ruff check`, `ruff format --check` and
`mypy`) before opening a pull request. They are the same checks that CI runs.

### 8.3 Using SimpleWiki for real notes

To use the `wiki` command from any folder, without the source code:

```text
uv tool install git+https://github.com/derekbez/simplewiki
wiki --help
```

To get the newest version later, run `uv tool upgrade simplewiki`.
