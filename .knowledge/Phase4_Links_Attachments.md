# Phase 4: Wiki Links and Attachments

> **Draft plan – review before starting.** This plan sets out the slices,
> their goals, the main steps and the "Done when" checks. It does not yet
> have the full detail of the Phase 1–3 plans: exact messages, every test
> case and every edge case. Before starting Phase 4, review this plan
> against what was actually built in Phases 1–3, settle the
> [open questions](#open-questions), and add that detail.

## What this phase delivers

By the end of Phase 4, pages can link to each other and hold files:

- **Wiki links:** `[[Composting]]` links to a page by title.
- **Dead links:** links to pages that do not exist are shown clearly and can
  be listed.
- **Backlinks:** each page shows which pages link to it.
- **Attachments:** images and documents can be uploaded and shown on a page.
- **Related pages:** each page suggests other pages with similar tags or
  words.

## Before you start

- Phase 3 must be complete.
- Read the Phase 4 outline in
  [specification.md](./specification.md#phase-4--wiki-links-and-attachments-outline).
- Same working method as before: one issue, branch and pull request per
  slice; all four checks pass.

## Link syntax (proposed)

| You type | Meaning |
| --- | --- |
| `[[Composting]]` | Link to the page with the title "Composting" |
| `[[Composting\|see composting]]` | The same link, showing the text "see composting" |
| `[[nature/composting]]` | Link to the page with that page ID |

How a **title link** is resolved:

1. Look for pages whose title matches, ignoring upper and lower case
   (`casefold()`).
2. If one of them is in the same section as the linking page, use it.
3. Otherwise, if exactly one page in the whole wiki matches, use it.
4. If none match, the link is **dead**. If several match, it is
   **ambiguous**.

A target containing `/` is treated as a page ID. Wiki links inside code
(between backticks or in a fenced code block) are ignored.

---

## Slice 4.1 – Domain: find wiki links in text

**Goal:** A pure function that finds every wiki link in a page body.

**Outline:**

- Add `WikiLink(target: str, label: str | None, is_page_id: bool)` and
  `find_wiki_links(body: str) -> tuple[WikiLink, ...]` in
  `domain/links.py`.
- Skip inline code and fenced code blocks.

**Done when:**

- [ ] All three forms in the syntax table are found correctly.
- [ ] Links inside code are ignored.

## Slice 4.2 – Application: resolve links

**Goal:** Work out where each link points, using the resolution rules.

**Outline:**

- Add a `LinkTarget` DTO with a status: `found`, `dead` or `ambiguous`,
  plus the matching page ID or IDs.
- Add `WikiService.resolve_links(page_id)`. It uses `list_pages()` to get
  every title and page ID, so no new port method is needed at first.
- Put the resolution rules in the Domain (a function that takes the link,
  the linking page's section and the list of titles), so they can be tested
  without fakes.

**Done when:**

- [ ] Same-section preference, dead links and ambiguous links behave as in
      the resolution rules.

## Slice 4.3 – Web: show wiki links in Reader Mode

**Goal:** Wiki links become working links in the browser.

**Outline:**

- Add a small Mistune inline plugin for `[[...]]`. It must escape all the
  text it outputs, just like the rest of the renderer.
- Found link: a normal link to `/page/<page-id>`.
- Dead link: shown with a `dead-link` CSS class. It links to
  `/new?title=<target>`, so the user can create the missing page.
- Ambiguous link: links to a search for the title.

**Done when:**

- [ ] All three link states display correctly.
- [ ] A link target containing HTML is shown as text, not markup.

## Slice 4.4 – Backlinks

**Goal:** Show which pages link to the current page.

**Outline:**

- Add `WikiService.get_backlinks(page_id)`. For now it reads every page and
  resolves its links. This is fine for a personal wiki of a few hundred
  pages; see [open questions](#open-questions).
- Show a **Backlinks** list in Reader Mode.
- Add `wiki links <page-id>`, which prints the page's outgoing links (with
  their status) and its backlinks.

**Done when:**

- [ ] Backlinks are correct for title links and page ID links.
- [ ] `wiki links` prints outgoing links and backlinks.

## Slice 4.5 – Dead link report

**Goal:** One place to see every broken link.

**Outline:**

- Add `WikiService.find_dead_links()`, returning each linking page with its
  dead and ambiguous links.
- Add `wiki links --dead` and a web page at `/links/dead`, linked from the
  header or home page.

**Done when:**

- [ ] Every dead or ambiguous link in the wiki is listed with the page it is
      on.

## Slice 4.6 – Attachment storage

**Goal:** Store files that belong to a page.

**Outline:**

- Add an `AttachmentStore` port with `save`, `list`, `open` and `delete`
  methods, and a filesystem adapter.
- Store files in `attachments/<page-id>/<file name>`, for example
  `attachments/nature/composting/photo.png`.
- Clean up file names: make the part before the extension a slug and the
  extension lower case. Refuse a name that already exists; never overwrite.
- Allow only listed file types, for example `.png`, `.jpg`, `.jpeg`, `.gif`,
  `.webp`, `.pdf`, `.txt`, `.docx`, `.xlsx`. **Do not allow `.svg` or
  `.html`**, which can contain scripts.
- Set a size limit per file (for example 10 MB) and raise
  `MAX_CONTENT_LENGTH` to match.

**Done when:**

- [ ] Files are stored in the right folder with clean names.
- [ ] Disallowed types, oversized files and duplicate names are refused
      without writing anything.

## Slice 4.7 – Keep attachments with their page

**Goal:** Renaming or deleting a page does not leave its files behind.

**Outline:**

- When a page is renamed (Phase 2 `rename_page`), move its attachment
  folder to the new page ID.
- When a page is deleted, move its attachment folder into the trash next to
  the page file.
- Decide what happens if the attachment move fails after the page has moved
  (see [open questions](#open-questions)).

**Done when:**

- [ ] After a rename or delete, no attachments are left in the old folder.

## Slice 4.8 – Upload and show attachments in the browser

**Goal:** Users can add files and see them on the page.

**Outline:**

- Add an upload form on the edit page (`multipart/form-data`, CSRF
  protected) that posts to `/attachments/<page-id>`.
- After uploading, show the Markdown the user can paste into the body, for
  example `![photo](attachment:photo.png)`. Paste it by hand; no JavaScript.
- Serve files from `GET /files/<page-id>/<file name>` using Flask's
  `send_from_directory`, which blocks paths such as `../`. Add the header
  `X-Content-Type-Options: nosniff`.
- Teach the Markdown renderer to turn `attachment:<name>` addresses into
  `/files/<page-id>/<name>`.
- List a page's attachments in Reader Mode.

**Done when:**

- [ ] An uploaded image appears in Reader Mode.
- [ ] Files cannot be read from outside the `attachments` folder.

## Slice 4.9 – Related pages

**Goal:** Suggest pages that seem connected.

**Outline:**

- Add a Domain function that scores how related two pages are: for example
  3 points per shared tag and 1 point per shared meaningful word, ignoring
  common words such as "the" and "and".
- Add `WikiService.related_pages(page_id, limit=5)`.
- Show **Related pages** in Reader Mode, below Backlinks.

**Done when:**

- [ ] Pages with shared tags or many shared words appear as related.
- [ ] A page is never listed as related to itself.

## Slice 4.10 – Update the documentation

**Outline:** update the README and user journeys with link syntax, the dead
link report, attachments (including allowed types and the size limit) and
related pages.

**Done when:**

- [ ] A user can learn the link syntax and how to attach a file from the
      README alone.

---

## Open questions

Settle these when reviewing the plan:

1. **Attachment links.** The `attachment:photo.png` form keeps working when a
   page is renamed or moved, but ordinary Markdown editors outside
   SimpleWiki cannot show it. Is that acceptable, or should page bodies use
   a relative path such as `../attachments/...`?
2. **Speed.** Backlinks, dead links and related pages read every page on
   each request. Is that fast enough for the expected wiki size, or should
   there be a disposable index (for example in `<wiki folder>/.cache/`)?
3. **Renames and links.** Renaming a page breaks title links to it. Should
   Phase 4 offer to update those links (currently on the wishlist)?
4. **Partial failure.** If a page moves but its attachment folder does not,
   should SimpleWiki undo the page move or report the problem?
5. **Ambiguous links.** Is linking to a search the best behaviour, or should
   the page show a list of choices?
6. **Trash.** Should attachments of deleted pages go in the same trash
   folder as the page, or a separate one?

## Phase 4 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI.
3. Links, backlinks, dead links and attachments behave the same after a page
   is renamed or deleted as they did before.
