param(
    [string]$ProjectPath = ".",
    [string]$Brief = "",
    [ValidateRange(1, 48)]
    [int]$MaxSkills = 12,
    [switch]$SkipNativeSkills,
    [switch]$LegacyDiscovery
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LocalPackageRoot = (Resolve-Path (Join-Path $ScriptDir "..")).Path
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$GlobalTemplateDir = Join-Path $CodexHome "templates\codex-md-os"
$LocalTemplateReady = (Test-Path -LiteralPath (Join-Path $LocalPackageRoot ".srednoff-package.json") -PathType Leaf) -and (Test-Path -LiteralPath (Join-Path $LocalPackageRoot ".codex\skills") -PathType Container)
$TemplateDir = if ($LocalTemplateReady) { $LocalPackageRoot } elseif (Test-Path -LiteralPath (Join-Path $GlobalTemplateDir ".srednoff-package.json")) { $GlobalTemplateDir } else { throw "Clean Srednoff OS distribution template not found; use the distribution's init script or install/update the global template." }

New-Item -ItemType Directory -Force -Path $ProjectPath | Out-Null
$TargetDir = (Resolve-Path $ProjectPath).Path
$ProjectDir = $TargetDir

try {
    $GitRootRaw = git -C $TargetDir rev-parse --show-toplevel 2>$null
    if ($LASTEXITCODE -eq 0 -and $GitRootRaw) {
        $GitRoot = (Resolve-Path $GitRootRaw).Path
        $HomeDir = (Resolve-Path $HOME).Path
        if ($GitRoot -eq $HomeDir -or $GitRoot -match '^[A-Za-z]:\\?$') {
            Write-Output "warning: git root resolved to $GitRoot; using requested directory $TargetDir instead"
        } else {
            $ProjectDir = $GitRoot
        }
    }
} catch {
    $ProjectDir = $TargetDir
}

$FreshSkillLibrary = -not (Test-Path -LiteralPath (Join-Path $ProjectDir ".codex\skills") -PathType Container)
$ExistingNativeSkills = Test-Path -LiteralPath (Join-Path $ProjectDir ".agents\skills")
$FileInitScript = Join-Path $TemplateDir "scripts\init_project_files.py"
$FileInitArgs = @("--package", $TemplateDir, "--project", $ProjectDir, "--apply")
if ($LegacyDiscovery) { $FileInitArgs += "--legacy-discovery" }
& python $FileInitScript @FileInitArgs
if ($LASTEXITCODE -eq 10) { exit 0 }
if ($LASTEXITCODE -ne 0) { throw "Project initialization preflight failed; existing files were preserved." }

$ProjectSkillsRoot = Join-Path $ProjectDir ".codex\skills"
$ProjectSkillIndex = Join-Path $ProjectDir ".codex\skill-index.json"
$ProfileScript = Join-Path $TemplateDir "scripts\skill_catalog.py"
& python $ProfileScript index --skills-root $ProjectSkillsRoot --relative-base $ProjectDir --output $ProjectSkillIndex
if ($LASTEXITCODE -ne 0) { throw "Skill index generation failed." }

if ($SkipNativeSkills -or $ExistingNativeSkills) {
    Write-Output "Native skills kept unchanged. Use the explicit profile command to install selected skills."
} else {
    & python $ProfileScript profile --skills-root (Join-Path $TemplateDir ".codex\skills") --project $ProjectDir "--brief=$Brief" --max-skills $MaxSkills --install
    if ($LASTEXITCODE -ne 0) { throw "Native skill deployment failed; user files were preserved." }
}

if ($FreshSkillLibrary -and -not $LegacyDiscovery) {
    & python (Join-Path $TemplateDir "scripts\compact_skill_discovery.py") --package $TemplateDir --previous-package $TemplateDir --active-root $ProjectSkillsRoot --apply
    if ($LASTEXITCODE -ne 0) { throw "Fresh compact discovery setup failed; no manifests were deleted." }
}

Write-Output ""
Write-Output "Srednoff OS initialized in:"
Write-Output "  $ProjectDir"

$StatusScript = Join-Path $CodexHome "scripts\srednoff-os-status.ps1"
if (Test-Path -LiteralPath $StatusScript) {
    & $StatusScript -ProjectPath $ProjectDir
}
