# Composite project and declaration compatibility

Idea sources (reference only; this guidance and fixture are original):
[Microsoft TypeScript build references](https://github.com/microsoft/typescript-skills/blob/35428d815ecb88e60da545d15167c03a9a84d2fd/plugins/typescript/skills/typescript-build-references/SKILL.md),
[Microsoft TypeScript publish types](https://github.com/microsoft/typescript-skills/blob/35428d815ecb88e60da545d15167c03a9a84d2fd/plugins/typescript/skills/typescript-publish-types/SKILL.md),
and [MIT license at that revision](https://github.com/microsoft/typescript-skills/blob/35428d815ecb88e60da545d15167c03a9a84d2fd/LICENSE).
See also the [TypeScript project-reference handbook](https://www.typescriptlang.org/docs/handbook/project-references.html).

- Record the existing build graph, compiler version, composite settings,
  declaration output paths and public import boundaries. Do not rewrite
  a project's build graph just to adopt project references.
- Build the producer and consumer with the pinned compiler. Check that the
  consumer resolves an emitted declaration, not a path alias into the
  producer's source. Verify the supported package artifact separately if
  package exports or publication layout are in scope.
- Rehearse a compatible change and a deliberately incompatible type change
  against the unchanged consumer. Require a successful baseline build and
  an actual consumer type diagnostic for the incompatible case; a missing
  compiler, module-not-found failure or stale declaration is not that proof.
- Measure incremental rebuild behavior separately from a forced rebuild.
  Do not describe a forced build as evidence of cache invalidation or
  source-only compilation as evidence of package resolution.

From this skill directory run `python references/test_composite_declarations.py -v`
with Python 3.10+ and an already available TypeScript 5.4+ compiler (`tsc`).
The fixture creates a two-project solution in a disposable directory,
builds the baseline, changes only the producer's return type, rebuilds
with `--force`, and requires the consumer to fail at its original typed use.
It does not install dependencies, operate on a real package, measure incremental
performance or test runtime/package-export compatibility. If the compiler or
a writable temporary directory is unavailable, the fixture reports a skip.
