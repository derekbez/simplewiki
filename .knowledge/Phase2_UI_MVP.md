# Phase 2: Web User Interface MVP

## Objective

Add a browser interface to the existing file-based wiki. The Flask
Presentation adapter must use the same Application use cases and filesystem
repository as the CLI; it must not introduce a second page model or storage
path. Phase 2 adds tag editing to page forms, but not a dedicated Tags view.

## Phase 0/1 contracts carried forward

- Markdown files with YAML frontmatter remain the source of truth; no database
  is introduced.
- Page identity and URLs use the canonical lowercase ASCII slug.
- Page lists and search results show title and slug, sorted by
  `title.casefold()` with slug as a tie-breaker.
- Search uses a case-insensitive literal substring over titles and Markdown
  bodies.
- New-page defaults remain `author: ""`, empty summary, `status: draft`, and
  UTC timestamps. Tags are an optional list.

## 1. Flask presentation adapter

- Add Flask, Mistune, and Flask-WTF as Phase 2 dependencies. Flask supplies
  Jinja2; do not install a separate template engine.
- Create an app factory that receives the Application use cases through the
  composition root.
- Keep Flask routes thin: validate/translate HTTP input, call Application,
  render a template, and translate errors into HTTP responses or form
  messages.
- Use server-rendered Jinja templates, ordinary HTML forms, and plain CSS. Do
  not add a JavaScript framework, CSS framework, or frontend build pipeline.
- Do not let routes read or write Markdown files directly.
- Test routes with Flask's test client and injected fake Application ports;
  do not start a long-running server in route tests.

## 2. Start the local wiki server

Command:

```text
wiki serve
```

Behavior:

- Start the Flask server on port `5000`, binding to `0.0.0.0` so devices on
  the trusted local network can connect.
- Print the local URL (`http://localhost:5000`) and each available LAN URL.
- Open the local URL in the user's default browser after the server starts.
- Keep running until interrupted by the user (Ctrl+C).
- If browser launch fails, keep the server running and leave the printed URLs
  available. Report server startup failures explicitly.
- Do not add authentication, accounts, or HTTPS. Clearly warn that this
  unauthenticated server is only for the local machine or a trusted LAN and
  must not be exposed to the public internet or port-forwarded.

## 3. Shared layout and navigation

Use a simple header, navigation panel, and content panel:

```text
+-----------------------------------------+
| Add Page     Search     Refresh         |
+------------------+----------------------+
| Navigation       | Content              |
|                  |                      |
+------------------+----------------------+
```

- The navigation panel lists all pages by title, alphabetically, with each
  link targeting the page slug.
- The navigation panel remains visible in Reader Mode and Edit Mode.
- On narrow screens, collapse the navigation panel behind a toggle while
  keeping page content readable and every page reachable.
- Search results are shown in the navigation area and each result links to
  the corresponding page.
- Refresh reloads the current page or page list from the filesystem.
- Phase 2 remains a flat page list. Sections, folders, attachments, wiki
  links, backlinks, and graph navigation are out of scope.

## 4. Reader Mode and page routes

- `GET /` displays the page list and an empty state when there are no pages.
- `GET /page/<slug>` displays the page in Reader Mode, which is the default.
- Reader Mode renders the Markdown body and displays the page metadata:
  title, author, created, updated, summary, status, and tags.
- Escape raw HTML in Markdown; raw HTML is not trusted or rendered as markup.
- An unknown slug returns a friendly 404 page.
- The page URL uses the slug, never the title.

## 5. Add and edit forms

### Add Page

- `GET /new` displays a form with title, optional Markdown body, and tags.
- `POST /new` calls the Application page-creation use case.
- Tags use a free-form comma-separated field. On save, trim whitespace,
  discard empty entries, remove case-insensitive duplicates, and preserve the
  spelling of the first occurrence.
- On success, redirect to the new page in Reader Mode.
- Invalid titles and duplicate slugs show a clear form error and never
  overwrite an existing page.

### Edit Page

- `GET /page/<slug>/edit` displays a form with the current Markdown body and
  comma-separated tags.
- `POST /page/<slug>/edit` calls an Application use case to update the body
  and tags.
- The form does not edit title or slug. Preserve title, slug, author,
  created, and summary; set `updated` to current UTC; preserve status.
- On success, redirect to Reader Mode for the same slug.
- A missing page returns 404; invalid form data is shown without discarding
  user input.

## 6. Search

- The header search submits to `GET /search?q=<query>`.
- Use the Phase 1 search contract: trimmed, non-empty, case-insensitive
  substring match against title and Markdown body only.
- Display matching titles and slugs in list order. A no-match result has a
  clear empty state; a blank query has a validation message.

## 7. Form protection and errors

- Use Flask-WTF to include and verify a CSRF token in every state-changing
  form. This does not add authentication or user accounts.
- Translate known Application errors into user-readable form messages or
  appropriate status codes; do not display tracebacks.
- Failed or invalid submissions must not partially write page files.

## Acceptance criteria

1. `wiki serve` starts the Flask app on port 5000 at `0.0.0.0`, reports local
   and available LAN URLs, opens the local URL, and remains running until
   interrupted.
2. The root page lists title/slug pairs in the same order as `wiki list`;
   empty wiki behavior is defined.
3. `/page/<slug>` renders the body and all listed metadata, escapes raw HTML,
   and returns a friendly 404 for an unknown slug.
4. Add and edit forms create/update files through Application use cases only.
   Repeated or case-varied tags are normalized as specified; other metadata
   remains unchanged during edit.
5. Search returns the same results and ordering as the CLI contract, including
   blank-query and no-match behavior.
6. State-changing POSTs without a valid CSRF token are rejected without
   modifying files.
7. Flask route tests cover successful and invalid form submissions, duplicate
   slug handling, missing pages, search, tag normalization, HTML escaping,
   and CSRF rejection.
8. The startup/help text and documentation state that the server is
   unauthenticated, local/trusted-LAN only, and not for public internet
   exposure.
9. The layout remains usable on a phone: navigation can be toggled and page
   content does not require horizontal scrolling at common narrow widths.
