# Fetch the Unity Technologies skills from their original repository.
#
# Those skills are published under the Unity Companion License, which ties distribution to
# Unity-dependent projects — so this repository does not vendor them. This script installs them
# from the upstream source into the shared skill library.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts/fetch_unity_skills.ps1
#   powershell -ExecutionPolicy Bypass -File scripts/fetch_unity_skills.ps1 -SkillsDir D:\AI\Hermes\SharedSkills\Unity

param(
    [string]$SkillsDir = '',
    [string]$Repo = 'https://github.com/Unity-Technologies/skills'
)

$ErrorActionPreference = 'Stop'
if (-not $SkillsDir) {
    $home_ = if ($env:HERMES_HOME) { $env:HERMES_HOME } else { Join-Path $env:LOCALAPPDATA 'hermes' }
    $SkillsDir = Join-Path $home_ 'shared-skills\unity'
}
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("unity-skills-" + [guid]::NewGuid().ToString('N'))
Write-Host "[toolkit] cloning $Repo"
git clone --depth 1 $Repo $tmp
$dest = Join-Path $SkillsDir 'third_party\unity-technologies'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Path (Join-Path $tmp 'skills\*') -Destination $dest -Recurse -Force
Copy-Item -Path (Join-Path $tmp 'LICENSE.md') -Destination (Join-Path $dest 'LICENSE.md') -Force
Remove-Item -Recurse -Force $tmp
$n = (Get-ChildItem $dest -Directory | Measure-Object).Count
Write-Host "[toolkit] installed $n Unity Technologies skills into $dest (Unity Companion License)"
