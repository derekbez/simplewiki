# SimpleWiki User Journeys

This document describes what a user does, step by step, in each phase. Each
journey shows what the user wants, what they do and what SimpleWiki does.
For exact rules, see [specification.md](./specification.md).

---

## Phase 1: Scaffold

### 1. Create a first page

**The user wants to:** write down a new idea.

1. The user runs `wiki add "Flowers and Trees" --content "Notes about
   flowers."`. (Without `--content`, the page starts empty.)
2. If this is the first time, SimpleWiki creates the wiki folder and prints
   `Created a new wiki at C:\Users\<name>\SimpleWiki`.
3. SimpleWiki makes the slug `flowers-and-trees` and creates
   `pages/flowers-and-trees.md` with frontmatter and the text.
4. SimpleWiki prints `Added "Flowers and Trees" (flowers-and-trees).`

**If something goes wrong:** if a page called `flowers-and-trees` already
exists, SimpleWiki says so and does not change it. The user chooses a
different title.

### 2. Check a page

**The user wants to:** see exactly what was saved.

1. The user runs `wiki view flowers-and-trees`.
2. SimpleWiki prints the whole file, including the frontmatter.

---

## Phase 2: Command line

### 3. See what is in the wiki

1. The user runs `wiki list`.
2. SimpleWiki lists every page as "Title  (page-id)", in alphabetical order
   by title. Pages in section folders show the section in their page ID, for
   example `(nature/composting)`.

### 4. Notice and fix a hand-edited file

**The user wants to:** keep their wiki healthy after editing files outside
SimpleWiki.

1. The user copied `garden-ideas.md` into `pages/nature/` from another app.
   It has no frontmatter. They also created `My Notes.md`.
2. The user runs `wiki list`.
3. SimpleWiki lists "Garden ideas  (nature/garden-ideas)" with the warning
   "This page has no frontmatter, so default values are shown." It also
   lists `My Notes.md` under "Files that cannot be opened" with the
   suggestion "Rename it to my-notes.md".
4. The user runs `wiki edit nature/garden-ideas` and saves. SimpleWiki
   writes complete frontmatter. The user renames `My Notes.md` to
   `my-notes.md`.
5. `wiki list` now shows no warnings.

### 5. Find something

1. The user runs `wiki search compost`.
2. SimpleWiki lists every page whose title or body contains "compost",
   ignoring upper and lower case.

### 6. Edit a page

1. The user runs `wiki edit flowers-and-trees`.
2. SimpleWiki opens the page body in their text editor (Notepad on Windows
   if no editor is set up).
3. The user makes changes, saves and closes the editor.
4. SimpleWiki saves the new body, updates the `updated` time and prints
   `Saved "Flowers and Trees" (flowers-and-trees).`

**If something goes wrong:** if the editor fails, nothing changes. If the
page was changed elsewhere while the editor was open, SimpleWiki does not
save, and tells the user where to find a copy of their text.

### 7. Fix a typo in a title

1. The user runs `wiki rename flowres "Flowers"`.
2. SimpleWiki changes the title, renames the file to `flowers.md` and prints
   the old and new page IDs.

### 8. Delete a page, and get it back

1. The user runs `wiki delete old-notes`.
2. SimpleWiki asks `Move "Old notes" (old-notes) to the trash? [y/N]`. The
   user types `y`.
3. SimpleWiki moves the file into the `trash` folder and prints where it is.
4. Later, the user changes their mind. They run `wiki home` to find the wiki
   folder, then move the file from `trash` back into `pages` and rename it.

---

## Phase 3: Web interface

### 9. Start the web interface

1. The user runs `wiki serve`.
2. SimpleWiki prints `On this computer: http://127.0.0.1:5000` and opens the
   browser.
3. The browser shows the page list.

### 10. Use the wiki from a phone at home

1. The user runs `wiki serve --lan`.
2. SimpleWiki prints a network address, such as
   `http://192.168.1.50:5000`, and a warning that anyone on the network can
   read and change the wiki.
3. On Windows, the firewall may ask for permission. The user allows
   **Private networks** only.
4. On their phone, connected to the same home Wi-Fi, the user opens the
   address. The page content appears first; the "Pages" link jumps to the
   page list.

### 11. Read a page

1. The user selects "Flowers and Trees" in the navigation panel.
2. The browser opens `/page/flowers-and-trees` and shows the formatted text
   and the page details: tags, summary, author, status and dates.
3. If the page has problems, a warning box explains them and offers an
   "Edit to fix" link.

### 12. Add a page with tags

1. The user selects **Add page**, types a title, some text and the tags
   `garden, Trees, garden`.
2. SimpleWiki saves the tags as `garden` and `Trees` (duplicates removed) and
   shows the new page.

### 13. Edit a page and its details

1. The user selects **Edit** on a page.
2. They change the text, add a summary and set the status to `published`.
3. SimpleWiki saves and shows the page with "Saved."

**If something goes wrong:** if the user had the same page open in two
tabs and saved in the other tab first, SimpleWiki does not save. The form
keeps the user's text and explains what happened.

### 14. Search from the browser

1. The user types "compost" into the header search box.
2. SimpleWiki shows the same results as `wiki search compost`.

---

## Phase 4: Wiki links and attachments

### 15. Link two pages

1. While editing "Garden Ideas", the user types `[[Composting]]`.
2. In Reader Mode, this becomes a link to the "Composting" page.
3. If no page has that title, the link is shown as a dead link pointing to
   `/new?title=Composting`. If more than one page matches, it shows an inline
   list of matching choices.
4. Both dead and ambiguous links appear on `/links/dead` and in
   `wiki links --dead`.

### 16. See what links here

1. The user opens "Composting".
2. A **Backlinks** list shows "Garden Ideas", because it links here.
3. Below **Backlinks**, **Related pages** suggests other pages with shared
   tags or meaningful words.

### 17. Add and remove a photo

1. On the edit page, the user saves any text changes first, then uploads
   `photo.png` using the separate upload form.
2. SimpleWiki stores it in `attachments/<page-id>/photo.png` and shows the
   Markdown snippet `![photo](attachment:photo.png)` to paste into the page
   body.
3. The user pastes the snippet into the page body and saves. Reader Mode shows
   the photo.
4. Later, the user can remove the file using the **Delete** button next to the
   attachment on the edit page.

---

## Phase 5: Sections

### 18. Organise pages into sections

1. The user creates a section called "Nature" (`wiki section add Nature` or
   the web form). SimpleWiki creates `pages/nature/` and its
   `_section.yaml`.
2. The user adds a page called "Garden Ideas" in the Nature section. Its page
   ID is `nature/garden-ideas`.
3. The user moves the existing page "Composting" into Nature
   (`wiki move composting nature`). Its page ID becomes
   `nature/composting`. Links by title, such as `[[Composting]]`, still work.
4. The navigation panel now groups pages under "Nature".

---

## Phase 6: Local AI assistance

### 19. Get suggestions from a local AI

1. The user installs Ollama, downloads a model and adds the server address
   and model name to `config.yaml`.
2. While editing a page, the user selects **Suggest tags**.
3. SimpleWiki asks the local AI server and shows suggested tags.
4. The user picks the tags they want. Nothing changes until they save.

**If something goes wrong:** if the AI server is not running, SimpleWiki
says so. Everything else keeps working.

---

## Phase 7: Alternative views

### 20. Browse by tag

1. The user opens the **Tags** view.
2. SimpleWiki lists every tag with its pages. A page with two tags appears
   under both.

### 21. See how pages connect

1. The user opens the **Graph** view.
2. SimpleWiki draws the pages as points, with lines for the links between
   them.
