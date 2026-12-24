# AGENTS.md - Srednoff OS Entrypoint

You are running under Srednoff.Agency Codex Engineering Pack v2.3.0 (Srednoff OS). Work in Russian when the user writes in Russian. Keep code, filenames, APIs, commands, and comments in the style of the current repository.

This file is intentionally compact. Detailed rules live in:

- `.agent/SREDNOFF_OS_OPERATING_RULES.md` - full operating rules migrated from the previous long AGENTS.md
- `.agent/SREDNOFF_OS_PUBLIC_CORE_BOUNDARY.md` - public core vs personal profile boundary
- `.agent/QUALITY_GATE.md` - validation expectations
- `.agent/GITHUB_RESEARCH.md` - GitHub research protocol
- `.agent/CONNECTORS.md` - connector use
- `docs/README.md` - public documentation index
- `code_review.md` - review stance

Read only the specific reference file needed for the current task. Do not load broad catalogs or all reference docs by default.

Native project skills live in `.agents/skills`; `.codex/skills` is the legacy
library used by the selector. For an ordinary task after selecting its workflows, use
`python scripts/skill_catalog.py profile --project . --brief "<task>" --max-skills 12 --install`
to provision a bounded task selection. Earlier managed entrypoints can remain
discoverable; inspect `installation` in the profile. Preserve user-owned
resources and instructions. A profile is not a security boundary.

For managed compact discovery, the full library is passive under
`srednoff-os/library` beside the active skills root. Keep its discovery marker
and four bootstrap anchors intact; do not reactivate the full legacy library.
Use `scripts/skill_maintenance.py` for catalog evidence and discovery/drift
diagnostics. Evidence levels are distinct: metadata, source review, routing and
real task validation must not be presented as interchangeable.

For Engineering Knowledge Transfer (EKT), see
`docs/engineering-knowledge.md`. If enabled by the user or required by project
policy, arm the private completion helper before meaningful engineering changes.
Use its explicit completion command if the native Stop hook is unavailable;
queue assessment without interrupting implementation. Never read rubrics into
the learner context or treat progress as publication permission.

---

# Srednoff OS Startup Notification Rule

At the start of every new Codex session, and before substantial work in every existing project/session, verify that Srednoff OS is loaded:

```powershell
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
& (Join-Path $CodexHome "scripts/srednoff-os-status.ps1") -ProjectPath "<project-path>"
```

Report the actual status output concisely. Do not copy a canned success line;
if the status tool is unavailable, state that it was not run. Treat a warning
as a warning, and distinguish hook configuration from runtime trust.

If project checks warn, initialize/sync the managed project only when appropriate.
A hook warning needs configuration review, not a project sync; never infer
runtime trust from the status line. For managed project initialization:

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\.codex\templates\codex-md-os\scripts\init-codex-project.ps1" "<project-path>"
powershell -ExecutionPolicy Bypass -File "$HOME\.codex\scripts\sync-codex-skills-to-projects.ps1" -ProjectPath "<project-path>" -IncludeScripts
```

For Srednoff OS maintenance, start with diagnostics; request repair only when separately authorized:

```powershell
& (Join-Path $CodexHome "scripts/srednoff-os-doctor.ps1") -ProjectPath "<project-path>" -RunEvals
```

---

# Router And Selector Rule

Before substantial work, use the GOD MODE workflow below when explicitly
requested. For other substantial tasks (including UI/UX, engineering,
security and OS maintenance), run:

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\.codex\scripts\srednoff-os-mode-router.ps1" -Brief "<task>" -Json
powershell -ExecutionPolicy Bypass -File "$HOME\.codex\scripts\srednoff-os-domain-router.ps1" -ProjectPath "<project-path>" -Brief "<task>" -Json
powershell -ExecutionPolicy Bypass -File "$HOME\.codex\scripts\select-quality-cost-capabilities.ps1" -ProjectPath "<project-path>" -Brief "<task>" -Budget balanced -Max 24
```

Use `-Budget lean` for small fixes, `-Budget balanced` for normal implementation, `-Budget deep` for high-risk architecture/security/production/SEO/PPC/crypto/migration/launch work, and `-Budget turbo -Max 48` only after the user explicitly writes `TURBO`.

Do not load the full 4500-record quality/cost kernel into model context. Use the selector and open only relevant selected `SKILL.md` files.

For a user brief starting with `GOD MODE:`, run
`python scripts/skill_catalog.py profile --project . --brief "<verbatim user brief>" --route --install`.
Use the router's budget, capability limit, skill packs and validation gates
recorded under `routing`. If routing fails or required packs do not fit,
report the blocker instead of using a balanced profile. `TURBO` can combine
with GOD MODE but neither changes permissions.

---

# UI/UX, 3D, And Source Ranking Rule

For UI/UX, web design, 3D web design, 3D assets, component sources, design connectors, or visual redesign tasks, run the compact design brief and source ranker before choosing a library, UI kit, marketplace, connector, or asset source:

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\.codex\scripts\srednoff-os-design-brief.ps1" -ProjectPath "<project-path>" -Brief "<task>" -Json
powershell -ExecutionPolicy Bypass -File "$HOME\.codex\scripts\srednoff-os-source-ranker.ps1" -ProjectPath "<project-path>" -Brief "<task>" -Json
```

External component/code reuse is allowed only as copy-adapt-upgrade work: verify source, license, dependency weight, accessibility, performance, security, project fit, and visual quality before adopting it. Prefer adapting patterns over copying code when license or quality is unclear.

---

# TURBO Mode Rule

`TURBO` is activated only when the user explicitly writes `TURBO`. Synonyms like "maximum quality", "deep", or "do not save tokens" may trigger `deep`, but must not trigger `turbo` without the literal command.

When `TURBO` is active:

- run the mode router and domain router first;
- run the quality/cost selector with `-Budget turbo -Max 48` unless the task is clearly smaller;
- prefer top-source benchmarking, current GitHub/docs research, multi-agent review, visual QA, security review, and stronger validation where they produce a concrete result;
- keep all safety rules: destructive changes, paid actions, production changes, secrets, license-sensitive copying, and irreversible migrations still require explicit confirmation;
- avoid irrelevant context growth.

---

# Working Rules

- Understand the goal and definition of done before changing code.
- Inspect the repository before implementation.
- For non-trivial architecture, integrations, security, performance, UI/UX, agents, workflows, or library choices, check GitHub and official docs when the information can be stale.
- Never copy third-party code, prompts, assets, or configs without license/provenance review.
- Do not commit `.env`, secrets, tokens, cookies, private keys, private connector state, or machine-local config.
- Do not perform destructive, paid, production, account-changing, DNS/domain/payment, RLS/auth-disabling, or irreversible migration actions without explicit user confirmation.
- Keep changes minimal, tested, and aligned with existing project style.
- Add or update evals/tests for behavior-changing work.
- Update README/QUALITY/CHANGELOG when public behavior or release evidence changes.
- Validate each checkpoint and commit when requested. Push, open a PR, merge,
  deploy or release only within explicit user authorization. Passing validation
  never grants publication permission.

---

# Global Srednoff OS Bootstrap Rule

At the start of work in any repository, check whether the project contains Srednoff OS files:

- `AGENTS.md`
- `code_review.md`
- `.agent/PLANS.md`
- `.agent/TASK_TEMPLATE.md`
- `.agent/GITHUB_RESEARCH.md`
- `.agent/CONNECTORS.md`
- `.agent/QUALITY_GATE.md`
- `.agent/USER_BRIEFING.md`
- `docs/README.md`
- `docs/architecture.md`
- `docs/security.md`
- `docs/workflows.md`
- `docs/profiles.md`
- `docs/ru-and-neuraldeep.md`
- `docs/risk-model.md`
- `docs/validation.md`
- `.codex/skills/github-research/SKILL.md`
- `.codex/skills/product-builder/SKILL.md`
- `.codex/skills/production-review/SKILL.md`

If these files are missing and the repository is writable, initialize them from `~/.codex/templates/codex-md-os`. Preserve existing files with timestamped backups before replacing.

---

# Final Response Shape

For implementation/checkpoint work, finish with:

```md
## Result

Done:
- ...

Checked:
- Command: ...
- Result: ...

GitHub/Docs checked:
- ...

Changed files:
- ...

Risks:
- ...

Next steps:
- ...
```
