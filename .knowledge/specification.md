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
author: Derek
created: 2026-12-04T12:00:00Z
updated: 2026-12-04T12:00:00Z
tags: []
summary: ""
status: draft
---

# Flowers and Trees
```

## Slug

Every page has a slug derived from the title.

Example:

```text
Flowers and Trees
```

becomes

```text
flowers-and-trees.md
```

## Tags

Tags are optional metadata assigned to pages.

Tags will become increasingly important in later phases.

## Search

Search must support full-text lookup across all pages.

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

Phase 1:

```text
wiki/
├── pages/
├── templates/
├── trash/
└── config.yaml
```

Future:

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

Create a fully usable file-based wiki without any web interface.

## Requirements

### Add Page

Command:

```bash
wiki add "Flowers and Trees"
```

Expected behaviour:

- Generate slug
- Create markdown file
- Add default frontmatter
- Populate title
- Set timestamps

### List Pages

Command:

```bash
wiki list
```

Expected behaviour:

- Display all pages
- Sort alphabetically

### View Page

Command:

```bash
wiki view flowers-and-trees
```

Expected behaviour:

- Display markdown content

### Edit Page

Command:

```bash
wiki edit flowers-and-trees
```

Expected behaviour:

- Open configured editor

### Search

Command:

```bash
wiki search rose
```

Expected behaviour:

- Search titles
- Search content
- Return matching pages

### Tags

Command:

```bash
wiki tags
```

Expected behaviour:

- List known tags

## Constraints

- Flat page structure only
- No folders
- No hierarchy
- No AI
- No attachments
- No web UI

## Success Criteria

A user can create, edit, search and maintain pages entirely from the command line.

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

The MVP does not require:

- User accounts
- Authentication
- HTTPS
- Internet exposure

Documentation must clearly state that the server is intended for trusted local network use only.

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

- Read page 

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
