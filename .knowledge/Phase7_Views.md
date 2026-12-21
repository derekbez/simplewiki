# Phase 7: Alternative Views

> **Draft plan – review before starting.** This plan sets out the slices,
> their goals, the main steps and the "Done when" checks. It does not yet
> have the full detail of the Phase 1–3 plans: exact messages, every test
> case and every edge case. Before starting Phase 7, review this plan
> against what was actually built in Phases 1–6, settle the
> [open questions](#open-questions) (especially the graph library), and add
> that detail.

## What this phase delivers

By the end of Phase 7, users can explore the same pages in different ways:

- **Tags view:** pages grouped by tag. A page with several tags appears
  under each one.
- **Sections view:** an overview of all sections and their pages.
- **Graph view:** a picture of how pages link to each other, for the whole
  wiki and for a single page.

All views are built from the page files. Nothing new is stored, apart from
an optional disposable cache.

## Before you start

- Phases 4 and 5 must be complete, because the views use links and
  sections.
- Read the Phase 7 outline in
  [specification.md](./specification.md#phase-7--alternative-views-outline).

---

## Slice 7.1 – Tags view

**Goal:** Browse pages by tag.

**Outline:**

- Add `WikiService.list_tags()`, returning each tag with its number of
  pages. Group tags that differ only in case (`casefold()`), showing the
  most common spelling.
- Add `WikiService.pages_with_tag(tag)`.
- **Command line:** `wiki tags` lists all tags; `wiki tags <tag>` lists the
  pages with that tag.
- **Web:** `GET /tags` lists tags with counts; `GET /tags/<tag>` lists the
  pages. Encode tags safely in addresses, because they can contain spaces.
- Make the tags in Reader Mode link to their tag page.

**Done when:**

- [ ] A page with two tags appears under both.
- [ ] Tags that differ only in case are treated as one tag.

## Slice 7.2 – Sections view

**Goal:** An overview of the wiki's structure.

**Outline:**

- Add `GET /sections`: every section with its display title, number of
  pages and page list, plus the pages with no section.
- Link to it from the header.
- Reuse the Phase 5 use cases; little new code should be needed.

**Done when:**

- [ ] Every section and page appears exactly once.

## Slice 7.3 – Graph data

**Goal:** A use case that describes the links between pages as data.

**Outline:**

- Add DTOs `GraphNode(page_id, title, section)` and
  `GraphEdge(from_id, to_id)`, and
  `WikiService.link_graph() -> (nodes, edges)` built from the Phase 4 link
  resolution. Dead and ambiguous links are not edges.
- Add `WikiService.local_graph(page_id, depth=1)`: the page, the pages it
  links to, and the pages that link to it.

**Done when:**

- [ ] Edges match the links and backlinks shown in Reader Mode.

## Slice 7.4 – Graph for one page

**Goal:** A small, readable graph on each page. Start here because it is
simpler and usually more useful than the whole-wiki graph.

**Outline:**

- **First try without JavaScript:** in Python, place the current page in
  the middle and its neighbours in a circle around it, then draw it as SVG
  in a Jinja template. Each point is a link to its page.
- Show it in Reader Mode, below Backlinks.
- Escape all titles placed in the SVG.

**Done when:**

- [ ] Each page shows its neighbours, and selecting a neighbour opens it.

## Slice 7.5 – Graph of the whole wiki

**Goal:** See the shape of the whole wiki.

**Outline:**

- Add `GET /graph`.
- Try the Python and SVG approach first, using a simple layout (for example
  grouping pages by section).
- If that is not clear enough, choose a small JavaScript graph library,
  record the choice and reasons in [TECH_STACK.md](./TECH_STACK.md), and
  **save the library file in `static/`**. Do not add npm or a build step,
  and do not load it from the internet, because SimpleWiki must work
  offline. Provide the graph data from `GET /graph.json`.
- Keep a plain list of pages and links below the graph for screen reader
  users and very large wikis.

**Done when:**

- [ ] A wiki of about 200 pages produces a graph that can be read and used.
- [ ] The graph works with no internet connection.

## Slice 7.6 – Update the documentation

**Outline:** update the README and user journeys with the tags view, the
sections view and both graph views.

**Done when:**

- [ ] Each view is described, with a short example of when it is useful.

---

## Open questions

Settle these when reviewing the plan:

1. **Graph library.** Is server-drawn SVG good enough? If not, which small
   library (for example Cytoscape.js or vis-network)? Check its size,
   licence and whether it works offline.
2. **Tag edges.** Should the graph also connect pages that share a tag, or
   only pages that link to each other?
3. **Speed.** Building the graph reads every page. Is a disposable cache
   needed by now (for example in `<wiki folder>/.cache/`)?
4. **Tag addresses.** Use the tag text in the address (encoded), or a slug
   made from the tag?
5. **Tag management.** Should this phase add renaming or merging a tag
   across all pages, or leave that for later?

## Phase 7 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI.
3. Every view works offline and shows the same pages as `wiki list`.
