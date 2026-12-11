# SimpleWiki User Journeys

This document outlines the expected flows and scenarios a user might follow through SimpleWiki, mapped against the project's development phases.

---

## 🚀 Phase 1: Command Line MVP Journeys

These flows cover the essential file-based functionality without a graphical interface.

### 1. Creating and Managing a New Page
**Goal:** A user wants to start a new document for a new idea.
**Steps:**
1.  User runs `wiki add "New Topic Title"`.
2.  The system generates a slug (e.g., `new-topic-title.md`).
3.  A new Markdown file is created in the appropriate location (e.g., `wiki/pages/`).
4.  The file is populated with default frontmatter, including the title and initial timestamps.
5.  User runs `wiki view new-topic-title` to confirm creation.

### 2. Discovering Content
**Goal:** A user wants to see what content already exists.
**Steps:**
1.  User runs `wiki list`.
2.  The CLI displays an alphabetically sorted list of all page slugs/titles.
3.  User selects a page, e.g., `wiki view flowers-and-trees`.
4.  The system displays the full content of that Markdown file.

### 3. Information Retrieval via Search
**Goal:** A user is looking for a specific concept or keyword.
**Steps:**
1.  User runs `wiki search keyword`.
2.  The system searches both page titles and content.
3.  The CLI returns a list of matching pages, allowing the user to select one for viewing.

### 4. Editing Content
**Goal:** A user needs to update an existing page.
**Steps:**
1.  User identifies the page, e.g., `flowers-and-trees`.
2.  User runs `wiki edit flowers-and-trees`.
3.  The system opens the page in the configured text editor.
4.  User makes and saves changes.
5.  (Implicit) Changes are persisted back to the Markdown file.

---

## 🌐 Phase 2: Web User Interface MVP Journeys

These flows introduce a browser interface while maintaining the file-based storage foundation.

### 5. Starting and Accessing the Wiki
**Goal:** A user wants to start the local wiki server and browse it.
**Steps:**
1.  User runs `wiki serve`.
2.  The server starts, binding to `0.0.0.0:5000`.
3.  The system automatically opens the user's default browser to the local URL (`http://localhost:5000`).
4.  User views the index/page list in the Navigation Panel.

### 6. Reading Content in Reader Mode
**Goal:** A user wants to read a page cleanly.
**Steps:**
1.  User navigates to a specific page via the Navigation Panel (e.g., "Flowers and Trees").
2.  The interface renders the Markdown content in a clean Reader Mode view.
3.  The user reads the content and sees the frontmatter metadata.

### 7. Browsing and Finding Content (UI Interaction)
**Goal:** A user is exploring the wiki's structure.
**Steps:**
1.  User views the Navigation Panel, which lists all available pages alphabetically.
2.  User uses the search functionality (via the header) to refine their list of potential pages.
3.  User clicks a page title to navigate to that page's content.

---

## 🔗 Phase 3: Wiki Features Journeys

These flows introduce metadata and relational capabilities.

### 8. Linking Content (Internal Linking)
**Goal:** A user wants to connect two ideas together.
**Steps:**
1.  User is editing Page A.
2.  User inserts a wiki link like `[[Page B]]` into the Markdown content.
3.  The system should render this as a clickable link in Reader Mode.

### 9. Discovering Connections (Backlinks)
**Goal:** A user is viewing a page and wants to see what other pages reference it.
**Steps:**
1.  User views Page B.
2.  The system automatically displays a "Backlinks" section listing Page A.

### 10. Managing Attachments
**Goal:** A user wants to include an image with a page.
**Steps:**
1.  User is editing a page.
2.  User uploads an image (e.g., `photo.png`).
3.  The image is stored in the attachments directory, and the page Markdown is updated to reference it.
4.  The image is displayed correctly in Reader Mode.

---

## 🌳 Phase 4: Sections Journeys

These flows introduce hierarchical organization.

### 11. Organizing Content by Sections
**Goal:** A user wants to group similar pages together logically.
**Steps:**
1.  User creates a new Section, e.g., "Nature", via the UI or CLI.
2.  User creates a new page, "Garden Ideas".
3.  User assigns "Garden Ideas" to the "Nature" Section during creation/editing.
4.  The Navigation Panel changes to display the hierarchical structure (Sections > Pages).
5.  User navigates to "Nature" and sees only pages related to Nature.

---

## 🧠 Phase 5 & 6: Advanced Assistance & Views Journeys

These flows leverage advanced features for power users.

### 12. AI-Assisted Content Creation (Phase 5)
**Goal:** A user creates content and wants AI to assist in metadata generation.
**Steps:**
1.  User drafts a page title and content.
2.  The AI agent analyzes the content and suggests relevant tags or a summary.
3.  User accepts or modifies the AI suggestions.

### 13. Visualizing Relationships (Phase 6)
**Goal:** A user wants to understand the overall structure and connections of their knowledge base.
**Steps:**
1.  User accesses the "Graph View".
2.  The system renders a graph visualizing connections (Wiki Links) between pages.

---