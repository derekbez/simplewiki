# Copilot Instructions for SimpleWiki

The authoritative architecture and dependency rules are documented in
[`.knowledge/ARCHITECTURE.md`](../.knowledge/ARCHITECTURE.md). Follow that
document when adding or changing code.

## Architecture

SimpleWiki currently has one bounded context: Wiki. Its Domain, Application,
Infrastructure, and Presentation modules are technical layers within that
context, not separate bounded contexts.

- **Domain** owns page concepts and business invariants. It imports only the
  standard library and Domain modules.
- **Application** owns use cases and the ports they require. It may depend on
  Domain but must not import Infrastructure or Presentation.
- **Infrastructure** implements Application-owned ports, such as the
  filesystem repository. It may use Application contracts and Domain types,
  but must not import Presentation.
- **Presentation** adapts CLI or web input/output to Application use cases. It
  must not access the filesystem or duplicate business rules.
- **Composition root** is the only place that wires concrete Infrastructure
  adapters to Application use cases. Keep this wiring separate from feature
  behavior.

Markdown files with YAML frontmatter are the source of truth. Do not introduce
a database as the MVP content store. Search, tags, and sections remain
capabilities of the Wiki context unless they later acquire genuinely distinct
business models.

## Development workflow

Define or update the domain concepts and rules, define the Application use
case and its required ports, implement adapters, connect the presentation
flow, then wire dependencies at the composition root. Test Domain rules
independently, Application with fake ports, Infrastructure with temporary
filesystems, and presentation behavior at its boundary.

The locked tools and dependency choices are in
[`.knowledge/TECH_STACK.md`](../.knowledge/TECH_STACK.md). Phase 0 documents
the intended setup and checks: `uv sync --group dev`, `uv run pytest`,
`uv run ruff check .`, and `uv run ruff format --check .`. Use the phase
documents for implementation scope and acceptance criteria.
