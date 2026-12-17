# SimpleWiki

## Project Overview

SimpleWiki is a lightweight, file-based wiki designed for personal knowledge management, learning, documentation and long-term information retention.

The system stores all content as Markdown files with YAML frontmatter. Files are the source of truth. No database is required.

The project is intended to be:

- Easy to understand
- Easy to deploy
- Easy to back up
- Usable by non-developers
- Extensible by developers and AI agents
- Incrementally expandable without requiring architectural redesign

---

# Core Principles

## Markdown First

All content is stored as Markdown files.

Users must be able to read and edit content using ordinary text editors.

## Files are the Source of Truth

The application may generate indexes, caches and metadata, but the Markdown files remain authoritative.

## No Database for MVP

The MVP must function entirely from the filesystem.

## Progressive Complexity

Each phase should provide usable value independently.

New features must not require rewriting previous phases.

## Human-Friendly

The UI and terminology should favour simplicity over technical correctness.

Examples:

- Page
- Section
- Tag
- Related Pages

Avoid advanced terminology where possible.

---

# Functional Specification

## Page

A page represents a single Markdown document.

Each page contains:

- YAML frontmatter
- Markdown content body

Example:

```markdown
---
title: Flowers and Trees
slug: flowers-and-trees
author: ""
created: 2026-12-04T12:00:00Z
updated: 2026-12-04T12:00:00Z
tags: []
summary: ""
status: draft
---

# Flowers and Trees
```

## Slug

Every page has a slug derived from the title. Normalize with Unicode NFKD,
fold to lowercase ASCII, replace each run of punctuation/whitespace/non-ASCII
characters with one hyphen, and trim hyphens. Reject a title if no ASCII
letters or digits remain. Slugs must be unique; collisions are errors and are
never resolved by automatic suffixing.

Example:

```text
Flowers and Trees
```

becomes

```text
flowers-and-trees.md
```

## Tags

Tags are optional metadata stored as a list in frontmatter. New pages start
with `tags: []`. The Phase 1 CLI preserves this field but does not manage it.
Phase 2 provides tag editing in the web page forms; the dedicated Tags view is
deferred to Phase 6.

## Search

Search matches a case-insensitive literal substring in page titles and
Markdown bodies, not in other frontmatter fields. Each matching page appears
once, in alphabetical title order. Empty queries are invalid; snippets and
relevance ranking are not required for the MVP.

---

# Technical Specification

## Language

Python 3.12+

## Backend Framework

Flask

Reasoning:

- Lightweight
- Mature
- Easy for beginners
- Large ecosystem
- Easy deployment

## Markdown Rendering

Recommended:

```text
markdown
```

or

```text
python-markdown
```

## YAML Handling

Recommended:

```text
PyYAML
```

## Frontmatter Handling

Recommended:

```text
python-frontmatter
```

## CLI Framework

Recommended:

```text
Typer
```

Alternative:

```text
argparse
```

Typer is preferred due to simplicity and readability.

## Optional Client Enhancements

Recommended:

```text
HTMX
```

Use only where it simplifies implementation.

Heavy JavaScript frameworks are intentionally avoided.

## Styling

Recommended:

```text
Bootstrap
```

or

```text
PicoCSS
```

The objective is clarity rather than visual sophistication.

## Storage Structure

Phase 0 and Phase 1:

```text
wiki/
├── pages/
└── config.yaml
```

Future phases create additional directories when needed:

```text
wiki/
├── pages/
├── attachments/
├── templates/
├── trash/
└── config.yaml
```

## Version Control

Git is strongly recommended from the beginning.

Benefits:

- History
- Backup
- Change tracking
- Recovery

---

# Phase 1 - Command Line MVP

## Objective

Create, list, view, edit, and search file-backed wiki pages from the command
line. The page identifier is the canonical lowercase ASCII slug; lists show
both the human-readable title and slug.

## Commands

### Add Page

```text
wiki add <title> [--content TEXT]
```

The title is required and `--content` is optional (empty body by default).
Create `wiki/pages/<slug>.md`, with `title`, `slug`, `author: ""`,
`created`/`updated` UTC timestamps, `tags: []`, `summary: ""`, and
`status: draft` in the YAML frontmatter. Slugs use NFKD normalization and
ASCII folding; punctuation/space runs become one hyphen. Reject an empty
slug. If a slug already exists, report a duplicate and do not overwrite or
auto-suffix it.

### List Pages

```text
wiki list
```

Display title and slug, one page per line, ordered by `title.casefold()` with
slug as a stable tie-breaker. An empty wiki prints `No pages found.`.

### View Page

```text
wiki view <slug>
```

Print the complete Markdown source file, including frontmatter. Slug lookup is
case-insensitive. An unknown slug is a clear error and returns a non-zero exit
code.

### Edit Page

```text
wiki edit <slug>
```

Open a temporary copy of the complete Markdown source in the configured
editor (`VISUAL`, then `EDITOR`). On successful save, use the edited body but
ignore all edited frontmatter values. Preserve the existing title, slug,
author, created timestamp, tags, summary, and status; refresh `updated` in
UTC; and rewrite valid frontmatter to the same page file. If no complete
leading frontmatter block remains, treat the edited text as the body. A
cancelled/failed editor leaves the stored page unchanged. If no editor is
configured, report how to configure one and do not modify the page.

### Search

```text
wiki search <query>
```

Trim and reject a blank query. Search a case-insensitive literal substring
across titles and Markdown bodies, not other frontmatter fields. Return each
matching page once, in list order, showing title and slug. Do not rank results
or require snippets. Print `No pages match "<query>".` when there are no
matches.

## Tags

Phase 1 creates and preserves the `tags: []` metadata field but provides no
tag command or assignment workflow. Phase 2 adds tag editing to the web page
form; Phase 6 adds a dedicated Tags view.

## Constraints

- Flat page structure; no sections or nested folders.
- No delete/trash, attachments, AI, search ranking, or web UI.
- All page files are UTF-8 Markdown with YAML frontmatter; files remain the
  source of truth.

## Success Criteria

A user can create, list, read, edit, and search pages with deterministic
commands and clear errors. Focused tests verify each command's outputs, exit
codes, filesystem effects, and the specified edge cases.

---

# Phase 2 - Web User Interface MVP

## Objective

Provide a simple browser-based interface on top of the file-based wiki.

The web interface must make the wiki usable for non-technical users while preserving the underlying file-based architecture. All content continues to be stored as Markdown files with YAML frontmatter.

---

## Local Wiki Server

### Objective

Provide a simple mechanism to launch and access the web interface without requiring knowledge of Flask, Python web servers or browser configuration.

### Start Server Command

Command:

```bash
wiki serve
```

Expected behaviour:

- Starts the Flask web server
- Displays the local access URL
- Displays the LAN access URL
- Opens the user's default browser automatically
- Continues running until stopped by the user

Example output:

```text
SimpleWiki Server Started

Local:
http://localhost:5000

LAN:
http://192.168.1.50:5000
```

### LAN Access

The web server should support access from other devices on the local network.

Examples:

- Desktop PC
- Laptop
- Tablet
- Mobile phone

The server should bind to:

```text
0.0.0.0
```

to allow LAN access.

### Security

The built-in server is intended for:

- Personal use
- Home networks
- Trusted local networks

The MVP does not include user accounts, authentication, or HTTPS. The server
is intended only for the local machine or a trusted local network. Public
internet exposure, including port forwarding, is out of scope and must be
explicitly discouraged in the setup documentation. State-changing web forms
must use CSRF tokens; this protection does not add accounts or login.

---

## Layout

```text
+-----------------------------------------+
| Header                                  |
+-----------------------------------------+
| Navigation | Content                    |
+-----------------------------------------+
```

The interface consists of:

- Header
- Navigation panel
- Content panel

The content panel operates in either Reader Mode or Edit Mode.

Only one mode is visible at any given time.

The layout must be responsive. On narrow screens, the navigation panel may
collapse behind a toggle so that page content remains readable and
navigable on a phone.

---

## Header

The header provides access to common actions.

Initial functions:

- Add Page
- Search
- Refresh

Example:

```text
+ Add Page    Search    Refresh
```

---

## Navigation Panel

Displays all pages in the wiki.

Phase 2 uses a flat page structure.

Pages are listed alphabetically.

Example:

```text
Bird Notes
ESP32 Display
Flowers and Trees
Garden Ideas
```

Functions:

- Select page
- Navigate pages
- Search results navigation

The navigation panel remains visible in both Reader Mode and Edit Mode.

---

## Reader Mode

### Objective

Provide a clean reading experience for Markdown content.

Reader Mode is the default mode.

Capabilities:

- Read page content rendered from Markdown.
- Display the page's frontmatter metadata in the reader.
- Escape raw HTML in Markdown rather than treating it as trusted markup.

The canonical page URL is `/page/<slug>`. Page routes use slugs, not titles.
An unknown slug returns a friendly 404 page.

## Page Creation

The Add Page action opens `/new`, with a form for title, optional Markdown
body, and tags. Submitting a valid form creates a page through the Application
use case and returns the user to the new page in Reader Mode. New page tags are
optional and default to an empty list. Invalid titles and duplicate slugs
produce a clear form error without overwriting an existing page.

## Edit Mode

The Edit action opens `/page/<slug>/edit`. The form allows editing the
Markdown body and tags; it does not allow changing the page title or slug.
Saving preserves the page's existing title, slug, author, created timestamp,
summary, and status; it saves the supplied tags and body and refreshes
`updated` in UTC. The web form does not expose raw YAML frontmatter.

Tags are entered as a comma-separated free-form field. On save, trim each
entry, discard blank values, remove case-insensitive duplicates, and preserve
the spelling of the first occurrence. Tags are displayed as page metadata.
Phase 2 does not provide a tag catalogue or Tags navigation view.

## Search and Navigation

The header search submits to `/search?q=<query>` and uses the Phase 1
case-insensitive substring behavior across titles and Markdown bodies. Results
show each matching page's title and slug in alphabetical order and link to
`/page/<slug>`. Blank queries show a clear validation message. The navigation
panel remains flat and alphabetically ordered; it remains visible in Reader
Mode and Edit Mode. The Refresh action reloads the current page/list from the
filesystem.

## Form and Server Boundaries

All web operations use the existing Application use cases; Flask routes do
not read or write page files directly. State-changing forms include and verify
a CSRF token. Page validation and persistence errors are shown as clear user
messages, not tracebacks.

The built-in server is unauthenticated by design and may bind to
`0.0.0.0` for trusted-LAN access. It must not be exposed to the public
internet. Document this limitation wherever the server is started.

# Phase 3 - Wiki Features

## Objective

Introduce relationships between pages.

## Features

### Wiki Links

```markdown
[[Composting]]
```

### Backlinks

Display pages that reference the current page.

### Attachments

Support:

- Images
- PDFs
- Documents

### Related Pages

Simple keyword-based implementation.

### Dead Link Detection

Identify links pointing to missing pages.

---

# Phase 4 - Sections

## Objective

Introduce organised hierarchy.

## Section Concept

A Section is a user-visible grouping of related pages.

Examples:

- Nature
- Projects
- Reference
- Learning

## Add Section

Capability:

```text
+ Add Section
```

Creates a new grouping.

## File Layout

```text
pages/
├── Nature/
├── Projects/
└── Reference/
```

## Add Page Enhancement

User may choose:

- Page title
- Destination section

## Navigation

Navigation panel changes from:

```text
Flat page list
```

to:

```text
Section
  Page
  Page
```

## Success Criteria

Users can organise growing knowledge bases into meaningful groups.

---

# Phase 5 - AI Assistance

## Objective

Use AI to improve discoverability and maintenance.

## Features

- Automatic tag suggestions
- Automatic summaries
- Suggested wiki links
- Semantic search
- Related page recommendations
- Knowledge gap identification

AI features must be advisory.

Users remain in control of modifications.

---

# Phase 6 - Alternative Knowledge Views

## Objective

Provide multiple ways to navigate the same information.

## Sections View

Traditional hierarchy.

## Tags View

Organise pages by tag.

Pages may appear in multiple tag collections.

## Graph View

Visualise relationships between pages.

Examples:

- Links
- References
- Related topics

The graph should prioritise clarity and usefulness.

---

# Wishlist

## Publishing

- Static HTML export
- PDF export
- ZIP export
- Read-only website generation

## Templates

Reusable page templates.

## Daily Notes

Automatic date-based pages.

## Journal Mode

Chronological note taking.

## Collections

Custom curated groups independent of sections.

## Ordering

Custom page ordering within sections.

Potential future implementation:

```text
.index
```

Metadata file controlling navigation order.

## Revision History UI

Expose Git history through the web interface.
