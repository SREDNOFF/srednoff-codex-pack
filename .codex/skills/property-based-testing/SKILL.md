---
name: property-based-testing
description: "Add property-based tests when a domain has meaningful invariants or many input combinations beyond a finite example table."
---

# Property Based Testing
Express a domain invariant independently of the implementation before writing generators.
## Decisions
- Generate valid and deliberately invalid inputs; preserve domain constraints instead of filtering nearly everything.
- Use round-trip, conservation, monotonicity, ordering, or reference-model properties where justified.
- Keep failure seeds and minimized examples for regression reproduction.
## Acceptance
Show that a known faulty implementation or mutation fails the property. Report execution budget, seed, smallest failing input, and any untested domain.

For command sequences, generator filtering or corpus replay, use the local
[stateful and fuzz testing playbook](references/fuzz-and-stateful-properties.md)
and inspect its runnable oracle before applying the method.

For Hypothesis, retain the smallest meaningful failing input as an explicit `@example` or ordinary regression. A seed, example database or version-specific reproduction blob is useful for diagnosis but is not a permanent regression by itself; record generator and tool versions. See [replaying failed tests](https://hypothesis.readthedocs.io/en/latest/tutorial/replaying-failures.html). Run `python references/stable_unique_property_test.py -v` for a deterministic finite-domain example and explicit replay that detects a dropped distinct item. Expect two passing tests; this stdlib exercise is not a Hypothesis exploration run.

Pinned primary references (open only for the selected topic):
- [Go testing.F](https://github.com/golang/go/blob/3fabb12ed4319bf21867d5ad5ff0032b9f21c8b1/src/testing/fuzz.go)
- [Google FuzzTest](https://github.com/google/fuzztest/blob/5d586d5c8a67322e2ab0598de18e34e2083bfd28/doc/fuzz-test-macro.md)
