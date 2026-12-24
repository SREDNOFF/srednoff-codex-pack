---
name: node-package-release-engineering
description: "Use this skill for npm package exports, ESM/CJS compatibility, semantic versioning, release automation, changelogs."
---

# Node Package Release Engineering

## Task Decisions

1. Inspect package exports, included files, supported Node versions and source/type artifacts before publish.
2. Validate a packed tarball in a clean consumer and use approved provenance/publish identity; do not publish during a dry run.

Use this skill for Programming tasks focused on npm package exports, ESM/CJS compatibility, semantic versioning, release automation, changelogs.

## Packed artifact checks

Build and pack using the repository's existing non-publishing build and pack commands; inspect the actual archive inventory for declared runtime/type artifacts and unexpected private or workspace-only files. Install that tarball in a disposable consumer outside the source workspace. Exercise root and documented subpath exports through every supported import/require condition, and compile representative public types using each supported module-resolution mode. Check the minimum supported runtime and any promised browser entrypoint using their actual environments. An intentionally absent required export must fail the smoke check; a successful source-tree import does not establish package compatibility. Do not publish during validation.

## Guardrails

- Do not publish or tag releases without explicit confirmation.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
