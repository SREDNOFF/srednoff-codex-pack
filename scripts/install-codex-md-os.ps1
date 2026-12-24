param([switch]$ReplacePersonalInstructions, [switch]$LegacyDiscovery)
$ErrorActionPreference = "Stop"

$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PackageRoot = (Resolve-Path (Join-Path $ScriptDir "..")).Path
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$TemplateDir = Join-Path $CodexHome "templates\codex-md-os"
if ((Test-Path -LiteralPath (Join-Path $CodexHome "srednoff-os\discovery-profile.json")) -or (Test-Path -LiteralPath (Join-Path $CodexHome "srednoff-os\version.json"))) {
    throw "Existing managed discovery profile found. Use update_installed_library.py with the previous public package; the fresh installer will not overwrite it."
}

function Backup-Path {
    param([Parameter(Mandatory=$true)][string]$Path)

    if (Test-Path -LiteralPath $Path) {
        $Backup = "$Path.bak.$Timestamp"
        Copy-Item -LiteralPath $Path -Destination $Backup -Recurse -Force
        Write-Output "backup: $Path -> $Backup"
    }
}

function Copy-TemplateItem {
    param([Parameter(Mandatory=$true)][string]$RelativePath)

    $Source = Join-Path $PackageRoot $RelativePath
    $Destination = Join-Path $TemplateDir $RelativePath

    if (-not (Test-Path -LiteralPath $Source)) {
        Write-Output "skip missing source: $Source"
        return
    }

    $Parent = Split-Path -Parent $Destination
    New-Item -ItemType Directory -Force -Path $Parent | Out-Null
    Backup-Path -Path $Destination
    Copy-Item -LiteralPath $Source -Destination $Parent -Recurse -Force
    Write-Output "installed template: $RelativePath"
}

function Copy-DirectoryContents {
    param(
        [Parameter(Mandatory=$true)][string]$Source,
        [Parameter(Mandatory=$true)][string]$Destination,
        [Parameter(Mandatory=$true)][string]$Label
    )

    if (-not (Test-Path -LiteralPath $Source -PathType Container)) {
        Write-Output "skip missing source: $Source"
        return
    }

    Backup-Path -Path $Destination
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    Get-ChildItem -LiteralPath $Source -Force | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $Destination -Recurse -Force
    }
    Write-Output "installed global: $Label -> $Destination"
}

& python -B (Join-Path $PackageRoot "scripts\preflight_global_install.py") --package $PackageRoot --home $CodexHome
if ($LASTEXITCODE -ne 0) { throw "Fresh global installation preflight failed." }

New-Item -ItemType Directory -Force -Path $CodexHome, $TemplateDir | Out-Null

Copy-TemplateItem "AGENTS.md"
Copy-TemplateItem ".srednoff-package.json"
Copy-TemplateItem "code_review.md"
Copy-TemplateItem ".agent"
Copy-TemplateItem ".codex\skills"
Copy-TemplateItem ".codex\skill-index.json"
Copy-TemplateItem ".codex\srednoff-os"
Copy-TemplateItem "evals"
Copy-TemplateItem "profiles"
Copy-TemplateItem "policies"
Copy-TemplateItem "registry"
Copy-TemplateItem "integrations"
Copy-TemplateItem "bundles"
Copy-TemplateItem "agents"
Copy-TemplateItem "docs"
Copy-TemplateItem "scripts"

Copy-DirectoryContents -Source (Join-Path $PackageRoot ".codex\skills") -Destination (Join-Path $CodexHome "skills") -Label "skills"
Copy-DirectoryContents -Source (Join-Path $PackageRoot ".codex\srednoff-os") -Destination (Join-Path $CodexHome "srednoff-os") -Label "srednoff-os"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "scripts") -Destination (Join-Path $CodexHome "scripts") -Label "scripts"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "evals") -Destination (Join-Path $CodexHome "evals") -Label "evals"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "profiles") -Destination (Join-Path $CodexHome "profiles") -Label "profiles"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "policies") -Destination (Join-Path $CodexHome "policies") -Label "policies"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "registry") -Destination (Join-Path $CodexHome "registry") -Label "registry"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "integrations") -Destination (Join-Path $CodexHome "integrations") -Label "integrations"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "bundles") -Destination (Join-Path $CodexHome "bundles") -Label "bundles"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "agents") -Destination (Join-Path $CodexHome "agents") -Label "agents"
Copy-DirectoryContents -Source (Join-Path $PackageRoot "docs") -Destination (Join-Path $CodexHome "docs") -Label "docs"

$GlobalAgents = Join-Path $CodexHome "AGENTS.md"
if (-not (Test-Path -LiteralPath $GlobalAgents) -or $ReplacePersonalInstructions) {
    Backup-Path -Path $GlobalAgents
    Copy-Item -LiteralPath (Join-Path $PackageRoot "AGENTS.md") -Destination $GlobalAgents -Force
} elseif ((Get-Content -LiteralPath $GlobalAgents -Raw -Encoding UTF8) -notmatch 'Srednoff OS') {
    Backup-Path -Path $GlobalAgents
    Add-Content -LiteralPath $GlobalAgents -Encoding UTF8 -Value ("`n# Srednoff OS Managed Entrypoint`nBefore substantial work, read `"" + (Join-Path $TemplateDir "AGENTS.md") + "`" for Srednoff OS routing and maintenance. Preserve existing personal instructions.`n")
}
Write-Output "installed global: $GlobalAgents"

$GlobalCodeReview = Join-Path $CodexHome "code_review.md"
$LocalCodeReview = Join-Path $PackageRoot "code_review.md"
if ((Test-Path -LiteralPath $LocalCodeReview) -and (-not (Test-Path -LiteralPath $GlobalCodeReview) -or $ReplacePersonalInstructions)) {
    Backup-Path -Path $GlobalCodeReview
    Copy-Item -LiteralPath $LocalCodeReview -Destination $GlobalCodeReview -Force
    Write-Output "installed global: $GlobalCodeReview"
}

Backup-Path -Path (Join-Path $CodexHome "skill-index.json")
$SkillIndexScript = Join-Path $PackageRoot "scripts\generate-skill-index.ps1"
if (Test-Path -LiteralPath $SkillIndexScript -PathType Leaf) {
    & $SkillIndexScript -SkillsRoot (Join-Path $CodexHome "skills") -OutputPath (Join-Path $CodexHome "skill-index.json") | Out-Host
}

Write-Output ""
if (-not $LegacyDiscovery) {
    & python -B (Join-Path $PackageRoot "scripts\compact_skill_discovery.py") --package $PackageRoot --previous-package $PackageRoot --active-root (Join-Path $CodexHome "skills") --apply
    if ($LASTEXITCODE -ne 0) { throw "Fresh compact discovery setup failed." }
}

Write-Output "Srednoff.Agency Codex Engineering Pack (Srednoff OS) v2.3.0 installed."
Write-Output ""
Write-Output "Add it to a project:"
Write-Output "  & `"$TemplateDir\scripts\init-codex-project.ps1`" C:\path\to\project"
Write-Output ""
Write-Output "Optional bash-compatible command:"
Write-Output "  $TemplateDir/scripts/init-codex-project.sh /path/to/project"
