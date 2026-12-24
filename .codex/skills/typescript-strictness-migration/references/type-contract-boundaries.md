# TypeScript: correlate public types without trusting wire input

Adapted from Seth Hobson's MIT event-map and discriminated-union patterns;
see [third-party notices](THIRD_PARTY_NOTICES.md).

Keep the relationship between a discriminant and its payload. A union of
keys plus an independently unioned payload permits crossed combinations.
For shipped public event objects, prefer a mapped union indexed back by
the event keys:

```typescript
type Events = { sent: { id: string }; failed: { code: number } };
type Message = {
  [K in keyof Events]: { kind: K; data: Events[K] };
}[keyof Events];

const accepted = { kind: "sent", data: { id: "a" } } satisfies Message;
// @ts-expect-error: sent cannot carry a failed payload
const crossed: Message = { kind: "sent", data: { code: 500 } };
```

- Validate untrusted input as `unknown` at the I/O boundary. A generic
  `response.json() as T` only changes the compiler's view. Use a schema
  already maintained by the project or a narrow validated decoder.
- Prove narrowing with a switch and an explicit never branch after decoding.
  For intentionally open protocols, keep unknown variants as a separate arm;
  do not force them through the known union for exhaustiveness.
- In conditional types, `T extends X ? A : B` distributes with a naked
  type parameter. Tuple-wrap both sides when the predicate must apply to
  the union as a whole. Include `never` and an actual mixed union in compile
  fixtures. Avoid deep recursive transforms over unconstrained inputs.
- Test old consumer source against the new emitted declarations and runtime
  separately; include valid cases and a negative `@ts-expect-error` tied
  to one expression. Compare with the pinned compiler and project settings.
  Do not switch on exactOptionalPropertyTypes or noUncheckedIndexedAccess
  across a monorepo just to fix one boundary.

For patch-like objects, distinguish an omitted optional field from an own
property whose value is `undefined`; determine whether null is explicitly
supported by the contract. For sparse keyed collections, handle missing
entries before use. The primary [exact optional properties](https://www.typescriptlang.org/tsconfig/exactOptionalPropertyTypes.html)
and [unchecked indexed access](https://www.typescriptlang.org/tsconfig/noUncheckedIndexedAccess.html)
documentation explains the compiler flags. A separate local fixture uses
`tsc --strict --exactOptionalPropertyTypes --noUncheckedIndexedAccess --noEmit --target ES2022 references/optional_index_contract.ts`.
Run `node --experimental-strip-types references/optional_index_contract.ts`
on a supporting Node version to check the distinct runtime behavior; this
does not validate the compile-time negative cases.

For a public API, pin which argument may infer a type parameter. For
TypeScript 5.4+, use built-in `NoInfer<T>` on the validation-only argument
when it must not widen inference. Check the consumer with an invalid value
and an independently inferred valid value. Compare the emitted .d.ts
through a real older-consumer build; a source-only build of the producer
does not exercise downstream inference or optional-field semantics.

For project references and emitted declaration compatibility, use the local
[composite build rehearsal](composite-declaration-rehearsal.md), including
its two-project compiler fixture. Source checks and package consumer checks
are separate gates.

Bundled fixture: `tsc --strict --noEmit --target ES2022 references/api_type_contract.ts`
on TypeScript 5.4+ validates the negative type cases. Independently run
`node --experimental-strip-types references/api_type_contract.ts` on a
supporting Node version for runtime decoding. Node strips the type syntax;
it cannot prove any compile-time assertion.
