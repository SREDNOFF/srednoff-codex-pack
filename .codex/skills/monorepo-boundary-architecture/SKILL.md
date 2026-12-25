---
name: monorepo-boundary-architecture
description: "Use this skill for monorepo package boundaries, workspace dependencies, shared libraries, build graph, ownership rules."
---

# Monorepo Boundary Architecture

## Task Decisions

1. Map workspace ownership, package exports, dependency direction and build/test caching inputs.
2. Exercise a cross-package contract change and prevent hidden imports that bypass public package boundaries.

Use this skill for Programming tasks focused on monorepo package boundaries, workspace dependencies, shared libraries, build graph, ownership rules.

## Boundary and affected-build rehearsal

Inventory declared workspace dependencies and public export entrypoints before moving code. Trace reverse dependencies to identify builds/tests required by a package change; treat shared configuration, code generation, lockfile and relevant environment inputs as explicit cache inputs, not incidental source files. Verify dynamic imports or generated dependencies separately when static mapping cannot resolve them.

Rehearse a three-package example: app depends on UI, UI depends on shared, and docs is independent. A shared-contract change must invalidate shared, UI and app, not docs. A public UI export is legal; importing its private source from app is not a public contract. Run `python references/test_workspace_boundaries.py` from this skill directory. The fixture models a declared graph and export table only; confirm actual package exports, build cache behavior and affected commands against the pinned workspace/build tool in the real project.

Check actual cached artifacts as well as affected tasks: [cache rehearsal](references/transitive-cache-evidence.md).

For an actual local Node.js package-exports check, run `node references/exports-fixture/test_exports.mjs` (Node.js 18+, no installation). It verifies the public export, proves the private file exists by relative import, and checks rejection of that same package subpath. This verifies package-specifier resolution in that runtime, not enforcement against relative imports, TypeScript aliases, or arbitrary bundler behavior. Validate those boundaries in the real workspace separately.

When the repository uses Nx or Turborepo, use the [resolved graph and cache evidence checklist](references/resolved-build-graph.md).

## Guardrails

- Do not introduce cross-package dependencies that violate existing architecture.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
