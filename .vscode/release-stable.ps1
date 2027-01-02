
$ErrorActionPreference = 'Stop'

# ============================================================
# NUSANTARA AI - RELEASE UNIVERSAL TO STABLE
# ============================================================

$SourceBranch = 'feature/universal-agent-core-v1'
$TargetBranch = 'stable'
$ExpectedOrigin = 'https://github.com/can9015/NusaAI.git'

# Root repository adalah folder induk .vscode
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $RepoRoot

$gitCommand = Get-Command git -ErrorAction SilentlyContinue
if (-not $gitCommand) {
    throw 'Git executable tidak ditemukan.'
}

$git = $gitCommand.Source

Write-Host ''
Write-Host '============================================' -ForegroundColor Cyan
Write-Host '       NUSANTARA AI - RELEASE MANAGER' -ForegroundColor Cyan
Write-Host '============================================' -ForegroundColor Cyan

# 1. Pastikan branch sumber benar
$currentBranch = (& $git branch --show-current | Out-String).Trim()

if ($LASTEXITCODE -ne 0 -or $currentBranch -ne $SourceBranch) {
    throw "Release harus dijalankan dari branch $SourceBranch. Branch aktif: $currentBranch"
}

# 2. Pastikan repository benar
$origin = (& $git remote get-url origin | Out-String).Trim()

if ($LASTEXITCODE -ne 0 -or $origin -ne $ExpectedOrigin) {
    throw 'Remote repository tidak sesuai. Release dibatalkan.'
}

# 3. Working tree wajib bersih
$changes = @(& $git status --porcelain)

if ($LASTEXITCODE -ne 0) {
    throw 'Gagal memeriksa status repository.'
}

if ($changes.Count -gt 0) {
    Write-Host 'Masih ada perubahan lokal:' -ForegroundColor Yellow
    $changes | ForEach-Object { Write-Host "  $_" }
    throw 'Commit dan push perubahan ke Universal terlebih dahulu menggunakan Ctrl+Alt+B.'
}

# 4. Ambil keadaan terbaru GitHub
Write-Host ''
Write-Host '[1/5] Mengambil data GitHub...' -ForegroundColor Cyan

& $git fetch origin

if ($LASTEXITCODE -ne 0) {
    throw 'Git fetch gagal.'
}

# 5. Pastikan local Universal sama dengan remote Universal
$localSource = (& $git rev-parse HEAD | Out-String).Trim()
$remoteSource = (& $git rev-parse "refs/remotes/origin/$SourceBranch" | Out-String).Trim()

if ($LASTEXITCODE -ne 0) {
    throw 'Remote branch Universal tidak ditemukan.'
}

if ($localSource -ne $remoteSource) {
    throw 'Universal lokal belum sama dengan GitHub. Push atau pull Universal terlebih dahulu.'
}

# 6. Pastikan remote Stable tersedia
& $git rev-parse --verify "refs/remotes/origin/$TargetBranch" *> $null

if ($LASTEXITCODE -ne 0) {
    throw 'Remote branch stable tidak ditemukan.'
}

# 7. Tampilkan commit yang akan dirilis
$releaseCommits = @(
    & $git log --oneline "origin/$TargetBranch..origin/$SourceBranch"
)

if ($LASTEXITCODE -ne 0) {
    throw 'Gagal membaca commit yang akan dirilis.'
}

if ($releaseCommits.Count -eq 0) {
    Write-Host ''
    Write-Host 'Tidak ada commit baru untuk dirilis.' -ForegroundColor Yellow
    exit 0
}

Write-Host ''
Write-Host '============================================' -ForegroundColor Cyan
Write-Host '          DAFTAR COMMIT RELEASE' -ForegroundColor Cyan
Write-Host '============================================' -ForegroundColor Cyan

$releaseCommits | ForEach-Object {
    Write-Host "  $_"
}

Write-Host ''
Write-Host "SUMBER : $SourceBranch" -ForegroundColor Green
Write-Host "TUJUAN : $TargetBranch" -ForegroundColor Green
Write-Host "JUMLAH : $($releaseCommits.Count) commit" -ForegroundColor Green

Write-Host ''
Write-Host 'Pastikan seluruh pengujian fitur sudah lulus.' -ForegroundColor Yellow
$confirmation = Read-Host 'Ketik RELEASE untuk melanjutkan'

if ($confirmation -cne 'RELEASE') {
    Write-Host 'Release dibatalkan. Tidak ada perubahan pada Stable.' -ForegroundColor Yellow
    exit 0
}

# 8. Pindah ke Stable
Write-Host ''
Write-Host '[2/5] Berpindah ke Stable...' -ForegroundColor Cyan

& $git show-ref --verify --quiet 'refs/heads/stable'
$stableExists = ($LASTEXITCODE -eq 0)

if ($stableExists) {
    & $git switch stable

    if ($LASTEXITCODE -ne 0) {
        throw 'Gagal berpindah ke branch stable.'
    }

    & $git pull --ff-only origin stable

    if ($LASTEXITCODE -ne 0) {
        throw 'Stable lokal tidak dapat diperbarui secara fast-forward. Periksa repository.'
    }
}
else {
    & $git switch --track -c stable origin/stable

    if ($LASTEXITCODE -ne 0) {
        throw 'Gagal membuat branch stable lokal.'
    }
}

# 9. Gabungkan Universal ke Stable
Write-Host ''
Write-Host '[3/5] Menggabungkan commit Universal...' -ForegroundColor Cyan

& $git merge --no-ff --no-edit "origin/$SourceBranch"
$mergeExit = $LASTEXITCODE

if ($mergeExit -ne 0) {
    $conflicts = @(
        & $git diff --name-only --diff-filter=U
    )

    & $git rev-parse -q --verify MERGE_HEAD *> $null
    $mergeInProgress = ($LASTEXITCODE -eq 0)

    if ($mergeInProgress) {
        Write-Host 'Konflik ditemukan. Membatalkan merge...' -ForegroundColor Yellow

        & $git merge --abort

        if ($LASTEXITCODE -ne 0) {
            throw 'Merge abort gagal. Jangan melakukan reset manual; periksa repository.'
        }
    }

    & $git switch $SourceBranch

    if ($LASTEXITCODE -ne 0) {
        throw 'Merge dibatalkan, tetapi gagal kembali ke branch Universal.'
    }

    if ($conflicts.Count -gt 0) {
        Write-Host 'File yang mengalami konflik:' -ForegroundColor Red
        $conflicts | ForEach-Object { Write-Host "  $_" }
    }

    throw 'Release dibatalkan. Tidak ada push ke Stable.'
}

# 10. Pastikan seluruh commit Universal masuk ke hasil merge
& $git merge-base --is-ancestor "origin/$SourceBranch" HEAD

if ($LASTEXITCODE -ne 0) {
    throw 'Verifikasi hasil merge gagal. Push tidak dilakukan.'
}

# 11. Push Stable
Write-Host ''
Write-Host '[4/5] Mengirim release ke GitHub Stable...' -ForegroundColor Cyan

& $git push origin stable

if ($LASTEXITCODE -ne 0) {
    throw 'Push gagal. Branch stable lokal dipertahankan untuk pemeriksaan.'
}

# 12. Kembali ke Universal
Write-Host ''
Write-Host '[5/5] Kembali ke branch pengembangan...' -ForegroundColor Cyan

& $git switch $SourceBranch

if ($LASTEXITCODE -ne 0) {
    throw 'Release berhasil di-push, tetapi gagal kembali ke Universal.'
}

Write-Host ''
Write-Host '============================================' -ForegroundColor Green
Write-Host '          RELEASE BERHASIL' -ForegroundColor Green
Write-Host '============================================' -ForegroundColor Green

Write-Host "Sumber : $SourceBranch"
Write-Host "Tujuan : origin/$TargetBranch"
Write-Host "Commit : $(& $git rev-parse --short origin/stable)"

Write-Host ''
Write-Host 'STATUS AKHIR:' -ForegroundColor Cyan
& $git status --short --branch

Write-Host ''
Write-Host 'Universal siap digunakan kembali.' -ForegroundColor Green
