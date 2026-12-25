# Install the Srednoff.Agency Codex Engineering Pack

This independent toolkit does not install Codex itself. Install Codex using its official documentation first. You need Git and Python 3.12 (the tested version; the PowerShell installer invokes `python`). PowerShell is required for the PowerShell installer, Status, Doctor, and PowerShell-based routing tools. Bash supports installation and project initialization on Linux. Hosted CI covers Windows and Ubuntu, not full runtime compatibility on every OS.

## 1. Choose install or upgrade

For a fresh, unmanaged Codex home, clone the public distribution and check out the stable release:

```sh
git clone https://github.com/SREDNOFF/srednoff-codex-pack.git
cd srednoff-codex-pack
git checkout v2.3.0
```

Follow the documentation from the checked-out tag for stable installation; `main` contains unreleased installer, diagnostics, and CI improvements not present in the stable archive. Review the scripts before running them. The installer writes managed files and creates backups where applicable. The development-branch fresh installer checks for conflicting existing files before copying; resolve reported conflicts instead of overwriting personal workflows. Bash legacy discovery also generates the skill index with Python. If you already have a managed installation, use the [conflict-preserving upgrade](RELEASE.md#upgrade), not the fresh installer. If you already have a managed project, use the project-upgrade procedure separately.

## 2. Install and initialize a project

Windows (PowerShell, from the package checkout):

```powershell
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$Project = 'C:\path\to\project'
& '.\scripts\install-codex-md-os.ps1'
& (Join-Path $CodexHome 'templates\codex-md-os\scripts\init-codex-project.ps1') $Project
```

Linux (Bash, from the package checkout):

```bash
codex_home="${CODEX_HOME:-$HOME/.codex}"
project="/path/to/project"
bash scripts/install-codex-md-os.sh
bash "$codex_home/templates/codex-md-os/scripts/init-codex-project.sh" "$project"
```

Replace the example project path before initializing. Review existing project instructions and use a clean test project first. Development-branch initialization preserves existing instructions; incompatible template paths fail before copying; reruns with compatible template files, a matching discovery index and a confirmed discovery mode make no changes; incomplete, inconsistent or unconfirmed state is reported instead of silently repaired. An initial project with pre-existing legacy skills may have a valid index but no recorded compact discovery mode; a later default initializer can report `discovery mode is unconfirmed`. Review the actual installation state and use the documented project-upgrade procedure rather than inventing a marker. Existing native `.agents/skills` are left untouched. Use the reviewed updater or explicit profile command for changes; older release tags have their own initialization semantics. If an execution-policy or managed-device restriction prevents a script from running, do not disable it; follow your administrator's approved procedure. Restart Codex or open a fresh session to refresh native skill discovery.

## 3. Verify without repair

Windows (same PowerShell session):

```powershell
& (Join-Path $CodexHome 'scripts\srednoff-os-status.ps1') -ProjectPath $Project
& (Join-Path $CodexHome 'scripts\srednoff-os-doctor.ps1') -ProjectPath $Project
```

Linux (same Bash session, with PowerShell 7 installed):

```bash
pwsh -NoProfile -File "$codex_home/scripts/srednoff-os-status.ps1" -ProjectPath "$project"
pwsh -NoProfile -File "$codex_home/scripts/srednoff-os-doctor.ps1" -ProjectPath "$project"
```

These diagnostics omit the optional repair flag. Read the actual findings: a fresh installation can have `package=OK`, `project=OK`, `hooks=NOT_CONFIGURED`, and `hook_trust=NOT_VERIFIED`. A warning is not a pass and an installed hook is not necessarily trusted. Review [validation and evidence](docs/validation.md) before running the full release checks or making any repair.

## 4. Optional hooks

The installer does not enable or trust hooks. Review [hooks.example.json](hooks.example.json) and the [security documentation](docs/security.md). If you choose to enable hooks, back up your existing hook/configuration files and merge only the intended groups into your existing configuration using the actual absolute installed script paths. Never replace an existing `hooks.json` with the example. Follow Codex's own review and trust process for each handler. The Engineering Knowledge Transfer Stop group is separately opt-in. The pack does not grant tool permissions or modify Codex's approval policy.

Do not commit private Codex configuration, hook state, `.env`, connector keys, credentials, or local task-profile artifacts.

## Troubleshooting

| Symptom | What it means | Next step |
|---|---|---|
| `package=WARN` | A package check did not pass | Rerun Status with `-Json` and inspect `failed_checks`; use Doctor without repair. |
| `project=SYNC_NEEDED` | A project readiness check did not pass | Verify the project path and its existing instructions. For an existing managed project, use the [project upgrade procedure](RELEASE.md#upgrade); do not blindly reinitialize. |
| `hooks=NOT_CONFIGURED` / `INCOMPLETE_CONFIG` | Optional package hook entries are absent or incomplete | Start without hooks, or review [optional setup](#4-optional-hooks). Do not overwrite existing configuration. |
| `hook_trust=NOT_VERIFIED` | Status does not check Codex runtime trust | Review the handler in Codex itself; never infer trust from configuration. |
| PowerShell is unavailable | PowerShell-based tools cannot run | Use an approved installation of PowerShell for Status, Doctor and routed profiles, or report these tools unavailable. Bash install alone is not full verification. |
| Profile reports omitted routed packs | The selected workflow is incomplete even if exit code is zero | Inspect `omitted_routed_packs`; do not silently substitute a different workflow. |

Status is informational (its process exit code is not an all-checks-passed gate). Doctor exits nonzero when it reports FAIL, but WARN can still exit zero. Read the actual findings. See [validation evidence](docs/validation.md).
