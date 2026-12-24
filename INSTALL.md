# Install the Srednoff.Agency Codex Engineering Pack

This independent toolkit does not install Codex itself. Install Codex using its official documentation first. You need Git and Python 3.12 (the tested version; the PowerShell installer invokes `python`). PowerShell is required for the PowerShell installer, Status, Doctor, and PowerShell-based routing tools. Bash supports installation and project initialization on Linux. Hosted CI covers Windows and Ubuntu, not full runtime compatibility on every OS.

## 1. Choose install or upgrade

For a fresh, unmanaged Codex home, clone the public distribution and check out the stable release:

```sh
git clone https://github.com/SREDNOFF/srednoff-codex-pack.git
cd srednoff-codex-pack
git checkout v2.3.0
```

The `main` branch may contain changes newer than this release. Review the scripts before running them. The installer writes managed files and creates backups where applicable. If you already have a managed installation, use the [conflict-preserving upgrade](RELEASE.md#upgrade), not the fresh installer. If you already have a managed project, use the project-upgrade procedure separately.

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

Replace the example project path before initializing. Review existing project instructions and use a clean test project first; initialization can replace differing managed paths after backup. If an execution-policy or managed-device restriction prevents a script from running, do not disable it; follow your administrator's approved procedure. Restart Codex or open a fresh session to refresh native skill discovery.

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
