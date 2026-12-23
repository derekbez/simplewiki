# SimpleWiki

SimpleWiki is a small, file-based wiki for personal notes. It is a learning
and teaching project, and it always runs on your own computer.

Every page is an ordinary Markdown file with a short block of YAML
frontmatter at the top, so you can read and edit your notes with any text
editor, with or without SimpleWiki.

## Project status

Phases 1 and 2 are complete, and Phase 3 is implemented and awaiting final
local network and phone verification (see
[Phase 3: Web interface](./.knowledge/Phase3_Web_UI.md)). You can add,
view, list, search, edit, rename and delete pages from the `wiki` command
line or from a web browser with `wiki serve`. SimpleWiki warns about
broken or hand-edited files rather than crashing. The next phase is
[Phase 4: Wiki links and attachments](./.knowledge/Phase4_Links_Attachments.md),
which is still a draft.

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

- [x] **Phase 1: Scaffold.** Project setup, automated checks, and
  `wiki add` and `wiki view` working end to end.
- [x] **Phase 2: Command line.** List (with warnings), search, edit, rename,
  delete and home.
- [ ] **Phase 3: Web interface.** A local browser interface, with optional
  home network access (implemented; awaiting final LAN/phone verification).
- [ ] **Phase 4: Wiki links and attachments.** Links, backlinks, dead links,
  attachments and related pages.
- [ ] **Phase 5: Sections.** Group pages into section folders.
- [ ] **Phase 6: Local AI assistance.** Suggestions from a local
  OpenAI-compatible server such as Ollama.
- [ ] **Phase 7: Alternative views.** Tags view and graph view.

## Installing for everyday use

To use the `wiki` command from any folder without cloning the repository,
install [uv](https://docs.astral.sh/uv/getting-started/installation/) and
run:

```text
uv tool install git+https://github.com/derekbez/simplewiki
wiki --help
```

To get the newest version later, run:

```text
uv tool upgrade simplewiki
```

## Commands

```text
wiki --home <folder> <command> ...     Use this wiki folder for one run.
wiki add <title> [--content TEXT]      Create a new page.
wiki view <page-id>                    Print a page's complete Markdown source.
wiki list                              List all pages, with warnings for problem files.
wiki search <query>                    Find pages by title or body text.
wiki edit <page-id>                    Edit a page's body in your text editor.
wiki rename <page-id> <new title>      Change a page's title, slug and filename.
wiki delete <page-id> [--yes]          Move a page to the trash folder.
wiki home [--set <folder>]             Show where the wiki folder is, or save a new one.
wiki serve [--lan] [--port N] [--no-browser]
                                       Start the web interface.
```

Example workflow:

```text
wiki add "Flowers and Trees" --content "Notes about flowers."
wiki list
wiki search flowers
wiki view flowers-and-trees
wiki edit flowers-and-trees
wiki rename flowers-and-trees "Garden Notes"
wiki delete garden-notes
```

## Using the web interface

Run:

```text
wiki serve
```

SimpleWiki starts a small web server and opens `http://127.0.0.1:5000` in
your browser. From there you can read, add, search, edit, rename and delete
pages. The web page also lets you edit a page's tags, summary, author and
status, which the command line does not. Press Ctrl+C in the terminal to
stop the server.

Options:

- `--port N` uses another port, for example `wiki serve --port 5001`. If
  port 5000 is already in use, SimpleWiki tells you which port to try next.
  On macOS, port 5000 is often used by AirPlay Receiver, so use
  `--port 5001`.
- `--no-browser` starts the server without opening a browser.
- `--lan` makes the wiki available to other devices on your network, such
  as your phone. Without `--lan`, only your own computer can reach it.

> **Warning:** SimpleWiki has no accounts or passwords. With `--lan`,
> anyone on your network can read and change your wiki. Only use `--lan` on
> a network you trust, such as your home network, and never forward the
> port to the internet.

## Using SimpleWiki on your phone

1. Connect your computer and your phone to the same home Wi-Fi network.
2. On your computer, run `wiki serve --lan`.
3. On Windows, Windows Defender Firewall may ask whether Python can use the
   network. Choose **Private networks** only.
4. SimpleWiki prints two addresses. On your phone, open the
   "On your network" address in the browser, for example
   `http://192.168.1.50:5000`.
5. When you have finished, press Ctrl+C on your computer to stop the
   server.

If SimpleWiki prints `address not found`, check that your computer is
connected to the network. You can also find its address in your network
settings.

On a phone, each page shows its content first. Tap **Pages** at the top to
jump to the list of pages.

## Choosing a text editor for `wiki edit`

`wiki edit` opens the page body in the editor set in your `VISUAL` or
`EDITOR` environment variable. If neither is set on Windows, SimpleWiki
uses Notepad. On macOS and Linux, set `EDITOR` first.

**Windows (PowerShell):**

```powershell
# For the current terminal session:
$env:EDITOR = "code --wait"

# Or save it permanently for your user account:
[Environment]::SetEnvironmentVariable("EDITOR", "code --wait", "User")
```

**macOS and Linux (bash or zsh):**

```sh
# For the current terminal session:
export EDITOR=nano

# To keep it permanently, add that line to ~/.zshrc (macOS) or ~/.bashrc (Linux).
# For Visual Studio Code, use:
export EDITOR="code --wait"
```

## Where your notes are stored

Your notes are kept in a `SimpleWiki` folder in your home folder, **not**
in this repository:

- Windows: `C:\Users\<your name>\SimpleWiki`
- macOS: `/Users/<your name>/SimpleWiki`
- Linux: `/home/<your name>/SimpleWiki`

To use another folder for one run, put `--home` before the command, for
example:

```text
wiki --home D:\Wiki\my-wiki add "Flowers and Trees"
wiki --home F:\project-wiki list
```

Every command in that run uses the folder you gave, and SimpleWiki creates
it if it does not exist yet. The flag does not change the folder used by
later runs.

To use another folder for all future runs, save it with `wiki home --set`:

```text
wiki home --set D:\Wiki\my-wiki
```

SimpleWiki creates the folder if it does not exist yet, and saves the
choice in a small file in your home folder. Run `wiki home` at any time to
print the active wiki folder. To switch to a different folder, run
`wiki home --set` again with the new folder.

The order of precedence is: `--home` for one run, then the
`SIMPLEWIKI_HOME` environment variable, then the folder saved with
`wiki home --set`, then the default folder. If `SIMPLEWIKI_HOME` is set,
`wiki home --set` still saves the folder but warns that the environment
variable will keep being used until you unset it.

To use another folder for all runs without saving a choice, set the
`SIMPLEWIKI_HOME` environment variable to that folder's path.

If `wiki serve` is already running, it keeps serving the old folder until
you stop it and start it again. The browser interface does not change the
wiki folder; use `wiki home --set` from the command line, then restart
`wiki serve`.

### Restoring a deleted page from the trash

`wiki delete` never destroys a file. It moves the page into the `trash`
folder inside your wiki folder with a timestamp added to its name, for
example `trash/garden-notes--20261204T120000Z.md` (or
`trash/nature/composting--20261204T120000Z.md` for a page in a section).

To restore a page:

1. Run `wiki home` to find your wiki folder.
2. Move the file from `trash/` back into `pages/` (or back into its section
   folder under `pages/`).
3. Rename the file to remove the `--<timestamp>` suffix (for example back
   to `garden-notes.md`), then run `wiki list` to check it.

SimpleWiki never empties the `trash` folder automatically. You can delete
files from `trash/` yourself whenever you no longer need them.

## Getting started (for contributors)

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

5. To try the commands without using your own wiki, set a temporary wiki
   folder. In PowerShell, run:

   ```powershell
   $env:SIMPLEWIKI_HOME = Join-Path ([System.IO.Path]::GetTempPath()) "simplewiki-$([guid]::NewGuid())"
   ```

   In bash or zsh, run `export SIMPLEWIKI_HOME="$(mktemp -d)/wiki"`.
   Then run:

   ```text
   uv run wiki add "Flowers and Trees" --content "Notes about flowers."
   uv run wiki view flowers-and-trees
   ```

   `wiki view` prints the complete Markdown file, including its YAML
   frontmatter. When you have finished, unset `SIMPLEWIKI_HOME` before
   using your own wiki (`Remove-Item Env:\SIMPLEWIKI_HOME` in PowerShell,
   or `unset SIMPLEWIKI_HOME` in bash or zsh).

See [TECH_STACK.md](./.knowledge/TECH_STACK.md#8-commands-contributors-need)
for more detail, and for how to install SimpleWiki for everyday use.
