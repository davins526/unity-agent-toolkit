# Unity Agent Toolkit — installer (Windows / PowerShell 5.1+)
#
# Copies the shared skill library, writes role profile fragments and MCP snippets,
# and verifies that the skills actually load. Never touches your model provider or keys.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts/install.ps1
#   powershell -ExecutionPolicy Bypass -File scripts/install.ps1 -SkillsDir D:\AI\Hermes\SharedSkills\Unity
#   powershell -ExecutionPolicy Bypass -File scripts/install.ps1 -HermesHome C:\tmp\hermes-test   # isolated test
#   powershell -ExecutionPolicy Bypass -File scripts/install.ps1 -Profiles technical-lead,developer,qa-engnr
#
# What it changes (only after making .bak backups):
#   <HermesHome>\profiles\<profile>\config.yaml   -> skills.external_dirs, mcp_servers.unity, platform_toolsets mcp-unity
#   <HermesHome>\profiles\<profile>\SOUL.md       -> role rules (existing content is kept, a marker block is appended)

param(
    [string[]]$Profiles = @('technical-lead', 'developer', 'qa-engnr'),
    [string]$SkillsDir = '',
    [string]$HermesHome = '',
    [string]$UnityProject = '',
    [switch]$SkipSkills,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
# allow -Profiles a,b,c (PowerShell -File passes it as one string)
$Profiles = @($Profiles | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$repo = Split-Path -Parent $PSScriptRoot
$utf8 = New-Object System.Text.UTF8Encoding($false)

function Info($m) { Write-Host "[toolkit] $m" -ForegroundColor Cyan }
function Warn($m) { Write-Host "[toolkit] $m" -ForegroundColor Yellow }

if (-not $HermesHome) {
    $HermesHome = if ($env:HERMES_HOME) { $env:HERMES_HOME } else { Join-Path $env:LOCALAPPDATA 'hermes' }
}
if (-not $SkillsDir) { $SkillsDir = Join-Path $HermesHome 'shared-skills\unity' }
if (-not $UnityProject) { $UnityProject = '' }

Info "repository : $repo"
Info "Hermes home: $HermesHome"
Info "skills dir : $SkillsDir"
Info "profiles   : $($Profiles -join ', ')"

# 1) skills ---------------------------------------------------------------
if (-not $SkipSkills) {
    if ($DryRun) { Info "would copy skills -> $SkillsDir" }
    else {
        New-Item -ItemType Directory -Force -Path $SkillsDir | Out-Null
        Copy-Item -Path (Join-Path $repo 'skills\*') -Destination $SkillsDir -Recurse -Force
        Info "skills copied to $SkillsDir"
    }
}

# 2) per-profile config + SOUL -------------------------------------------
$python = Get-Command python -ErrorAction SilentlyContinue
foreach ($p in $Profiles) {
    $pdir = Join-Path $HermesHome "profiles\$p"
    if (-not (Test-Path $pdir)) {
        Warn "profile '$p' not found at $pdir — create it first: hermes profile create $p"
        continue
    }
    $cfg = Join-Path $pdir 'config.yaml'
    $bak = "$cfg.bak." + (Get-Date -Format 'yyyyMMdd-HHmmss')
    if (-not $DryRun) { Copy-Item $cfg $bak -Force; Info "backup: $bak" }
    $args = @((Join-Path $repo 'scripts\patch_config.py'), '--config', $cfg, '--skills-dir', $SkillsDir, '--role', $p)
    if ($DryRun) { $args += '--dry-run' }
    if ($python) { & $python.Source @args }
    else { Warn 'python not found in PATH — merge profiles/<role>/config.fragment.yaml by hand' }

    $soul = Join-Path $pdir 'SOUL.md'
    $soulTpl = Join-Path $repo "profiles\$p\SOUL.md"
    if ((Test-Path $soulTpl) -and -not $DryRun) {
        $existing = if (Test-Path $soul) { Get-Content $soul -Raw } else { '' }
        if ($existing -notmatch '<!-- unity-agent-toolkit:rules -->') {
            $block = "`n<!-- unity-agent-toolkit:rules -->`n" + (Get-Content $soulTpl -Raw) + "`n<!-- /unity-agent-toolkit:rules -->`n"
            [System.IO.File]::WriteAllText($soul, ($existing + $block), $utf8)
            Info "SOUL.md rules appended for $p"
        } else { Info "SOUL.md rules already present for $p" }
    }
}

# 3) Unity MCP fetch + verify --------------------------------------------
$uvx = Join-Path $HermesHome 'tools\uv-0.13.5-win32-x64\uvx.exe'
if (-not (Test-Path $uvx)) { $uvx = (Get-ChildItem (Join-Path $HermesHome 'tools') -Recurse -Filter uvx.exe -ErrorAction SilentlyContinue | Select-Object -First 1).FullName }
if ($uvx) { Info "uvx: $uvx (put this into mcp_servers.unity.command)" } else { Warn 'uvx.exe not found — install Hermes toolchain or set command manually' }

Info 'verifying skills…'
if ($python) { & $python.Source (Join-Path $repo 'scripts\verify_skills.py') --skills-dir $SkillsDir }

Info 'done. Next:'
Write-Host '  1) put your model into the profile: hermes -p <profile> model'
Write-Host '  2) start the Unity bridge: Window -> MCP for Unity -> Start Server'
Write-Host '  3) new session so mcp-unity is registered: /new (or restart the gateway)'
Write-Host '  4) acceptance: python scripts\unity_mcp_accept.py'
if ($UnityProject) { Write-Host "  5) project: $UnityProject" }
