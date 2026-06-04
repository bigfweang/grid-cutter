# Domain Docs

How engineering skills should consume this repo's domain documentation when exploring the codebase.

## Layout

This is a single-context repo.

Read:

- `CONTEXT.md` at the repo root for product language and domain concepts.
- `docs/adr/` for architectural decisions, once ADRs exist.
- `AGENTS.md` for implementation guidance and acceptance criteria.

If one of these files does not exist yet, proceed silently.

## Vocabulary Rules

Use the project's domain vocabulary consistently in issue titles, PRDs, test names, and implementation notes.

Important terms include:

- `Grid Cutter`: the local desktop tool.
- `crop region`: the final rectangle exported as an image.
- `raw detected region`: an initial detected rectangle before padding or cleanup.
- `Auto Grid Lines`: mode that detects horizontal and vertical grid lines.
- `Auto Boxes`: mode that detects closed black panel frames.
- `Fixed Grid`: fallback mode using explicit rows and columns.
- `reading order`: top-to-bottom, left-to-right ordering.

## ADR Rules

If an implementation choice contradicts an existing ADR, surface the conflict explicitly before proceeding.

