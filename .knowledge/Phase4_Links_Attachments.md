# Phase 4: Wiki Links and Attachments

> **Draft plan – decisions settled, ready for final task breakdown.** The open
> questions and conflicts found when reviewing this plan against the
> specification, architecture, codebase and tests have been resolved in
> [Decisions settled](#decisions-settled). Before implementing a slice, check
> its exact wording, error messages and test cases.

## What this phase delivers

By the end of Phase 4, pages can link to each other and hold files:

- **Wiki links:** `[[Composting]]` links to a page by title.
- **Dead and ambiguous links:** missing targets are shown clearly and listed in
  a report; ambiguous targets show an inline list of matching choices.
- **Backlinks:** each page shows which pages link to it.
- **Attachments:** images, PDFs and common documents can be uploaded, shown on
  a page and deleted.
- **Related pages:** each page suggests other pages with similar tags or
  words.

## Before you start

- Phase 3 must be complete (currently implemented and awaiting final LAN and
  phone verification; see `README.md`).
- Read the Phase 4 outline in
  [specification.md](./specification.md#phase-4--wiki-links-and-attachments-outline).
- Same working method as before: one issue, branch and pull request per slice;
  all four checks (`pytest`, `ruff check`, `ruff format --check` and `mypy`)
  pass.
- Keep `tests/test_architecture.py` passing. Presentation may only import
  Domain types and exceptions (`DOMAIN_TYPES`), so expose link parsing and
  resolution helpers through the Application layer rather than importing
  `domain/links.py` directly from `presentation/web/markdown.py`. Only locked
  runtime libraries are allowed outside SimpleWiki (note that `werkzeug` is
  not in `RUNTIME_LIBRARIES`, even inside `TYPE_CHECKING` blocks).

## Link syntax

| You type | Meaning |
| --- | --- |
| `[[Composting]]` | Link to the page with the title "Composting" |
| `[[Composting\|see composting]]` | The same link, showing the text "see composting" |
| `[[nature/composting]]` | Link to the page with that page ID |

How a **title link** is resolved:

1. Trim surrounding spaces from the target (and label, if present).
2. Look for pages whose title matches, ignoring upper and lower case
   (`casefold()`). Problem pages match using their fallback title (the same
   rule as search).
3. If one of them is in the same section as the linking page, use it.
4. Otherwise, if exactly one page in the whole wiki matches, use it.
5. If none match, the link is **dead**. If several match, it is **ambiguous**.

How a **page ID link** is resolved:

- A target containing `/` or `\` is treated as a page ID.
- Trim spaces, replace `\` with `/` and match case-insensitively (`casefold()`),
  following the same normalisation rules as `PageId.parse()`.
- An invalid page ID containing `/` (for example `[[CI/CD]]` or `[[a/b/c]]`)
  is treated as **dead** and never raises an error.

Other rules:

- Empty or whitespace-only targets (such as `[[]]` or `[[   ]]`) and empty
  targets with a label (`[[|label]]`) are ignored and left as literal text.
  An empty label (`[[Composting|]]`) uses the target as the display text.
- Wiki links inside inline code (between backticks) or in a fenced code block
  are ignored.
- Wiki links inside Markdown tables, headings, blockquotes and lists work
  normally.
- A link to the page it appears on is a **self-link**. It is flagged and
  ignored: rendered as plain text (the label or target, with no `<a>`), shown
  as `(self)` in `wiki links <page-id>`, and excluded from backlinks and the
  dead-link report.
- Links to pages with problems (for example `slug-mismatch` or
  `no-frontmatter`) still resolve.
- Links to pages in the trash show as **dead**.
- Backlinks, dead links and related pages scan all pages on each request. No
  `.cache/` index is added in Phase 4.

---

## Slice 4.1 – Domain: find wiki links in text

**Goal:** A pure function that finds every wiki link in a page body.

**Outline:**

- Add `WikiLink(target: str, label: str | None, is_page_id: bool)` and
  `find_wiki_links(body: str) -> tuple[WikiLink, ...]` in `domain/links.py`.
- Trim spaces around `target` and `label`; normalise `\` to `/` when
  recognising page ID targets; treat empty targets as literal text rather than
  links; treat empty labels as `None`.
- Skip inline code and fenced code blocks.

**Done when:**

- [ ] All three forms in the syntax table are found correctly.
- [ ] Links inside inline code and fenced code blocks are ignored.
- [ ] Empty targets, whitespace padding and backslashes are handled safely.

## Slice 4.2 – Domain & Application: resolve links

**Goal:** Work out where each link points, using the resolution rules.

**Outline:**

- Put the resolution rules in `domain/links.py` (taking a link, the linking
  page's `PageId` and the list of `(page_id, title)` pairs), so they can be
  tested without fakes.
- Add a `LinkTarget` DTO with a status of `found`, `dead`, `ambiguous` or
  `self`, plus the matching page ID or IDs (sorted by casefolded title then
  page ID).
- Add `WikiService.resolve_links(page_id)`. It uses `list_pages()` to get every
  title (including fallback titles) and page ID, so no new port method is
  needed.
- Add an Application helper function for parsing and resolving links in a
  body, so Presentation (the Mistune plugin) does not import `domain/links.py`
  directly and `tests/test_architecture.py` stays green.

**Done when:**

- [ ] Same-section preference, dead links and ambiguous links behave as in the
      resolution rules.
- [ ] Page ID links match case-insensitively and normalise `\` to `/`.
- [ ] Invalid page IDs containing `/` (such as `[[CI/CD]]` or `[[a/b/c]]`)
      resolve as `dead`.
- [ ] Self-links are flagged as `self` and ignored for backlinks.
- [ ] Links to pages with problems resolve using their fallback title.
- [ ] Links to pages in the trash show as `dead`.

## Slice 4.3 – Web: show wiki links in Reader Mode

**Goal:** Wiki links become working links in the browser.

**Outline:**

- Add a Mistune inline plugin in `presentation/web/markdown.py` for `[[...]]`,
  calling the Application link helper. Keep `escape=True` and the `"table"`
  plugin, and keep the existing tests blocking raw HTML and `javascript:`
  links.
- **Found link:** a normal `<a href="/page/<page-id>">` link.
- **Dead link:** shown with a `dead-link` CSS class, linking to
  `/new?title=<target>` so the user can create the missing page. Update
  `GET /new` in `routes.py` to pre-fill `AddPageForm.title` from the `title`
  query parameter (escaped safely by WTForms).
- **Ambiguous link:** render an inline list of matching choices with no
  JavaScript (for example a `<details>` element or inline group of links to
  each matching `/page/<page-id>`).
- **Self-link:** render as plain text (the label or target) with no `<a>`.

**Done when:**

- [ ] All four link states (`found`, `dead`, `ambiguous`, `self`) display
      correctly.
- [ ] Clicking a dead link opens `/new` with the title pre-filled.
- [ ] A link target or label containing HTML is shown as text, not markup.
- [ ] Links inside tables, headings, lists and blockquotes render correctly,
      while links inside code stay literal.

## Slice 4.4 – Backlinks

**Goal:** Show which pages link to the current page.

**Outline:**

- Add `WikiService.get_backlinks(page_id)`. It reads every page and resolves
  its links (fine for a personal wiki of a few hundred pages; no `.cache/`
  index in Phase 4).
- Show a **Backlinks** list in Reader Mode, sorted by casefolded title then
  page ID.
- Add `wiki links <page-id>`, which prints the page's outgoing links (with
  status: `found`, `dead`, `ambiguous` or `self`) and its backlinks.

**Done when:**

- [ ] Backlinks are correct for title links and page ID links.
- [ ] Self-links are not counted as backlinks and show as `(self)` in
      `wiki links <page-id>`.
- [ ] `wiki links <page-id>` prints outgoing links and backlinks.

## Slice 4.5 – Dead link report

**Goal:** One place to see every broken or ambiguous link.

**Outline:**

- Add `WikiService.find_dead_links()`, returning each linking page with its
  dead and ambiguous links (excluding self-links).
- Add `wiki links --dead` (clearly labelling each entry as `dead` or
  `ambiguous`, and exiting with code `0` even when entries are found).
- Add a web page at `/links/dead`, clearly labelling `dead` and `ambiguous`
  entries, and link to it from **both** the site header and the home page.

**Done when:**

- [ ] Every dead and ambiguous link in the wiki is listed with the page it is
      on and its status label.
- [ ] Self-links do not appear in the report.
- [ ] `/links/dead` is linked from both the header and the home page.

## Slice 4.6 – Attachment storage

**Goal:** Store files that belong to a page.

**Outline:**

- Add an `AttachmentStore` port in `application/ports.py` with `save`, `list`,
  `open`, `delete`, `move` and `move_to_trash` methods, plus a
  `FilesystemAttachmentStore` adapter in `infrastructure/`.
- Pass `AttachmentStore` into `WikiService.__init__` and update
  `bootstrap.py`, `tests/conftest.py` (add `FakeAttachmentStore`) and
  `tests/presentation/test_web_files.py`.
- Store files in `attachments/<page-id>/<file name>`, for example
  `attachments/nature/composting/photo.png`. Create `attachments/` lazily on
  the first upload, matching `trash/`.
- Clean up file names: split off the final extension (preserving double
  extensions inside the stem slug, or rejecting files with no extension), turn
  the stem into a slug with `generate_slug`, and lower-case the extension. If
  the stem has no ASCII letters or digits (for example `日本語.png` or
  `---.pdf`), refuse the upload with a clear error message.
- Refuse a cleaned name that already exists (case-insensitively); never
  overwrite an existing file.
- Allow only these extensions: `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`,
  `.pdf`, `.txt`, `.docx`, `.xlsx`. **Do not allow `.svg` or `.html`**, which
  can contain scripts.
- Enforce a 10 MB limit per uploaded file. In `presentation/web/app.py`, raise
  **both** `MAX_CONTENT_LENGTH` and `MAX_FORM_MEMORY_SIZE` to 10 MB (adding a
  small note if multipart framing overhead needs to be considered when checking
  a 10 MB file upload), and update
  `tests/presentation/test_web.py::test_too_large_submission_returns_413` to
  match the new 10 MB limit.

**Done when:**

- [ ] Files are stored in the right folder with clean names, and
      `attachments/` is created lazily on first upload.
- [ ] Disallowed types, extensionless files, non-ASCII stems, oversized files
      and duplicate names are refused without writing anything.
- [ ] `FakeAttachmentStore` and `FilesystemAttachmentStore` both match the
      `AttachmentStore` port under strict `mypy`.

## Slice 4.7 – Keep attachments with their page

**Goal:** Renaming or deleting a page moves its files too.

**Outline:**

- When `WikiService.rename_page` changes the page ID (`renamed.page_id !=
  old_id`), move its attachment folder from `attachments/<old-id>/` to
  `attachments/<new-id>/`. (If only the title casing changed and the page ID is
  unchanged, leave attachments in place.)
- When `WikiService.delete_page` moves a page to trash, move its attachment
  folder into the **same** trash folder next to the page file, using the same
  timestamped stem (for example `trash/old-notes--20261204T120000Z/` or
  `trash/nature/composting--20261204T120000Z/`). Note that
  `FilesystemPageRepository.move_to_trash` currently chooses the timestamp and
  any `-2` collision suffix itself, so derive the attachment trash folder name
  from the returned page path (`trash_path.with_suffix("")`).
- **Partial failure rule:** if the page move or trash succeeds but moving the
  attachment folder fails, leave the page moved and report a clear error or
  warning containing the old attachment path so the user can move it manually.
- Note: renaming a page does **not** rewrite wiki links to it; updating links
  on rename remains on the wishlist.

**Done when:**

- [ ] After a rename that changes the page ID, attachments live under the new
      page ID and nothing remains in the old folder.
- [ ] After a delete, attachments live in the same trash folder next to the
      trashed page file using the matching timestamped name.
- [ ] If moving the attachment folder fails after the page moves, the user gets
      a clear error naming the old attachment path.

## Slice 4.8 – Upload, show and delete attachments in the browser

**Goal:** Users can add, view and remove files on a page.

**Outline:**

- Add a separate upload form on the edit page (`multipart/form-data`, CSRF
  protected) that posts to `/attachments/<path:page_id>`. Include a clear note
  warning the user to save unsaved text edits before uploading, because the
  upload redirects back to the edit page.
- After uploading, show a flash message with the exact Markdown snippet to
  paste into the body: `![stem](attachment:name.ext)` for images and
  `[name.ext](attachment:name.ext)` for other allowed files. No JavaScript.
- List existing attachments on the edit page, each with a CSRF-protected
  **Delete** button (POST to `/attachments/<path:page_id>/<filename>/delete`
  with a confirmation step, or a confirmation page matching page delete).
- Serve files from `GET /files/<path:page_id>/<filename>` using Flask's
  `send_from_directory`, validating `page_id` and blocking path traversal such
  as `../`. Always send `X-Content-Type-Options: nosniff`. Serve `.png`, `.jpg`,
  `.jpeg`, `.gif`, `.webp`, `.pdf` and `.txt` inline, and serve `.docx` and
  `.xlsx` with `Content-Disposition: attachment`.
- In `presentation/web/markdown.py`, turn `attachment:<name>` addresses into
  `/files/<page-id>/<name>` while continuing to block unsafe schemes such as
  `javascript:`. Render image extensions with `<img>`, other allowed files with
  `<a>`, and missing `attachment:<name>` references as muted broken text (not a
  broken image or 404 link).
- List a page's attachments in Reader Mode.

**Done when:**

- [ ] An uploaded image appears in Reader Mode, and non-image files link to
      download or view safely.
- [ ] A missing `attachment:<name>` reference renders as muted broken text.
- [ ] Attachments can be deleted from the edit page with CSRF protection.
- [ ] Files cannot be read from outside the `attachments` folder, and responses
      include `X-Content-Type-Options: nosniff`.

## Slice 4.9 – Related pages

**Goal:** Suggest pages that seem connected.

**Outline:**

- Add a Domain function that scores how related two pages are:
  - 3 points per shared tag (case-insensitive);
  - 1 point per shared meaningful word across title and body (minimum word
    length 3, ignoring a small built-in list of common stop words such as "the"
    and "and");
  - minimum score of 2 before a page is suggested;
  - break ties by casefolded title then page ID (matching specification
    section 8).
- Add `WikiService.related_pages(page_id, limit=5)`.
- Show **Related pages** in Reader Mode, below **Backlinks** (web only; no CLI
  command in Phase 4).

**Done when:**

- [ ] Pages with shared tags or shared meaningful words appear as related when
      their score is at least 2.
- [ ] Ties follow the standard page order.
- [ ] A page is never listed as related to itself.

## Slice 4.10 – Update the documentation

**Outline:** update `README.md` (and check `user_journeys.md` and
`specification.md`) with link syntax, ambiguous choices, the dead-link report,
attachments (allowed types, 10 MB limit, deleting, restoring attachments from
trash alongside the page) and related pages.

**Done when:**

- [ ] A user can learn the link syntax, how to attach or delete a file, and how
      to restore a deleted page with its attachments from the README alone.

---

## Decisions settled

| Topic | Decision |
| --- | --- |
| Attachment links (Open Q1) | Keep `attachment:photo.png` so links survive renames and moves. |
| Performance / indexing (Open Q2) | Scan all pages on each request in Phase 4; no `.cache/` index yet. |
| Renames and links (Open Q3) | Keep link-updating on the wishlist; dead and ambiguous links appear in the report. |
| Partial failure (Open Q4) | Leave the page moved and report a clear error or warning with the old attachment path. |
| Ambiguous links (Open Q5) | Show an inline list of matching choices with no JavaScript (matching `specification.md`). |
| Trash location (Open Q6) | Same `trash/` folder next to the page file (`trash/<slug>--<stamp>/` or `trash/<section>/<slug>--<stamp>/`). |
| Upload UX | Separate upload form on the edit page with a copy-paste Markdown snippet (no JS; warn to save text edits first). |
| Allowed file types & size limits | `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.pdf`, `.txt`, `.docx`, `.xlsx` (no `.svg` or `.html`), 10 MB per file; raise both `MAX_CONTENT_LENGTH` and `MAX_FORM_MEMORY_SIZE` to 10 MB and update the existing 413 test. |
| Dead-link report navigation | Link to `/links/dead` from both the header and the home page. |
| Deleting attachments | Add a CSRF-protected delete button and confirmation on the edit page; create `attachments/` lazily on first upload. |
| Defaults adopted for Round 3 | Self-links render as plain text, show as `(self)` in `wiki links <page-id>` and are omitted from backlinks/`--dead` (`--dead` exits `0`); ambiguous links appear in `/links/dead` and `wiki links --dead` with status labels; images render with `<img>`, other files with `<a>` and missing `attachment:` as muted broken text; `.docx`/`.xlsx` serve as downloads and images/PDF/`.txt` inline; expose link helpers through Application to respect `tests/test_architecture.py`; invalid `/` targets resolve as `dead`; related pages use 3 pts/tag + 1 pt/word (title + body, min length 3, small stop-word list, min score 2, standard tie-break, web only). |

## Phase 4 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI.
3. Links, backlinks, dead/ambiguous links and attachments behave cleanly across
   page renames and deletes.
