# Mengunduh versi branch 'stable' dari GitHub, memasangnya, dan kembali ke versi lama bila gagal.
param([string]$Sha)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'
Add-Type -AssemblyName System.Windows.Forms
$App = Split-Path $PSScriptRoot -Parent
$Repo = 'can9015/NusaAI'
$Tmp = Join-Path $env:TEMP 'onoai-update'
$Log = Join-Path $env:TEMP 'onoai-update.log'
$applied = $false

function Mirror($from, $to) {
    robocopy $from $to /MIR /XD .venv __pycache__ /XF .env /R:2 /W:1 | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "Gagal menyalin $from" }
}
function Running { Get-Process python, pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$App\*" } }

# beri waktu aplikasi dan server menutup diri (maksimal 20 detik)
foreach ($i in 1..20) { Start-Sleep 1; if (-not (Running)) { break } }
if (Running) { [void][Windows.Forms.MessageBox]::Show('Tutup OnoAI dulu, lalu jalankan update lagi.', 'OnoAI'); exit 1 }
try {
    if (-not $Sha) { $Sha = Invoke-RestMethod "https://api.github.com/repos/$Repo/commits/stable" -Headers @{Accept='application/vnd.github.sha'} }
    if ($Sha -eq (Get-Content "$App\version.txt" -ErrorAction SilentlyContinue)) {
        [void][Windows.Forms.MessageBox]::Show('OnoAI sudah versi terbaru.', 'OnoAI')
    } else {
        Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue
        New-Item $Tmp -ItemType Directory | Out-Null
        Invoke-WebRequest "https://github.com/$Repo/archive/$Sha.zip" -OutFile "$Tmp\src.zip" -UseBasicParsing
        Expand-Archive "$Tmp\src.zip" $Tmp
        $src = (Get-ChildItem $Tmp -Directory | Select-Object -First 1).FullName + '\NusantaraAI'
        if (-not (Test-Path "$src\installer\setup.ps1")) { throw 'Paket update tidak lengkap' }
        foreach ($d in 'agent', 'desktop_ui', 'installer') { Mirror "$App\$d" "$App\backup\$d" }
        $applied = $true
        foreach ($d in 'agent', 'desktop_ui') { Mirror "$src\$d" "$App\$d" }
        Copy-Item "$src\installer\setup.ps1", "$src\installer\update.ps1" "$App\installer" -Force
        $p = Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$App\installer\setup.ps1`" -Auto" -Wait -PassThru
        if ($p.ExitCode -ne 0) { throw 'Pemasangan komponen gagal' }
        Set-Content "$App\version.txt" $Sha -Encoding ascii
        Remove-Item "$App\failed.txt" -ErrorAction SilentlyContinue
    }
} catch {
    Add-Content $Log "$(Get-Date) $($_.Exception.Message)"
    if ($applied) {
        foreach ($d in 'agent', 'desktop_ui', 'installer') { Mirror "$App\backup\$d" "$App\$d" }
        $env:UV_PYTHON_INSTALL_DIR = "$App\python"
        Start-Process "$App\uv.exe" -ArgumentList 'sync --frozen --no-dev --python 3.12' -WorkingDirectory "$App\agent" -WindowStyle Hidden -Wait
        Set-Content "$App\failed.txt" $Sha -Encoding ascii
    }
    [void][Windows.Forms.MessageBox]::Show("Update gagal, memakai versi sebelumnya.`nCatatan: $Log", 'OnoAI')
}
$env:ONOAI_SKIP_UPDATE = '1'
Start-Process "$App\agent\.venv\Scripts\pythonw.exe" -ArgumentList "`"$App\desktop_ui\app_ui.py`"" -WorkingDirectory "$App\desktop_ui"
