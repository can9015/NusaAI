# Membuat NusantaraAI\dist\OnoAI-Setup.exe
$ErrorActionPreference = 'Stop'
$uv = (Get-Command uv).Source
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 belum ada. Jalankan: winget install JRSoftware.InnoSetup' }
& $iscc "/DUvExe=$uv" (Join-Path $PSScriptRoot 'onoai.iss')
if ($LASTEXITCODE -ne 0) { throw 'Build installer gagal.' }
