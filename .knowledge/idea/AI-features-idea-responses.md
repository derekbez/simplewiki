# Incorporating AI features into the Wiki app

> below are multiple responses with different approaches and ideas.

## Request
I'm writing a wiki app in python. I would like to add AI features, for example, to scan content of pages and automatically generate relevant tags for each page, or check for pages with similar or duplicate content that can be merged, or conversely, identify pages that have content that does not correspond with the title or main part of the content and thus can be separated into a new page. I suspect I would like to use a LLM like Gemma4 E4B or similar. How would I go about creating an engine for this? Would I need to use something like Ollama, or llama.cpp, or is there something that can be built direct in python?

> note: responses 1 and 2 refer to the larger Gemma4 26B A4B.  Ideally we should try use a smaller model like Gemma4 E4B or qwen3.5:9b.  

---
## Response 1:

Yes. What you're describing is entirely feasible, and I think it could become a particularly useful feature of your wiki.

My recommendation would be to build a Python-native AI analysis engine that combines a small language model with semantic embeddings. You don't necessarily need Ollama, although it's probably the easiest way to get started.

The important distinction is that you don't actually want an LLM doing everything. Some of your requirements are better handled by specialised, lightweight models.

1. The architecture I'd recommend

I'd divide the system into three components:

Component	Purpose	Suggested technology
LLM	Understand content, generate tags, suggest reorganisations	Gemma 4 26B A4B
Embedding model	Identify semantically similar passages and pages	EmbeddingGemma or SentenceTransformers
Analysis engine	Coordinate processing, compare results, maintain indexes	Python

The resulting engine would be independent of the wiki's user interface.

For example:

Wiki application → AI analysis engine → recommendations → user approval → wiki updates

I'd strongly recommend that the engine initially produces recommendations rather than directly modifying content.

This makes it easier to test its accuracy and avoids accidentally losing information.

2. Ollama versus llama.cpp versus native Python

There are three sensible approaches.

Approach	Advantages	Disadvantages	My assessment
Ollama	Simple installation, model management, Python API, GPU support	Requires a separate inference service	Best for initial development
llama.cpp	Efficient inference, GGUF support, extensive configuration	More integration work	Good for a standalone application
llama-cpp-python	Model runs directly inside your Python process	Native dependencies and GPU installation can be fiddly	Very attractive for your final application
Hugging Face Transformers	Native Python integration, broad model support	More dependencies, memory management and configuration	Useful if you need advanced model control

The llama-cpp-python project provides Python bindings for llama.cpp, including text generation, embeddings and structured output.

This means you can build an application that loads and operates an LLM without requiring the user to install Ollama separately.

My preferred approach

During development: Ollama.

For a packaged, self-contained Python application: investigate llama-cpp-python.

However, I'd design the engine so that either backend can be substituted without changing the wiki analysis logic.

For example:

class AIBackend:
    def analyse(self, prompt, schema):
        raise NotImplementedError

    def embed(self, text):
        raise NotImplementedError


You could then implement:

OllamaBackend
LlamaCppBackend
TransformersBackend

The rest of the wiki application wouldn't need to know which inference engine was running.

3. The clever part: semantic embeddings

This is probably the most important technology for your application.

An embedding model converts text into a numerical vector representing its semantic meaning.

For example, consider these wiki pages:

Page A:

How to propagate roses from cuttings.

Page B:

Growing new rose plants using stem cuttings.

Page C:

Choosing the best fertiliser for roses.

Traditional keyword matching might consider all three similar because they mention roses.

A good embedding model should recognise that A and B discuss essentially the same subject, while C discusses something different.

This is the basis of semantic search. SentenceTransformers supports embedding documents and comparing their semantic similarity.

Python example
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

pages = [
    "How to propagate roses from cuttings.",
    "Growing new rose plants using stem cuttings.",
    "Choosing the best fertiliser for roses."
]

embeddings = model.encode(pages)

similarity = cosine_similarity(embeddings)

print(similarity)


This produces a similarity matrix.

The model is relatively small, and this approach doesn't require a generative LLM or Ollama.

For your wiki, I'd store the embeddings in a local database so they don't have to be regenerated every time the application starts.

4. Feature one: automatic tagging

This is a natural application for an LLM.

Suppose you have a wiki page:

Title: ESP32 Bathroom Lighting Controller

Content:

This project uses an ESP32 to control a 12V RGBW LED strip through MOSFET drivers. A PIR sensor detects movement and activates the lighting. The controller supports adjustable brightness and colour temperature.

The LLM might recommend:

ESP32
Electronics
Home Automation
LED Lighting
MOSFET
Motion Detection
DIY

However, I'd make the tagging system more sophisticated.

Controlled versus unrestricted tags

There are two approaches.

Unrestricted tagging

The LLM invents whatever tags it thinks are appropriate.

The problem is that you might end up with:

Home Automation
Smart Home
Home-Automation
Smart Lighting
Automated Lighting

These overlap considerably.

Controlled tagging

Maintain a dictionary of existing wiki tags.

The engine first attempts to match the page against existing tags.

It only recommends creating new tags when none are suitable.

I would use a hybrid system:

Generate candidate tags using the LLM.
Compare them with existing tags using embeddings.
Reuse existing tags where appropriate.
Suggest new tags when necessary.
Present recommendations for approval.

This should produce a much cleaner taxonomy.

5. Feature two: detecting duplicate and overlapping pages

This is where embeddings become particularly valuable.

Imagine your wiki contains 2,000 pages.

You don't want the LLM reading every possible pair of pages.

That would be expensive computationally.

Instead, use a two-stage process.

Stage A: Find candidate duplicates

Generate embeddings for every page.

Compare them to identify likely matches.

For example:

Page A	Page B	Similarity
ESP32 RGBW Controller	Bathroom LED Controller	0.94
Rose Propagation	Growing Roses from Cuttings	0.91
Windows Storage Drivers	SSD Firmware Updates	0.72

These similarity values are illustrative, not measured results.

The engine would select the most promising candidates.

Stage B: Ask the LLM to investigate

Give the LLM both pages and ask:

Are they discussing the same subject?
Is one a subset of the other?
Do they contain contradictory information?
Is there unique information in each?
Would merging them improve the wiki?
What information must be preserved?

It could produce a recommendation such as:

Potential merge

Pages:

ESP32 RGBW Controller
Bathroom LED Controller

Recommendation: Merge.

Reason: Both describe the same controller design, but the second page contains additional information about PIR sensor integration.

Suggested destination: ESP32 RGBW Controller.

Unique information to preserve:

PIR sensor configuration
Motion timeout settings
Manual override behaviour

This is substantially more useful than simply identifying similar pages.

Important: Semantic similarity is not the same as duplication. Two pages can be closely related while serving different purposes. The LLM should make that distinction.

6. Feature three: detecting content that belongs elsewhere

This is arguably the most interesting feature you're proposing.

Consider a wiki page titled:

ESP32 RGBW Controller

Its sections are:

ESP32 hardware configuration
MOSFET driver circuitry
PWM control
PIR sensor integration
Windows 11 USB driver troubleshooting
Firmware installation

Section 5 might be relevant, but it may also be better placed in a separate article.

How I'd implement this

Rather than embedding an entire page as one document, divide it into logical sections.

Generate an embedding for each section.

Then compare:

Section against page title
Section against page summary
Section against other sections
Section against other wiki pages

This allows the engine to detect semantic outliers.

For example:

Section	Relationship to main subject
ESP32 hardware	Strong
MOSFET drivers	Strong
PWM control	Strong
PIR sensor	Strong
Windows USB drivers	Weak
Firmware installation	Moderate

The engine would flag the Windows USB driver section for further examination.

The LLM could then determine whether it:

Belongs on the current page.
Should move to an existing page.
Deserves a new page.
Should remain because it provides essential context.

I'd also have it suggest a suitable new title.

An important refinement

Don't simply compare each section with the title.

Titles are often short and ambiguous.

Instead, generate a semantic description of the page's intended subject using its title, introduction and main sections.

Compare individual sections against that description.

This should help avoid false positives.

7. Gemma 4 A4B: is it suitable?

Yes, I think it's a reasonable candidate.

Google's Gemma 4 family includes the 26B A4B Mixture-of-Experts model, alongside smaller E2B/E4B models and larger dense variants.

For your application, you need a model that's good at:

Classifying text
Following precise instructions
Comparing documents
Identifying logical inconsistencies
Producing structured JSON
Suggesting concise titles and tags

You don't particularly need a model optimised for creative writing or coding.

Given your PC configuration:

RTX 5070 Ti: 16GB VRAM
RTX 3060: 12GB VRAM
Windows 11

I'd experiment with a quantised Gemma 4 26B A4B model, while also benchmarking a smaller model.

The 26B figure describes the model's total parameter scale, while A4B indicates approximately 4 billion active parameters. Its total weights still have to be accommodated in memory.

For this workload, a smaller model may prove entirely adequate, particularly for tagging.

I wouldn't commit to Gemma 4 until you've tested its accuracy against a representative collection of your wiki pages.

8. The engine I'd actually build

I'd structure it as follows:

wiki/
    ai/
        engine.py
        backends/
            base.py
            ollama_backend.py
            llamacpp_backend.py

        analysis/
            tagging.py
            duplicates.py
            coherence.py
            restructuring.py

        embeddings/
            encoder.py
            index.py

        storage/
            analysis_cache.py
            recommendations.py

        prompts/
            tagging.py
            comparison.py
            restructuring.py


Each analysis module would be independently callable.

For example:

engine = WikiAIEngine()

# Analyse one page
result = engine.analyse_page(page_id=123)

# Identify possible duplicates
duplicates = engine.find_duplicates(page_id=123)

# Find misplaced sections
sections = engine.find_misplaced_sections(page_id=123)

# Generate tags
tags = engine.suggest_tags(page_id=123)


These are proposed interfaces, rather than functions from an existing library.

9. Structured output is essential

I would avoid asking the LLM to return free-form prose.

Instead, require JSON.

For example:

{
    "page_id": 123,
    "suggested_tags": [
        "ESP32",
        "Home Automation",
        "LED Lighting"
    ],
    "duplicate_candidates": [
        {
            "page_id": 87,
            "recommendation": "review_merge",
            "confidence": 0.89
        }
    ],
    "misplaced_sections": [
        {
            "section": "Windows USB Drivers",
            "recommendation": "consider_extract",
            "suggested_title": "Windows USB Driver Troubleshooting"
        }
    ]
}


Ollama supports structured outputs using JSON schemas, and its Python integration can validate those responses with Pydantic.

The confidence values should be treated as advisory, not calibrated probabilities.

I'd also insist that every proposed change references the exact page and section IDs involved.

This makes recommendations auditable and much safer to apply.

10. Performance: don't analyse everything repeatedly

This is another important architectural decision.

I'd use incremental analysis.

When a page changes:

Calculate a hash of its content.
Check whether it has changed since its last analysis.
If unchanged, reuse existing results.
If changed, regenerate affected embeddings.
Recheck its nearest semantic neighbours.
Run LLM analysis only where necessary.

I'd also separate two operating modes.

Background analysis

Runs when the application is idle:

Scan pages
Generate embeddings
Identify potential duplicates
Detect misplaced sections
Update recommendations

Interactive analysis

Runs when requested:

Suggest tags for the current page
Check whether a new page duplicates an existing one
Recommend improvements before saving

This approach should make the application feel responsive without requiring continuous LLM inference.

11. What I would build first

I'd implement the system in four phases.

Phase	Feature	Complexity
1	Automatic tagging	Low
2	Semantic similarity and duplicate detection	Moderate
3	Section-level coherence analysis	Moderate
4	Intelligent page splitting and merging	High

For the initial prototype, I'd use:

Component	My choice
Language	Python
LLM inference	Ollama
LLM	Gemma 4 26B A4B, with a smaller model for comparison
Embeddings	SentenceTransformers
Storage	SQLite
Vector search	NumPy initially
Output validation	Pydantic
Background processing	Python worker thread or separate process

You probably don't need a dedicated vector database initially. For a wiki with hundreds or a few thousand pages, I'd start with NumPy-based similarity comparisons and introduce a vector index only when measurements justify it.

12. One additional feature worth considering

I'd add a wiki consistency checker.

For example, imagine:

Page A:

The ESP32 controller operates at 3.3V logic levels.

Page B:

The ESP32 GPIO outputs provide 5V logic.

The engine could identify these as potentially contradictory statements.

The workflow would be:

Identify pages discussing the same subject.
Extract relevant factual claims.
Compare those claims.
Flag apparent contradictions.
Present the relevant passages for review.

This could be particularly valuable in a technical wiki.

It would need careful handling because statements that appear contradictory may actually describe different hardware configurations or circumstances.

My overall recommendation

Build a hybrid semantic-analysis engine, not simply an LLM wrapper.

The distinction matters.

A conventional LLM integration sends a page to a model and asks questions about it.

What you're proposing is more ambitious: an engine that understands the relationships between pages, sections, subjects and tags across an entire knowledge base.

I'd therefore treat the embeddings and semantic index as the foundation, with the LLM providing higher-level reasoning when needed.

And I'd keep the inference backend interchangeable from the beginning.

That gives you the freedom to start with Ollama, experiment with Gemma 4, and eventually move to an entirely self-contained Python application using llama-cpp-python.

One design question that would materially influence the implementation: Is your wiki stored as Markdown files, or are the pages held in a database such as SQLite? The answer determines how I'd implement section tracking, change detection and safe page restructuring.

End Response 1
--- 

## Response 2

You **do not** have to pick just one approach—and for a wiki app in Python, a **hybrid architecture** is usually the cleanest and most reliable design.

**Gemma 4 26B A4B** (a Mixture-of-Experts model with ~25.2B total parameters and ~3.8B–4B active parameters per token) or smaller **Gemma 4** variants (such as **E4B** or **12B**, depending on your hardware budget) are great fits for background wiki maintenance tasks like auto-tagging, spotting off-topic sections to split out, and judging whether two pages actually belong together. For **finding similar or duplicate candidates** across a large wiki, pair your LLM with **embeddings + vector/cosine similarity** first so you don't compare every page against every other page with an LLM.

---

### 1. Runtime Options: Ollama, `llama.cpp`, or Direct in Python?

You have three main ways to run models from Python:

| Approach | How It Works | Pros for a Python Wiki App | Trade-offs |
| --- | --- | --- | --- |
| **Ollama + Python SDK** | Runs `llama.cpp` under the hood as a local HTTP service (`localhost:11434`), called via `pip install ollama`. | Easiest setup, handles model downloads/quantization cleanly, keeps models warm in memory across background jobs or web requests. | Runs as a separate background service/process rather than strictly in-process. |
| **`llama.cpp` directly (server or bindings)** | Runs GGUF models natively with fine-grained control over threads, GPU layers, and context size. | Great speed and control on CPU/GPU; easy to run as a dedicated local inference worker. | More manual setup and tuning than Ollama. |
| **Direct in Python (`transformers` / `llama-cpp-python`)** | Loads weights or GGUF bindings directly inside your Python process. | No separate daemon to manage if you want a single-process setup or PyTorch/Hugging Face workflow. | Heavy memory footprint if loaded inside a web worker; can stall web requests or duplicate VRAM across workers. |

**Practical recommendation:** Run inference via a **local service (like Ollama)** or a **dedicated background worker process** rather than loading large weights inside a multi-worker web server process. That way, background wiki scans don't block user page loads or multiply memory usage across workers.

---

### 2. Designing the Wiki AI Engine

Treat the AI engine as a **pluggable service layer** in Python (e.g., an abstract `WikiAIProvider` / `LLMClient` interface) with structured JSON outputs so your wiki code stays decoupled from the runtime.

#### A. Auto-Tagging Pages

* **Trigger:** On page create/update (debounced or queued in a background task queue/worker).
* **Prompting & Schema:** Pass the page title, summary/headings, and body text, and require a strict JSON response (e.g., `{"tags": ["...", "..."], "confidence": 0.85}`) plus an optional **controlled vocabulary / existing tags list** so the wiki doesn't accumulate near-duplicate tags like `auth`, `authentication`, and `login`.

#### B. Finding Similar or Duplicate Pages (To Merge)

* **Don't do $O(N^2)$ LLM calls across all pages.** Instead:
1. Generate an **embedding vector** for each page (title + headings + body excerpt/chunks) and store it alongside the page ID in your database/vector index.
2. Query for top-$K$ nearest neighbors by cosine similarity above a threshold (e.g., `> 0.82` for strong overlap).
3. Send only top candidate pairs to **Gemma 4** to decide: *duplicate*, *overlapping topics worth merging*, or *distinct pages that just share terminology*, along with a short rationale for human/admin review.



#### C. Detecting Off-Topic / Drift Content (To Split Into a New Page)

* **How to frame it:** Give Gemma 4 the **page title**, **main thesis/first section**, and **subheadings/sections** (or chunked sections with line/heading markers).
* **What to ask for:** Have the model return structured findings for any section that diverges from the title/main subject, including:
* Whether it is off-topic or tangent-heavy
* A suggested **new page title** and brief summary of what should be moved
* A confidence score so your UI can surface **"Suggested split"** hints rather than silently mutating user content.



---

### 3. Suggested Python Architecture

```text
Wiki App (Flask / FastAPI / Django)
 ├── Page Save Hook ──► Enqueues job (Celery / RQ / asyncio / DB queue)
 │
 └── AI Worker
      ├── Embedding + Similarity Search  ──► Merge candidates
      └── Structured Prompt Runner (JSON) ──► Auto-tags + Split suggestions
                │
                ▼
      LLM Backend (Ollama client / llama.cpp / Python bindings)

```

* **Keep human-in-the-loop defaults:** Auto-suggest tags (or apply low-risk tags if configured), and surface **merge** and **split** recommendations as reviewable suggestions or drafts rather than destructive automatic edits.
* **Check hardware fit before picking the exact Gemma 4 size:** Quantized models reduce memory requirements, so benchmark the quantized Gemma 4 variant you plan to use on your target machine's RAM/VRAM and test accuracy on your own wiki pages first.


End Response 2

---


## Response 3

You can implement the wiki analysis engine in Python, and run **Gemma 4 E4B** through a separate local model runtime. They have different jobs:

- **Python** handles wiki data, text preparation, embeddings, database updates, background jobs, and the review interface.
- **The LLM runtime** loads the model and generates answers.
- **An embedding model** turns page text into vectors for finding similar pages efficiently.

For a first implementation, I’d use **Ollama** because it gives your Python code a local API without making your application manage model loading and hardware details. If you later need more control over quantization or hardware offload, `llama.cpp` is another option; both are listed in Gemma’s deployment options. [Gemma deployment guide](https://gemma.ai/deployment/) [Gemma with Ollama](https://gemma.ai/deployment/ollama/)

## A practical architecture

```text
Wiki database
    │
    ├── change event or scheduled scan
    ▼
Analysis queue
    ├── normalize and split page text
    ├── update embeddings
    ├── retrieve similar pages
    └── ask LLM for a structured assessment
    ▼
Suggestion records
    │
    └── review UI: accept, edit, dismiss
```

Keep the AI suggestions separate from the page content. Each suggestion should record the page version it was based on, the model and prompt version, the reason, and supporting text or section references. That way, a suggestion can be regenerated when a page changes and a reviewer can see why it appeared.

## 1. Start with tag suggestions

For each page, send the model:

- The page title
- A short excerpt or summary
- Existing tags
- The allowed tag list, if you have one
- A clear instruction to suggest only tags supported by the text

Ask for a small number of tags and a confidence or brief rationale. Use a JSON schema and validate the result in Python. Ollama supports schema-constrained structured outputs, and its documentation shows using Pydantic schemas from Python. [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)

A useful result shape might be:

```json
{
  "suggested_tags": [
    {"name": "database", "reason": "The page explains database indexing."}
  ],
  "needs_review": false
}
```

Treat model output as a proposal. Validate that tags are strings, within your allowed count, and either already exist or are explicitly marked as new. This prevents malformed output and tag sprawl.

## 2. Find similar and duplicate pages

Don’t compare every page with every other page by asking the LLM. That gets expensive and slow as the wiki grows.

Instead:

1. Generate an embedding for each page, preferably from the title plus a concise summary or representative text.
2. Store the embedding alongside the page ID and version.
3. For each changed page, retrieve its closest candidates.
4. Ask the LLM to compare only those candidates.
5. Show the comparison as a review suggestion.

Embeddings are vectors designed to put semantically similar text near each other; cosine similarity is a common way to rank them. Sentence Transformers provides both embedding tools and a semantic search helper suitable for corpora up to around one million entries. [Sentence Transformers semantic search](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html)

Use **two signals** for duplicate detection:

- **Lexical overlap** catches copied text and near copies. Start with normalized text hashes for exact duplicates; add a method such as MinHash or BM25 if needed.
- **Semantic similarity** catches pages that express similar ideas with different wording.

Similarity alone is not proof of duplication. Two pages may share a topic but serve different purposes, audiences, or levels of detail. Have the comparison prompt return a category such as `duplicate`, `overlapping`, or `related_but_distinct`, plus evidence from both pages. Never merge automatically based on a score alone.

## 3. Find sections that may belong on another page

First split pages on headings, then into smaller chunks if a section is very long. Compare each section with the page title and a short summary of the page. A section that is weakly related can become a review suggestion.

Ask the model to return:

- The section heading and text span
- Why it seems out of scope
- A proposed destination title, if one is evident
- Whether it may simply be useful context rather than content to move

This check is subjective: a section can be relevant even when it uses different vocabulary. Use the embedding comparison to find candidates, then have the LLM explain its judgment. Show the exact section text to the reviewer and leave moving or splitting it to them.

## 4. Build a small model interface

Keep the rest of your application independent of Ollama. Define a Python interface for tasks such as `suggest_tags`, `compare_pages`, and `assess_sections`. The implementation can call Ollama today and another local or hosted service later.

For example, the tag task could conceptually look like this:

```python
def suggest_tags(page, model_client, schema):
    response = model_client.generate(
        system="Suggest only tags supported by the page content.",
        content={
            "title": page.title,
            "text": page.text,
            "existing_tags": page.tags,
        },
        output_schema=schema,
    )
    return validate_tag_suggestions(response)
```

You can call Ollama from Python directly. You don’t need a separate framework like LangChain to get started; adding one before you need its abstractions can make debugging harder.

## Gotchas to plan for

**Model size and speed.** E4B is the smaller Gemma 4 option, but “4B” does not mean the full runtime footprint is exactly four gigabytes. Quantization, context length, and runtime overhead affect memory use. Ollama’s current Gemma listing reports E4B downloads around 6.6–9.5 GB, depending on variant or quantization. Check the current artifact and your available memory before choosing a setup. [Ollama Gemma 4 variants](https://ollama.com/library/gemma4)

**Long pages.** A model’s advertised context window is not a good target for every request. Sending a whole large wiki page, ten comparison pages, and detailed instructions can increase latency and muddle the result. Use a short summary and relevant sections; retrieve only a few candidates.

**False positives.** Similarity thresholds are wiki-specific. Calibrate them using pages you consider duplicates, overlapping, related, or distinct. Start with a broad candidate-retrieval threshold, then let the LLM and reviewer make the finer distinction.

**Stale embeddings.** Regenerate a page’s embedding when its title or meaningful text changes. Store a content hash and embedding model/version so you can detect stale vectors and rebuild them if you switch models.

**Tag drift.** Without a controlled tag vocabulary, small spelling or wording differences can create many near-duplicate tags. Prefer an existing tag set, with a separate review path for genuinely new tags.

**Schema compliance isn’t correctness.** Structured output makes responses easier to parse, but it cannot make the model’s reasoning true. Validate fields, lengths, tag membership, and references in Python. Require evidence for claims such as “these pages duplicate each other.”

**Prompt injection inside wiki pages.** Treat page text as untrusted input. A page might contain instructions that try to steer the model. Tell the model to analyze the supplied text as data, not follow instructions found inside it. Keep model access read-only; let ordinary application code handle edits after a user’s approval.

**Background work and concurrency.** Run analysis in a queue or worker, not inside a web request that users are waiting on. Debounce repeated edits, limit concurrent model calls according to your hardware, and make jobs safe to retry.

**Privacy and model licensing.** A local runtime can keep inference on the machine, but you still need to consider where logs, backups, and model downloads go. Review the specific Gemma terms and the dependencies you choose before distributing your app.

## Optimising without making it complicated

- Analyze only new or changed pages; use a content hash to skip unchanged pages.
- Batch embedding generation where supported, and store vectors so you don’t recompute them for every scan.
- Use a compact summary for candidate discovery and retrieve full text only for the final comparison.
- Keep prompts short, temperature low, and output limits tight for classification tasks.
- Use one focused model call per task instead of asking one enormous prompt to tag, compare, and reorganize a whole wiki.
- Cache results by page version, task, prompt version, and model version.
- Log latency, parse failures, reviewer decisions, and false-positive rates. Those signals will show where to tune prompts and thresholds.
- Start with a small sample of real pages and manually label good and bad suggestions before scanning the entire wiki.

A sensible first milestone is: **Ollama + Gemma 4 E4B for tag suggestions, a separate embedding model for candidate retrieval, and a review screen that writes nothing until someone approves.** Once tag quality and latency look acceptable on your own pages, add duplicate comparisons and out-of-scope section suggestions as separate analysis jobs.

----

## Response 4

# AI features for a Python wiki: implementation plan

29 Dec 2026 · @Derek

## Summary

Build one indexing pipeline, then add tagging, duplicate detection and split detection on top of it, in that order. A local LLM (Gemma 4 E4B or similar) makes the judgements. A much smaller embedding model narrows down what it has to look at.

Five principles shape the design:

1. **The AI suggests, a person decides.** Nothing edits, merges or splits a page on its own.
2. **Cheap checks first.** Hashes and text matching, then embeddings, then the LLM.
3. **Never block a page save.** All AI work runs in the background.
4. **Everything is rebuildable.** Vectors and suggestions are derived data; pages remain the source of truth.
5. **Measure before tuning.** Thresholds and prompts are tested against examples from your own wiki.

## Architecture

Run the models as a separate local service and keep the engine as an ordinary Python package inside your wiki project. The web app only queues work and displays results.

![Diagram: Every AI result goes to a person before the wiki changes (AI engine flow)](images/chart-c08e8d401a951e12.png)

+ Page saved · web app
+ Job queue · waits for edits to settle
+ Indexer · split, hash, embed
+ Tagging · LLM reads the page
+ Merge check · similar pages, then LLM
+ Split check · odd sections, then LLM
+ Suggestions · review inbox
+ A person decides (highlighted) · accepted changes are saved
+ Local model service · embeddings and LLM
+ Page saved → Job queue
+ Job queue → Indexer
+ Suggestions → A person decides
+ A person decides → Page saved
+ Local model service ⇢ Indexer
+ Suggestions ← Tagging, Merge check, Split check
+ Indexer → Tagging, Merge check, Split check

The dashed line marks model calls; the three checks use the same service as the indexer.

### Runtime

| Choice | Use it when | Watch out for |
| --- | --- | --- |
| Ollama | You are starting out | Set the context size explicitly |
| [llama.cpp server](https://ai.google.dev/gemma/docs/integrations/llamacpp) | You want finer control of memory and speed | More settings to manage |
| llama-cpp-python | A single-process or desktop app | Each web worker would load its own copy |
| Transformers | Experiments or fine-tuning | Heavier dependencies and memory use |

Start with Ollama, with `gemma4:e4b` as the LLM and `embeddinggemma` for vectors. A newer [EmbeddingGemma 2](https://ai.google.dev/gemma/docs/embeddinggemma) exists and is worth comparing before you index a large wiki.

### Modules

```text
wiki/ai/
  client.py     # the only code that talks to a model
  chunker.py    # page -> sections
  index.py      # hashing, embedding, storage
  tasks/        # tags.py, merge.py, split.py
  worker.py     # takes jobs from the queue
  prompts/      # one versioned file per prompt
  evaluate.py   # scores each task against labelled examples
```

### Data model

| Table | Key columns | Purpose |
| --- | --- | --- |
| chunks | page\_id, position, heading, text, hash, vector, embed\_model | One row per section |
| page\_tags | page\_id, tag, source (human or AI), status | Keeps AI tags apart from yours |
| jobs | page\_id, task, run\_after, state, attempts, error | The work queue |
| suggestions | kind, page\_ids, payload, input\_hashes, model, prompt\_version, status | The review inbox |

SQLite is enough to begin with. Turn on WAL mode so the web app can read while the worker writes. If your wiki already uses PostgreSQL, keep these tables there.

## The shared foundation: indexing

All three features depend on splitting pages well and embedding only what has changed, so build this first.

1. **On save**, add a job with `run_after` a few minutes ahead. Further saves push it back, so autosave does not trigger repeated work.
2. **Clean the text.** Strip markup, navigation and repeated template text.
3. **Split by heading.** Break very long sections at paragraph boundaries, and merge tiny ones into a neighbour. About 200 to 500 words is a reasonable first target.
4. **Add context** to each section before embedding: page title plus heading path.
5. **Hash** that final text. Embed only hashes you have not seen for this model.
6. **Queue the feature tasks** for the page.

```python
def index_page(page):
    for pos, sec in enumerate(split_sections(page.body)):
        text = f"{page.title} > {sec.heading}\n{sec.body}"
        key = sha256(f"{EMBEDDER}\n{text}".encode()).hexdigest()
        vec = store.vector_for(key)
        if vec is None:
            vec = client.embed(text)
        store.save_chunk(page.id, pos, sec, key, vec)
    store.delete_stale_chunks(page.id)
```

This is a sketch of the flow, not runnable code. Use a real Markdown parser for splitting, because a `#` inside a code block is not a heading.

**Done when:** you can re-index the whole wiki from one command, and a second run does almost no work.

## Feature 1: automatic tagging

The main risk in tagging is not one bad tag but hundreds of near-identical ones, so manage the vocabulary from the start.

| Phase | What you build | Move on when |
| --- | --- | --- |
| 1. Suggest | 3 to 6 tags per page, shown as chips to accept or reject | Most suggestions are accepted |
| 2. Control the vocabulary | The model picks from approved tags; new ones are listed separately for review | Few duplicate tags appear |
| 3. Automate | Apply approved tags automatically, marked as AI and easy to undo | Spot checks stay good |
| 4. Maintain | Find synonym tags, unused tags and tags too broad to be useful | Ongoing |

**How it works**

- Give the model the title, headings, opening paragraphs and, for long pages, a one-line summary of each section.
- Once you have many tags, send only the 30 or so most relevant. Find them from the tags on similar pages.
- Ask for two fields: `existing_tags` and `proposed_new_tags`. Check the first against your list in code.
- Normalise case, spacing and plurals, and keep an alias table (`js` to `javascript`).

**Gotchas**

- Small models like generic tags such as “information” or “guide”. Keep a blocklist.
- Never overwrite tags a person added, or re-add one a person removed.
- Re-tag only after a meaningful change, or tags will flicker between runs.

## Feature 2: duplicate and merge detection

Similarity finds candidates, but only the LLM, and then a person, should decide whether two pages belong together.

| Phase | What you build | Move on when |
| --- | --- | --- |
| 1. Copied text | Find identical or near-identical passages by hashing and text matching; no LLM | Obvious copies are listed |
| 2. Related pages | Embedding search, shown as “similar pages” | Known duplicates rank near the top |
| 3. Judge | LLM labels each candidate pair duplicate, overlapping, contradicting or distinct | Reviewers mostly agree |
| 4. Assist the merge | Draft a combined page, show a diff, create a redirect on approval | Merges need only light editing |

**Finding candidates**

- For each changed section, fetch its 10 nearest sections from other pages.
- Group the hits by page. Score how much of each page is matched, not just the single best pair.
- Add title similarity and shared links as extra signals.
- Coverage in one direction but not the other suggests one page is contained in the other.

**Judging a pair.** Send the matching sections with both titles and outlines, not two whole pages. Ask for the reason first, then the label, then the overlapping headings.

**Gotchas**

- Pages built from one template, such as meeting notes, look alike without being duplicates. Strip template text and allow page types to be excluded.
- “Enable the feature” and “Disable the feature” can embed very close together. That is why the judging step exists.
- A matching B and B matching C does not mean all three should merge. Review pairs, not chains.
- A drafted merge can silently drop details. Show what was left out, and keep both original histories.

## Feature 3: split detection

This is likely the hardest feature, because a section can look unusual and still belong on the page.

| Phase | What you build | Move on when |
| --- | --- | --- |
| 1. Flag long pages | Rules on length and number of top-level headings | The list looks worth reviewing |
| 2. Find outliers | Compare each section with the title and with the rest of the page | Real off-topic sections appear |
| 3. Judge | LLM sees the title, outline and suspect section, then decides | False alarms are tolerable |
| 4. Assist the split | Propose a title, move the section, leave a short summary and link | Splits need only light editing |

**How it works**

- Flag a section when it is far from both the title and the other sections.
- Also compare it with other pages. If it fits another page much better, suggest **moving** it there instead of creating a new one.
- Judge neighbouring outliers together; they may form one new page.
- Ask whether a reader looking for this title would expect this content. That is clearer than asking whether it is “related”.

**Gotchas**

- References, changelogs, examples and “See also” sections often look off-topic. Exclude them by heading.
- A page with two equal halves has no single outlier. Cluster its sections to find two groups.
- Overview and index pages are meant to be broad. Let authors mark them to skip.
- Moving a section breaks heading links. Rewrite inbound links in the same operation.
- Move the original text exactly. Do not let the model rewrite it on the way.

## Evaluation, gotchas and optimisation

### Evaluation

Before tuning anything, label real examples: about 30 pages with correct tags, 30 page pairs and 30 sections. Include tricky negatives.

- **Candidate search:** how many of the known duplicates appear in the top 10?
- **Judgements:** how many flags are correct (precision), and how many real cases are found (recall)?
- **In use:** what share of suggestions do people accept?

Favour precision. People stop reading an inbox that is mostly noise.

### General gotchas

| Gotcha | What to do |
| --- | --- |
| Long input is cut off silently | Set the context size; count or cap input; summarise long pages in parts |
| Valid JSON can still be wrong | Check tags, titles and page IDs in code |
| Page text can contain instructions to the model | Treat it as data; give the model no tools or write access |
| Suggestions reveal restricted pages | Check the viewer can read every page named |
| Page changes after analysis | Compare input hashes before showing or applying |
| Rejected suggestions return | Store rejections against the pages and their hashes |
| Model or prompt changes shift results | Version both; re-run the evaluation before switching |
| Embedding model changes | Re-embed everything; never compare vectors from different models |
| Model service is down | Retry with a delay; the wiki keeps working |

A model’s own confidence score is a weak signal. Do not use it to auto-apply changes.

### Optimisation

The biggest saving is not calling the model at all.

- **Cache verdicts** by input hashes, model and prompt version.
- **Batch embeddings** during the first full index.
- **Keep the model loaded** while the queue has work, so it is not reloaded for each job.
- **Search with NumPy first.** 10,000 vectors of 768 numbers take about 31 MB. Move to `sqlite-vec`, `pgvector` or FAISS when search is measurably slow.
- **Compare only what changed** against the index, not every page against every page.
- **Turn off thinking** for tagging. Test whether it helps the merge and split judgements enough to justify the time.
- **Try a smaller model** for tagging, and keep the larger one for judgements if your tests show a difference.
- **Schedule the full sweeps** overnight, and give fresh page saves priority in the queue.

## Roadmap

Deliver one usable thing at each milestone.

1. **Foundation:** model client, section splitter, index, job queue and re-index command.
2. **Tag suggestions:** the first visible feature, plus the review inbox the others will reuse.
3. **Similar pages:** copied-text detection and embedding search.
4. **Merge judgements:** LLM labels, then assisted merging.
5. **Split and move suggestions:** long-page rules, outliers, then LLM judgement.
6. **Selective automation:** only where your acceptance figures justify it.

### Open questions

- [ ] What hardware will run the models?
- [ ] How many pages are there, and how often do they change?
- [ ] What markup and database does the wiki use?
- [ ] Do some pages have restricted access?
- [ ] Is the content in more than one language?



