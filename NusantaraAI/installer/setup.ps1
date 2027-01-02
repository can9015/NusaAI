# Layar pengecekan dan pemasangan komponen OnoAI. Aman dijalankan ulang.
param([switch]$Auto)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'
$App    = Split-Path $PSScriptRoot -Parent
$Agent  = Join-Path $App 'agent'
$Python = Join-Path $Agent '.venv\Scripts\python.exe'
$Uv     = Join-Path $App 'uv.exe'
$Model  = 'qwen3.5:4b-q4_K_M'
$Log    = Join-Path $env:TEMP 'onoai-setup.log'
$Ollama = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $App 'python'
Set-Content $Log 'Instalasi OnoAI'

$form = New-Object Windows.Forms.Form -Property @{Text='Instalasi OnoAI'; ClientSize='620,520'; StartPosition='CenterScreen'; FormBorderStyle='FixedDialog'; MaximizeBox=$false}
$list = New-Object Windows.Forms.ListView -Property @{Location='10,10'; Size='600,190'; View='Details'; FullRowSelect=$true; CheckBoxes=$true}
[void]$list.Columns.Add('Komponen', 240); [void]$list.Columns.Add('Status', 340)
$bar  = New-Object Windows.Forms.ProgressBar -Property @{Location='10,210'; Size='600,22'}
$now  = New-Object Windows.Forms.Label -Property @{Location='10,238'; Size='600,20'}
$box  = New-Object Windows.Forms.TextBox -Property @{Location='10,262'; Size='600,210'; Multiline=$true; ReadOnly=$true; ScrollBars='Vertical'}
$btn  = New-Object Windows.Forms.Button -Property @{Location='470,482'; Size='140,28'; Text='Mohon tunggu...'; Enabled=$false}
$form.Controls.AddRange(@($list, $bar, $now, $box, $btn))

function Say($text) { $box.AppendText("$text`r`n"); Add-Content $Log $text; [Windows.Forms.Application]::DoEvents() }

# Menjalankan program sambil menjaga jendela tetap responsif
function Run($file, $arguments) {
    $out = "$env:TEMP\onoai-out.txt"; $err = "$env:TEMP\onoai-err.txt"
    $p = Start-Process $file -ArgumentList $arguments -WorkingDirectory $Agent -WindowStyle Hidden -PassThru -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $p.Handle
    while (-not $p.HasExited) {
        $last = Get-Content $err -Tail 1 -ErrorAction SilentlyContinue
        if ($last) { $now.Text = ($last -replace '\x1b\[[0-9;?]*[A-Za-z]', '') -replace '[^\x20-\x7e]', '' }
        [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 300
    }
    if ($p.ExitCode -ne 0) {
        Get-Content $err -Tail 15 | ForEach-Object { Say $_ }
        throw "Gagal (kode $($p.ExitCode))"
    }
}
function Download($url, $name) {
    $target = Join-Path $env:TEMP $name
    Say "Mengunduh $url"
    Run 'curl.exe' "-L --fail --retry 3 -# -o `"$target`" $url"
    return $target
}
function OllamaUp { try { $null = Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 2; $true } catch { $false } }
function StartOllama {
    if (OllamaUp) { return }
    Start-Process $Ollama -ArgumentList 'serve' -WindowStyle Hidden
    foreach ($i in 1..60) { if (OllamaUp) { return }; [Windows.Forms.Application]::DoEvents(); Start-Sleep 1 }
    throw 'Ollama tidak merespons'
}
function HasWebView {
    $id = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
    [bool](@("HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$id", "HKCU:\Software\Microsoft\EdgeUpdate\Clients\$id") | Where-Object { Test-Path $_ })
}

$steps = @(
    @{Name='Visual C++ Runtime'; Check={ (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64' -ErrorAction SilentlyContinue).Installed -eq 1 }; Install={
        Run (Download 'https://aka.ms/vs/17/release/vc_redist.x64.exe' 'vc_redist.x64.exe') '/install /quiet /norestart' }},
    @{Name='WebView2 (tampilan aplikasi)'; Check={ HasWebView }; Install={
        Run (Download 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' 'webview2.exe') '/silent /install' }},
    @{Name='Python dan semua library'; Check={ if (-not (Test-Path $Python)) { return $false }; try { Run $Uv 'sync --frozen --no-dev --check'; $true } catch { $false } }; Install={
        Run $Uv 'sync --frozen --no-dev --managed-python --python 3.12' }},
    @{Name='Ollama'; Check={ (Test-Path $Ollama) -or (Get-Command ollama -ErrorAction SilentlyContinue) }; Install={
        Run (Download 'https://ollama.com/download/OllamaSetup.exe' 'OllamaSetup.exe') '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-' }},
    @{Name="Model $Model"; Check={
        if (-not (Test-Path $Ollama)) { $c = Get-Command ollama -ErrorAction SilentlyContinue; if ($c) { $script:Ollama = $c.Source } else { return $false } }
        StartOllama
        [bool]((Invoke-RestMethod 'http://127.0.0.1:11434/api/tags').models | Where-Object name -eq $Model) }; Install={
        StartOllama; Run $Ollama "pull $Model" }},
    @{Name='Model rembg (hapus background)'; Check={ (Test-Path "$HOME\.u2net\isnet-general-use.onnx") -or (Test-Path "$HOME\.rembg\models\isnet-general-use\isnet-general-use.onnx") }; Install={
        Run $Python "-c `"from rembg import new_session; new_session('isnet-general-use')`"" }},
    @{Name='Uji server OnoAI'; Check={ $false }; Install={
        $env:NUSA_API_PORT = '8791'; $env:NUSA_RUNTIME_DIR = Join-Path $env:LOCALAPPDATA 'OnoAI\runtime'
        $p = Start-Process $Python -ArgumentList '-m nusantara_ai serve' -WorkingDirectory $Agent -WindowStyle Hidden -PassThru
        try {
            foreach ($i in 1..60) {
                try { $null = Invoke-RestMethod 'http://127.0.0.1:8791/health' -TimeoutSec 2; return } catch {}
                [Windows.Forms.Application]::DoEvents(); Start-Sleep 1
            }
            throw 'Server tidak merespons'
        } finally { if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force } } }}
)
foreach ($s in $steps) { $item = $list.Items.Add($s.Name); [void]$item.SubItems.Add('Menunggu') }

$script:ok = $false; $script:busy = $true; $script:state = 'check'; $script:have = @{}
$form.Add_FormClosing({ if ($script:busy) { $_.Cancel = $true } })

function CheckAll {
    $build = [Environment]::OSVersion.Version.Build
    $free = [int]((Get-PSDrive (Split-Path $App -Qualifier).TrimEnd(':')).Free / 1GB)
    Say "Windows build $build (minimal 19045), ruang kosong $free GB (disarankan 10 GB)"
    Say "GPU NVIDIA: $(if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {'terdeteksi'} else {'tidak terdeteksi, model berjalan di CPU (lebih lambat)'})"
    for ($i = 0; $i -lt $steps.Count; $i++) {
        $item = $list.Items[$i]; $item.SubItems[1].Text = 'Memeriksa...'; [Windows.Forms.Application]::DoEvents()
        try { $found = [bool](& $steps[$i].Check) } catch { $found = $false }
        $script:have[$i] = $found; $item.Checked = $found
        $item.SubItems[1].Text = if ($found) { 'Sudah terinstal di PC Anda' } else { 'Belum terinstal' }
    }
    $script:state = 'install'; $script:busy = $false; $btn.Enabled = $true; $btn.Text = 'Instal'
    $now.Text = 'Klik Instal untuk memasang pendukung yang belum ada (perlu internet).'
}
function InstallAll {
    $script:busy = $true; $btn.Enabled = $false; $btn.Text = 'Mohon tunggu...'; $failed = 0
    for ($i = 0; $i -lt $steps.Count; $i++) {
        $s = $steps[$i]; $item = $list.Items[$i]
        if (-not $script:have[$i]) {
            try {
                $item.SubItems[1].Text = 'Memproses...'; Say "$($s.Name): mulai"; $bar.Style = 'Marquee'
                & $s.Install
                $item.SubItems[1].Text = 'Selesai'; $item.Checked = $true; Say "$($s.Name): selesai"
            } catch { $failed++; $item.SubItems[1].Text = 'GAGAL'; Say "$($s.Name): $($_.Exception.Message)" }
        }
        $bar.Style = 'Blocks'; $bar.Value = [int](100 * ($i + 1) / $steps.Count)
    }
    $old = "$env:APPDATA\NusantaraAI"; $new = "$env:APPDATA\OnoAI"
    if ((Test-Path $old) -and -not (Test-Path $new)) { New-Item $new -ItemType Directory | Out-Null; Copy-Item "$old\*.json" $new }
    $script:busy = $false; $script:ok = ($failed -eq 0); $script:state = 'done'; $btn.Enabled = $true
    if ($script:ok) { $now.Text = 'Semua komponen siap.'; $btn.Text = 'Buka OnoAI' }
    else { $now.Text = "$failed komponen gagal. Jalankan 'Cek komponen OnoAI' untuk mengulang."; $btn.Text = 'Tutup' }
}
$form.Add_Shown({ CheckAll; if ($Auto) { InstallAll; if ($script:ok) { $form.Close() } } })
$btn.Add_Click({
    if ($script:state -eq 'install') { InstallAll; return }
    if ($script:ok -and -not $Auto) { Start-Process (Join-Path $Agent '.venv\Scripts\pythonw.exe') -ArgumentList "`"$App\desktop_ui\app_ui.py`"" -WorkingDirectory "$App\desktop_ui" }
    $form.Close()
})
[void]$form.ShowDialog()
exit ([int](-not $script:ok))
