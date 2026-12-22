# Phase 2: Command Line

## What this phase delivers

By the end of Phase 2, the `wiki` command is a complete, usable tool:

```text
wiki add <title> [--content TEXT]       (from Phase 1)
wiki view <page-id>                     (from Phase 1; now also shows warnings)
wiki list                               List all pages, with warnings for problem files.
wiki search <query>                     Find pages by title or body text.
wiki edit <page-id>                     Edit a page's body in your text editor.
wiki rename <page-id> <new title>       Change a page's title, slug and filename.
wiki delete <page-id> [--yes]           Move a page to the trash folder.
wiki home                               Show where the wiki folder is.
```

Tags, summary, author and status are **not** edited from the command line.
The web interface in Phase 3 edits them. Creating sections and moving pages
between sections is Phase 5, although pages that a user has put into a
section folder by hand already work in every command.

## Before you start

- Phase 1 must be complete.
- Re-read [specification.md](./specification.md) sections 5 to 8: changing
  pages safely, page problems, search and page order.
- Follow the same working method as Phase 1: one GitHub issue, branch and
  pull request per slice, with all four checks passing.
- The output and exit code rules from
  [Phase 1](./Phase1_Scaffold.md#command-line-output-rules-used-from-slice-111)
  still apply.

---

## Slice 2.1 – `wiki list` for valid pages

**Goal:** List every page, in the standard order.

**Steps:**

1. In `application/dtos.py`, create frozen dataclasses:
   - `PageSummary(page_id: PageId, title: str)`. Slice 2.2 adds problems.
   - `PageListing(pages: tuple[PageSummary, ...])`. Slice 2.2 adds
     unopenable files.
2. Add `list_pages() -> PageListing` to the `PageRepository` port, the fake
   and the filesystem repository. The filesystem version looks at `.md`
   files directly in `pages/` and in each section folder one level down. It
   ignores files and folders whose names start with `.` or `_`.
3. Add `WikiService.list_pages()`. It sorts pages by `title.casefold()`, then
   by page ID text.
4. Add the `wiki list` command. Print one line per page:

   ```text
   Flowers and Trees  (flowers-and-trees)
   Garden Ideas  (nature/garden-ideas)
   ```

   If there are no pages, print `No pages found.` and exit with code 0.

**Tests:** ordering (including titles that differ only in case, and equal
titles); pages in a section folder; ignored files (`notes.txt`,
`_section.yaml`, `.hidden/page.md`); the empty wiki message.

**Done when:**

- [x] `wiki list` shows every page, including pages in section folders, in
      the specified order.
- [x] An empty wiki shows `No pages found.`

## Slice 2.2 – Detect page problems

**Goal:** Read hand-edited or broken files without crashing, and record what
is wrong with them.

**Steps:**

1. In `application/dtos.py`, add:
   - `PageProblem(code: str, detail: str = "")`, with a `message` property
     that returns the plain English text from the table below. Both the
     command line and the web interface use this text, so it is written
     once.
   - `UnopenableFile(path: str, code: str, suggestion: str)`, where `path`
     is relative to `pages/` and uses `/`.
   - `LoadedPage(page: WikiPage, problems: tuple[PageProblem, ...])`.
   - Add `problems: tuple[PageProblem, ...] = ()` to `PageSummary`, and
     `unopenable: tuple[UnopenableFile, ...] = ()` to `PageListing`.
2. In `infrastructure/page_file_format.py`, replace Phase 1's
   `text_to_page` with
   `read_page_text(text: str, page_id: PageId, modified: datetime) ->
   LoadedPage`. It follows
   [specification section 6.1](./specification.md#61-problems-with-a-page-that-can-still-be-opened)
   exactly, including the fallback values. It never raises an error for a
   badly formed file.
3. Change `PageRepository.get` to return `LoadedPage`. Update the fake, the
   filesystem repository and `WikiService`.
4. In the filesystem repository's `list_pages`, report files with
   `invalid-name`, `too-deep` or `not-utf8` as `UnopenableFile` entries (see
   [specification section 6.2](./specification.md#62-files-that-cannot-be-opened)).
   For `invalid-name`, suggest a new name made with `generate_slug`, for
   example `Rename it to "my-notes.md".` If no slug can be made, suggest
   `Rename it using only the letters a-z, digits 0-9 and hyphens.`
   For `not-utf8`, suggest `The file is not valid UTF-8. Open it in a text
   editor and save it as UTF-8.` Search skips these files too.

Problem messages:

| Code | `message` text |
| --- | --- |
| `no-frontmatter` | `This page has no frontmatter, so default values are shown.` |
| `unreadable-frontmatter` | `The frontmatter could not be read, so the whole file is shown as page text.` |
| `missing-fields` | `Some frontmatter fields are missing or invalid: <detail>. Default values are shown.` (`detail` lists the field names) |
| `slug-mismatch` | `The slug in the frontmatter does not match the file name. The file name is used.` |

**Tests (in `tmp_path`):** one test for each problem code, including that
the whole text is kept as the body for `unreadable-frontmatter`; the fallback
title (`garden-ideas.md` gives `Garden ideas`); fallback timestamps come from
the file's modified time; a valid file has no problems; `My Notes.md`,
`Projects/plan.md` and `a/b/page.md` are reported as unopenable with the
right code.

**Done when:**

- [x] Every problem in the specification is detected, and no file can make
      `list_pages` or `get` crash.
- [x] No content is ever lost: for every problem, all of the file's text is
      available as the body or the metadata.

## Slice 2.3 – Show warnings in `wiki list` and `wiki view`

**Goal:** Users can see which files need attention and how to fix them.

**Steps:**

1. In `wiki list`, print each problem under its page, indented by four
   spaces and starting with `Warning:`. Then, if there are unopenable files,
   print a blank line, the heading `Files that cannot be opened:` and one
   indented line per file. Finally, if any page has problems, print a blank
   line and a fix-it note. Example:

   ```text
   Composting  (nature/composting)
       Warning: The slug in the frontmatter does not match the file name. The file name is used.
   Flowers and Trees  (flowers-and-trees)
   Garden ideas  (nature/garden-ideas)
       Warning: This page has no frontmatter, so default values are shown.

   Files that cannot be opened:
       My Notes.md: Rename it to "my-notes.md".
       a/b/page.md: Pages can only be one folder deep. Move it into "pages" or a section folder.

   2 pages have problems. To fix one, run "wiki edit <page-id>" and save it.
   ```

   All of this goes to standard output, and the exit code is 0. A wiki with
   problems is still a working wiki.
2. In `wiki view`, after printing the source, print each problem to standard
   error as `Warning: <message>`. The exit code is still 0.

**Tests:** CLI tests with a fake repository that returns problems and
unopenable files; check the exact output above and the exit code.

**Done when:**

- [x] `wiki list` output matches the example exactly.
- [x] `wiki view` prints warnings to standard error without changing what it
      prints to standard output.

## Slice 2.4 – `wiki search`

**Goal:** Find pages by text in their title or body.

**Steps:**

1. Add `search(text: str) -> tuple[PageSummary, ...]` to the port, the fake
   and the filesystem repository. Compare using `casefold()` on both sides.
   Search the title (or fallback title) and the body only. Skip unopenable
   files.
2. Add `WikiService.search_pages(query: str)`. Trim the query. If it is
   empty, raise a new `EmptySearchError` (in `application/errors.py`).
   Sort the results in the standard order.
3. Add `wiki search <query>`. Print results in the same format as
   `wiki list` (without warnings). If there are none, print
   `No pages match "<query>".` and exit with code 0. For an empty query,
   print `Type some text to search for.` to standard error and exit with
   code 1.

**Tests:** matches in the title; matches in the body; case differences; a
word that appears only in `tags` or `summary` does **not** match; a page
that matches in both title and body appears once; special characters such as
`.*` are treated as plain text; empty and spaces-only queries.

**Done when:**

- [x] Search follows [specification section 7](./specification.md#7-search)
      exactly.

## Slice 2.5 – `wiki home`

**Goal:** Users can find their files.

**Steps:**

1. Change `create_cli` to also receive the wiki folder path from
   `bootstrap.py`.
2. Add `wiki home`, which prints the full path of the wiki folder.

**Done when:**

- [x] `wiki home` prints the path, and respects `SIMPLEWIKI_HOME`.

## Slice 2.6 – The text editor helper

**Goal:** Open the user's text editor on some text and get the edited text
back. This slice does not save anything to the wiki.

**File:** `presentation/cli/editor.py`. This is part of the command-line
interface: it uses a temporary file outside the wiki folder, never a page
file.

**Steps:**

1. Create `find_editor_command(environ: Mapping[str, str], is_windows: bool)
   -> list[str] | None`:
   - use `VISUAL` if it is set and not blank, otherwise `EDITOR`;
   - if neither is set, return `["notepad"]` on Windows and `None`
     elsewhere;
   - split the value into a program and its arguments with
     `shlex.split(value, posix=not is_windows)`, then remove surrounding
     quotes from each part. This allows values such as `code --wait` or
     `"C:\Program Files\Notepad++\notepad++.exe" -multiInst`.
2. Create `edit_text(text: str, command: list[str]) -> str | None`:
   - write `text` to a temporary UTF-8 file ending in `.md` (so editors
     show Markdown highlighting), then **close** the file. On Windows, an
     open file cannot be edited by another program.
   - find the program's full path with `shutil.which`. This is needed on
     Windows for commands such as `code`, which is really `code.cmd`. If it
     is not found, raise a clear error naming the program.
   - run the editor with `subprocess.run` and wait for it to close.
   - if the editor's exit code is 0, read and return the file's text;
     otherwise return `None`.
   - always delete the temporary file at the end.
3. Create `save_rescue_copy(text: str) -> Path`, which writes text to a new
   file in the system's temporary folder and returns its path. Slice 2.7
   uses it when a save is refused, so the user's work is not lost.

**Tests:** `find_editor_command` for every rule above. For `edit_text`, use
a tiny Python script as the "editor" (run with `sys.executable`) that
changes the file, and another that exits with code 1. Check that the
temporary file is always deleted.

**Done when:**

- [x] The editor is chosen exactly as described, including the Windows
      Notepad fallback.
- [x] Edited text is returned when the editor succeeds, `None` when it
      fails, and no temporary file is left behind.

## Slice 2.7 – `wiki edit`

**Goal:** Change a page's body safely, and repair problem pages.

**Steps:**

1. Add `PageChangedError` to `application/errors.py`.
2. Add `update(page: WikiPage) -> None` to the port, the fake and the
   filesystem repository. The filesystem version:
   - raises `PageNotFoundError` if the file no longer exists;
   - reads the existing frontmatter and keeps any **unknown fields** (fields
     SimpleWiki does not use), passing them to `page_to_text`;
   - writes the file atomically.
3. Add `WikiService.update_page(page_id: str, body: str, expected_updated:
   datetime) -> SaveResult`, where `SaveResult` is `SAVED` or `UNCHANGED`
   (an `enum.Enum` in `dtos.py`):
   - load the page. If its `updated` value is not `expected_updated`, raise
     `PageChangedError`;
   - if the body is the same **and** the page has no problems, return
     `UNCHANGED` without writing;
   - otherwise, save `page.with_body(body, clock.now())` and return `SAVED`.
     Saving writes complete frontmatter, which repairs any problems.
4. Add `wiki edit <page-id>`:
   1. Load the page and remember its `updated` value.
   2. Find the editor. If there is none, print this to standard error and
      exit with code 1:

      ```text
      No text editor is set up. Set the EDITOR environment variable, for example:
          PowerShell:  $env:EDITOR = "code --wait"
          macOS/Linux: export EDITOR=nano
      ```

   3. Open **only the body** in the editor. The frontmatter is not shown,
      so the user cannot make changes that would be ignored.
   4. If the editor fails, print `The editor closed with an error, so the
      page was not changed.` to standard error and exit with code 1.
   5. Call `update_page`. Print `Saved "<title>" (<page-id>).` or
      `No changes made.`
   6. If `PageChangedError` is raised, save a rescue copy and print
      `The page was changed by something else while you were editing, so
      your changes were not saved. Your text is in <path>.` to standard
      error, and exit with code 1.
5. Pass the editor functions into `create_cli` from `bootstrap.py`, so
   tests can use a fake editor.

**Tests:** application tests for each `update_page` rule; repository tests
that unknown frontmatter fields survive a save and that a problem page is
repaired; CLI tests with a fake editor for success, no change, editor
failure, no editor configured and a conflict.

**Done when:**

- [x] A successful edit changes only the body and `updated`; all other
      metadata and unknown fields are kept.
- [x] Editing and saving a problem page repairs it, and `wiki list` no
      longer warns about it.
- [x] A failed editor or a conflict never changes the page or loses the
      user's text.

## Slice 2.8 – `wiki rename`

**Goal:** Change a page's title, which may also change its slug and filename.

**Steps:**

1. Add `move(old_id: PageId, page: WikiPage) -> None` to the port, the fake
   and the filesystem repository. The filesystem version raises
   `DuplicatePageError` if the new file exists. When the path changes,
   publish the new file with the same atomic, no-overwrite operation as
   Phase 1 (keeping unknown fields), then delete the old file.
2. Add `WikiService.rename_page(page_id: str, new_title: str) -> PageId`:
   - build the new slug from the new title. The section stays the same;
   - if the slug is unchanged (for example only the capital letters changed),
     update the title in the same file;
   - otherwise, call `move`;
   - set `updated` to the current time.
3. Add `wiki rename <page-id> <new title>`. Print `Renamed "<old title>"
   (<old-id>) to "<new title>" (<new-id>).` Use the existing error messages
   for invalid titles, duplicates and unknown pages.

Renaming does not update wiki links in other pages. From Phase 4, links to
the old name are shown as dead links.

**Tests:** rename with a new slug (old file gone, new file present, created
time kept); rename that only changes capital letters (same file); rename to
an existing slug (nothing changes); rename a page in a section (stays in the
section).

**Done when:**

- [x] A renamed page keeps its body, created time, tags and unknown fields.
- [x] A rename never overwrites another page.

## Slice 2.9 – `wiki delete`

**Goal:** Remove a page safely, with a way to get it back.

**Steps:**

1. Add `move_to_trash(page_id: PageId, now: datetime) -> Path` to the port,
   the fake and the filesystem repository. The filesystem version moves the
   file to `trash/<slug>--<YYYYMMDDTHHMMSSZ>.md`, or
   `trash/<section>/<slug>--<YYYYMMDDTHHMMSSZ>.md`, creating folders as
   needed. The time in the name means deleting two pages with the same slug
   never clashes.
2. Add `WikiService.delete_page(page_id: str) -> Path`.
3. Add `wiki delete <page-id> [--yes]`:
   - without `--yes`, ask `Move "<title>" (<page-id>) to the trash? [y/N]`.
     Anything other than `y` or `yes` prints `Nothing was deleted.` and
     exits with code 0;
   - on success, print `Moved "<title>" (<page-id>) to <trash path>. To
     restore it, move the file back into the pages folder.`

SimpleWiki never empties the trash. Users can delete files from it by hand.

**Tests:** the file moves to the right trash path and disappears from
`wiki list`; answering "no" changes nothing; `--yes` skips the question;
deleting the same slug twice gives two different trash files; deleting a
problem page works.

**Done when:**

- [x] Deleted pages are moved, never destroyed.
- [x] Nothing is deleted without confirmation or `--yes`.

## Slice 2.10 – Update the documentation

**Steps:**

1. Update [README.md](../README.md): mark Phase 2 as done, list the commands,
   explain where the wiki folder is, how to restore a page from the trash,
   and how to install SimpleWiki for everyday use with `uv tool install`
   (see [TECH_STACK.md section 8.3](./TECH_STACK.md#83-using-simplewiki-for-real-notes)).
2. Explain how to set `EDITOR` on Windows, macOS and Linux.

**Done when:**

- [x] A new user can install SimpleWiki, create, find, edit, rename and
      delete pages using only the README.

---

## Phase 2 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI.
3. A wiki folder containing deliberately broken files (one example of each
   problem code) can be listed, searched, viewed and repaired without errors
   or lost text.
