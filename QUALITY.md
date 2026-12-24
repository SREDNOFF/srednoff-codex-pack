# Srednoff OS Quality Status

This file records historical release-validation snapshots and scope limitations. For current branch/PR status, inspect GitHub Actions for the exact commit; previous passes do not certify new changes.

For the [skill pilots](docs/skill-pilots.md), install the test-only dependency
with `python -m pip install PyYAML==6.0.3` in your development environment.
Run `python -m unittest discover -s tests -v` from the repository root.
The YAML suite checks each shipped manifest against the catalog reader.
Profile fixtures exercise routing, installation, budgets and override refusal;
they are not live vendor tests or evidence of improved model performance.

The [second audit](docs/skill-audit-round-two.md) compares bounded profiles
and replays synthetic PostHog events and MCP Apps bindings. Doctor reports
an incomplete historical scan as WARN, never as proof of full coverage.
Use `-OldSessionsTimeoutSeconds` for the optional scan (default 8, max 120).

The local EKT preview reports new evidence separately in the
[EKT report](ENGINEERING_KNOWLEDGE_TRANSFER_REPORT.md).

For v2.2.0 see the [Principal Engineering release evidence](RELEASE.md#verified-quality).
The snapshots below describe earlier versions.

## November 2026 Verification

Maintenance release `v2.1.2-20261116`, verified 2026-11-16.

| Gate | Result |
|---|---:|
| Metadata/structural catalog audit | 416/416; no structural errors |
| Catalog, resource and source-set freshness | PASS |
| Actual-record selector | 61/61, including all 20 additions and negative controls |
| Catalog/update/compact regressions | 54/54 |
| Security fixtures / broken backend regression | 18/18; malformed, empty and failed hooks rejected |
| Bootstrap smoke suites | 3 additional platform-specific tests; Windows 2 pass + 1 Unix-only skip |
| Benchmark harness | 9/9; not a fresh model benchmark |
| Compact project init/sync | 4 bootstrap manifests, all 416 indexed |
| Brief default/save | PASS, manual filesystem smoke |
| Full local doctor | 46 OK, 1 historical-project warning, 0 FAIL |
| Registry / required docs | 38 / 12 |

Structural, source-family, routing and task-quality evidence remain separate.
The inventory explicitly marks pending non-priority domain reviews and all
behavioral evidence as not run. Source mapping does not certify every API claim.
Exact-commit Windows/Ubuntu CI is required for the published release. Discovery
diagnostics report filesystem candidates, not exact host token usage.

## Historical October Verification

Verified 2026-10-15 for maintenance package `v2.1.2-20261015.1`.

| Check | Result |
|---|---:|
| Actual-record selector | 40/40 |
| Catalog and installation regressions | 25/25 |
| Benchmark-harness regressions | 9/9 |
| Skill metadata | 396/396 |
| Structural catalog audit and index freshness | PASS |
| Source registry | 34 sources |
| Documentation | 11 files |
| Native project init, explicit / empty brief | 4 / 2 installed skills |
| Full local doctor | 45 OK, 1 WARN, 0 FAIL |
| PowerShell parser / Bash syntax | PASS |

The environment warning is the broad historical-entrypoint scan, including
donor checkouts. Third-party instructions were not forcibly synchronized.
Structural checks and deterministic routing do not establish multi-model task
quality or monetary ROI. CI status is commit-specific in GitHub Actions.

## Historical August Smoke Status

Last verified: 2026-08-28.

Checkpoint 0 preflight was recorded on 2026-07-09 in `.agent/SREDNOFF_OS_CHECKPOINT_0_PREFLIGHT.md`. Checkpoints 1-13 added the public core boundary, compact entrypoint, profile system, quality modes, security hooks, RU/NeuralDeep gates, donor research validation, and structured docs. Checkpoint 14 closed the release with a full validation pass, public release note, and updated README banner. The post-release stress test added hook false-positive regressions, empty/no-brief eval coverage, and a selector fast path.

| Check | Status | Command |
|---|---:|---|
| Selector regression suite | PASS, 34/34 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-selector.ps1` |
| v2.1.1 compatibility evals | PASS, 13/13 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-v211.ps1` |
| v2.1.2 routing/source evals | PASS, 19/19 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-v212.ps1` |
| Independent security fixture evals | PASS, 14/14 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-security-fixtures.ps1` |
| Profile evals | PASS, 4/4 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-profiles.ps1` |
| Quality mode evals | PASS, 5/5 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-quality-modes.ps1` |
| Policy evals | PASS, 5/5 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-policies.ps1` |
| Bundle evals | PASS, 9/9 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-bundles.ps1` |
| Agent evals | PASS, 8/8 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-agents.ps1` |
| RU CLI evals | PASS, 4/4 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-ru-cli.ps1` |
| NeuralDeep registry evals | PASS, 5/5 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-neuraldeep-registry.ps1` |
| NeuralDeep importer evals | PASS, 5/5 | `powershell -ExecutionPolicy Bypass -File .\scripts\test-srednoff-os-neuraldeep-importer.ps1` |
| Fast skill metadata validation | PASS, 373/373 | `powershell -ExecutionPolicy Bypass -File .\scripts\quick-validate-all-skills.ps1 -Mode fast` |
| Kernel catalog validation | PASS, 4500 records | `powershell -ExecutionPolicy Bypass -File .\scripts\validate-quality-cost-kernel.ps1` |
| Source registry metadata validation | PASS, 28 sources | `powershell -ExecutionPolicy Bypass -File .\scripts\validate-source-registry.ps1` |
| Donor research metadata validation | PASS, 3 sources | `powershell -ExecutionPolicy Bypass -File .\scripts\validate-donor-research.ps1` |
| Docs validation | PASS, 10 files | `powershell -ExecutionPolicy Bypass -File .\scripts\validate-docs.ps1` |
| PowerShell parse check | PASS, 41 scripts | `Get-ChildItem .\scripts, .\integrations -Filter *.ps1 -File -Recurse` with PowerShell parser |
| Bash syntax check | PASS, 3 scripts | `bash -n scripts/init-codex-project.sh scripts/install-codex-md-os.sh .codex/skills/agentic-seo-skill/scripts/pre_commit_seo_check.sh` |
| Srednoff OS doctor | PASS, 44/44 | `powershell -ExecutionPolicy Bypass -File .\scripts\srednoff-os-doctor.ps1 -ProjectPath . -RunEvals -FixSafe` |
| GitHub Actions CI | PRESENT | `.github/workflows/ci.yml` installs ShellCheck and PSScriptAnalyzer on runners |
| Secret scan | PASS | high-confidence token/path scan before publication |
| Benchmark harness regressions | PASS, 9/9 | `python -m unittest discover -s benchmarks -p "test_*.py" -v` |
| Local Codex benchmark baseline | RECORDED, limited | `benchmarks/results/2026-07-27-local-baseline.md` |
| Public release note | PRESENT | `RELEASE.md` |

## Selector Changes From Audit

- Local clone fallback: selector wrappers now prefer the repository-local `.codex/skills` and scripts before `$HOME\.codex`.
- Local skill index: `select_core_capabilities.py` can build a skill index directly from `SKILL.md` files when `skill-index.json` is not present.
- Direct aliases: explicit task terms such as `record replay`, `source ranking`, and `design brief` are surfaced even when the selected capability is broad.
- Multi-match output: `ids` format now shows up to three mapped skills so one direct match does not hide another.
- Stronger fixture semantics: selector evals now support `expectedAll`, not only `expectedAny`.
- Fast validation: skill metadata smoke checks now support YAML block scalar descriptions such as `description: >`.
- Expanded kernel: deterministic catalog generation now produces 4500 records with 75 capability slugs per domain and 1800/1800/900 Group 1/2/3 distribution.
- Selector speed: the local wrapper uses portable `.codex/skill-index.json` when present, avoiding repeated `SKILL.md` scans; the optional `-ProjectScan off` path measured about 3.7s locally for low-context interactive selection while `auto/full` remain available for richer project evidence.
- CI coverage: pull requests and pushes now run Windows PowerShell validation, Ubuntu Bash syntax/ShellCheck, kernel validation, registry validation, and eval suites.
- Source registry provenance: UI/3D source ranking now includes license, provenance, vetted status, and copy policy metadata for every registered source.
- Independent security fixtures: hook behavior is now tested from external fixture data instead of only inline/manual cases.
- Hook false-positive hardening: OpenAI key detection now avoids blocking ordinary hyphenated text such as source-ranking gate names while still blocking high-confidence key shapes.
- External prompt mining: claimed-leak and prompt-dump repositories are now handled through a provenance-first skill that extracts only abstract, vendor-neutral patterns and rejects verbatim proprietary prompt text.
- MCP migration: the selector routes `2026-07-28`, stateless transport, `server/discover`, Tasks extension, and SDK v2 requests to a compatibility-first migration workflow.
- Agentic workflow safety: `gh aw` repository automations now have a dedicated pin/compile/audit/safe-output workflow with least-privilege and untrusted-trigger gates.
- Portable plugin governance: remote catalogs are discovery inputs, not trust; bundles require exact artifact identity, bounded paths, no escaping symlinks, normalized capability-name collision checks, and separate approval-policy review.
- Agentic workflow hardening: pinned stable checksums, compiler-version policy, Zizmor high/critical gating, and safe-output artifact redaction are required before enabling schedules or writes.
- MCP SDK era negotiation: TypeScript v2 explicit opt-in and Python v2 release-specific extension coverage are tested as distinct migration intents; `requestState` is treated as integrity-protected untrusted input.
- Three.js WebGPU source policy: `WebGPURenderer` remains experimental, requires WebGL2 fallback validation, asynchronous initialization handling, and TSL migration review for legacy shader/post-processing paths.
- Remote skill supply chain: MCP-delivered skill archives require pinned provenance, bounded extraction, traversal protection, refresh TTLs, and no automatic script execution.
- Selector ROI: `ProjectScan=off` preserves direct task routing without repository scanning; on the 2026-07-19 fixture it averaged 0.968s versus 3.894s for `auto` while selecting the same MCP migration skill.
- Profile system: public defaults, maintainer examples, agency settings, and RU-market settings now live in a portable `profiles/` layer with privacy fixtures and doctor coverage.
- Quality modes: `fast`, `standard`, `production`, and `critical` now map task risk to selector budget, capability count, and validation gates without changing the old `normal/deep/turbo` compatibility fields.
- Security hook decisions: high-confidence secrets and destructive actions are blocked, externally visible or bypass-prone actions ask for confirmation, and audit entries store findings plus input hashes without raw prompt/tool input.
- RU policies: Russian-market data, payments, messaging, marketplace, and NeuralDeep/source-import work now has local policy gates with deterministic fixtures.
- RU bundles: Russian-market SEO, marketplaces, enterprise, 1C, LLM, content, payments, messaging, and DevOps workflows now have disabled selector metadata presets.
- RU agents: specialist markdown profiles now provide compact role lenses linked to bundles, policies, and existing skills.
- RU CLI wrappers: search/audit/import/install compatibility scripts are read-only or recommendation-only and do not install external tools.
- Donor research manifest: claimed-leak and prompt-archive donor repos now have machine-readable provenance, risk, accepted-pattern, rejected-pattern, and copy-policy gates.
- Structured public docs: `docs/` now separates architecture, security, workflows, profiles, RU/NeuralDeep, risk, and validation docs with a deterministic docs validator.
- Public release layer: `RELEASE.md`, checkpoint 14 notes, and the GitHub README banner now summarize the validated public package.
- NeuralDeep registry: candidate skills, MCP servers, and CLI tools are represented as disabled metadata with trust report and import log structure; nothing is installed or enabled.
- NeuralDeep importer: local manifests can be imported as disabled metadata only after license, provenance, HTTPS source, duplicate, and trust-score checks.

## What This Does Not Promise

- It does not make Codex, Claude, or any model obey instructions with mathematical certainty.
- It does not replace platform-level permissions, sandboxing, secret management, or human approval.
- It does not prove all 4500 kernel records are individually optimal.
- It does not guarantee that every skill improves every project.

## Known Residual Risks

- Full skill validation can still take longer than smoke validation because it invokes the external skill validator for each skill.
- Source ranking is heuristic and must be reviewed before copying third-party code or assets.
- Public forks can become unsafe if users add their own `.env`, `config.toml`, `hooks.state`, tokens, or machine-specific paths.
- The selector still relies on handcrafted terms and fixtures; broader benchmark coverage is needed before making stronger claims.
- The first local coding-agent baseline covers one small CLI task. It found no
  correctness advantage for the Srednoff OS arm and measured higher latency,
  higher observed token use in completed runs, and one timeout. Broader
  repository-repair tasks and independent reruns are required before any
  effectiveness claim.
- Native Windows results depend on the selected `elevated` or `unelevated`
  sandbox implementation. Never mix sandbox modes in one aggregate.

## Release Gate

Before publishing a new release, run:

```powershell
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-selector.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-v211.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-v212.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-security-fixtures.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-profiles.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-quality-modes.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-policies.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-bundles.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-agents.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-ru-cli.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-neuraldeep-registry.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\test-srednoff-os-neuraldeep-importer.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\quick-validate-all-skills.ps1" -Mode fast
powershell -ExecutionPolicy Bypass -File ".\scripts\validate-quality-cost-kernel.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\validate-source-registry.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\validate-donor-research.ps1"
powershell -ExecutionPolicy Bypass -File ".\scripts\validate-docs.ps1"
& ".\scripts\srednoff-os-doctor.ps1" -ProjectPath . -RunEvals
python -m unittest discover -s benchmarks -p "test_*.py" -v
```
