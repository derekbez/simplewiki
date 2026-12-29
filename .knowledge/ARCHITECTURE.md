# SimpleWiki Architecture

This document explains **where code goes** and **which parts of the code may
use which other parts**. Read it before adding or moving code. Terms in
*italics* are explained in the [glossary](./GLOSSARY.md).

For product behaviour, read [specification.md](./specification.md). For tools
and libraries, read [TECH_STACK.md](./TECH_STACK.md).

## 1. The big picture

SimpleWiki is a small program with a few clearly separated parts. Each part
has one job:

| Part | Its job | Example |
| --- | --- | --- |
| **Domain** | The rules about pages that are always true. | "A slug is lower-case letters, digits and hyphens." |
| **Application** | The things a user can do (*use cases*). | "Add a page", "Rename a page". |
| **Infrastructure** | Talking to the outside world. | Reading and writing Markdown files. |
| **Presentation** | Talking to the user. | The `wiki` command line, the web pages. |
| **Composition root** | Starting the program and connecting the parts. | `bootstrap.py` |

Keeping these apart has three benefits:

- You can test the rules and use cases quickly, without touching real files.
- You can change how something is stored or shown without touching the rules.
- When you add a feature, it is clear which file it belongs in.

## 2. One bounded context

A *bounded context* is an area of a product with its own vocabulary and
rules. SimpleWiki has one: **Wiki**. Its vocabulary is Page, Page ID, Slug,
Section, Tag and Search.

The command line and the web interface are two ways of using the **same**
Wiki context. They share one page model and one set of rules; they must not
each have their own copy.

Search, tags, sections and links are features of the Wiki context. Only
create a second bounded context if a future feature develops its own separate
vocabulary and rules. The Phase 6 AI assistant does not need one: it is an
outside service used through a *port*.

## 3. Folder layout

```text
src/simplewiki/
├── __init__.py                  Package version.
├── bootstrap.py                 Composition root and the main() entry point.
├── domain/
│   ├── __init__.py
│   ├── exceptions.py            WikiDomainError and its subclasses.
│   ├── slug.py                  generate_slug(), is_valid_slug().
│   ├── page_id.py               PageId value object.
│   ├── page.py                  PageMeta and WikiPage.
│   └── tags.py                  normalise_tags().
├── application/
│   ├── __init__.py
│   ├── errors.py                PageChangedError and other use-case errors.
│   ├── ports.py                 PageRepository and Clock protocols.
│   ├── dtos.py                  PageSummary, PageProblem, PageListing, ...
│   └── wiki_service.py          WikiService: one method per use case.
├── infrastructure/
│   ├── __init__.py
│   ├── wiki_home.py             Finds and creates the wiki folder.
│   ├── page_file_format.py      Converts between WikiPage and file text.
│   ├── filesystem_repository.py FilesystemPageRepository.
│   └── system_clock.py          SystemClock: the real current time.
└── presentation/
    ├── __init__.py
    ├── cli/
    │   ├── __init__.py
    │   ├── app.py               Typer commands.
    │   └── editor.py            Opens the user's text editor (Phase 2).
    └── web/                     Phase 3.
        ├── __init__.py
        ├── app.py               Flask app factory.
        ├── routes.py            URL handlers.
        ├── forms.py             WTForms forms (Flask-WTF adds CSRF protection).
        ├── markdown.py          Markdown to safe HTML.
        ├── server.py            Starts Flask's server safely; finds the network address.
        ├── templates/           Jinja templates.
        └── static/              CSS.

tests/
├── conftest.py                  Shared fixtures, fake clock, fake repository.
├── test_architecture.py         Checks the import rules below.
├── domain/
├── application/
├── infrastructure/
└── presentation/
```

Create files only when a slice needs them. The tree shows where they go.

## 4. Responsibilities of each layer

### 4.1 Domain

The Domain holds the core ideas and the rules that must always be true:

- `generate_slug(title)` and `is_valid_slug(text)`.
- `PageId`: a *value object* holding an optional `section` and a `slug`. It
  can be created from text such as `nature/composting`
  (`PageId.parse(text)`) and turned back into text (`str(page_id)`). It
  applies the input rules from the specification: trim, lower case,
  backslash to forward slash, validate.
- `PageMeta`: title, author, created, updated, tags (a tuple), summary and
  status. It does **not** hold the slug or section; those belong to `PageId`.
- `WikiPage`: a `PageId`, a `PageMeta` and a body. It is *immutable*: methods
  such as `with_body(body, now)` return a new `WikiPage` instead of changing
  the old one.
- Exceptions: `WikiDomainError` and its subclasses `InvalidTitleError`,
  `InvalidPageIdError`, `PageNotFoundError` and `DuplicatePageError`.

Rules for the Domain:

- It imports only the Python standard library and other Domain modules.
- It never reads the clock. Any function that needs the current time takes a
  `now` argument. This keeps tests predictable.
- It never reads files, environment variables or user input.

### 4.2 Application

The Application holds the *use cases*: the things a user can do. All use
cases are methods on `WikiService`, for example `add_page`, `get_page`,
`get_page_source`, `list_pages`, `search_pages`, `update_page`,
`rename_page` and `delete_page`.

The Application also defines the *ports* it needs. A port is a description
of a capability, written as a Python `typing.Protocol`, without saying how it
works:

- `PageRepository`: store, find, list, search, move and trash pages.
- `Clock`: `now()` returns the current UTC time.
- Phase 4 adds `AttachmentStore` (save, list, open, delete, move and
  move_to_trash attachments).
- Phase 6 adds `AiAssistant`.

It also defines the *DTOs* (simple data shapes) that use cases return:

- `PageSummary`: page ID, title and a tuple of `PageProblem` values.
- `PageProblem`: one of the problem codes in the specification, such as
  `no-frontmatter` or `slug-mismatch`.
- `UnopenableFile`: a path relative to `pages/`, a problem code and a
  suggested fix.
- `PageListing`: the page summaries and the unopenable files.

Rules for the Application:

- It imports Domain and Application modules only.
- It receives its ports through `WikiService.__init__` (*dependency
  injection*). It never creates a repository or reads environment variables
  itself.
- It never prints, opens files, starts programs or handles web requests.
- It sorts page lists (title ignoring case, then page ID) so every interface
  shows the same order.

### 4.3 Infrastructure

Infrastructure implements the ports using real technology:

- `wiki_home.py` finds the wiki folder (`SIMPLEWIKI_HOME` or the default),
  creates it if needed and reports whether it was just created.
- `page_file_format.py` converts file text to a `WikiPage` plus any problems,
  and converts a `WikiPage` back to file text. This is where frontmatter,
  timestamps, field order, unknown fields and fallback values are handled.
- `FilesystemPageRepository` implements `PageRepository`: atomic writes,
  duplicate checks, the trash folder, finding problem files.
- `FilesystemAttachmentStore` (Phase 4) implements `AttachmentStore`:
  filename cleaning, allow-listed extensions, size limit, no overwrites,
  moving and trashing attachment folders.
- `SystemClock` implements `Clock`.

Rules for Infrastructure:

- It may import Application ports and DTOs, and Domain types and exceptions.
- It must not import Presentation or `bootstrap.py`.
- It contains no use-case logic. For example, it does not decide the order
  of a page list; the Application does.
- It may raise Domain exceptions such as `DuplicatePageError`.

### 4.4 Presentation

Presentation turns user input into use-case calls and turns results into
output:

- `cli/app.py`: Typer commands. Each command reads its arguments, calls one
  `WikiService` method, prints the result and chooses an exit code.
- `cli/editor.py`: opens the user's text editor on a temporary file and
  returns the edited text. This temporary file is part of the user interface,
  not page storage.
- `web/`: Flask routes, forms, templates and Markdown rendering (Phase 3).

Rules for Presentation:

- It may import Application modules, and Domain **types and exceptions**
  (for example `PageId` and `PageNotFoundError`). It must not call Domain
  rules directly to make business decisions.
- It must not import Infrastructure.
- It must never read or write files in the wiki folder. All page access goes
  through `WikiService`.
- It turns known errors into clear messages and exit codes or HTTP status
  codes. It never shows a Python traceback for an expected error.

### 4.5 Composition root

`bootstrap.py` is the only place that knows about every layer. Its `main()`
function:

1. finds the wiki folder using `wiki_home.py`;
2. creates `FilesystemPageRepository` and `SystemClock`;
3. creates `WikiService` with them;
4. creates the CLI (and, for `wiki serve`, the Flask app) with the service;
5. runs the CLI.

It contains no feature logic. Tests can build the same objects with fakes
instead of the real filesystem and clock.

## 5. Import rules

Imports may only point **inwards**, towards the Domain:

```text
Presentation   ──► Application ──► Domain
Presentation   ──► Domain (types and exceptions only)
Infrastructure ──► Application (ports and DTOs) and Domain
bootstrap.py   ──► every layer
```

| Code in… | May import from `simplewiki.` … | Other imports |
| --- | --- | --- |
| `domain` | `domain` | Python standard library only |
| `application` | `domain`, `application` | Python standard library only |
| `infrastructure` | `domain`, `application`, `infrastructure` | Standard library and locked libraries |
| `presentation` | `domain` (types and exceptions), `application`, `presentation` | Standard library and locked libraries |
| `bootstrap.py` | everything | Standard library and locked libraries |

`tests/test_architecture.py` checks these rules automatically. It reads each
source file with Python's `ast` module, collects its imports and fails if any
import breaks the table. For "standard library only" it uses
`sys.stdlib_module_names`. There must also be no import cycles.

## 6. How a request flows through the layers

Example: the user runs `wiki add "Flowers and Trees"`.

1. **Presentation** (`cli/app.py`) reads the title argument and calls
   `service.add_page("Flowers and Trees", content="")`.
2. **Application** (`WikiService.add_page`) asks the clock for the time,
   asks the Domain to build a `WikiPage` (which creates the slug and checks
   the title), and calls `repository.add(page)`.
3. **Infrastructure** (`FilesystemPageRepository.add`) checks that
   `pages/flowers-and-trees.md` does not exist, converts the page to text and
   writes it atomically.
4. **Application** returns the new `PageId`.
5. **Presentation** prints `Added "Flowers and Trees" (flowers-and-trees).`
   and exits with code 0.

If the slug already exists, Infrastructure raises `DuplicatePageError`. The
Application lets it pass up unchanged. Presentation catches it, prints a
clear message to standard error and exits with code 1.

Errors must never be turned into results that look like success.

## 7. How to add a feature

Follow these steps, in this order:

1. **Domain.** Add or change rules and types. Write Domain tests.
2. **Application.** Add the use case to `WikiService`. If it needs a new
   capability, add a method to a port (or a new port). Write tests using
   fakes for the ports.
3. **Infrastructure.** Implement any new port methods. Write tests against
   real files in a temporary folder (pytest's `tmp_path`).
4. **Presentation.** Add the command, route or form. Write tests at this
   boundary: Typer's `CliRunner` for commands, Flask's test client for routes.
5. **Composition root.** Wire up anything new.
6. **Run all checks** (see [TECH_STACK.md](./TECH_STACK.md)).

## 8. How to test each layer

| Layer | How to test | Uses real files? |
| --- | --- | --- |
| Domain | Call functions and constructors directly. Pass fixed `now` values. | No |
| Application | Use `FakePageRepository` (an in-memory dictionary) and `FakeClock` from `tests/conftest.py`. | No |
| Infrastructure | Use pytest's `tmp_path` folder. | Yes, temporary only |
| Presentation (CLI) | Use Typer's `CliRunner` with a service built on fakes. Pass a fake editor function for `wiki edit`. | No |
| Presentation (web) | Use Flask's test client with a service built on fakes. | No |

Each port has one fake. If the port changes, update the fake in the same
pull request. The type checker (mypy) checks that real adapters and fakes
both match their port.

## 9. Rules for growth

- Markdown files stay authoritative. Any index or cache must be disposable
  and rebuildable from the files.
- Keep each Presentation adapter thin. Behaviour shared by the command line
  and the web belongs in the Application or Domain.
- Put every new outside technology (for example the AI server) behind a port,
  so it can be replaced or faked without changing the use cases.
- Add a new bounded context only for a genuinely separate business area, not
  to separate technical layers.
- The web server is unauthenticated. It listens only on `127.0.0.1` unless
  the user passes `--lan`. Never make LAN access the default.
