# Menerbitkan commit saat ini ke semua pengguna (branch 'stable'), lalu membuat setup.exe.
$ErrorActionPreference = 'Stop'
if (git -C $PSScriptRoot status --porcelain) { throw 'Masih ada perubahan yang belum di-commit.' }
git -C $PSScriptRoot push origin HEAD:stable
if ($LASTEXITCODE -ne 0) { throw 'Push ke stable gagal.' }
& (Join-Path $PSScriptRoot 'build.ps1')
