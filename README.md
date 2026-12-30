<p align="center">
  <img src=".github/assets/srednoff-os-banner.svg" alt="Srednoff.Agency Codex Engineering Pack" width="100%">
</p>

<h1 align="center">Codex Engineering Pack</h1>

<p align="center">
  <strong>Engineering discipline for AI-assisted software development.</strong><br>
  Srednoff.Agency · Principal Engineering &amp; Human Knowledge Transfer Edition
</p>

<p align="center">
  <a href="https://github.com/SREDNOFF/srednoff-codex-pack/actions/workflows/ci.yml"><img alt="Main branch CI" src="https://img.shields.io/github/actions/workflow/status/SREDNOFF/srednoff-codex-pack/ci.yml?branch=main&style=flat-square&label=main%20CI"></a>
  <a href="https://github.com/SREDNOFF/srednoff-codex-pack/releases/tag/v2.3.0"><img alt="Stable release v2.3.0" src="https://img.shields.io/badge/stable-v2.3.0-0f766e?style=flat-square"></a>
  <a href="LICENSE"><img alt="Public core: MIT" src="https://img.shields.io/badge/license-MIT-111827?style=flat-square"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="docs/README.md">Docs</a> ·
  <a href="#release-evidence">Evidence</a> ·
  <a href="README.ru.md">Русский</a>
</p>

---

## Executive Summary

The Codex Engineering Pack is an independent, open-source workflow layer for
Codex (formerly Srednoff OS). It helps turn a programming brief into a scoped
engineering task: understand the repository, select relevant instructions,
make a focused change, validate the behavior, and report evidence.

A small bug fix should not require an encyclopedic prompt; changing an SDK,
concurrent service or data migration deserves explicit invariants and stronger
checks. The pack provides a structured way to make that distinction without
changing the underlying model.

| Development catalog | What the count means |
|---|---|
| **417 indexed skill manifests** | Focused workflows, specialist instructions and references |
| **4,500 capability records** | Script-readable scoring inputs, not 4,500 installed skills |

Selected native entrypoints form a bounded task profile. Previously installed
entries and other discovery scopes may still be present. Neither count implies
a measured improvement in model quality, latency or token consumption.

## About

| Engineering challenge | What the pack adds |
|---|---|
| Unfamiliar repository | Readiness status and focused investigation guidance |
| Regressing behavior | Observable failure, regression test and corrected behavior |
| Public API or SDK change | Type, runtime and consumer compatibility checks |
| Async or data processing | Lifecycle, ownership, idempotency, ordering and recovery scenarios |
| Frontend interaction | State transitions, semantic controls and visual QA |
| Dependency or library change | Source provenance, artifact inspection and compatibility review |

Created by **Ivan Srednoff**, [Srednoff.Agency](https://srednoff.agency).
This project is not affiliated with or endorsed by OpenAI. It does not install
Codex, supply a model, or grant access to external services.

## Quick Start

### Preview a selection without installing

From a reviewed development checkout, point PowerShell at an existing disposable
project and preview a profile for an ordinary programming task:

```powershell
$Project = 'C:\path\to\test-project'
python scripts/skill_catalog.py profile --project "$Project" --brief "Fix a Python text-normalization regression with a failing unit test" --budget lean --max-skills 4
```

On an empty local test project at the PR #14 revision, this brief selected
`test-driven-development` (3,241 selected instruction-body characters), without
creating `.agents/skills`. Other project context can change the selection.

This does not deploy skills; it writes `.agent/skill-profile.json` under the
project, so it is **not a filesystem dry run**. Review the selected workflows
before adding `--install`. The maximum is a ceiling, not a required count.
`--check` compares a previously generated preview with a fresh computation;
it is not a deployment audit and cannot be combined with `--install`.

### Install the stable release

Read [INSTALL.md](INSTALL.md) before installation. You need Codex installed
separately, Git and Python 3.12 (the tested version). PowerShell is required
for PowerShell-based diagnostics and routing; Linux installation supports Bash.

Windows (PowerShell):

```powershell
git clone https://github.com/SREDNOFF/srednoff-codex-pack.git
cd srednoff-codex-pack
git checkout v2.3.0
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$Project = 'C:\path\to\project'
& '.\scripts\install-codex-md-os.ps1'
& (Join-Path $CodexHome 'templates\codex-md-os\scripts\init-codex-project.ps1') $Project
```

Linux: [install and initialize with Bash](INSTALL.md#2-install-and-initialize-a-project).
Replace the example project path, review scripts and use a disposable project
for your first run. Installation and initialization write managed files.
The stable tag has its own instructions and behavior; safeguards added to the
development branch may not exist in older releases.

Already using the pack? Use the [conflict-preserving upgrade](RELEASE.md#upgrade)
with the exact previous distribution as the comparison base. Do not run the
fresh installer over an existing managed installation. Preview any update and
review its reported conflicts before applying it.

`main` and active pull requests may contain changes newer than v2.3.0. If
evaluating a reviewed development commit, use that revision's installation and
validation guidance in a separate disposable environment.

### Verify readiness

In the same PowerShell session, check status without requesting repair:

```powershell
& (Join-Path $CodexHome 'scripts\srednoff-os-status.ps1') -ProjectPath $Project
```

`package=OK` and `project=OK` describe the reported checks, not all possible
runtime behavior. The optional hooks may be `NOT_CONFIGURED`, and Status reports
`hook_trust=NOT_VERIFIED`. This is not a reason to enable hooks automatically.
See [diagnostics and troubleshooting](INSTALL.md#3-verify-without-repair) and
the [optional hook instructions](INSTALL.md#4-optional-hooks).

### Your first task

Open a fresh Codex session in the initialized project. A normal programming
brief is enough to start; no special mode is required.

```text
Fix the label normalization bug without changing the public interface.
Show the failing regression before the fix, rerun it afterwards, and
report the exact commands, changed files and remaining limitations.
```

Follow the [first-task walkthrough](docs/workflows.md#first-task-walkthrough)
for the expected local evidence, without assuming the exercise already passed.

### GOD MODE

For a task that explicitly needs the critical engineering workflow:

```text
GOD MODE: Investigate a Go goroutine leak on cancellation. Prove the root cause,
add a regression test and check whether the public SDK error contract changes.
```

Inspect the routed profile from the package checkout:

```powershell
python scripts/skill_catalog.py profile --project "$Project" --brief "GOD MODE: Go goroutine leak on cancellation; SDK error compatibility" --route
```

Read the selected packs, budget, omitted packs and requested validation gates.
An omitted routed pack means that the requested workflow is incomplete even if
the command exits successfully. A gate listed in a profile is planned work,
not evidence that it ran. See [Principal Engineering](docs/principal-engineering.md).

## Russian Version

The full Russian guide is maintained separately: **[README.ru.md](README.ru.md)**.
English and Russian programming briefs are covered by routing fixtures; actual
task coverage depends on the selected workflow.

## Architecture

The pack separates the user brief, script-side selector inputs, native skill
discovery, engineering work and evidence. An inexpensive selector query is not
equivalent to a completed implementation.

<p align="center">
  <img src=".github/assets/engineering-flow.svg" alt="Engineering workflow: task and context, selection, implementation, verification and evidence" width="540">
</p>

| Component | Responsibility |
|---|---|
| `AGENTS.md` | Compact project entrypoint |
| Mode and domain routers | Suggest workflow depth and relevant specialist packs |
| `quality-cost-skill-kernel` | Script-readable capability registry and heuristic ranking |
| `skill_catalog.py` | Inspect skills, generate a profile and optionally deploy selected entries |
| `.agents/skills` | Project-native selected entries, not an exclusive context limit |
| Tests, validators, Doctor and CI | Report distinct forms of validation evidence |

The [architecture guide](docs/architecture.md) covers ownership, startup,
profile paths and evidence. The [validation guide](docs/validation.md) documents
selector timing separately from model evaluation.

## Capability Map

| Area | Representative workflows |
|---|---|
| **Programming** | Python and TypeScript contracts, Go compatibility, Java/Spring integration, async cleanup, refactoring, dependency boundaries |
| **Testing** | Red/green regression, local negative controls, fixture cleanup, cross-language JSON vectors, mutation evidence |
| **Data and backend** | Idempotent retries, revision-aware backfills, keyset pagination, preview-bound imports and schema validation |
| **Frontend and UI** | Input composition, loading/error states, keyboard behavior, design systems and screenshot QA |
| **3D and graphics** | WebGL resource lifetime, asset validation, local visual evidence |
| **Technical writing** | Runnable examples, architecture decision records, release notes and documentation |
| **Architecture and delivery** | Workspace dependency graphs, public declarations, packaged artifacts and compatibility checks |

Specialist coverage includes SEO/PPC, localization, mobile, Mini Apps and
approved integration workflows. See the [principal capability matrix](docs/principal-capability-matrix.md)
and [growth, web and Mini Apps guide](docs/growth-web-miniapps-skill-pack.md).

## Quality Modes

Choose a workflow depth according to the task. These are selection ceilings,
not measured improvements in model quality or latency.

| Mode | Budget | Maximum capabilities | Intended scope |
|---|---|---:|---|
| `fast` | lean | 8 | Small fixes and documentation |
| `standard` | balanced | 16 | Normal implementation and review |
| `production` | deep | 24 | Higher-impact delivery work |
| `critical` | deep | 32 | Data integrity, migrations and compatibility |
| `TURBO` | turbo | 48 | Explicit user request for broader depth |
| `GOD MODE:` | deep | 32 | Explicit critical engineering workflow |

Combining explicit `GOD MODE:` and `TURBO` raises the routed ceiling to 48.
Neither changes the model or its reasoning effort, grants permissions, removes
required review, or authorizes external publication. Earlier native entries may
remain discoverable; the profile reports its own selected scope.

## Principal Engineering Pack

Identify an invariant before proposing a fix, then capture evidence proportional
to the claim. The following are representative development-branch workflows:

| Example | Evidence to look for |
|---|---|
| Python normalization regression | Exact failing assertion in baseline; passing same tests after fix |
| Local webhook receiver | Invalid data rejected; replayed event not repeated; stale event does not overwrite new state |
| CSV import | Preview bound to the input and plan revision; identifier values survive round-trip |
| TypeScript consumer | Emitted declaration accepted by a compatible consumer; incompatible change produces the intended compiler error |
| Go API rename | Unchanged consumer accepts the alias; distinct type or changed wire tag fails the relevant check |
| Migration backfill | Restarted batch preserves newer committed state under the tested local invariant |
| Frontend interaction | Tested control and state transitions with reproducible browser or local fixture evidence |

Start with the [local programming and webhook walkthroughs](docs/workflows.md).
Language-specific examples describe the invariants they cover and identify
unavailable toolchains explicitly. A synthetic fixture is not proof of an
external provider contract, a production rollout, comprehensive language
conformance or deployment readiness. Tests involving actual databases or
browser runtimes require a representative disposable environment.

### Engineering Knowledge Transfer

[EKT](docs/engineering-knowledge.md) complements the coding workflow with local
practice: explaining changes, technical English, exercises and assessment.
It does not automatically launch or switch models.

| Mode | Purpose |
|---|---|
| `EKT QUICK` / `EKT STANDARD` | Short or standard review of an invariant, test and fix |
| `EKT DEEP` / `EKT BLIND DEBUG` | Architectural reasoning or root-cause practice without a prewritten solution |
| `EKT INTERVIEW` | Explain engineering work and trade-offs in English |
| `EKT REVIEW` / `EKT STATUS` | Review exercises and inspect local progress |

Practice progress is not a certificate of independent engineering qualification.

### Upstream provenance

The pack records relevant public sources and exact revisions. It uses selected
ideas, references and separately documented adaptations, not a wholesale import
of other agent bundles. The existing lock records 37 pinned components; PR #14
adds original local material informed by Microsoft TypeScript Skills, Nx,
Turborepo, Samber Go, Supabase and the Agent Skills specification. The source
notes in the relevant skill references identify the pinned public revisions.

Read the [upstream research inventory](UPSTREAM_ENGINEERING_RESEARCH.md),
[skill pilots](docs/skill-pilots.md), [second audit](docs/skill-audit-round-two.md)
and [provenance lock](registry/UPSTREAM_SKILLS_LOCK.json). Referenced material
retains its own terms; a public URL or matching content hash does not establish
permission to reuse code, assets or instructions.

## Release Evidence

| Evidence surface | How to interpret it |
|---|---|
| [Stable release](RELEASE.md) | Release-specific notes and verified checks, not proof about later commits |
| [Quality reports](QUALITY.md) | Historical validation snapshots, limitations and the maintained release-gate link |
| [GitHub Actions](https://github.com/SREDNOFF/srednoff-codex-pack/actions/workflows/ci.yml) | Actual check outcomes for a particular commit and platform |
| [Changelog](CHANGELOG.md) | Unreleased changes are not a new tagged release |
| [Benchmark harness](benchmarks/README.md) | Local comparison methodology; passing harness tests are not model benchmarks |

The [previous merged engineering cycle](https://github.com/SREDNOFF/srednoff-codex-pack/pull/13)
at [commit `7c0c669`](https://github.com/SREDNOFF/srednoff-codex-pack/commit/7c0c669dd06ddc55068eacde64af3e966f9ff173)
added executable programming examples and hardened test evidence. The next
[merged development PR](https://github.com/SREDNOFF/srednoff-codex-pack/pull/14)
at [`2b76e53`](https://github.com/SREDNOFF/srednoff-codex-pack/commit/2b76e5312a81736c1353375cb19af01b25fd91ec)
extends compatibility examples, proof reporting and ordinary programming
selection. [CI #71](https://github.com/SREDNOFF/srednoff-codex-pack/actions/runs/51667654973) passed on Windows and Ubuntu, and PR #14 merged into `main` as [`7fd70c2`](https://github.com/SREDNOFF/srednoff-codex-pack/commit/7fd70c23db19132e83810d6789e3335f679c9ef3). The stable v2.3.0 tag was not changed. Its recorded local validation results were:

| Measurement | Recorded result |
|---|---:|
| Full local suite | 242 tests: 217 passed, 25 skipped |
| Affected-area suite | 24 tests: 20 passed, 4 skipped |
| Known selection examples | 5/12 → 12/12 |
| Additional routing fixtures | 44 cases |
| Separate new holdout | 7/8 |
| Synthetic selector timing, single observed run | 2.57 s → 0.34 s |

These are commit-specific local results. Skips are not passes; the holdout is
not a comprehensive quality score. Passing legacy routing assertions can allow extra labels; see [membership vs. exact-set evaluation](docs/validation.md#actual-profile-holdout). A single synthetic timing is not a general
performance estimate, model speed, token savings or a controlled model-quality
comparison. Local Go and TypeScript compiler checks, Python 3.13 queue shutdown, and real PostgreSQL/browser scenarios were not verified in that local environment. Refer to the exact GitHub checks for runner-specific evidence.

### November 2026: Quality and compact discovery

Historical: compact discovery, retained private overrides and workflow reviews.
See the [November research](docs/november-2026-research.md) for recorded evidence.
To preview a discovery-mode change from a reviewed package, use resolved paths
for both versions and the active installation:

```powershell
python scripts/compact_skill_discovery.py --package CURRENT --previous-package PREVIOUS --active-root ACTIVE
```

Review the dry run before applying. Restoration changes discovery mode; it is
not a version rollback. See [upgrade and restoration guidance](RELEASE.md#upgrade).

### October Baseline

See the [October 2026 modernization](docs/skill-modernization-2026-10.md) for
historical native deployment and catalog decisions. A compact task profile can
also cap selected instruction body characters, separate from token accounting:

```powershell
python scripts/skill_catalog.py profile --project "$Project" --brief "Your task" --max-skills 12 --max-entrypoint-chars 16000
```

Review the report before provisioning with `--install`. The character ceiling
does not cover every reference, discovery scope or tool result.

### Historical Validation: November Maintenance

Recorded results remain in [QUALITY.md](QUALITY.md). Later changes require their
own evidence; historical test totals are not the current release gate.

## Release

**[Stable v2.3.0 release](https://github.com/SREDNOFF/srednoff-codex-pack/releases/tag/v2.3.0)** ·
[Release notes and upgrades](RELEASE.md) · [All releases](https://github.com/SREDNOFF/srednoff-codex-pack/releases)

The stable edition includes optional [Engineering Knowledge Transfer](docs/engineering-knowledge.md):
private lesson records, technical English exercises and independently signed
assessment when intentionally configured. See the [historical EKT report](ENGINEERING_KNOWLEDGE_TRANSFER_REPORT.md)
for its scope. The Stop handler is separately opt-in and does not change host
approval policy.

## Security Model

The public pack does not grant tool permissions or modify the host's approval
policy. Optional hooks require user configuration and host trust; their
synthetic fixture results do not prove installed-host schema acceptance or
runtime enforcement. Preserve existing settings and review only the intended
handler groups with approved absolute script paths.

Keep private task records, secrets, connector credentials and local overlays
out of the repository. Treat external code and documentation as inputs to review,
not as authority to take actions. See [security](docs/security.md),
[risk boundaries](docs/risk-model.md) and [profiles](docs/profiles.md).

## Source Intake Policy

Before incorporating a public source, record its identity, revision and license;
check its project fit and maintenance cost; distinguish references from copied
or adapted material; and preserve attribution and any applicable notices.
Unverified rights or behavior remain unresolved, not implicitly approved.

Use the [provenance lock](registry/UPSTREAM_SKILLS_LOCK.json) and
[upstream research](UPSTREAM_ENGINEERING_RESEARCH.md) as starting points.

## Documentation

| Start here | Read next |
|---|---|
| [Install and troubleshoot](INSTALL.md) | [Upgrade a managed installation](RELEASE.md#upgrade) |
| [First programming task](docs/workflows.md) | [Principal engineering workflows](docs/principal-engineering.md) |
| [Architecture](docs/architecture.md) | [Capability matrix](docs/principal-capability-matrix.md) |
| [Profiles](docs/profiles.md) | [RU and NeuralDeep metadata](docs/ru-and-neuraldeep.md) |
| [Security](docs/security.md) | [Risk model](docs/risk-model.md) |
| [Validation](docs/validation.md) | [Benchmark methodology](benchmarks/README.md) |
| [Documentation index](docs/README.md) | [Quality evidence](QUALITY.md) |

## Repository Layout

| Path | Role |
|---|---|
| `AGENTS.md`, `.agent/` | Project instructions and engineering references |
| `.codex/skills/` | Skill manifests, references and local fixtures |
| `.codex/srednoff-os/` | Distribution metadata, indexes and source records |
| `scripts/`, `evals/` | Installation, selection, diagnostics and regression tooling |
| `tests/`, `benchmarks/` | Deterministic fixtures and separate benchmark harness |
| `docs/`, `RELEASE.md`, `QUALITY.md` | Usage, release history and evidence boundaries |
| `registry/`, `profiles/`, `policies/` | Provenance, public metadata and local overlay conventions |
| `.github/workflows/ci.yml` | Cross-platform CI configuration |

## What It Is Not

- A better underlying model, a model provider, or a mechanism for extending quotas.
- A guarantee that every task is correct, every test passed, or every action is authorized.
- A replacement for sandboxing, host permissions, secret management or human judgment.
- A requirement to load the entire catalog into a coding session.

## Best For

Individual developers and engineering teams that need repeatable local workflows,
explicit compatibility checks, useful failure evidence, and a manageable set
of agent instructions. Adopt it first in a disposable project and compare the
actual results with your existing workflow.

## License

The public core is [MIT](LICENSE). Upstream material retains its recorded terms;
see the [provenance lock](registry/UPSTREAM_SKILLS_LOCK.json).

<p align="center">
  <a href="https://srednoff.agency">Srednoff.Agency</a> ·
  <a href="https://github.com/SREDNOFF">Ivan Srednoff on GitHub</a> ·
  <a href="README.ru.md">Русская версия</a>
</p>
