# Instructions

Instructions are important for AI agents working in a project (repository).
They tell an AI agent how to behave within the project.

> **Analogy:** In a restaurant, the equivalent would be the operating procedure
> manuals — the documents that describe food safety practices, purchasing, and
> reordering procedures, and so on.

## GitHub Copilot in VS Code

For GitHub Copilot in VS Code, the primary instructions file is
`copilot-instructions.md`.

Depending on the size of the project, you can also have separate, topic-specific
instruction files such as `coding.instructions.md` and
`ui-design.instructions.md`.

## Example Folder Structure

```text
my-project/
├── .github/
│   ├── copilot-instructions.md
│   └── instructions/
│       ├── coding.instructions.md
│       └── ui-design.instructions.md
```

## What to Include in Copilot Instructions

Good instruction files give the agent the context it cannot infer from the code
alone: the *intent* behind the project and the rules that must always be
followed. Typical things to include:

- **Project overview** — what the project is, who it is for, and the current
  phase or maturity (e.g., prototype, production).
- **Architecture** — the high-level design pattern and how the layers fit
  together, so the agent places new code in the right layer.
- **Conventions and principles** — naming, style, testing, and design rules
  the agent should always follow (or always avoid).
- **Commands** — how to build, test, lint, and run the project, so the agent
  uses the real workflow instead of guessing.
- **Boundaries** — things the agent should not do, such as editing generated
  files, touching a locked-down directory, or adding new dependencies without
  approval.

### Generic Examples

Example snippets that could appear in a `copilot-instructions.md` or a
topic-specific instructions file:

```markdown
## Architecture
The project follows a layered architecture: domain logic is framework-agnostic,
and all external concerns (storage, network, UI) live behind interfaces.
Place new code in the layer that matches its responsibility.

## Coding Conventions
- Prefer small, single-purpose functions.
- Every public function has a docstring and unit tests.
- Do not introduce new dependencies without discussing it first.

## Commands
- Build: `npm run build`
- Test: `npm test`
- Lint: `npm run lint`

## Boundaries
- Never edit files under `generated/` — they are produced by tooling.
- Never commit secrets or credentials.
```

### Best Practices for Writing Instructions

- **Keep it short and specific.** Instructions are prompt context — every line
  competes for attention. Prefer concise rules over long prose.
- **Write rules, not commentary.** "Use TypeScript strict mode" beats a
  paragraph explaining why types matter.
- **Scope topic files narrowly.** Each `*.instructions.md` file should cover one
  topic (coding style, UI design, testing) and apply where it is relevant.
- **Keep instructions current.** Outdated instructions are worse than none —
  update them when the project changes.

