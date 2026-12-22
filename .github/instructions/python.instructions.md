---
applyTo: "**/*.py"
description: Write and review simple, typed Python that follows SimpleWiki's architecture.
---

# Python coding practices

## Keep code easy to read

- Use names from the wiki's vocabulary, such as `page_id`, `slug` and
  `section`. Prefer clear control flow to clever one-liners.
- Keep each function focused on one job. Extract a helper when it gives
  a rule a clear name or prevents the same rule from being implemented twice.
  Do not add classes or interfaces for imagined future needs.
- Match nearby code. Use Ruff for formatting and linting, and keep type
  annotations compatible with strict mypy. Fix type mismatches rather than
  hiding them with `Any` or broad ignores.
- Explain non-obvious decisions in comments. Do not repeat what the code
  already says.

## Give each layer one responsibility

Follow the [architecture and import rules](../../.knowledge/ARCHITECTURE.md).

- Keep rules about pages in Domain and use-case coordination in Application.
  Keep filesystem access and file-format handling in Infrastructure.
- Keep CLI commands and web routes focused on turning input into
  `WikiService` calls and presenting the result. Do not duplicate wiki
  rules in either interface.
- Pass dependencies explicitly. Give `WikiService` its Application-owned
  ports through its constructor, and pass the current time into Domain rules
  that need it. Wire real adapters in `bootstrap.py`; use fakes in tests.

## Handle errors and protect behaviour

- Handle expected errors where the code can recover or explain the problem.
  Do not silently turn an unexpected failure into an empty result or success.
- Keep changes within the current slice. Preserve existing behaviour unless
  the slice calls for a change.
- Add focused tests for changed behaviour and important failure cases.
  Test what the caller can observe rather than which internal helpers ran.
