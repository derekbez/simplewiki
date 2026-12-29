# SimpleWiki Specification

This document describes **what** SimpleWiki does. It is the authoritative
source for product behaviour and for the rules about how pages are stored.

- For **where code goes**, read [ARCHITECTURE.md](./ARCHITECTURE.md).
- For **which tools and libraries** to use, read [TECH_STACK.md](./TECH_STACK.md).
- For **step-by-step work**, read the phase documents listed in
  [Phases](#phases).
- For unfamiliar terms, read the [glossary](./GLOSSARY.md).

---

## 1. Project overview

SimpleWiki is a small wiki for personal notes. It is a learning and teaching
project, and it always runs on your own computer.

Every page is a Markdown file with a short block of YAML frontmatter at the
top. You can read and edit these files with any text editor, even without
SimpleWiki. The files are the only copy of your content; there is no database.

The project aims to be:

- easy to understand, for people with limited software development
  experience;
- easy to install, run and back up;
- built in small, working steps, where each step adds something useful and
  does not require earlier work to be rewritten.

---

## 2. Core principles

1. **Markdown first.** All content is stored as Markdown text.
2. **Files are the source of truth.** SimpleWiki may build indexes or caches
   to make things faster, but these must be disposable. Deleting them must
   never lose information, because they can be rebuilt from the files.
3. **No database.** Every feature up to and including Phase 7 works from the
   filesystem alone.
4. **Local by design.** SimpleWiki runs on your computer. The web server
   listens only on your own computer unless you explicitly ask it to accept
   connections from your local network. There are no user accounts, no login
   and no HTTPS.
5. **Friendly words.** The interface uses plain terms such as Page, Section,
   Tag and Related pages. Where a precise technical term is needed, use it
   and explain it.
6. **Tolerant of hand edits.** Because people can edit the files directly,
   SimpleWiki must cope with files that are incomplete or slightly wrong. It
   warns about problems and helps the user fix them; it never crashes or
   deletes content because a file is unusual.

---

## 3. The wiki folder

### 3.1 Where the wiki lives

The **wiki folder** (also called the *wiki home*) holds all of a user's pages.

- Default location: a folder called `SimpleWiki` in the user's home folder.
  - Windows: `C:\Users\<your name>\SimpleWiki`
  - macOS: `/Users/<your name>/SimpleWiki`
  - Linux: `/home/<your name>/SimpleWiki`
- To use a different folder for one run, put `--home` before the command,
  for example `wiki --home D:\Wiki\my-wiki add "Flowers and Trees"`. Every
  command in that run uses that folder, and SimpleWiki creates it if it
  does not exist yet. `--home` takes precedence over `SIMPLEWIKI_HOME` and
  the default, but it does not change the folder used by later runs.
- To use a different folder for all future runs, run
  `wiki home --set <folder>`. SimpleWiki creates the folder if it does not
  exist yet and saves the choice in `~/.simplewiki/home` (a file in the
  user's home folder, outside every wiki folder). Run `wiki home --set`
  again to switch to a different folder. The order of precedence is:
  `--home` for one run, then `SIMPLEWIKI_HOME`, then the saved folder,
  then the default. A running `wiki serve` keeps serving the folder it
  started with until it is restarted; the browser interface does not
  change the wiki folder.
- To use a different folder for all runs without saving a choice, set the
  `SIMPLEWIKI_HOME` environment variable to the full path of that folder.
- If the folder does not exist, SimpleWiki creates it the first time any
  command needs it, and prints this message to standard error:

  ```text
  Created a new wiki at C:\Users\<your name>\SimpleWiki
  ```

- `wiki home` prints the location of the wiki folder (Phase 2).

The wiki folder is deliberately **not** inside the source code repository.
This stops personal notes from being committed to GitHub by accident. Whether
a user backs up their wiki folder with Git, OneDrive or anything else is their
own choice.

### 3.2 What is inside the wiki folder

```text
SimpleWiki/
├── config.yaml              Settings. Empty until a feature needs settings.
├── pages/                   All pages live under this folder.
│   ├── flowers-and-trees.md         A page with no section.
│   └── nature/                      A section folder.
│       ├── _section.yaml            Section settings (from Phase 5).
│       └── composting.md            A page in the "nature" section.
├── trash/                   Deleted pages (created on first delete, Phase 2).
└── attachments/             Images and files (from Phase 4).
```

Rules for the `pages` folder:

- Only files ending in `.md` are pages. Other files are ignored.
- Files and folders whose names start with `.` or `_` are ignored. This lets
  other tools keep their own hidden folders (for example `.obsidian`) and
  lets SimpleWiki keep settings files such as `_section.yaml`.
- Pages may be directly inside `pages/`, or inside **one** level of section
  folder. Pages in deeper folders are not opened; they are reported as
  problems (see [section 6](#6-page-problems-and-warnings)).

---

## 4. Pages

### 4.1 What a page file looks like

A page file has a frontmatter block between two `---` lines, followed by the
Markdown body.

```markdown
---
title: Flowers and Trees
slug: flowers-and-trees
author: ''
created: '2026-12-04T12:00:00Z'
updated: '2026-12-04T12:00:00Z'
tags: []
summary: ''
status: draft
---
Notes about flowers.
```

SimpleWiki does not add a heading to the body. The title is shown from the
frontmatter.

### 4.2 Frontmatter fields

| Field | Type | Meaning | New page default |
| --- | --- | --- | --- |
| `title` | text | The human-readable page name. | The title the user typed, with spaces trimmed from each end |
| `slug` | text | A copy of the page's filename without `.md`. Kept for readability; the filename always wins. | Generated from the title |
| `author` | text | Optional author name. | `''` (empty) |
| `created` | timestamp | When the page was created. Never changed after that. | The current time |
| `updated` | timestamp | When SimpleWiki last saved the page. | The current time |
| `tags` | list of text | Optional labels. | `[]` (empty list) |
| `summary` | text | Optional one-line description. | `''` (empty) |
| `status` | `draft` or `published` | A label for the user's own use. It does not change any behaviour. | `draft` |

Rules for writing frontmatter:

- **Timestamps** are always UTC (Coordinated Universal Time), written as text
  in the form `YYYY-MM-DDTHH:MM:SSZ`, for example `2026-12-04T12:00:00Z`.
  YAML may put quotes around them; that is fine. Seconds are the smallest
  unit; fractions of a second are dropped.
- When **reading**, SimpleWiki accepts a timestamp written as text or one
  that YAML has already converted into a date and time. A timestamp with no
  time zone is treated as UTC.
- Fields are always written in the order shown in the table above.
- **Unknown fields are kept.** If a user or another tool has added extra
  frontmatter fields, SimpleWiki keeps them, unchanged, after its own fields
  whenever it saves the page.
- The section is **not** stored in frontmatter. The folder a page is in
  decides its section. This means a user can move a page to another section
  by moving the file, and nothing gets out of step.
- Files are always read and written as UTF-8 and always end with a newline.

### 4.3 Slugs

A **slug** is the short, web-safe name used for a page's filename and web
address. SimpleWiki makes a slug from a title like this:

1. Trim spaces from each end of the title.
2. Apply Unicode NFKD normalisation. This splits accented letters into a
   plain letter plus an accent mark, so `é` becomes `e` + accent.
3. Remove every character that is not plain ASCII (this drops the accent
   marks).
4. Change all letters to lower case.
5. Replace each run of characters that are not `a`–`z` or `0`–`9` with a
   single hyphen (`-`).
6. Remove hyphens from the start and end.
7. If nothing is left, the title is invalid.

Examples:

| Title | Slug |
| --- | --- |
| `Flowers and Trees` | `flowers-and-trees` |
| `  Café & Crème!  ` | `cafe-creme` |
| `ESP32 Display -- v2` | `esp32-display-v2` |
| `日本語` | *invalid: no ASCII letters or digits remain* |
| `!!!` | *invalid* |

This is ASCII folding, not translation. Titles written only in scripts that
do not fold to ASCII letters (for example Japanese or Arabic) are rejected,
with a message asking the user to include some Latin letters or digits.

A valid slug matches this pattern: lower-case letters and digits, with single
hyphens between groups (`^[a-z0-9]+(-[a-z0-9]+)*$`).

### 4.4 Sections

A **section** is a folder that groups related pages, for example `nature` or
`projects`. Sections are a full feature in Phase 5, but **page identity
includes the section from Phase 1**. This means sections can be added later
without changing how pages are identified, stored or linked.

- A section folder name follows the same rules as a slug.
- Sections are one level deep. A section cannot contain another section.
- From Phase 5, a section folder may contain `_section.yaml` with a display
  title, for example `title: Nature Notes`. Without it, the folder name is
  shown.
- Before Phase 5, SimpleWiki creates pages only directly inside `pages/`, but
  it lists, opens, edits and searches pages that a user has put inside a
  section folder by hand.

### 4.5 Page IDs

A **page ID** identifies exactly one page. It is the page's path inside the
`pages` folder, without `.md`, always using a forward slash.

| File | Page ID |
| --- | --- |
| `pages/flowers-and-trees.md` | `flowers-and-trees` |
| `pages/nature/composting.md` | `nature/composting` |

Rules:

- A page ID is either `<slug>` or `<section>/<slug>`.
- Page IDs are unique. The same slug may be used in two different sections:
  `nature/composting` and `projects/composting` are different pages.
- Two titles that produce the same slug in the same section are duplicates.
  The second page is refused with a clear message. SimpleWiki never
  overwrites a page and never adds a number to make a slug unique.
- When a user types a page ID, SimpleWiki trims spaces, changes it to lower
  case and changes any backslash (`\`) to a forward slash, then checks that
  it is a valid page ID. So `Nature\Composting` finds `nature/composting`.
- The command line and web addresses always use page IDs, never titles.

---

## 5. Changing pages safely

These rules apply to every way of changing a page (command line or web).

- **Atomic writes.** SimpleWiki writes the new content to a temporary file in
  the same folder, then replaces the page file in one step. If the computer
  crashes part-way through, the user has either the old page or the new
  page, never half of one.
- **No silent overwrites.** Creating, renaming or moving a page never
  replaces an existing page.
- **Conflict check.** When a page is opened for editing, SimpleWiki remembers
  its `updated` value. When saving, it checks that value again. If the page
  was saved by someone else in the meantime (for example in another browser
  tab), the save is refused with a clear message and the user's text is not
  lost.
- **Saving repairs a page.** Saving a page that has problems (see section 6)
  writes complete, valid frontmatter, using the fallback values that
  SimpleWiki showed the user.
- **No change, no save.** If an edit changes nothing, the file is not
  rewritten and `updated` is not changed.

---

## 6. Page problems and warnings

Because users can edit files by hand, some files will not match the rules.
SimpleWiki **reports** these problems; it does not refuse to start, crash or
change the file without being asked.

### 6.1 Problems with a page that can still be opened

| Problem code | When it happens | What SimpleWiki does instead |
| --- | --- | --- |
| `no-frontmatter` | The file has no frontmatter block. | Uses the whole file as the body. |
| `unreadable-frontmatter` | The frontmatter is not valid YAML, or is not a set of named fields. | Uses the **whole file, including the broken frontmatter text,** as the body, so nothing is lost. |
| `missing-fields` | One or more fields are missing or have the wrong type, for example no `title` or a `created` value that is not a date. | Uses a fallback value for each missing or wrong field. |
| `slug-mismatch` | The `slug` field is missing or differs from the filename. | Uses the filename. |

Fallback values:

- **title:** made from the filename. Replace hyphens with spaces and make the
  first letter upper case: `garden-ideas.md` becomes `Garden ideas`.
- **created** and **updated:** the file's last-modified time, in UTC.
- **tags:** an empty list. **author** and **summary:** empty text.
  **status:** `draft`.

### 6.2 Files that cannot be opened

| Problem code | When it happens |
| --- | --- |
| `invalid-name` | The file name (without `.md`) or its section folder name is not a valid slug, for example `My Notes.md` or `Projects/plan.md`. |
| `too-deep` | The file is more than one folder below `pages/`, for example `pages/a/b/page.md`. |
| `not-utf8` | The file is not valid UTF-8 text, so it cannot be read safely. |

These files have no valid page ID or cannot be read as text, so SimpleWiki
cannot open them. They are
listed separately with a suggested fix, such as "Rename to `my-notes.md`".

### 6.3 Where problems are shown

- `wiki list` shows each page's problems under that page, then lists files
  that cannot be opened, then prints a short note explaining how to fix them.
- `wiki view` prints the file as it is, then prints any problems to standard
  error.
- `wiki search` searches problem pages using their fallback title.
- The web interface marks problem pages in the navigation list and shows a
  warning box at the top of the page.
- Editing and saving a page (command line or web) repairs it.

---

## 7. Search

- Search looks for the query as plain text, not a pattern, in page titles and
  page bodies. It does not search other frontmatter fields.
- Upper and lower case are treated as the same.
- Spaces are trimmed from each end of the query. An empty query is an error.
- Each matching page appears once, in the same order as the page list.
- There is no ranking and there are no snippets (see the
  [wishlist](#wishlist)).

## 8. Page order

Wherever pages are listed (command line, navigation panel or search results),
sort them by title, ignoring upper and lower case (Python
`title.casefold()`). If two titles are the same, sort by page ID.

---

## Phases

SimpleWiki is built in phases. Each phase is split into small **slices**. A
slice is a piece of work small enough for one pull request, with one to three
"done when" checks.

| Phase | Name | Plan | Plan status |
| --- | --- | --- | --- |
| 1 | Scaffold | [Phase1_Scaffold.md](./Phase1_Scaffold.md) | Detailed |
| 2 | Command line | [Phase2_CLI.md](./Phase2_CLI.md) | Detailed |
| 3 | Web interface | [Phase3_Web_UI.md](./Phase3_Web_UI.md) | Detailed |
| 4 | Wiki links and attachments | [Phase4_Links_Attachments.md](./Phase4_Links_Attachments.md) | Decisions settled |
| 5 | Sections | [Phase5_Sections.md](./Phase5_Sections.md) | Draft |
| 6 | Local AI assistance | [Phase6_Local_AI.md](./Phase6_Local_AI.md) | Draft |
| 7 | Alternative views | [Phase7_Views.md](./Phase7_Views.md) | Draft |

The draft plans for Phases 4–7 list slices, outline steps, "done when" checks
and open questions. Before starting one of these phases, review its plan
against what has been built, settle its open questions, and add the same
level of detail as Phases 1–3: exact messages, tests and edge cases.

### Phase 1 – Scaffold

Set up the project, tools and automated checks, then build one thin feature
through every layer: `wiki add` and `wiki view`. See
[Phase1_Scaffold.md](./Phase1_Scaffold.md).

### Phase 2 – Command line

Complete the command line: `list` (with problem warnings), `search`, `edit`,
`rename`, `delete` and `home`. See [Phase2_CLI.md](./Phase2_CLI.md).

Command summary:

```text
wiki add <title> [--content TEXT]      Phase 1
wiki view <page-id>                     Phase 1
wiki list                               Phase 2
wiki search <query>                     Phase 2
wiki edit <page-id>                     Phase 2
wiki rename <page-id> <new title>       Phase 2
wiki delete <page-id> [--yes]           Phase 2
wiki home                               Phase 2
wiki serve [--lan] [--port N] [--no-browser]   Phase 3
```

### Phase 3 – Web interface

A browser interface served by `wiki serve`. By default it is available only
at `http://127.0.0.1:5000` on the user's own computer. `--lan` makes it
available to other devices on the local network, with a clear warning. See
[Phase3_Web_UI.md](./Phase3_Web_UI.md).

### Phase 4 – Wiki links and attachments (outline)

- **Wiki links.** `[[Composting]]` links to a page by title.
  `[[nature/composting]]` links to a page by page ID.
  `[[Composting|see composting]]` shows different link text. A title link
  looks first in the current page's section, then in the whole wiki. If more
  than one page matches, the link is shown as ambiguous with a list of
  choices.
- **Dead and ambiguous links.** Links to pages that do not exist are shown
  differently in Reader Mode and link to `/new?title=<target>`. Dead and
  ambiguous links are listed together on `/links/dead` (linked from the header
  and home page) and by `wiki links --dead`, clearly labelled as dead or
  ambiguous.
- **Backlinks.** Each page shows which other pages link to it (self-links are
  not counted). `wiki links <page-id>` prints outgoing links (with status) and
  backlinks.
- **Attachments.** Upload images (`.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`),
  `.pdf`, `.txt`, `.docx` and `.xlsx` files up to 10 MB from a separate upload
  form on the web edit page (`.svg` and `.html` are refused). Files are stored
  in `attachments/<page-id>/` (created lazily on first upload) and referenced
  from the page body as `attachment:<name>` so links survive renames and moves.
  Attachments can be deleted from the edit page. Deleting a page moves its
  attachments into the same `trash/` folder next to the page file.
- **Related pages.** Suggest up to 5 pages in Reader Mode that share tags or
  meaningful words (minimum score 2).

### Phase 5 – Sections (outline)

Because page IDs have included the section since Phase 1, this phase adds
features without changing how pages are stored.

- Create a section (`wiki section add <name>` and a web form). This creates
  the folder and `_section.yaml`.
- Add a page into a section (`wiki add <title> --section <name>` and a
  choice on the web form).
- Move a page between sections (`wiki move <page-id> <section>` and a web
  action). Moving changes the page ID; wiki links by title keep working.
- Rename a section and delete an empty section.
- The navigation panel groups pages under their sections.

### Phase 6 – Local AI assistance (outline)

- AI features use an **OpenAI-compatible API** running on the user's own
  computer, for example [Ollama](https://ollama.com) at
  `http://localhost:11434/v1`. LM Studio and llama.cpp's server also work.
- AI is **off by default**. It is turned on in `config.yaml` with a server
  address and model name.
- If the configured address is not on the user's own computer, SimpleWiki
  warns that page content will be sent to another machine.
- Suggested features: summary suggestions, tag suggestions, wiki link
  suggestions, related pages and semantic search (search by meaning). Any
  stored embeddings (number lists that represent meaning) are a disposable
  cache in the wiki folder.
- AI only **suggests**. The user must accept a suggestion before any page is
  changed.
- If the AI server is not running, AI features show a clear message and the
  rest of SimpleWiki keeps working.

### Phase 7 – Alternative views (outline)

- **Sections view:** the section tree (from Phase 5).
- **Tags view:** pages grouped by tag. A page can appear under several tags.
- **Graph view:** a picture of how pages link to each other. This probably
  needs a small JavaScript library; decide which one at the start of the
  phase and record it in [TECH_STACK.md](./TECH_STACK.md).

---

## Wishlist

Ideas that are not yet planned into a phase:

- Search snippets (a short extract around each match) and simple ranking.
- Update wiki links automatically when a page is renamed or moved.
- Publishing: static HTML export, PDF export, ZIP export, read-only website.
- Page templates.
- Daily notes and a journal mode.
- Collections: curated groups of pages, independent of sections.
- Custom page order within a section, stored in `_section.yaml`.
- Revision history in the web interface, using Git, for users who keep their
  wiki folder in Git.
- Restore from trash in the web interface.
