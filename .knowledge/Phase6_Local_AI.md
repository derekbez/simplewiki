# Phase 6: Local AI Assistance

> **Draft plan – review before starting.** This plan sets out the slices,
> their goals, the main steps and the "Done when" checks. It does not yet
> have the full detail of the Phase 1–3 plans: exact messages, prompts,
> every test case and every edge case. AI tools change quickly, so before
> starting Phase 6, check the current state of Ollama and the `openai`
> Python package, review this plan against what was built in Phases 1–5,
> settle the [open questions](#open-questions), and add that detail.

## What this phase delivers

By the end of Phase 6, SimpleWiki can ask an AI model running on the user's
own computer for suggestions:

- a summary for a page;
- tags for a page;
- wiki links to add;
- related pages and search by meaning ("semantic search").

**Principles:**

- **Off by default.** Nothing changes for users who do not set it up.
- **Local first.** The AI server runs on the user's computer, for example
  [Ollama](https://ollama.com). Sending page content to another computer
  needs an explicit setting and shows a warning.
- **Suggestions only.** The AI never changes a page. The user chooses
  whether to use each suggestion, and nothing is saved until they save.
- **Optional.** If the AI server is not running, SimpleWiki says so and
  everything else keeps working.

## Before you start

- Phase 3 must be complete. Link suggestions and related pages also need
  Phase 4.
- Install Ollama and download a chat model and an embedding model, so you
  can try things by hand. Embedding models turn text into a list of numbers
  that represents its meaning.
- Read the Phase 6 outline in
  [specification.md](./specification.md#phase-6--local-ai-assistance-outline).

## Settings (proposed)

In `config.yaml` in the wiki folder:

```yaml
ai:
  enabled: true
  base_url: http://localhost:11434/v1   # Ollama's OpenAI-compatible address
  chat_model: llama3.2
  embedding_model: nomic-embed-text
  timeout_seconds: 60
  allow_remote: false                   # must be true to use another computer
```

---

## Slice 6.1 – Read the AI settings

**Goal:** SimpleWiki knows whether AI is on and how to reach it.

**Outline:**

- Add an `AiSettings` dataclass and read the `ai:` block of `config.yaml` in
  Infrastructure. Missing block, or `enabled: false`, means AI is off.
- Check the settings and report clear problems, for example a missing model
  name or a `base_url` that is not a web address.
- **Remote check:** if the host in `base_url` is not `localhost`,
  `127.0.0.1` or `::1`, refuse to use it unless `allow_remote: true` is set.
  When it is set, show a warning that page content will be sent to that
  computer.

**Done when:**

- [ ] Valid, missing and invalid settings are handled with clear messages.
- [ ] A remote address is refused unless `allow_remote: true` is set.

## Slice 6.2 – The AI port and adapters

**Goal:** Use cases can ask for suggestions without knowing which AI server
is used.

**Outline:**

- Add an `AiAssistant` port in Application with methods such as
  `suggest_summary`, `suggest_tags`, `suggest_links` and `embed`.
- Add `AiUnavailableError` for "AI is off", "server not running" and
  "timed out".
- Run `uv add openai` and create `OpenAiCompatibleAssistant` in
  Infrastructure. Create the client with the configured `base_url` and a
  placeholder API key (Ollama does not check it).
- Create `DisabledAssistant`, which raises `AiUnavailableError` with "AI is
  turned off" for every call. `bootstrap.py` chooses which adapter to use.
- Add `FakeAiAssistant` to `tests/conftest.py`. **Tests and CI never call a
  real AI server.**

**Done when:**

- [ ] mypy confirms that both adapters and the fake match the port.
- [ ] No test needs a running AI server.

## Slice 6.3 – `wiki ai status`

**Goal:** Users can check their AI set-up.

**Outline:**

- Add `wiki ai status`. It prints whether AI is on, the server address,
  whether the server answers, and whether each configured model is
  available.
- Give practical hints, for example "Is Ollama running?" or "Run
  `ollama pull llama3.2`".

**Done when:**

- [ ] Each common problem gives a message that tells the user what to do.

## Slice 6.4 – Suggest a summary

**Goal:** The first AI feature, end to end.

**Outline:**

- Add `WikiService.suggest_summary(page_id) -> str`.
- In the adapter, ask the model for a one-sentence summary. Trim the answer
  and limit its length. If the answer is empty or unusable, raise a clear
  error rather than showing nonsense.
- **Web:** add a "Suggest summary" button to the edit form. It posts the
  form, keeps everything the user typed, and shows the suggestion next to
  the summary field with a "Use this" button. No JavaScript is needed.
- **Command line:** `wiki suggest summary <page-id>` prints the suggestion.
  `--apply` saves it after the user confirms.

**Done when:**

- [ ] The user sees a suggestion and can accept or ignore it.
- [ ] Nothing is saved unless the user chooses to save.

## Slice 6.5 – Suggest tags

**Goal:** Suggest tags, preferring tags already used in the wiki.

**Outline:**

- Send the page text and a list of existing tags to the model. Ask for
  JSON (a list of strings), check the answer and pass the tags through
  `normalise_tags`.
- Show the suggestions on the edit form as tick boxes. Add the chosen tags
  to the tags field when the user selects "Add selected".
- Add `wiki suggest tags <page-id>`.

**Done when:**

- [ ] Suggested tags are normalised and never replace the user's tags
      without their choice.
- [ ] An answer that is not valid JSON gives a clear message, not a crash.

## Slice 6.6 – Suggest wiki links

**Goal:** Help users connect pages.

**Outline:**

- **Start without AI.** Find existing page titles that appear as plain
  text in the body and suggest turning them into `[[links]]`. This is
  useful even when AI is off.
- With AI on, also ask the model which existing pages the text relates to,
  from a list of page titles.
- Show the suggestions on the edit form. The user adds them by hand.

**Done when:**

- [ ] Title mentions are suggested with AI off.
- [ ] AI suggestions only ever name pages that exist.

## Slice 6.7 – Search by meaning

**Goal:** Find pages about a topic even when they use different words.

**Outline:**

- Store embeddings in a disposable cache file in the wiki folder, for
  example `.cache/embeddings.json`. The folder name starts with `.`, so
  SimpleWiki ignores it when listing pages.
- For each page, store the page ID, a hash of its text (a short code that
  changes whenever the text changes), the embedding model name and the
  embedding. Only re-embed pages whose hash or model has changed.
- Add `wiki ai reindex` to rebuild the cache, and delete the cache safely
  if it is damaged.
- Add `wiki search --meaning <query>` and a "Search by meaning" option in
  the web search. Rank pages by cosine similarity (a standard way to compare
  two embeddings); plain Python is fast enough for a personal wiki.
- When AI is on, Phase 4's related pages can also use embeddings.

**Done when:**

- [ ] Deleting the cache loses nothing; it is rebuilt on the next search
      or reindex.
- [ ] Changing the embedding model rebuilds the affected entries.

## Slice 6.8 – Update the documentation

**Outline:** add a README section on setting up Ollama: install it, download
the models, edit `config.yaml` and run `wiki ai status`. Explain what is sent
to the AI server and the `allow_remote` warning.

**Done when:**

- [ ] A user can set up local AI and get a first suggestion using only the
      README.

---

## Optional extra: knowledge gaps

After the slices above, consider a "knowledge gaps" report. It would combine
dead links (Phase 4) with topics mentioned often but with no page of their
own, and ask the AI to suggest pages worth writing. Plan it in detail only if
the other features prove useful.

## Open questions

Settle these when reviewing the plan:

1. **Default models.** Which chat and embedding models work well on an
   ordinary laptop? Check current Ollama recommendations.
2. **Slow answers.** A local model can take tens of seconds. Is a waiting
   page enough, or should suggestions run in the background? (Background
   work would probably need JavaScript or a page that refreshes itself.)
3. **Long pages.** What happens when a page is longer than the model can
   read at once? Cut it short, or summarise it in parts?
4. **Prompts.** Where should prompts live, so learners can read and change
   them? For example, as text files inside the Infrastructure package.
5. **Cache format.** Is JSON fast enough, or is a different file format
   needed for large wikis? It must stay disposable either way.
6. **Command names.** Is `wiki suggest ...` plus `wiki ai ...` clear, or
   should everything AI-related be under `wiki ai ...`?

## Phase 6 is complete when

1. Every slice's "Done when" list is ticked.
2. All four checks pass locally and in CI, without an AI server.
3. With AI turned off, SimpleWiki behaves exactly as it did before Phase 6.
