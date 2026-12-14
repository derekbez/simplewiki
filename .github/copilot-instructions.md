# Copilot Instructions for SimpleWiki

This file provides instructions and context to help Copilot and other AI assistants understand the architecture, conventions, and workflow of the SimpleWiki codebase.

## 🗺️ High-Level Architecture: Layered Design

The architecture adheres strictly to the **Onion/Hexagonal Architecture** pattern, separating the core business logic from external concerns like file storage or web delivery. The domain is isolated and contains no external dependencies.

The layers are structured as follows (from innermost to outermost):

1.  **🧠 Domain Layer (Core)**: Contains the pure, unchanging business logic and core data structures (Entities, Value Objects). This layer is framework-agnostic.
2.  **💾 Infrastructure Layer (Plumbing)**: Handles external concerns such as persistence (File System/Database), API calls, and logging. This layer implements the data access interfaces (Repositories) defined by the Domain.
3.  **⚙️ Application Layer (Orchestrator)**: Coordinates the business tasks. Services in this layer receive requests, use Domain entities, and delegate data operations to Infrastructure Repositories to execute the required workflow.
4.  **🌐 Presentation Layer (Edge)**: The public interface (e.g., Flask routes). It receives external requests, translates them into internal Application commands, and formats the final response. It is kept as thin as possible.

**Development Workflow:** Always start by defining the Domain Entities and abstract interfaces (Ports). Then, implement the Infrastructure adapters (Implementations). Finally, build the Application Services that orchestrate the flow.

## 📝 Key Conventions & Principles

*   **Files as Source of Truth**: SimpleWiki is designed to be file-based. All content is stored in Markdown files utilizing YAML frontmatter. The filesystem is the definitive source of truth; a traditional database is not the core storage mechanism.
*   **Markdown First**: Content must be structured using Markdown.
*   **Progressive Complexity**: The project follows a phased roadmap, starting from a simple CLI MVP and growing toward a full web UI and AI assistance. Code should be written with this phased approach in mind.
*   **Design Principle**: Focus on making components robust and testable through strong separation of concerns.

## 🔨 Build, Test, and Lint Commands

No explicit or documented build, test, or lint CLI commands were found in the primary repository files. Given the current phase of the project (Phase 1: CLI MVP), setup instructions are pending implementation. Developers should refer to the project's roadmap for development goals.