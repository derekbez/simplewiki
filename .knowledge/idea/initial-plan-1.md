This is a very good scope. It starts as a useful personal tool and naturally grows into an AI-assisted knowledge base without requiring a heavyweight database or complicated framework.

My strongest recommendation would be:

Keep Markdown files as the source of truth forever.

Even when AI, search, tagging and web UI arrive later, everything should still be plain files that can be opened, edited, backed up and indexed with ordinary tools.

That keeps the project understandable, portable and useful as a learning platform.

SimpleWiki

A file-based personal wiki written in Python.

The system stores pages as Markdown files with YAML frontmatter. No database is required.

Goals:

Easy to understand
Easy to back up
Human-readable files
Works from command line
Incrementally expandable
Suitable for learning Python and web development
Optional AI features that enhance rather than replace user control
Design Principles
Plain files first

Each wiki page is a markdown file.

Example:

wiki/
├── pages/
│   ├── flowers-and-trees.md
│   ├── gardening-tips.md
│   └── composting.md
└── attachments/


The files can be edited using:

VS Code
Notepad++
Obsidian
Vim
Any text editor
No database

Metadata is stored in frontmatter.

Example:

---
title: Flowers and Trees
slug: flowers-and-trees
author: Derek
created: 2026-12-04T09:15:00Z
updated: 2026-12-04T09:15:00Z
tags: []
summary: ""
status: draft
---

# Flowers and Trees

Notes go here.

Predictable behaviour

Commands should do exactly what they say.

Avoid "magic".

Examples:

wiki add "Flowers and Trees"
wiki list
wiki view flowers-and-trees
wiki edit flowers-and-trees

Phase 1 - Command Line Wiki
Purpose

Provide a simple knowledge store from the terminal.

No web interface.

No AI.

Just files.

Command: Add
wiki add "Flowers and Trees"


Creates:

pages/flowers-and-trees.md


Behaviour:

Generate slug
Create file
Populate frontmatter
Open editor optionally
Command: List
wiki list


Output:

flowers-and-trees
gardening-tips
composting


Options:

wiki list --tag garden
wiki list --recent
wiki list --drafts

Command: View
wiki view flowers-and-trees


Displays markdown content.

Command: Edit
wiki edit flowers-and-trees


Opens configured editor.

Command: Delete
wiki delete flowers-and-trees


Moves page to recycle folder.

Never permanently deletes immediately.

Command: Search

Simple text search.

wiki search "rose"


Output:

flowers-and-trees
gardening-notes
rose-pruning

Command: Tags
wiki tags


Lists known tags.

Example:

garden
nature
reference
todo

File Structure
wiki/
├── pages/
├── attachments/
├── templates/
├── trash/
└── config.yaml

Templates

Support page templates.

Example:

wiki add "Robin" --template species


Produces:

---
title: Robin
tags:
  - bird
species:
status: draft
---

# Robin


Useful for:

Species notes
Projects
People
Books
Meeting notes
How-to guides
Phase 2 - Web Interface
Purpose

Browse and edit through a browser.

Read-only first.

Editing later.

Technology

Suggested:

Flask
Markdown library
HTMX (optional)

Keep JavaScript minimal.

Layout
+------------------------------------------------------+
| Header                                               |
+------------------------------------------------------+
| Left      | Middle              | Right              |
|            |                     |                    |
| Tree       | Markdown            | Rendered           |
| View       | Source              | Preview            |
|            |                     |                    |
+------------------------------------------------------+

Left Panel

Hierarchy view.

Example:

Nature
 ├─ Trees
 ├─ Flowers
 └─ Birds

Projects
 ├─ ESP32
 └─ NAS


Generated from:

folders
tags
links
Centre Panel

Raw markdown.

Suitable for learning markdown.

Right Panel

Rendered markdown.

Supports:

headings
lists
tables
code blocks
images
links
Navigation

Search box at top.

[ Search pages... ]


Live filtering as user types.

Page Links

Wiki-style links.

Example:

See [[Composting]]


Automatically resolves to:

composting.md

Attachments

Support:

attachments/robin.jpg


For:

images
PDFs
documents
Phase 3 - AI Assistance

AI should assist rather than modify automatically.

Everything remains user-controlled.

Auto Tagging

When a page is created:

wiki add "Oak Trees"


AI suggests:

tags:
 - trees
 - gardening
 - nature


User can accept or ignore.

Summary Generation

Generate:

summary: Common notes about oak trees and cultivation.

Semantic Search

Instead of:

search "oak"


allow:

search "large native British trees"


Returns relevant pages.

Similar Pages

On page view:

Related Pages

- ash-trees
- woodland-plants
- native-hedgerows

Knowledge Gaps

AI identifies weak areas.

Example:

Pages mention composting 12 times.

No dedicated composting article exists.

Suggested Links

Detect:

Oak trees are common...


Suggest:

[[Oak Trees]]


link insertion.

Phase 4 - Teaching Mode

A particularly useful feature for learning.

Explain This Page

Button:

Explain


Produces:

beginner explanation
intermediate explanation
expert explanation
Quiz Generation

Generate questions from page contents.

Example:

What is the purpose of a tap root?

Flashcards

Generated from article.

Useful for:

study
certification preparation
bird identification
gardening knowledge
Phase 5 - Knowledge Management
Backlinks

Show:

Referenced By

garden-planning
woodland-project
hedgerows

Graph View

Simple relationship graph.

Oak Trees
  |
Trees
  |
Woodland


No need for a sophisticated Obsidian-style graph.

Keep it understandable.

Dead Link Detection

Find:

[[Page That Doesn't Exist]]


and report them.

Orphan Detection

Pages with no incoming references.

Duplicate Detection

Identify pages with overlapping content.

Phase 6 - Publishing

Optional.

Static Site Export

Generate:

output/


containing HTML.

Can be hosted:

GitHub Pages
NAS web server
Raspberry Pi
Local web server
Export Formats

Support:

wiki export html
wiki export pdf
wiki export zip

Wishlist

These are intentionally lower priority.

Only add them when the basics are proven useful.

Daily Notes
wiki today


Creates:

2026-12-04.md

Journal Mode

Simple chronological notes.

To-do Integration

Frontmatter:

tasks:
 - Buy compost
 - Plant roses

Page Status
status:
 - draft
 - active
 - archived

Version History

Store revisions using Git.

Advantages:

simple
proven
educational
easy backups
Attachment Management
wiki attach oak-tree image.jpg


Automatically copies file.

Reading Lists

Track:

books
articles
videos

using templates.

Collections

Virtual folders based on tags.

Example:

tag:nature


shows all nature-related pages.

Suggested MVP

If I were building this myself, the first release would contain only:

wiki add
wiki list
wiki view
wiki edit
wiki search
wiki tags


plus:

markdown files
yaml frontmatter
slug generation
git repository support

Everything else can be layered on later.

That gives you a genuinely useful personal wiki in perhaps 500-1000 lines of Python, while leaving a very clean path toward the three-pane browser UI and later AI-assisted knowledge management features.