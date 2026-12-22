# Phase 3: Web Interface

## What this phase delivers

By the end of Phase 3, `wiki serve` starts a web interface where a user can
read, add, edit, rename, delete and search pages in a browser. It uses the
same `WikiService` and the same page files as the command line. There is no
second page model and no second way of storing pages.

The web interface also edits the metadata that the command line does not:
tags, summary, author and status.

**Safety by default.** The server listens only on `127.0.0.1`, which means
only the user's own computer can connect. To use it from a phone or tablet
on the same home network, the user must run `wiki serve --lan` and will see
a clear warning. There are no user accounts, passwords or HTTPS.

## Before you start

- Phase 2 must be complete.
- Read [TECH_STACK.md section 2.1](./TECH_STACK.md#21-required-settings-for-safety)
  (required safety settings) and
  [section 3](./TECH_STACK.md#3-user-interface-rules) (user interface rules).
- Same working method: work in slice order using either slice-level
  branches or a phase branch (such as `phase3/web-ui`) with focused
  commits; all four checks pass.

## Web addresses

| Method and address | Purpose |
| --- | --- |
| `GET /` | Home: the page list, or a welcome message if the wiki is empty |
| `GET /page/<page-id>` | Read a page (Reader Mode) |
| `GET /new`, `POST /new` | Add a page |
| `GET /edit/<page-id>`, `POST /edit/<page-id>` | Edit a page |
| `GET /rename/<page-id>`, `POST /rename/<page-id>` | Rename a page |
| `GET /delete/<page-id>`, `POST /delete/<page-id>` | Confirm, then move a page to the trash |
| `GET /search?q=<text>` | Search |
| `GET /static/...` | The CSS file |

Notes:

- `<page-id>` may contain one `/` (for example `nature/composting`), so these
  routes use Flask's `path` converter: `/page/<path:page_id>`.
- The action comes **before** the page ID (`/edit/nature/composting`, not
  `/page/nature/composting/edit`). Otherwise the address for editing a page
  called `nature` would look exactly like the address for reading a page
  called `nature/edit`.
- Every form that changes something uses `POST` and a CSRF token. After a
  successful `POST`, redirect with status 303 to a `GET` page. This stops the
  browser from submitting the form twice if the user presses Refresh.
- There is no Refresh button. Every request reads the files again, so the
  browser's own Refresh button always shows the latest content.

---

## Slice 3.1 – The Flask app and the home page

**Goal:** A Flask app, built by a function, that shows the page list.

**Steps:**

1. Run `uv add flask mistune flask-wtf`.
2. Create `presentation/web/app.py` with
   `create_app(service: WikiService, secret_key: str) -> Flask`. It stores
   the service on the app (for example in `app.extensions["wiki_service"]`),
   sets `SECRET_KEY` and `MAX_CONTENT_LENGTH` (1 MB), and registers the
   routes from `routes.py` using a Flask Blueprint.
3. Create `GET /`, rendering `templates/home.html` with the page list from
   `service.list_pages()`. If the wiki is empty, show "Your wiki has no pages
   yet" and a link to add one.
4. Add `create_app` to the import rules: it lives in Presentation, so it must
   not import Infrastructure.

**Tests:** create the app with a `WikiService` built on fakes and use
Flask's test client (`app.test_client()`). Check the page list order and the
empty wiki message. Tests never start a real server.

**Done when:**

- [x] `GET /` lists pages in the same order as `wiki list`.
- [x] The architecture test passes.

## Slice 3.2 – `wiki serve`

**Goal:** Start the web interface safely with one command.

**Steps:**

1. Create `presentation/web/server.py` with
   `run_server(app: Flask, host: str, port: int, open_browser: bool) -> None`:
   - before starting, check the port is free by briefly binding a socket to
     it. If it is not free, raise a clear error;
   - if `open_browser` is true, start a `threading.Timer` that opens
     `http://127.0.0.1:<port>` with `webbrowser.open` after one second. If
     opening the browser fails, ignore the failure: the address is printed;
   - call `app.run(host=host, port=port, debug=False, use_reloader=False)`.
2. Add `wiki serve [--lan] [--port N] [--no-browser]` to the command line.
   `bootstrap.py` builds the Flask app with a new secret key from
   `secrets.token_hex(32)` and passes it to the command.
   - Without `--lan`, use host `127.0.0.1`. With `--lan`, use host
     `0.0.0.0` (all network connections).
   - `--port` defaults to `5000`.
3. Print this when the server starts:

   ```text
   SimpleWiki is running.

       On this computer: http://127.0.0.1:5000

   Press Ctrl+C to stop the server.
   ```

   With `--lan`, add the network address and a warning:

   ```text
       On your network:  http://192.168.1.50:5000

   WARNING: Anyone on your network can read and change this wiki. There is no password.
   Only use --lan on a network you trust, such as your home network.
   Never forward this port to the internet.
   ```

   To find the network address, open a UDP socket, "connect" it to
   `10.255.255.255` (no data is sent) and read the socket's own address. If
   this fails, print `On your network: address not found` instead.
4. If the port is busy, print `Port 5000 is already in use. Try: wiki serve
   --port 5001` to standard error and exit with code 1.
5. When the user presses Ctrl+C, print `Server stopped.` and exit with
   code 0.

Notes for users (also add these to the README in Slice 3.10):

- With `--lan` on Windows, Windows Defender Firewall may ask whether Python
  can use the network. Choose **Private networks** only.
- On macOS, port 5000 may be used by AirPlay Receiver. Use `--port 5001`.

**Tests:** the host chosen with and without `--lan`; the printed messages;
the busy-port message. Replace `run_server` with a fake so tests never start
a server.

**Done when:**

- [x] `wiki serve` is reachable at `http://127.0.0.1:5000` and **not** from
      another device.
- [ ] `wiki serve --lan` is reachable from another device on the network and
      prints the warning.
- [x] Debug mode and the reloader are off.

## Slice 3.3 – Layout and navigation

**Goal:** Every page shares one simple, responsive layout.

**Steps:**

1. Create `templates/base.html` with three areas:

   ```text
   +-------------------------------------------------------+
   | SimpleWiki    [+ Add page]   [Search......] [Search]   |
   +----------------+--------------------------------------+
   | Pages          | Content                              |
   |  Composting    |                                      |
   |  Flowers ...   |                                      |
   +----------------+--------------------------------------+
   ```

   - **Header:** the name "SimpleWiki" (a link to `/`), an "Add page" link
     and a search form that submits to `/search`.
   - **Navigation panel** (with `id="pages"`): every page title, linking to
     `/page/<page-id>`, in the standard order. Mark pages that have problems
     with the text "(needs fixing)". Mark the current page.
   - **Content panel:** filled in by each template.
2. Create `static/style.css` with plain CSS:
   - wide screens (at least `48em`): two columns, navigation on the left;
   - narrow screens such as phones: one column, with the content **first**
     and the navigation panel below it (use CSS grid `order`). The header
     shows a "Pages" link to `#pages`, so the list is one tap away. This
     needs no JavaScript;
   - long words and code blocks must not make the page wider than the
     screen (`overflow-wrap: anywhere` for text, `overflow-x: auto` for
     `pre`).
3. Use readable defaults: a system font, a comfortable line length (about
   70 characters), and clear focus outlines for keyboard users.

**Tests:** the navigation panel appears on every page and links to the right
addresses; problem pages show "(needs fixing)".

**Done when:**

- [x] On a phone-sized screen (for example 375 pixels wide), content shows
      first, every page is reachable, and nothing needs sideways scrolling.

## Slice 3.4 – Reader Mode

**Goal:** Read a page as formatted text.

**Steps:**

1. Create `presentation/web/markdown.py` with a renderer made by
   `mistune.create_markdown(escape=True)`. **Never** use `mistune.html`,
   which does not escape HTML (see
   [TECH_STACK.md section 2.1](./TECH_STACK.md#21-required-settings-for-safety)).
2. Add `GET /page/<path:page_id>`:
   - if the page ID is valid but not in its standard form (for example
     upper case), redirect to the standard address;
   - if the page does not exist or the ID is invalid, show the friendly
     404 page from Slice 3.9;
   - otherwise, show the title, the rendered body and a metadata box with
     tags, summary, author, status, created and updated. Show times as, for
     example, `4 Dec 2026, 12:00 UTC`;
   - if the page has problems, show a warning box at the top listing each
     problem's message and an "Edit to fix" link;
   - show buttons for Edit, Rename and Delete.

**Tests:** Markdown is rendered (a heading and a list); `<script>alert(1)</script>`
in the body appears as text, not as a script; a `javascript:` link is not
rendered as a working link; mixed-case IDs redirect; an unknown page returns
404; problem warnings appear.

**Done when:**

- [x] Pages render correctly and raw HTML is always escaped.
- [x] Unknown pages return a friendly 404 page.

## Slice 3.5 – Search

**Goal:** Search from the header.

**Steps:**

1. Add `GET /search?q=<text>`. Call `service.search_pages`. Show the results
   as links in the standard order.
2. If there are no results, show `No pages match "<text>".`
3. If the query is empty, show `Type some text to search for.` with status
   400.
4. Keep the search text in the header search box on the results page.

**Tests:** the same cases as the command-line search tests, through the web.

**Done when:**

- [x] Web search gives exactly the same results, in the same order, as
      `wiki search`.

## Slice 3.6 – Add a page

**Goal:** Create pages from the browser, with tags.

**Steps:**

1. Add `normalise_tags(tags: Iterable[str]) -> tuple[str, ...]` to a new
   `domain/tags.py`. It trims each tag, removes empty ones and removes
   duplicates that differ only in case (`casefold()`), keeping the first
   spelling and the original order. For example, `["Garden", " garden",
   "", "Trees"]` gives `("Garden", "Trees")`.
2. Change `WikiService.add_page` to accept `tags: Iterable[str] = ()` and
   pass them through `normalise_tags`.
3. Create a Flask-WTF form in `forms.py` with title (required), body
   (optional) and tags (optional text). Flask-WTF adds and checks the CSRF
   token automatically.
4. Add `GET /new` and `POST /new`. Split the tags field on commas. On
   success, redirect (303) to the new page. On an invalid title or a
   duplicate, show the form again with the user's input still filled in and
   the same messages as the command line.

**Tests:** tag normalisation (Domain test); a successful add; an invalid
title; a duplicate (the original page is unchanged); a `POST` without a
valid CSRF token is rejected and creates nothing. In tests, CSRF can be
turned off for most cases with `WTF_CSRF_ENABLED = False`, but keep at least
one test with it turned on.

**Done when:**

- [x] Pages can be added with tags, and tags are normalised as specified.
- [x] Invalid or unprotected submissions create nothing and show a clear
      message.

## Slice 3.7 – Edit a page

**Goal:** Edit the body and metadata from the browser, safely.

**Steps:**

1. Extend `WikiService.update_page` with optional keyword arguments `tags`,
   `summary`, `author` and `status`. Arguments not passed keep their current
   values. Tags go through `normalise_tags`. Add a `PageMeta` method in the
   Domain that returns a copy with these values changed.
2. Extend the "no change" rule: return `UNCHANGED` only if every field is
   the same **and** the page has no problems.
3. Create an edit form with: body (a large text box), tags (comma-separated),
   summary, author, status (a choice of `draft` or `published`) and a hidden
   `expected_updated` field holding the page's `updated` time when the form
   was opened. Title is not on this form; use Rename instead.
4. Add `GET /edit/<path:page_id>` and `POST /edit/<path:page_id>`:
   - on `SAVED` or `UNCHANGED`, redirect (303) to the page. Show
     "Saved." or "No changes made." using Flask's `flash` messages;
   - on `PageChangedError`, show the form again **with the user's text still
     in it** and the message: "This page was changed somewhere else after you
     opened it, so your changes were not saved. Copy your text, reload the
     page, and make your changes again.";
   - an unknown page returns 404.
5. If the page has problems, show the warning box above the form and
   explain that saving will fix them.

**Tests:** editing each field; fields not on the form (title, created and
unknown frontmatter fields) are kept; a conflict keeps the user's text and
changes nothing; saving repairs a problem page; CSRF is required.

**Done when:**

- [x] Body, tags, summary, author and status can be edited; everything else
      is kept.
- [x] Two browser tabs cannot silently overwrite each other's changes.

## Slice 3.8 – Rename and delete

**Goal:** The same rename and delete features as the command line.

**Steps:**

1. Add `GET /rename/<path:page_id>` (a form with the new title) and
   `POST /rename/<path:page_id>`, calling `service.rename_page`. On success,
   redirect to the page's new address. Show errors on the form.
2. Add `GET /delete/<path:page_id>`, which asks "Move '<title>' to the
   trash?" with a Delete button (a `POST` form) and a Cancel link.
3. Add `POST /delete/<path:page_id>`, calling `service.delete_page`. Redirect
   to `/` with the message "Moved '<title>' to the trash."

**Tests:** rename success and duplicate; delete moves the file; a `GET`
request never deletes anything; CSRF is required for both.

**Done when:**

- [x] Rename and delete behave exactly like the command-line versions.

## Slice 3.9 – Error pages

**Goal:** Users never see a Python traceback.

**Steps:**

1. Add friendly templates for:
   - **404:** "Page not found", with a link home and a search box;
   - **400 (CSRF failure):** "This form has expired. Go back, reload the
     page and try again.";
   - **413:** "That submission is too large.";
   - **500:** "Something went wrong. The details have been written to the
     terminal where SimpleWiki is running."
2. Log unexpected errors with Python's `logging` module so they appear in
   the terminal.

**Tests:** each error page appears with the right status code, and the 500
page contains no traceback text.

**Done when:**

- [x] Every error shows a friendly page with the correct status code.

## Slice 3.10 – Update the documentation

**Steps:**

1. Update [README.md](../README.md): mark Phase 3 as done, and explain
   `wiki serve`, `--lan`, `--port`, `--no-browser`, the security warning,
   the Windows firewall question and the macOS port 5000 note.
2. Add a short "Using SimpleWiki on your phone" section.

**Done when:**

- [ ] A new user can start the web interface and use it from a phone on
      their home network using only the README.

---

## Phase 3 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI.
3. Every feature works the same way from the command line and the browser,
   because both use the same `WikiService`.
4. The server listens only on `127.0.0.1` unless `--lan` is used, and debug
   mode is always off.
