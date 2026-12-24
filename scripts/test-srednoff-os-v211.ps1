param(
    [string]$ProjectPath = "",
    [switch]$Json
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PackageRoot = (Resolve-Path -LiteralPath (Join-Path $ScriptDir "..")).Path
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
if (-not $ProjectPath -or $ProjectPath -eq "<project-path>") {
    $ProjectPath = $PackageRoot
}

function Resolve-LocalOrHomeScript {
    param([string]$Name)
    $Local = Join-Path $ScriptDir $Name
    if (Test-Path -LiteralPath $Local -PathType Leaf) { return $Local }
    return (Join-Path $CodexHome "scripts\$Name")
}

function Resolve-LocalOrHomeEval {
    param([string]$Name)
    $Local = Join-Path $PackageRoot "evals\$Name"
    if (Test-Path -LiteralPath $Local -PathType Leaf) { return $Local }
    return (Join-Path $CodexHome "evals\$Name")
}

$ModeRouter = Resolve-LocalOrHomeScript "srednoff-os-mode-router.ps1"
$DomainRouter = Resolve-LocalOrHomeScript "srednoff-os-domain-router.ps1"
$InventoryScript = Resolve-LocalOrHomeScript "srednoff-os-mcp-inventory.ps1"
$HookScript = Resolve-LocalOrHomeScript "srednoff-os-hook.ps1"
$ModeFixtures = Resolve-LocalOrHomeEval "srednoff-os-mode-fixtures.json"
$DomainFixtures = Resolve-LocalOrHomeEval "srednoff-os-domain-fixtures.json"

function Add-Result {
    param([string]$Id, [bool]$Passed, [string]$Detail)
    [pscustomobject]@{ id = $Id; passed = $Passed; detail = $Detail }
}

$Results = @()

$Modes = Get-Content -LiteralPath $ModeFixtures -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($Fixture in $Modes) {
    $Out = & $ModeRouter -Brief ([string]$Fixture.brief) -Json | ConvertFrom-Json
    $Results += Add-Result -Id ("mode:" + $Fixture.id) -Passed ($Out.mode -eq $Fixture.expectedMode) -Detail "expected=$($Fixture.expectedMode); actual=$($Out.mode)"
}

$Domains = Get-Content -LiteralPath $DomainFixtures -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($Fixture in $Domains) {
    $Out = & $DomainRouter -ProjectPath $ProjectPath -Brief ([string]$Fixture.brief) -Json | ConvertFrom-Json
    $Missing = @($Fixture.expectedDomains | Where-Object { $Out.domains -notcontains $_ })
    $Results += Add-Result -Id ("domain:" + $Fixture.id) -Passed ($Missing.Count -eq 0) -Detail "expected=$($Fixture.expectedDomains -join ','); actual=$($Out.domains -join ','); missing=$($Missing -join ',')"
}

# Exercise the inventory parser against a disposable, synthetic config.
$FixtureDir = Join-Path ([System.IO.Path]::GetTempPath()) ("srednoff-inventory-eval-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $FixtureDir | Out-Null
try {
    $ConfigPath = Join-Path $FixtureDir "config.toml"
    @'
[mcp_servers.magic]
command = "fixture-command"
[mcp_servers.magic.env]
FIXTURE = "placeholder"
'@ | Set-Content -LiteralPath $ConfigPath -Encoding UTF8
    $Inventory = & $InventoryScript -ConfigPath $ConfigPath -OutDir $FixtureDir -Json | ConvertFrom-Json
    $Servers = @($Inventory.items | Where-Object { $_.kind -eq "mcp_server" })
    $FalseEnvServers = @($Servers | Where-Object { $_.name -match '\.env$' })
    $Magic = @($Servers | Where-Object { $_.name -eq "magic" })
    $Results += Add-Result -Id "mcp:no-env-server" -Passed ($Servers.Count -eq 1 -and $FalseEnvServers.Count -eq 0) -Detail "synthetic_servers=$($Servers.Count); false_env_servers=$($FalseEnvServers.Count)"
    $Results += Add-Result -Id "mcp:magic-env" -Passed ($Magic.Count -eq 1 -and [bool]$Magic[0].has_env -and $Magic[0].command -eq "fixture-command") -Detail "synthetic_magic_count=$($Magic.Count); magic_has_env=$([bool]$Magic[0].has_env)"
} finally {
    Remove-Item -LiteralPath $FixtureDir -Recurse -Force
}

$HookFixtureDir = Join-Path ([System.IO.Path]::GetTempPath()) ("srednoff-hook-eval-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $HookFixtureDir | Out-Null
$PreviousCodexHome = $env:CODEX_HOME
$CurrentPowerShell = (Get-Process -Id $PID).Path
try {
    $env:CODEX_HOME = $HookFixtureDir
    $EvalCwd = $HookFixtureDir
    $DangerPayload = [ordered]@{
        cwd = $EvalCwd
        tool_name = "shell_command"
        tool_input = @{
            command = "git reset --" + "hard"
        }
    }
    $Danger = $DangerPayload | ConvertTo-Json -Compress -Depth 5
    $DangerOut = $Danger | & $CurrentPowerShell -NoProfile -File $HookScript -Mode PreToolUse | Out-String
    $Results += Add-Result -Id "hook:block-danger" -Passed ($DangerOut -match '"decision"\s*:\s*"block"' -and $DangerOut -match "git_reset_hard") -Detail (($DangerOut -replace "\s+", " ").Trim())

    $SafePayload = [ordered]@{
        cwd = $EvalCwd
        tool_name = "shell_command"
        tool_input = @{
            command = "Get-ChildItem"
        }
    }
    $Safe = $SafePayload | ConvertTo-Json -Compress -Depth 5
    $SafeOut = $Safe | & $CurrentPowerShell -NoProfile -File $HookScript -Mode PreToolUse | Out-String
    $Results += Add-Result -Id "hook:allow-safe" -Passed ($SafeOut -match "preflight passed") -Detail (($SafeOut -replace "\s+", " ").Trim())
} finally {
    $env:CODEX_HOME = $PreviousCodexHome
    Remove-Item -LiteralPath $HookFixtureDir -Recurse -Force
}

$Failed = @($Results | Where-Object { -not $_.passed })
$Summary = [ordered]@{
    name = "Srednoff OS v2.1.1 eval suite"
    version = "v2.1.1"
    total = @($Results).Count
    passed = @($Results | Where-Object { $_.passed }).Count
    failed = $Failed.Count
    results = @($Results)
}

if ($Json) {
    $Summary | ConvertTo-Json -Depth 8
} else {
    Write-Output "Srednoff OS v2.1.1 evals: passed=$($Summary.passed) failed=$($Summary.failed) total=$($Summary.total)"
    foreach ($Result in $Results) {
        $State = if ($Result.passed) { "ok" } else { "FAIL" }
        Write-Output "$State`t$($Result.id)`t$($Result.detail)"
    }
}

if ($Failed.Count -gt 0) { exit 1 }
