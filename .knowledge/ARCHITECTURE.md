# SimpleWiki Architecture

## Purpose

This document defines the architectural boundaries for SimpleWiki. It is the
source of truth for where business rules, use cases, external integrations, and
user interfaces belong.

SimpleWiki is a local, file-based wiki. Markdown files with YAML frontmatter are
the source of truth; indexes or caches may be derived, but must be rebuildable.
The application is intended for use on the local machine or a trusted local
network. Authentication is not currently planned, and the server must not be
exposed to the public internet.

## Bounded contexts

The current product has one bounded context: **Wiki**. Its shared language
includes terms such as Page, Slug, Tag, and Section. The CLI and web interface
are different ways of interacting with this same context; they do not have
separate copies of its business rules or page model.

Search, tags, and sections are capabilities within the Wiki context for now,
not separate bounded contexts. Create another bounded context only when a
capability develops its own distinct business language, rules, and lifecycle.
If that happens, the context must own its model and communicate through
explicit contracts; other contexts must not reach into its internal modules or
reuse its internal entities.

Bounded contexts describe business-model boundaries. The layers below describe
separation of technical responsibilities inside the Wiki context. They are
related, but they are not interchangeable concepts.

## Layers and responsibilities

### Domain

Owns the core Wiki concepts and rules: entities, value objects, invariants, and
domain services. It must not depend on Flask, Typer, the filesystem, YAML
libraries, or other application/infrastructure packages. Keep it framework-
and I/O-independent.

### Application

Owns use cases and coordinates domain behavior. Examples include creating,
listing, retrieving, updating, and searching pages. It defines the contracts
(ports) needed by those use cases and depends on abstractions, not concrete
adapters. It must not print to a terminal, handle HTTP requests, open files, or
import Infrastructure or Presentation modules.

Place a port in the inner policy layer that needs that capability. A
domain-level contract belongs with the Domain; a use-case-specific persistence
or integration contract belongs with the Application. Infrastructure must
never own an interface that inner layers need to import.

### Infrastructure

Implements the outbound ports with concrete technical details, such as
filesystem access, Markdown/frontmatter serialization, configuration, and
future external integrations. It may depend on the inner-layer contracts and
domain types it implements, but not on Presentation. It contains no
application use-case orchestration or domain policy.

For the MVP, the filesystem adapter reads and writes Markdown files with YAML
frontmatter. No database is required.

### Presentation

Contains user-facing adapters: the CLI and, in Phase 2, the Flask web UI. Each
adapter translates user input into Application calls and formats results or
errors for its channel. Presentation must not access the filesystem or
Infrastructure directly for feature behavior, and must not duplicate domain
rules.

### Composition root

A composition root is the startup boundary that constructs concrete
Infrastructure adapters and injects them into Application use cases, then
provides those use cases to a Presentation adapter. It is the only permitted
place to know both the abstractions and their concrete implementations. Keep
wiring isolated from command handlers, routes, and business logic.

## Dependency rules

Dependencies point inward toward policy:

```text
Presentation ───────> Application ───────> Domain
                            ▲                  ▲
                            │                  │
Infrastructure ────────────┴──────────────────┘

Composition root ──> Presentation, Application, Infrastructure
```

In concrete terms:

- Domain imports only the Python standard library and its own modules.
- Application imports Domain and its own modules; it does not import
  Infrastructure or Presentation.
- Infrastructure imports the inner-layer contracts and types it implements;
  it does not import Presentation or application entry points.
- Presentation imports Application contracts/use cases; feature handlers do
  not import Infrastructure or Domain directly.
- The composition root may import all required layers to construct the object
  graph. This wiring exception does not permit business logic to leak across
  boundaries.
- No layer may import an outer layer, and dependencies must not form cycles.

Use dependency injection at the composition root. Do not let an Application
service construct its own filesystem repository or inspect environment
variables to locate the wiki.

## Interaction flow

For a CLI command or web request:

1. Presentation validates and translates the external input.
2. Presentation calls one Application use case.
3. Application applies the workflow and delegates domain decisions to Domain.
4. Application uses its required ports; Infrastructure adapters fulfill those
   contracts and perform I/O.
5. Application returns a result; Presentation formats it for the user.

Errors should be explicit and translated at the boundary that can present
useful information. Do not turn storage or validation failures into
success-shaped results.

## Architectural workflow

Implement a feature in this order:

1. Define or update the Domain concepts and invariants.
2. Define the Application use case and the ports it needs, placing each port
   in the inner layer that owns the requirement.
3. Implement Infrastructure adapters for those ports.
4. Implement or update the Presentation adapter.
5. Wire the concrete adapters and use cases at the composition root.
6. Test Domain rules independently, Application with fakes for its ports, and
   Infrastructure against the real filesystem using temporary directories.
   Add focused Presentation tests for input/output behavior.

## Change and growth rules

- Keep Markdown files authoritative. Any generated index or cache must be
  disposable and reconstructable from those files.
- Add a new bounded context only for a genuinely distinct business model, not
  merely to separate technical layers or CRUD operations.
- Keep each presentation adapter thin; shared behavior belongs in Application
  or Domain, according to responsibility.
- Add infrastructure behind a port so replacing its implementation does not
  require changes to Domain or use-case policy.
- Phase 2's local/LAN server is unauthenticated by design. Document that it is
  for local or trusted-LAN use only and not for public internet exposure.
