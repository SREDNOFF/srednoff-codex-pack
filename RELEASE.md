# Srednoff OS Public Release Note

## v2.3.0: Principal Engineering & Human Knowledge Transfer

This section describes the tagged stable release, not every later commit on main. See [the v2.3.0 release](https://github.com/SREDNOFF/srednoff-codex-pack/releases/tag/v2.3.0).

**Srednoff.Agency Codex Engineering Pack.** Better agents. Better engineers.
The existing repository uses the new `srednoff-codex-pack` slug; internal
commands and managed installation paths remain compatible.

- EKT captures an opt-in private lesson after a clean engineering commit,
  or uses explicit completion on hosts without a trusted Stop hook.
- Human Competency Memory keeps practice and signed historical levels in
  SQLite, with separate backup and recovery. It is not a proficiency guarantee.
- Independent publishers can enforce a signed, one-use Git transition
  without giving the agent a signing key or remote credentials.

See [EKT usage and trust boundaries](docs/engineering-knowledge.md) and the
[verification, upgrade, and rollback report](ENGINEERING_KNOWLEDGE_TRANSFER_REPORT.md).
The prior v2.2.0 release evidence follows.

## v2.2.0: Principal Engineering Edition

An engineering operating layer for Codex that routes technical work from
root cause and regression proof to reviewable evidence. It retains the
existing UI, 3D, web, mobile and marketing workflows.

- **GOD MODE:** use the explicit `GOD MODE:` prefix for the critical
  engineering profile: deep budget, up to 32 capabilities, concrete selected
  packs and named validation requirements. Explicit `TURBO` can be combined
  with GOD MODE for a 48-capability ceiling without bypassing safety.
- **Specializations:** bilingual language and risk routing for codebase
  investigation, async and concurrency, API/SDK compatibility, cross-language
  review, reliability and property-based testing.
- **Upstream-first:** 31 pinned components with license metadata and
  distinct adaptation/reference decisions. See the
  [research inventory](UPSTREAM_ENGINEERING_RESEARCH.md) and
  [provenance lock](registry/UPSTREAM_SKILLS_LOCK.json).
- **Handoff and memory:** verify cross-model handoff V2 against Git and test
  evidence. Failure Memory stores versioned candidates and digest-bound
  reviews; it does not autonomously modify skills or apply lessons.
- **Security and validation:** executable contract and regression checks,
  preserved hook policies, Windows and Ubuntu workflow validation, and
  separate reporting of unavailable example toolchains.

### Verified quality

| Check | Evidence |
|---|---|
| Skills and selector catalog | 416 indexed skills; 4,500 script-only capability records |
| Application tests | Windows: 77 passed, 1 platform skip; Ubuntu: 78 passed |
| Benchmark harness | Windows: 25 passed, 2 skips; Ubuntu: 26 passed, 1 skip |
| Selector and security | 61/61 selector evals; 18/18 security fixtures |
| Local Doctor | 49 OK, 0 FAIL; 1 WARN for unsynchronized historical projects |
| Upstream records | 31 pinned components; lock validation is not legal clearance |
| Hosted CI | [Windows and Ubuntu workflow](https://github.com/SREDNOFF/srednoff-codex-pack/actions/workflows/ci.yml) |
| Engineering examples | Node.js, Python asyncio, TypeScript runtime, Go and Go seed tests, Rust and C++ on hosted runners; standalone TypeScript compilation and Kotlin checks blocked on the hosted images |

Technical examples cover individual invariants, not every supported
toolchain or language. Benchmark harness tests do not measure programming
quality. The PostHog pilot uses a static policy arm, not the actual OS
runtime; a controlled full-OS comparison has not been performed.

### Upgrade

Use the [fresh installer](INSTALL.md) only for an unmanaged Codex home.
For a managed installation, supply the exact previous public distribution as
the three-way base. Verify the previous version before proceeding; do not
guess it from main. From the target checkout (use a release tag for a stable
upgrade), preview the changes, replacing `PREVIOUS`:

```powershell
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
python scripts/update_installed_library.py --package . --previous-package PREVIOUS --home "$CodexHome"
# Review the dry-run conflicts and proposed file count before adding --apply.
```

Review the preview and back up your installation before rerunning with
`--apply`. The updater backs up changed files, preserves personal instructions
and modified files, and reports unresolved conflicts. After applying, run
[Status and Doctor without repair](INSTALL.md#3-verify-without-repair) from the
installed scripts. Do not treat a warning as a pass. Existing hook settings
and runtime trust remain separate; review any desired hook changes separately.
Use `--project-installation` with the target project path as `--home` to
upgrade a managed project separately. Open a fresh Codex session to verify
native discovery; an existing chat may retain its old context. Neither a
selected profile nor a passing gate authorizes a push, merge or release.

For Bash with Python 3, the same preview is:

```bash
codex_home="${CODEX_HOME:-$HOME/.codex}"
python3 scripts/update_installed_library.py --package . --previous-package PREVIOUS --home "$codex_home"
```

Inspect the preview before supplying `--apply`.

Compact discovery restoration is a discovery-mode change, not a version
rollback. The development branch refuses restoration if an update changed
the passive library or if legacy activation would omit skills. Keep compact
mode active until a reviewed migration resolves any reported conflict.

[Full changelog](CHANGELOG.md) · [Engineering workflow](docs/principal-engineering.md) ·
[English README](README.md) · [Русский README](README.ru.md)

## November Maintenance: v2.1.2-20261116

By **Ivan Srednoff (Иван Среднёв)**, [Srednoff.agency](https://srednoff.agency).

| Area | Shipped |
|---|---|
| Catalog | 416 structurally checked skills; 196 existing workflows improved, 20 added |
| Code | RSC/cache contracts, Postgres lock budgets, dependency reachability, OIDC provenance |
| Design/sites/UI/UX | Token drift, annotation feedback, layout stress, font delivery, accessible charts |
| 3D | Procedural geometry, UV/topology, glTF validation, texture/device checks, GPU lifecycle |
| Advertising | MCP tool drift, offline reconciliation, consent and placement audits |
| Context | Reversible passive library, bounded native profiles, duplication diagnostics |
| Maintenance | Whole-catalog hashes, source metadata drift, safe project/global updates |
| Evidence | 54 catalog/update tests; 61 routing cases; 18 security fixtures; 9 harness tests |

Runtime compatibility stays v2.1.2. The 4500-record kernel remains script-only.
No automatic advertising-account connection, upstream engine download, model
switch or approval bypass is included. Existing chats need discovery refresh
or a fresh session after compaction; already-read context cannot be erased.
Independent task-quality gains across models are not claimed.

[Research](docs/november-2026-research.md) · [Quality evidence](QUALITY.md) ·
[Русский README](README.ru.md).

## October Maintenance: v2.1.2-20261015.1

**Code. Design. Advertising. 3D. Websites. UI/UX.**

By Ivan Srednoff (Иван Среднёв), [Srednoff.agency](https://srednoff.agency).

This update ports useful workflows from the Claude edition without importing
its runtime-specific hooks or pretending to switch the user's model.

| Area | Delivered |
|---|---|
| Code | React composition/performance; 16 focused Python/infra workflows |
| Design and UI/UX | Specific acceptance criteria, task-based critique, smaller triggers |
| Advertising | Read-only Google Ads MCP workflow, experiment and attribution rigor |
| 3D | Blender source-to-GLB authoring and target-viewer validation |
| Catalog | 396 installable skills; 4500 script-only capability records |
| Deployment | Native profiles, resource hashes, conflicts preserved, backup-first updater |
| Evidence | 40 routing scenarios, 25 catalog/update tests, 9 harness tests |

The structural audit passes without errors, catchall triggers, or duplicate
bodies. This is not a claim that every workflow has been independently
benchmarked on every model. The local doctor reports 45 OK, 1 historical-session
warning, and 0 failures. Exact-commit Windows/Ubuntu CI is required for publication.

See [modernization decisions](docs/skill-modernization-2026-10.md),
[Russian README](README.ru.md), and [current quality evidence](QUALITY.md).

## Original July Release

Release date: 2026-07-09

Srednoff OS v2.1.2 is a quality/cost-aware operating layer for Codex. This release closes the vNext checkpoint run and packages the public core for sharing, review, and reuse.

Stress-test hardening update, 2026-07-09: the public branch now includes a hook false-positive fix, extra regression fixtures, empty-brief/no-brief eval coverage, and a selector fast path for low-context calls.

## What Changed

| Area | Result |
|---|---|
| Startup | Compact `AGENTS.md` entrypoint with linked reference docs |
| Selector | 4500-record script-only quality/cost kernel with compact selected skill reads |
| Quality modes | `fast`, `standard`, `production`, `critical`, plus explicit `TURBO` override |
| Security | Prompt/tool preflight hooks, ask/block decisions, redacted audit logging |
| Source intake | UI/3D source registry, donor research manifest, provenance/license gates |
| Selector performance | Optional `-ProjectScan off` path for faster low-context capability selection |
| RU workflows | RU policies, bundles, agents, and safe CLI wrappers |
| NeuralDeep | Disabled registry and controlled metadata importer, no auto-install |
| Documentation | Structured public docs under `docs/` |
| CI | Windows and Ubuntu validation through GitHub Actions |

## Validation Snapshot

| Gate | Status |
|---|---:|
| Selector evals | PASS, 11/11 |
| v2.1.1 evals | PASS, 13/13 |
| v2.1.2 evals | PASS, 16/16 |
| Security fixtures | PASS, 14/14 |
| Profiles | PASS, 4/4 |
| Quality modes | PASS, 5/5 |
| Policies | PASS, 5/5 |
| Bundles | PASS, 9/9 |
| Agents | PASS, 8/8 |
| RU CLI | PASS, 4/4 |
| NeuralDeep registry | PASS, 5/5 |
| NeuralDeep importer | PASS, 5/5 |
| Kernel | PASS, 4500 records |
| Source registry | PASS, 17 sources |
| Donor research | PASS, 3 sources |
| Docs | PASS, 8 files |
| Skills smoke | PASS, 308/308 |
| Doctor | PASS, 44/44 |
| GitHub Actions | PASS, Windows and Ubuntu |

## Safety Notes

- External code, prompt, skill, MCP, CLI, and asset sources require provenance and license review.
- NeuralDeep registry entries are disabled and untrusted by default.
- RU policies are conservative review gates, not legal advice.
- Hooks reduce accidental misuse but do not replace sandboxing, secret management, or human approval.

## Entry Points

- [README](README.md)
- [Documentation portal](docs/README.md)
- [Quality evidence](QUALITY.md)
- [Changelog](CHANGELOG.md)
- [Checkpoint plan](.agent/SREDNOFF_OS_VNEXT_CHECKPOINTS.md)
