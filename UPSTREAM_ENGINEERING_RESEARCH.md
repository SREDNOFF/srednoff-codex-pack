# Upstream Engineering Research

Checkpoint: 2026-11-28. Canonical skills from `7f13d71` remain primary.
The [file-level lock](registry/UPSTREAM_SKILLS_LOCK.json) records the 13
selected or referenced paths, exact commits, raw SHA-256, license evidence
scope, and canonical mappings. No upstream implementation, skill body, hook
or provider CLI was redistributed or executed. ADAPT means independent
workflow wording with an attributed pinned reference.

## Primary Inventory

Repository-level SPDX metadata is not permission to reuse a component.

| Source | Default | Verified head | License evidence | Disposition |
|---|---|---|---|---|
| [Trail of Bits](https://github.com/trailofbits/skills) | main | `149d7b21f4067765b82e67029730b42d228ef4b4` | CC BY-SA 4.0 root | Reference-only diff scope and review provenance. Do not install audit/automation plugins. |
| [Superpowers](https://github.com/obra/superpowers) | main | `22f0b463e7a5e579904dd6211a520321035526f7` | MIT root | Adapt debugging and completion verification, not worktree or session orchestration. |
| [Sentry Skills](https://github.com/getsentry/skills) | main | `a582c51ee29d0f35e6ac321340796f77d43da733` | Apache 2.0 root | Reference-only evidence-backed review. Avoid default PR operations. |
| [Sentry application](https://github.com/getsentry/sentry) | master | `8dd7ca92a1d8dc717eacb352d04ed38a68d91d42` | GitHub NOASSERTION | Inspected `.agents/skills/sentry-backend-bugs/SKILL.md`; product-specific examples and incident counts not generalized. |
| [Samber Go](https://github.com/samber/cc-skills-golang) | main | `d68d80aec298e1b74b37c2a472c002b5217248b3` | MIT root and checked skill frontmatter | Adapt version-aware concurrency checks and testing; read supporting references only on demand. |
| [OpenAI Skills](https://github.com/openai/skills) | main | `49f948faa9258a0c61caceaf225e179651397431` | `gh-fix-ci/LICENSE.txt` and `gh-address-comments/LICENSE.txt`: Apache 2.0 | Adapt log identity and approval workflow; comments remain reference-only; no GitHub helpers executed. |
| [WSHObson](https://github.com/wshobson/agents) | main | `c96b5f6552dba32e4492307493ee613581430715` | MIT root | Pinned references for Python/Rust only. Validate examples against actual toolchains. |
| [Anthropic Skills](https://github.com/anthropics/skills) | main | `e4bb5d960d87126ff3b3a8af1a104b7db67560ba` | `skills/mcp-builder/LICENSE.txt`: Apache 2.0 | Reference-only MCP design/evaluation workflow, no built-in external services copied. |
| [MCP specification](https://github.com/modelcontextprotocol/modelcontextprotocol) | main | `fdc75bd0668db05f5b43e4fc76c2e5aa54296a42` | Mixed / NOASSERTION | Revision-specific lifecycle reference, not an Agent Skill. |
| [MCP TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk) | main | `5ee54ee30ddc00a914a3d981880f87fdce0e6246` | NOASSERTION | Metadata only; no supported-version or conformance claim. |
| [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) | main | `77001c96f9507be0f4d009b83210a384a5e08bda` | MIT root | Metadata only; no supporting tooling imported. |
| [MCP Go SDK](https://github.com/modelcontextprotocol/go-sdk) | main | `13d3c71f7f58d668d74ed67df680e686e9e09709` | NOASSERTION | Metadata only. |
| [MCP Rust SDK](https://github.com/modelcontextprotocol/rust-sdk) | main | `c78f27640634976d542d5bacc1ec8be39c6ff310` | NOASSERTION | Metadata only. |
| [Microsoft Skills](https://github.com/microsoft/skills) | main | `47eb3888eb42aef074fcb617931bf6e5934e45d9` | MIT root | Tree inspection found separately packaged vendor hooks and telemetry tooling; nothing imported. SDK/eval implementation audit pending. |

## Selected Workflow Comparison

| Component | New value over previous canonical behavior | Dependency or constraint | Validation boundary |
|---|---|---|---|
| Superpowers debugging/verification | Working analogue plus per-boundary evidence; fresh claim-specific verification | Project-native tooling; do not take over agent routing | Skill review and local catalog tests, not model effectiveness |
| Trail of Bits differential review | Risk-dependent review depth and changed callers | Defensive scope only; no executable import | Pinned text/reference inspection |
| Trail of Bits second-opinion | Explicit review target, Codex schema and distinct Gemini/Antigravity references | CLI availability and client approval; external source transfer is not implied | Reference only, not provider validation |
| Samber concurrency/testing | Producer ownership, cancelled sends, table scope, leak checks and version-aware `synctest` | Go version, race toolchain/CGO, repo-approved tooling | Language-specific guidance; no new dependency installed |
| OpenAI CI/review | Match failed log to PR head and workflow run; separate external checks from Actions | Authenticated `gh`; review threads may need GraphQL | Inspected helper source but did not execute it |
| Sentry review | Check actionable defects before style and examine changed callers | Sentry-specific examples are optional and not assumed generally | Pinned text/reference inspection |
| WSHObson async | Python task ownership and Rust cancellation references | Verify Python and Tokio versions; no assumptions about dependencies | Pinned text/reference inspection |
| MCP lifecycle/builder | Separate negotiated normative lifecycle from framework defaults and examples | Pin installed SDK and negotiated protocol revision | No live transport or cross-SDK conformance claim |

Additional upstream references: [Rust Cargo SemVer guidance](https://github.com/rust-lang/cargo/blob/master/doc/book/src/reference/semver.md)
and [JetBrains Lincheck](https://github.com/JetBrains/lincheck). These are
technical references/tools, not installed Agent Skills. Do not add tooling
without a demonstrated need and project support.

Not complete: candidate-by-candidate scores, all requested secondary skill
bodies and supporting artifacts, MCP SDK conformance suites, JVM/TypeScript
specialization, empirical context/quality comparisons, and external reviewer
runtime validation. No numerical quality scores assigned without an agreed
review of the full candidate and its supporting material.

RC provenance check: 31 unique pinned component files matched their
SHA-256 digests; ten are classified ADAPT and twenty-one REFERENCE_ONLY.
Adapted MIT technical material has local notices for Samuel Berthe, Seth
Hobson and Jesse Vincent. The OpenAI CI workflow is a conceptual adaptation
under its component Apache-2.0 license; its sources and helper were not
redistributed. Restricted C++ guideline text and Trail of Bits reciprocal
material remain link-only. A matching hash proves identity, not license
compatibility or legal clearance; unresolved reference-only license fields
are not permission to redistribute.

## December 30, 2026: Java and AI workflow comparison

Reviewed [ai-engineering-skills](https://github.com/letenkov/ai-engineering-skills/tree/9f0f30eb02becc02e6c19f104e015ffdd016dac2)
(16 skills, 34 tracked files) against this pack at
[3c9b4c9](https://github.com/SREDNOFF/srednoff-codex-pack/tree/3c9b4c9fc07ee0fc0e379101b7897dcbef853915).
The donor tree had no license or explicit reuse grant. **Reference-only;
zero donor files imported or executed.** New text and fixtures in this
pack are independently authored and rely on the relevant framework
documentation. A public repository and attribution do not establish reuse rights.

| Reviewed donor topic | Decision |
|---|---|
| Spring AI, advisors | Add explicit Java/Spring runtime guidance; separate call and streaming delivery |
| Spring JDBC, Flyway, Maven, Testcontainers | Add focused Java persistence/test evidence references without copying the donor catalog |
| Structured output, input/output guards | Strengthen existing acceptance and delivery boundaries |
| Grounding and hallucination | Strengthen existing RAG evidence and access-change checks |
| LLM evaluation | Clarify complete case accounting in the existing eval workflow |
| Architecture and tool safety | Keep existing engineering and permission boundaries; no extra role |
| Requirements and release readiness | Add conditional measurement and restore-proof criteria |

The donor's reported small pilot scored three comparable planning pairs
15/18 vs 18/18 with longer runtime and larger output; one pair was excluded.
It did not demonstrate runtime behavior of Java applications, per-skill
improvements, or superiority to this pack. We do not present structural
validation or synthetic routing fixtures as model-quality evidence.
