# Phase 5: Sections

> **Draft plan – review before starting.** This plan sets out the slices,
> their goals, the main steps and the "Done when" checks. It does not yet
> have the full detail of the Phase 1–3 plans: exact messages, every test
> case and every edge case. Before starting Phase 5, review this plan
> against what was actually built in Phases 1–4, settle the
> [open questions](#open-questions), and add that detail.

## What this phase delivers

By the end of Phase 5, users can organise pages into sections:

- create, rename and delete sections;
- add a page directly into a section;
- move a page from one section to another;
- see pages grouped by section in the command line and the web interface.

**No change to how pages are stored.** Page IDs have included an optional
section since Phase 1 (`section/slug`), and every command has worked with
section folders since Phase 2. This phase adds the features to manage
sections. No existing page needs to be converted.

## Before you start

- Phase 4 must be complete. Moving a page must also move its attachments,
  and links must keep working.
- Read [specification.md section 4.4](./specification.md#44-sections) and
  the Phase 5 outline in the specification.

## Section rules (from the specification)

- A section is a folder directly inside `pages/`. Sections cannot contain
  other sections.
- The folder name follows the slug rules. It is made from the section name
  the user types, for example "Nature Notes" becomes `nature-notes`.
- The section's display name is stored in `pages/<section>/_section.yaml`,
  for example `title: Nature Notes`. If that file is missing (for example in
  a folder made by hand), the folder name is shown.
- Pages directly inside `pages/` have no section. They are shown under a
  heading such as "Other pages".

---

## Slice 5.1 – Domain: sections

**Goal:** A model for a section and its rules.

**Outline:**

- Add `Section(slug: str, title: str)` as a frozen dataclass in
  `domain/section.py`. Creating one from a name uses `generate_slug`.
- Add `InvalidSectionError`, `SectionNotFoundError`,
  `DuplicateSectionError` and `SectionNotEmptyError`.

**Done when:**

- [ ] Section names become slugs using the same rules as page titles.

## Slice 5.2 – Read and list sections

**Goal:** SimpleWiki knows which sections exist, including folders made by
hand.

**Outline:**

- Add a `SectionRepository` port with `list_sections()` (more methods in
  later slices). The filesystem adapter may be the same class as
  `FilesystemPageRepository` or a separate one.
- Read `_section.yaml` with PyYAML. If it is missing, use the folder name
  as the title. If it cannot be read, use the folder name and report a
  problem, in the same way as page problems.
- Add `WikiService.list_sections()`, sorted by title, ignoring case.
- Add `wiki section list`, showing each section's title, slug and number of
  pages.

**Done when:**

- [ ] Hand-made folders and folders with `_section.yaml` are both listed.
- [ ] A broken `_section.yaml` produces a warning, not a crash.

## Slice 5.3 – Create a section

**Goal:** `wiki section add <name>` and a web form.

**Outline:**

- Add `create_section(section)` to the port and adapter. It creates the
  folder and `_section.yaml`, and refuses a duplicate.
- Add `WikiService.add_section(name)`, the command and a web form at
  `/sections/new`.

**Done when:**

- [ ] A new section appears in `wiki section list` and in the web interface.
- [ ] A duplicate section name is refused without changing anything.

## Slice 5.4 – Add a page into a section

**Goal:** Choose a section when creating a page.

**Outline:**

- Let `WikiService.add_page` accept an optional section slug and check that
  the section exists.
- Add `wiki add <title> --section <section>`.
- Add a section choice (a drop-down list) to the web Add page form, with
  "No section" as the default.

**Done when:**

- [ ] A page created in a section has the page ID `section/slug` and is
      stored in that folder.

## Slice 5.5 – Move a page

**Goal:** Move a page to another section, or out of all sections.

**Outline:**

- Add `WikiService.move_page(page_id, section | None)`. It uses the
  existing `move` port method, so the slug stays the same and the section
  changes.
- Move the page's attachment folder too (see Phase 4).
- Refuse if a page with the same slug already exists in the target section.
- Add `wiki move <page-id> <section>` and `wiki move <page-id> --no-section`,
  and a "Move" action in the web interface.

Title links (`[[Composting]]`) keep working after a move. Page ID links
(`[[nature/composting]]`) to the old ID become dead links and appear in the
dead link report.

**Done when:**

- [ ] A moved page keeps its content, metadata and attachments.
- [ ] A move never overwrites another page.

## Slice 5.6 – Rename and delete sections

**Goal:** Change a section's name, or remove an empty section.

**Outline:**

- **Rename:** `wiki section rename <section> <new name>`. Update the title
  in `_section.yaml`. If the slug changes, rename the folder and the
  matching attachment folders. Warn the user that every page ID in the
  section changes, and ask for confirmation.
- **Delete:** `wiki section delete <section>`. Only allowed when the section
  has no pages. Remove `_section.yaml` and the folder.
- Add web forms for both, with a confirmation page for delete.

**Done when:**

- [ ] Renaming a section never overwrites another section.
- [ ] A section that still has pages cannot be deleted.

## Slice 5.7 – Show pages grouped by section

**Goal:** Users see the structure of their wiki.

**Outline:**

- Change `wiki list` to group pages under section headings, with "Other
  pages" (pages without a section) first. Keep the warnings from Phase 2.
- Change the web navigation panel to show each section as a heading with
  its pages beneath. Use `<details open>` so a section can be folded away
  without JavaScript.
- Add `GET /section/<section>`, listing the section's pages.
- Show the section name, linking to the section page, on each page in
  Reader Mode.

**Done when:**

- [ ] The command line and the navigation panel show the same grouping and
      order.

## Slice 5.8 – Update the documentation

**Outline:** update the README and user journeys with how to create,
rename, delete and use sections, and how to move pages between them.

**Done when:**

- [ ] A user can organise their wiki into sections using only the README.

---

## Open questions

Settle these when reviewing the plan:

1. **Name for pages without a section.** "Other pages", "Unsorted",
   "General" or something else?
2. **Hand-made folders.** Should SimpleWiki create `_section.yaml` for a
   hand-made folder automatically, or only when the user renames the
   section?
3. **Ordering.** Is alphabetical order enough, or should `_section.yaml` hold
   a custom page order now (currently on the wishlist)?
4. **Section rename and links.** Renaming a section changes every page ID in
   it, which breaks page ID links. Should SimpleWiki offer to update them?
5. **Deleting a section with pages.** Should there be an option to move its
   pages to "no section" first, instead of refusing?
6. **Nested sections.** The specification says one level only. Confirm this
   is still right before building.

## Phase 5 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI.
3. A wiki created before Phase 5 works unchanged, and its hand-made section
   folders appear as sections.
