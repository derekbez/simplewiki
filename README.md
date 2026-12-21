# SimpleWiki

SimpleWiki is a small, file-based wiki for personal notes. It is a learning
and teaching project, and it always runs on your own computer.

Every page is an ordinary Markdown file with a short block of YAML
frontmatter at the top, so you can read and edit your notes with any text
editor, with or without SimpleWiki.

## Project status

Detailed plans for Phases 1 to 3 and draft plans for Phases 4 to 7 are
written. **The application has not been built yet**, so there is no `wiki`
command to install or run. The next step is [Phase 1: Scaffold](./.knowledge/Phase1_Scaffold.md), starting with
Slice 1.1.

## Core principles

- **Markdown first.** Content is stored as readable Markdown.
- **Files are the source of truth.** There is no database. Any index or cache
  can be deleted and rebuilt from the files.
- **Simple to learn from.** A small Python stack, clear layers and small
  steps.
- **Built in slices.** Each phase is split into small slices. Each slice adds
  something that works, without rewriting earlier work.
- **Local by design.** The web interface is available only on your own
  computer unless you choose `wiki serve --lan`. There are no accounts or
  passwords, so never make it reachable from the internet.
- **Tolerant of hand edits.** Broken or incomplete files produce warnings,
  not crashes, and saving a page repairs it.

## Documentation

Start with the glossary if you are new to these ideas.

| Document | What it covers |
| --- | --- |
| [Glossary](./.knowledge/GLOSSARY.md) | Plain explanations of the terms used |
| [Specification](./.knowledge/specification.md) | What SimpleWiki does, and the rules for files, pages and sections |
| [Architecture](./.knowledge/ARCHITECTURE.md) | Where code goes, and which parts may use which |
| [Technology stack](./.knowledge/TECH_STACK.md) | Tools, libraries, settings and commands |
| [User journeys](./.knowledge/user_journeys.md) | Step-by-step examples of using SimpleWiki |
| [Phase 1: Scaffold](./.knowledge/Phase1_Scaffold.md) | Project setup, checks, `wiki add` and `wiki view` |
| [Phase 2: Command line](./.knowledge/Phase2_CLI.md) | `list`, `search`, `edit`, `rename`, `delete`, `home` and problem warnings |
| [Phase 3: Web interface](./.knowledge/Phase3_Web_UI.md) | `wiki serve` and the browser interface |
| [Phase 4: Wiki links and attachments](./.knowledge/Phase4_Links_Attachments.md) | Draft plan: links, backlinks, dead links, attachments, related pages |
| [Phase 5: Sections](./.knowledge/Phase5_Sections.md) | Draft plan: creating, moving and grouping by sections |
| [Phase 6: Local AI assistance](./.knowledge/Phase6_Local_AI.md) | Draft plan: suggestions and search by meaning from a local AI server |
| [Phase 7: Alternative views](./.knowledge/Phase7_Views.md) | Draft plan: tags view, sections view and graph view |

The Phase 4–7 plans are drafts. Review each one and add detail before
starting that phase.

## Roadmap

- [ ] **Phase 1: Scaffold.** Project setup, automated checks, and
  `wiki add` and `wiki view` working end to end.
- [ ] **Phase 2: Command line.** List (with warnings), search, edit, rename,
  delete and home.
- [ ] **Phase 3: Web interface.** A local browser interface, with optional
  home network access.
- [ ] **Phase 4: Wiki links and attachments.** Links, backlinks, dead links,
  attachments and related pages.
- [ ] **Phase 5: Sections.** Group pages into section folders.
- [ ] **Phase 6: Local AI assistance.** Suggestions from a local
  OpenAI-compatible server such as Ollama.
- [ ] **Phase 7: Alternative views.** Tags view and graph view.

## Where your notes are stored

Your notes are kept in a `SimpleWiki` folder in your home folder (for
example `C:\Users\<your name>\SimpleWiki`), **not** in this repository. To
use another folder, set the `SIMPLEWIKI_HOME` environment variable. From
Phase 2, `wiki home` prints the location.

## Getting started (for contributors)

These commands will work once Phase 1, Slice 1.1 is complete.

1. Install [Git](https://git-scm.com/), [VS Code](https://code.visualstudio.com/)
   and [uv](https://docs.astral.sh/uv/getting-started/installation/). On
   Windows you can install uv with `winget install --id=astral-sh.uv -e`.
2. Clone this repository and open it in VS Code. Accept the recommended
   extensions.
3. Install the project and its tools:

   ```text
   uv sync --group dev
   ```

4. Check that everything works:

   ```text
   uv run wiki --help
   uv run pytest
   uv run ruff check .
   uv run ruff format --check .
   uv run mypy
   ```

See [TECH_STACK.md](./.knowledge/TECH_STACK.md#8-commands-contributors-need)
for more detail, and for how to install SimpleWiki for everyday use.
