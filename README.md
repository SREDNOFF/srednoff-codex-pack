<p align="center">
  <img src=".github/assets/srednoff-os-banner.svg" alt="Srednoff.Agency Codex Engineering Pack" width="100%">
</p>

<h1 align="center">Srednoff.Agency &#8212; Codex Engineering Pack</h1>

<p align="center">
  <strong>Better agents. Better engineers.</strong><br>
  Principal Engineering &amp; Human Knowledge Transfer Edition · v2.3.0
</p>

<p align="center">
  Created by <strong>Ivan Srednoff (&#1048;&#1074;&#1072;&#1085; &#1057;&#1088;&#1077;&#1076;&#1085;&#1105;&#1074;)</strong><br>
  <a href="https://srednoff.agency">Srednoff.agency</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-111827?style=for-the-badge"></a>
  <a href="https://github.com/SREDNOFF/srednoff-codex-pack/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/SREDNOFF/srednoff-codex-pack/ci.yml?branch=main&style=for-the-badge&label=CI"></a>
  <a href="https://github.com/SREDNOFF/srednoff-codex-pack/releases"><img alt="Releases" src="https://img.shields.io/github/v/release/SREDNOFF/srednoff-codex-pack?style=for-the-badge"></a>
  <img alt="Skills" src="https://img.shields.io/badge/skills-416-16a34a?style=for-the-badge">
  <img alt="Kernel" src="https://img.shields.io/badge/kernel-4500-7c3aed?style=for-the-badge">
</p>

<p align="center">
  <a href="#about">About</a>
  |
  <a href="#quick-start">Quick Start</a>
  |
  <a href="README.ru.md">Русская версия</a>
  |
  <a href="#architecture">Architecture</a>
  |
  <a href="#capability-map">Capability Map</a>
  |
  <a href="#release-evidence">Release Evidence</a>
  |
  <a href="#security-model">Security</a>
  |
  <a href="docs/README.md">Docs</a>
  |
  <a href="RELEASE.md">Release</a>
</p>

---

## Executive Summary

An independent engineering toolkit for Codex, formerly Srednoff OS. It is not affiliated with OpenAI. v2.3.0 adds [Engineering Knowledge Transfer](docs/engineering-knowledge.md): a Git-backed private lesson queue, technical English practice, and optional independently signed assessment. The repository name changes; installed paths and commands do not.

Srednoff OS gives AI coding agents in Codex a repeatable engineering workflow. It starts with a compact entrypoint, routes by language and risk, and provisions a bounded native Agent Skills profile. The full registry stays script-side: **416 indexed skill implementations** are distinct from **4,500 capability records** used for scoring. Neither is a count of skills loaded for a task.

The **Principal Engineering Pack** covers codebase investigation, preventing regressions, concurrency, API and SDK contracts, and evidence-based release review. The [engineering handbook](docs/principal-engineering.md) explains the workflow and executable gates; [RELEASE.md](RELEASE.md) separates verified results from limitations.

| Normal agent failure mode | Srednoff OS answer | Intended outcome |
|---|---|---|
| Cold project context | Startup status and project bootstrap | Clearer readiness diagnostics |
| Context overload | 4500-record script-only kernel with compact selector output | Bounded task context |
| Weak source hygiene | License, provenance, vetted, and copy-policy gates | Safer component, asset, prompt, skill, MCP, and CLI intake |
| Hidden safety gaps | Prompt/tool hooks plus deterministic fixtures | Earlier block/ask decisions |
| Unclear release quality | Doctor, evals, validators, and CI | Evidence-backed changes |
| Public/private drift | Public profiles and local overlays | Shareable repo without personal state |
| Old sessions drifting | Sync scripts with timestamped backups | New and old projects stay aligned |

## About

Srednoff OS is built for developers who want coding agents to behave like a disciplined engineering workspace: fast when the task is small, deeper when risk is real, and explicit about validation before changes are published.

| Principle | Implementation |
|---|---|
| Quality without context waste | 4500 capabilities stay script-only; selector returns a compact shortlist |
| Safety before automation | Optional, configured and trusted hooks can block or ask according to their checks; they do not replace sandbox or tool approval |
| Source hygiene | UI kits, 3D assets, prompt repos, skills, MCPs, and CLIs pass provenance and license gates |
| Public shareability | Personal overlays stay out of the public core |
| Release evidence | CI, doctor, evals, validators, and quality docs back public claims |

Author: Ivan Srednoff (Иван Среднёв), [Srednoff.agency](https://srednoff.agency).

## Quick Start

Choose the [stable v2.3.0 distribution](https://github.com/SREDNOFF/srednoff-codex-pack/releases/tag/v2.3.0); `main` may contain newer changes. If you already have a managed installation, use the [conflict-preserving updater](RELEASE.md#upgrade) instead of the fresh installer. See [INSTALL.md](INSTALL.md) for prerequisites, Linux commands and optional hooks.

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

Replace the project path and review scripts before running them. The install and initialization steps write managed files; follow the checked-out tag’s documentation because newer guarantees may not exist in older releases. Use a clean test project first. Verify without requesting repair:

```powershell
& (Join-Path $CodexHome 'scripts\srednoff-os-status.ps1') -ProjectPath $Project
```

Read the actual status. A fresh profile can report `package=OK`, `project=OK`, `hooks=NOT_CONFIGURED`, and `hook_trust=NOT_VERIFIED`. Installers preserve existing hook configuration: [optional hook setup](INSTALL.md#4-optional-hooks) is separate and requires review and trust in Codex. The EKT Stop group is opt-in. Do not treat package checks as runtime hook trust.

Linux/Bash: [install and initialize with Bash](INSTALL.md#2-install-and-initialize-a-project); PowerShell 7 is needed for Status, Doctor, and the PowerShell-based tools. Open a fresh Codex session after installation.

### Your first task

Open a fresh Codex session in the initialized test project. Start with a small, ordinary task and review what changed before publishing anything. [Follow the first-task walkthrough](docs/workflows.md#first-task-walkthrough).

### GOD MODE

Start a task with the explicit prefix below. State the invariant and the evidence needed to prove the fix.

```text
GOD MODE: Investigate a Go goroutine leak on cancellation. Prove the root cause,
add a regression test and check whether the public SDK error contract changes.
```

To inspect the same routed profile from the package checkout, use the test project path from Quick Start:

```powershell
python scripts/skill_catalog.py profile --project "$Project" --brief "GOD MODE: Go goroutine leak on cancellation; SDK error compatibility" --route
```

The command writes a profile report under the specified project, not native entrypoints. Read the report's budget, selected packs, omissions and validation gates. An omitted routed pack means that the requested workflow is incomplete even if the command exits successfully. Add `--install` only after deciding to install into the intended test project. Gates describe work still to do unless backed by execution evidence.

## Russian Version

Srednoff OS - это инженерная надстройка для Codex, которая помогает работать не как случайный чат, а как повторяемый рабочий процесс: проверка проекта, выбор режима, подбор нужных навыков, защита от опасных действий, контроль источников и доказуемая валидация перед коммитом.

Ключевая идея: качество должно расти, но контекст не должен раздуваться. Поэтому каталог на 4500 возможностей не загружается в модель целиком. Его читает селектор, а Codex открывает только те `SKILL.md`, которые реально нужны для текущей задачи.

| Что делает Srednoff OS | Зачем это нужно |
|---|---|
| Проверяет загрузку системы в начале работы | Снижает риск работы в неподготовленной сессии |
| Инициализирует старые и новые проекты | Правила, навыки и проверки остаются одинаковыми |
| Выбирает режим и домен задачи | Малые задачи не получают лишний контекст, сложные получают усиленную проверку |
| Подбирает навыки через ROI-селектор | Ограничивает объём выбранных инструкций |
| Проверяет источники, лицензии и происхождение | Меньше риска слепого копирования компонентов, ассетов, промптов и CLI |
| Запускает doctor, evals, validators и CI | Результат подтверждается командами, а не словами |

Быстрый старт: [установка стабильного релиза и проверка](#quick-start) · [подробная инструкция](INSTALL.md) · [отдельный русский README](README.ru.md).

Для UI/UX, 3D, SEO/PPC, мобильных приложений, архитектуры, безопасности и production-задач система сначала маршрутизирует задачу и выбирает минимальный полезный набор навыков. Режим `TURBO` включается только literal-командой `TURBO` и означает максимальную полезную глубину проверки без отключения safety-правил.

## Architecture

```mermaid
flowchart TB
    subgraph S["1. Session bootstrap"]
        A["User task"] --> B["srednoff-os-status"]
        B --> C{"Project ready?"}
        C -- "No" --> D["Init or sync template"]
        C -- "Yes" --> E["Use existing project layer"]
        D --> E
    end

    subgraph R["2. Routing"]
        E --> RISK["Classify language and risk from task"]
        RISK --> F["Mode router"]
        F --> G["Domain router"]
        G --> H["Quality/cost selector"]
    end

    subgraph W["3. Focused work"]
        H --> I["Native skill profile"]
        I --> REF["Selected skills and specialist references"]
        REF --> J["Investigate and implement"]
    end

    subgraph V["4. Evidence"]
        J --> K["Run regression tests and applicable gates"]
        K --> M["Adversarial review"]
        M --> EV["Verify evidence"]
        EV --> L["Human-approved publication"]
        EV -. "EKT enabled" .-> EKT["Private lesson and assessment"]
        EKT -. "Where policy requires" .-> HG["Human Knowledge Gate"]
        HG -. "Independent approval required" .-> L
    end

    classDef phase fill:#eff6ff,stroke:#2563eb,color:#111827;
    classDef gate fill:#ecfdf5,stroke:#059669,color:#111827;
    classDef action fill:#f8fafc,stroke:#64748b,color:#111827;
    class B,C,H,K,L gate;
    class A,D,E,F,G,I,J,M action;
```

```mermaid
flowchart TB
    subgraph INPUT["Inputs"]
        A["Task brief"]
        B["Project files"]
        C["Git signals"]
        D["Installed skills"]
    end

    subgraph SELECT["Selector scoring"]
        E["Intent and domain match"]
        F["Estimated token cost"]
        G["Quality gain"]
        H["Overlap removal"]
    end

    subgraph OUTPUT["Compact output"]
        I["Group 1: token-saving"]
        J["Group 2: balanced-value"]
        K["Group 3: heavyweight-result"]
        L["Read only chosen skills"]
    end

    A --> E
    B --> E
    C --> E
    D --> E
    E --> F --> G --> H
    H --> I
    H --> J
    H --> K
    I --> L
    J --> L
    K --> L

    classDef input fill:#f8fafc,stroke:#64748b,color:#111827;
    classDef score fill:#fefce8,stroke:#ca8a04,color:#111827;
    classDef output fill:#ecfdf5,stroke:#059669,color:#111827;
    class A,B,C,D input;
    class E,F,G,H score;
    class I,J,K,L output;
```

Design principle: the kernel is not model context. It is a script-readable catalog. Codex reads only the selected skill files needed for the current task.

The workflow above combines executable routing and checks with agent and human review. An emitted gate is not a receipt that a check ran, and a passing check is not permission to publish.

## Capability Map

| Layer | Files | Purpose | Gate |
|---|---|---|---|
| Entrypoint | `AGENTS.md` | Compact Codex operating entrypoint | Startup status |
| Rules | `.agent/*.md` | Reference docs, plans, checkpoints, quality gates | Read only when relevant |
| Skills | `.codex/skills/*/SKILL.md` | Focused capability instructions | Selector chosen |
| Kernel | `quality-cost-skill-kernel` | 4500 capability records | `validate-quality-cost-kernel.ps1` |
| Routers | `srednoff-os-mode-router.ps1`, `srednoff-os-domain-router.ps1` | Quality mode and domain routing | v2.1.1/v2.1.2 evals |
| Source ranking | `design-source-registry.json`, `srednoff-os-source-ranker.ps1` | UI/3D/component source decisions | Source registry validation |
| Security hooks | `srednoff-os-hook.ps1` | Secret/destructive/preflight gates | Security fixtures |
| Profiles | `profiles/` | Public defaults and local overlay boundary | Profile evals |
| RU layer | `policies/`, `bundles/`, `agents/`, RU CLI scripts | Russian-market risk-aware metadata | Policy, bundle, agent, RU CLI evals |
| NeuralDeep | `registry/neuraldeep/`, `integrations/neuraldeep/` | Disabled candidate metadata and controlled importer | Registry/importer evals |
| Donor research | `donor-research.json` | Prompt/source donor clean-room decisions | Donor validator |
| Documentation | `docs/`, `RELEASE.md`, `QUALITY.md` | Public evidence and usage docs | Docs validator |
| Agent benchmark | `benchmarks/` | Harness and pilot policy-arm comparison; not a full OS comparison | Hidden oracle and harness regressions |
| CI | `.github/workflows/ci.yml` | Windows and Ubuntu validation | GitHub Actions |

## Quality Modes

| Mode | Budget | Max capabilities | Use when |
|---|---:|---:|---|
| `fast` | lean | 8 | Tiny fixes, quick checks, low-risk docs |
| `standard` | balanced | 16 | Normal build, debug, review, refactor |
| `production` | deep | 24 | Launch, deploy, SEO/PPC/growth, mobile, 3D |
| `critical` | deep | 32 | Security, auth, data, payments, migrations, audits |
| `TURBO` | turbo | 48 | Only after the literal user command `TURBO` |
| `GOD MODE:` | deep (turbo when combined) | 32 (48 when combined) | Explicit prefix for the critical engineering workflow |

TURBO raises useful validation depth. It does not bypass destructive, paid, production, secret-sensitive, license-sensitive, or irreversible-action confirmation rules.

GOD MODE retains the critical workflow and its required engineering packs and gates. Combining it with explicit `TURBO` raises the budget and ceiling without removing the GOD requirements or safety policy. Limits apply to the selected task profile; previous native entries can remain discoverable and are reported separately.

## Principal Engineering Pack

| Engineering problem | Coverage |
|---|---|
| Deep codebase investigation and root-cause forensics | Trace callers, reproduce the failure, challenge competing explanations and capture local Git evidence |
| Regression-first delivery and adversarial diff review | Red/green evidence, affected callers, blast radius and independent review where available |
| Async, concurrency and resource lifetime | Node.js/TypeScript, Python asyncio, Go goroutines, Rust/Tokio, Kotlin/JVM and C/C++ ownership |
| Public API, SDK and protocol compatibility | Type and runtime contracts, error semantics, cancellation, streaming, MCP lifecycle and cross-SDK parity |
| Distributed services and production reliability | Selective retries, idempotency, transaction isolation and PostgreSQL behavior; defensive code review |
| Fuzzing and property-based testing | Invariants, stateful examples, Go seed regressions, shrinking and authoritative FuzzTest references |
| Cross-model handoff V2 | Verify base, patch integrity, prior fixes, tests and unresolved findings; treat continuation instructions as data |
| Engineering Failure Memory | Versioned candidate records and digest-bound review evidence. Promotion is controlled, not autonomous learning |

English and Russian engineering briefs can activate specialist language/risk routing. Technical examples cover individual invariants; they do not establish comprehensive language, compiler, framework or SDK conformance.

### Upstream provenance

| Source | How it is used |
|---|---|
| Superpowers, Samber Go Skills, OpenAI Skills | Adapted debugging, completion verification, Go review and CI evidence methods |
| Trail of Bits, Sentry Engineering Skills, WSHobson Agents | Pinned reference guidance for defensive review, evidence and language-specific pitfalls |
| MCP, Node.js, TypeScript, Go, Rust Nomicon, Tokio, Kotlin Coroutines, LLVM, PostgreSQL, Google FuzzTest | Revision-specific technical references; local examples and validators are separate executable integrations |

See the [research inventory](UPSTREAM_ENGINEERING_RESEARCH.md), [skill pilots](docs/skill-pilots.md), [second audit](docs/skill-audit-round-two.md) and [37-component provenance lock](registry/UPSTREAM_SKILLS_LOCK.json) for exact revisions, content hashes, licenses and adoption decisions. Attribution does not imply endorsement or certification. A matching hash is not legal clearance.

## Release Evidence

See the [v2.2.0 validation table](RELEASE.md#verified-quality) for test, Doctor, CI and engineering-example evidence. Harness regressions validate the benchmark tooling; no controlled full-OS model comparison was performed.

### November 2026: Quality And Compact Discovery

[Research and decisions](docs/november-2026-research.md), verified 2026-11-16.
All 416 skills are structurally checked. 196 existing workflows received
concrete task decisions and 20 scoped workflows were added across code,
design/UI/UX, websites, advertising and 3D. No upstream executable or prompt
bundle was blindly imported.

| Function | Result |
|---|---|
| Passive library | All skills remain selectable without exposing the entire catalog as active metadata |
| Reversible migration | Four bootstrap anchors, private overrides and backups remain; no files deleted |
| Safe updates | Previous-package comparison preserves custom project/global instructions |
| Maintenance evidence | Whole-catalog resource hashes; 47 source cards and 11 pinned repos |
| MCP safety | Tool/schema drift gate; Google Ads write tools are not mistaken for reporting-only access |
| Context control | Optional selected-body character cap; no claim of exact token accounting |
| Design continuity | Optional saved short brief; default remains read-only |

```powershell
python scripts/skill_catalog.py profile --project "$Project" --brief "Your task" --max-skills 12 --max-entrypoint-chars 16000 --install
python scripts/compact_skill_discovery.py --package CURRENT --previous-package PREVIOUS --active-root ACTIVE
```

Run these examples from the package checkout with `$Project` set to the intended
target project, not the package itself. The first command installs selected skills;
omit `--install` to write and review the profile report first. The second command
is dry-run. Review it before `--apply`; `--restore` provides
conflict-safe rollback. Refresh host discovery/start a fresh session after
migration: existing chat context is not erased. The startup skills counter is
catalog availability, not active metadata. [Русский README](README.ru.md).

### October Baseline

The [October 2026 modernization](docs/skill-modernization-2026-10.md) adds bounded
native `.agents/skills` deployment, content-hash freshness checks, and 23 new
workflows. It narrows 192 trigger descriptions and specializes 105 existing
workflows for code, design, advertising, 3D, websites, and UI/UX.

```powershell
python scripts/skill_catalog.py profile --project "$Project" --brief "Your task" --max-skills 12 --install
```

The limit is a ceiling, not a target: the heuristic selector may recommend fewer
skills than requested. Review relevance before installation, and refine the brief
if the suggestions do not fit. The limit bounds this task's selection, not every
previously installed entrypoint. See `installation` in profile JSON for project-native counts.
Earlier files are retained; user resources are not deleted.

Read the [Russian introduction](README.ru.md). Model effectiveness and monetary
ROI require actual task benchmarks; structural validation is reported separately.

### Historical Validation: November Maintenance

The previous maintenance baseline, verified 2026-11-16:

| Check | Result |
|---|---:|
| Srednoff OS doctor | 46 OK, 1 environment WARN, 0 FAIL |
| Selector evals, actual selected records | PASS, 61/61 |
| Catalog and safe deployment regressions | PASS, 54/54 |
| Catalog freshness and structural audit | PASS, 416 workflows; no structural errors |
| v2.1.1 evals | PASS, 13/13 |
| v2.1.2 evals | PASS, 19/19 |
| Security fixtures | PASS, 18/18 |
| Profiles | PASS, 4/4 |
| Quality modes | PASS, 5/5 |
| Policies | PASS, 5/5 |
| Bundles | PASS, 9/9 |
| Agents | PASS, 8/8 |
| RU CLI | PASS, 4/4 |
| NeuralDeep registry | PASS, 5/5 |
| NeuralDeep importer | PASS, 5/5 |
| Kernel | PASS, 4500 records |
| Source registry | PASS, 38 sources |
| Donor research | PASS, 3 sources |
| Docs | PASS, 12 files |
| Skill metadata smoke | PASS, 416/416 |
| Benchmark harness regressions | PASS, 9/9 |
| GitHub Actions | Windows and Ubuntu required; see commit-specific CI |

Release details:

- [Public release note](RELEASE.md)
- [Quality evidence](QUALITY.md)
- [Changelog](CHANGELOG.md)
- [Checkpoint report](.agent/SREDNOFF_OS_CHECKPOINT_14_RELEASE.md)
- [Reproducible Codex benchmark](benchmarks/README.md)
- [Local benchmark baseline](benchmarks/results/2026-07-27-local-baseline.md)

## Release

Release line: [v2.3.0 Principal Engineering &amp; Human Knowledge Transfer](https://github.com/SREDNOFF/srednoff-codex-pack/releases). The v2.2.0 release evidence below is historical.
The previous November maintenance release was `v2.1.2-20261116`.

The local doctor's warning reports unsynchronized historical project entrypoints
in the workstation-wide scan. It is not reported as a pass. Fresh installation
was checked with both an explicit and an empty brief.

| Release item | Status |
|---|---|
| Public package | [GitHub releases](https://github.com/SREDNOFF/srednoff-codex-pack/releases) |
| GitHub Actions | Windows and Ubuntu; see release-specific evidence |
| Hook false-positive regression | Fixed and covered |
| Empty-brief script behavior | Covered through no-brief CLI path and v2.1.2 evals |
| Selector fast path | `-ProjectScan off` available for low-context interactive selection |
| Release note | [RELEASE.md](RELEASE.md) |

## Security Model

Srednoff OS treats external sources and tool actions as supply-chain inputs.

| Risk surface | Posture |
|---|---|
| Secrets | Block high-confidence tokens, keys, cookies, and private material |
| Destructive commands | Block or ask before local or production damage |
| External installs | Ask before package, MCP, CLI, or tool installation |
| Prompt/donor repos | Extract abstract patterns only; no verbatim leaked prompt reuse |
| UI/3D assets | Verify provenance, license, dependency weight, accessibility, and performance |
| NeuralDeep candidates | Disabled and untrusted until item-level human review |
| RU regulated workflows | Conservative review gates; not legal advice |

Hooks reduce accidental misuse. They do not replace sandboxing, OS permissions, secret managers, legal review, or human approval.

## Source Intake Policy

```mermaid
flowchart TB
    A["Candidate source"] --> B["Identify provenance"]
    B --> C["Check license"]
    C --> D{"Allowed to reuse?"}
    D -- "No or unclear" --> E["Extract abstract pattern only"]
    D -- "Yes" --> F["Review dependency and security cost"]
    F --> G{"Project fit?"}
    G -- "No" --> E
    G -- "Yes" --> H["Copy-adapt-upgrade or metadata import"]
    E --> I["Record decision"]
    H --> I
    I --> J["Validator"]
    J --> K["Human review before enablement"]

    classDef risk fill:#fef2f2,stroke:#dc2626,color:#111827;
    classDef review fill:#fefce8,stroke:#ca8a04,color:#111827;
    classDef safe fill:#ecfdf5,stroke:#059669,color:#111827;
    class D,G review;
    class E risk;
    class H,I,J,K safe;
```

Allowed: pattern extraction, metadata, small project-fit adaptations after review.

Blocked: blind copying, unreviewed installs, prompt-leak text reuse, hidden-policy reconstruction, and enabling untrusted MCP/CLI tools.

## Documentation

| Topic | Link |
|---|---|
| Documentation index | [docs/README.md](docs/README.md) |
| Architecture | [docs/architecture.md](docs/architecture.md) |
| Security | [docs/security.md](docs/security.md) |
| Workflows | [docs/workflows.md](docs/workflows.md) |
| Profiles | [docs/profiles.md](docs/profiles.md) |
| RU and NeuralDeep | [docs/ru-and-neuraldeep.md](docs/ru-and-neuraldeep.md) |
| Risk model | [docs/risk-model.md](docs/risk-model.md) |
| Validation | [docs/validation.md](docs/validation.md) |
| Reproducible benchmark | [benchmarks/README.md](benchmarks/README.md) |
| Benchmark and selector v2 plan | [docs/benchmark-v2-plan.md](docs/benchmark-v2-plan.md) |

## Repository Layout

| Path | Contents |
|---|---|
| `AGENTS.md` | Compact Codex operating entrypoint |
| `code_review.md` | Review stance and issue-first review behavior |
| `.agent/` | Plans, rules, checkpoint reports, public/private boundary |
| `.codex/skills/` | Skill definitions and agent profiles |
| `.codex/srednoff-os/` | Version, source registry, watchlist, donor research |
| `docs/` | Public documentation portal |
| `profiles/` | Public profile metadata and sanitized overlay examples |
| `policies/` | RU and NeuralDeep policy gates |
| `bundles/` | Disabled RU domain bundle presets |
| `agents/` | Disabled RU specialist role lenses |
| `registry/neuraldeep/` | Disabled NeuralDeep candidate registry |
| `integrations/neuraldeep/` | Controlled metadata importer |
| `scripts/` | Install, sync, status, doctor, selector, routers, validators |
| `evals/` | Regression fixtures |
| `benchmarks/` | Isolated coding-agent benchmark, hidden oracles, regressions, and public summaries |
| `.github/workflows/ci.yml` | Cross-platform validation |

## What It Is Not

| Not promised | Reality |
|---|---|
| A stronger model | It is an operating layer around Codex behavior |
| Mathematical obedience | It improves routing, checks, and evidence but cannot guarantee model behavior |
| A secret manager | It detects likely leaks; secrets still belong in proper stores |
| Legal clearance | It records provenance and forces review; humans approve legal risk |
| A reason to load everything | The selector exists to keep context small |

## Best For

| User | Fit |
|---|---|
| Solo developer | Wants Codex to behave consistently across projects |
| Small team | Needs repeatable rules, quality gates, and contribution hygiene |
| UI/UX or 3D web builder | Needs source ranking before copying components or assets |
| SEO/PPC/growth operator | Needs research discipline and validation gates |
| Automation-heavy workflow owner | Needs hooks, sync scripts, evals, and templates |

## License

The public core is [MIT](LICENSE). Upstream items retain their recorded terms and attribution; see the [provenance lock](registry/UPSTREAM_SKILLS_LOCK.json).
