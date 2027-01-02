# Membuat NusantaraAI\dist\OnoAI-Setup.exe
$ErrorActionPreference = 'Stop'
$uv = (Get-Command uv).Source
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 belum ada. Jalankan: winget install JRSoftware.InnoSetup' }
$sha = git -C $PSScriptRoot rev-parse HEAD
# stable berisi commit merge: bila isinya sama, catat sha stable agar setup baru tidak langsung minta update
git -C $PSScriptRoot diff --quiet origin/stable HEAD -- ..
if ($LASTEXITCODE -eq 0) { $sha = git -C $PSScriptRoot rev-parse origin/stable }
Set-Content (Join-Path $PSScriptRoot 'version.txt') $sha -Encoding ascii -NoNewline
& $iscc "/DUvExe=$uv" (Join-Path $PSScriptRoot 'onoai.iss')
if ($LASTEXITCODE -ne 0) { throw 'Build installer gagal.' }
