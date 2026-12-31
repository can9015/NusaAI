# Menerbitkan commit saat ini ke semua pengguna (branch 'stable'), lalu membuat setup.exe.
$ErrorActionPreference = 'Stop'
# Rilis memakai alur yang sama dengan task "Release to Stable" (merge ke stable).
& (Join-Path $PSScriptRoot '..\..\.vscode\release-stable.ps1')
& (Join-Path $PSScriptRoot 'build.ps1')
