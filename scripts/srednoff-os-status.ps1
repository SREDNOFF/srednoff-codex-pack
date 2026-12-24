param(
    [string]$ProjectPath = ".",
    [switch]$Json
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PackageRootPath = Resolve-Path -LiteralPath (Join-Path $ScriptDir "..") -ErrorAction SilentlyContinue
$PackageRoot = if ($PackageRootPath) { $PackageRootPath.Path } else { "" }
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }

function Resolve-LocalOrHome {
    param(
        [string]$LocalRelative,
        [string]$HomeRelative,
        [string]$PathType = "Any"
    )
    $Local = if ($PackageRoot) { Join-Path $PackageRoot $LocalRelative } else { "" }
    $HomePath = Join-Path $CodexHome $HomeRelative
    if ($Local) {
        if ($PathType -eq "Container" -and (Test-Path -LiteralPath $Local -PathType Container)) { return $Local }
        if ($PathType -eq "Leaf" -and (Test-Path -LiteralPath $Local -PathType Leaf)) { return $Local }
        if ($PathType -eq "Any" -and (Test-Path -LiteralPath $Local)) { return $Local }
    }
    return $HomePath
}

function Test-DistributionTemplate {
    param([string]$Root)
    if (-not $Root) { return $false }
    $ManifestPath = Join-Path $Root ".srednoff-package.json"
    if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { return $false }
    try {
        $Manifest = Get-Content -LiteralPath $ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($Manifest.schema_version -ne 1 -or $Manifest.kind -ne "srednoff-os-distribution") { return $false }
    } catch { return $false }
    foreach ($RelativePath in @("AGENTS.md", "scripts/init-codex-project.ps1", "scripts/init-codex-project.sh", "scripts/skill_catalog.py", "scripts/init_project_files.py", ".codex/skills/quality-cost-skill-kernel/references/core-3000-capabilities.json")) {
        if (-not (Test-Path -LiteralPath (Join-Path $Root $RelativePath) -PathType Leaf)) { return $false }
    }
    return $true
}

$TemplateAvailable = (Test-DistributionTemplate -Root $PackageRoot) -or (Test-DistributionTemplate -Root (Join-Path $CodexHome "templates/codex-md-os"))
$SkillRoot = Resolve-LocalOrHome ".codex\skills" "skills" "Container"
$KernelRoot = Join-Path $SkillRoot "quality-cost-skill-kernel"
$KernelCatalog = Join-Path $KernelRoot "references\core-3000-capabilities.json"
$ExpectedKernelRecords = 4500
$Selector = Resolve-LocalOrHome "scripts\select-quality-cost-capabilities.ps1" "scripts\select-quality-cost-capabilities.ps1" "Leaf"
$SkillIndex = Resolve-LocalOrHome ".codex\skill-index.json" "skill-index.json" "Leaf"
$GlobalAgents = Resolve-LocalOrHome "AGENTS.md" "AGENTS.md" "Leaf"
$VersionFile = Resolve-LocalOrHome ".codex\srednoff-os\version.json" "srednoff-os\version.json" "Leaf"
$HooksJson = Join-Path $CodexHome "hooks.json"
$Doctor = Resolve-LocalOrHome "scripts\srednoff-os-doctor.ps1" "scripts\srednoff-os-doctor.ps1" "Leaf"

function Test-TextContains {
    param([string]$Path, [string]$Pattern)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    $Text = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
    return ($Text -match [regex]::Escape($Pattern))
}

function Count-JsonArray {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return 0 }
    $Data = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    return $Data.Count
}

function Get-SrednoffVersion {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return "unknown" }
    try {
        $Data = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($Data.version) { return [string]$Data.version }
    } catch {
        return "unknown"
    }
    return "unknown"
}

function Get-SrednoffHookConfiguration {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return "NOT_CONFIGURED" }
    try {
        $Config = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch {
        return "INVALID_CONFIG"
    }
    foreach ($Event in @("SessionStart", "UserPromptSubmit", "PreToolUse")) {
        $Entry = @($Config.hooks.$Event | ForEach-Object { $_.hooks } | Where-Object {
            $_.type -eq "command" -and
            $_.command -match 'srednoff-os-hook\.ps1\b' -and
            $_.command -match ("-Mode\s+" + [regex]::Escape($Event) + "\b")
        })
        if ($Entry.Count -eq 0) { return "INCOMPLETE_CONFIG" }
    }
    return "CONFIGURED"
}

$ResolvedProject = (Resolve-Path -LiteralPath $ProjectPath -ErrorAction SilentlyContinue)
$ProjectRoot = if ($ResolvedProject) { $ResolvedProject.Path } else { $ProjectPath }
$ProjectAgents = Join-Path $ProjectRoot "AGENTS.md"
$ProjectKernel = Join-Path $ProjectRoot ".codex\skills\quality-cost-skill-kernel\references\core-3000-capabilities.json"

$KernelCount = Count-JsonArray -Path $KernelCatalog
$SkillIndexCount = Count-JsonArray -Path $SkillIndex
if ($SkillIndexCount -eq 0 -and (Test-Path -LiteralPath $SkillRoot -PathType Container)) {
    $SkillIndexCount = @(Get-ChildItem -LiteralPath $SkillRoot -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName "SKILL.md") }).Count
}
$ProjectKernelCount = Count-JsonArray -Path $ProjectKernel
$Version = Get-SrednoffVersion -Path $VersionFile
$HookConfiguration = Get-SrednoffHookConfiguration -Path $HooksJson

$Checks = [ordered]@{
    GlobalAgents = (Test-Path -LiteralPath $GlobalAgents -PathType Leaf)
    GlobalNamed = (Test-TextContains -Path $GlobalAgents -Pattern "Srednoff OS")
    VersionManifest = ($Version -in @("v2.3.0", "v2.2.0", "v2.1.2"))
    Hooks = ($HookConfiguration -eq "CONFIGURED")
    Doctor = (Test-Path -LiteralPath $Doctor -PathType Leaf)
    Template = $TemplateAvailable
    Kernel = ($KernelCount -eq $ExpectedKernelRecords)
    Selector = (Test-Path -LiteralPath $Selector -PathType Leaf)
    SkillIndex = ($SkillIndexCount -gt 0)
    ProjectAgents = (Test-Path -LiteralPath $ProjectAgents -PathType Leaf)
    ProjectNamed = (Test-TextContains -Path $ProjectAgents -Pattern "Srednoff OS")
    ProjectKernel = ($ProjectKernelCount -eq $ExpectedKernelRecords)
}

$Failed = @($Checks.GetEnumerator() | Where-Object { -not $_.Value } | ForEach-Object { $_.Key })
$Status = if ($Failed.Count -eq 0) { "OK" } else { "WARN" }
$PackageFailed = @($Failed | Where-Object { $_ -ne "Hooks" -and $_ -notlike "Project*" })
$PackageStatus = if ($PackageFailed.Count -eq 0) { "OK" } else { "WARN" }
$ProjectFailed = @($Failed | Where-Object { $_ -like "Project*" })
$ProjectStatus = if ($ProjectFailed.Count -eq 0) { "OK" } else { "SYNC_NEEDED" }

$Result = [ordered]@{
    name = "Srednoff OS"
    version = $Version
    status = $Status
    package_status = $PackageStatus
    project_status = $ProjectStatus
    hook_configuration = $HookConfiguration
    hook_trust = "NOT_VERIFIED"
    project = $ProjectRoot
    kernel_records = $KernelCount
    project_kernel_records = $ProjectKernelCount
    skill_index_entries = $SkillIndexCount
    failed_checks = $Failed
    checks = $Checks
}

if ($Json) {
    $Result | ConvertTo-Json -Depth 5
    exit 0
}

$FailedText = if ($Failed.Count -gt 0) { " | failed=" + ($Failed -join ",") } else { "" }
Write-Output "Srednoff.Agency Codex Engineering Pack (Srednoff OS) $Version loaded: $Status | package=$PackageStatus | project=$ProjectStatus | hooks=$HookConfiguration | hook_trust=NOT_VERIFIED | skills=$SkillIndexCount | kernel=$KernelCount | selector=$($Checks.Selector)$FailedText"
