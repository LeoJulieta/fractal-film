# I.2 - Sustitucion real de verify_receipt.py por el candidato (checkout objetivo)
$ErrorActionPreference = 'Stop'
$co = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
$iDir = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-i-2026-11-27'
$target = Join-Path $co 'verify_receipt.py'
$srcFixed = Join-Path $co 'verify_receipt_fixed.py'
$fixedSha = '697C630FBE8DFA7192BB0F1B62CE3020976B51361D8BCD70BE96BCC8F4EF4301'

# Sustitucion (unico archivo autorizado)
Copy-Item -Path $srcFixed -Destination $target -Force

# Verificar SHA post-sustitucion
$postSha = (Get-FileHash -Path $target -Algorithm SHA256).Hash
Write-Output ("I.2 SHA post-sustitucion: " + $postSha)
Write-Output ("I.2 esperado            : " + $fixedSha)
if ($postSha -ne $fixedSha) {
    Write-Output "FALLO I.2 - SHA no coincide - ROLLBACK INMEDIATO"
    $backupFile = Join-Path $iDir 'backup\verify_receipt.py.orig'
    Copy-Item -Path $backupFile -Destination $target -Force
    Write-Output ("rollback SHA: " + (Get-FileHash -Path $target -Algorithm SHA256).Hash)
    exit 1
}
Write-Output "SUSTITUCION VERIFICADA"

# Matriz POST y comparacion vs PRE: solo verify_receipt.py puede diferir
$post = @{}
Get-ChildItem -Path $co -Recurse -File -Force | Where-Object { $_.FullName -notmatch '\\\.git\\' } | ForEach-Object {
    $rel = $_.FullName.Substring($co.Length + 1)
    $post[$rel] = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
}
$postPath = Join-Path $iDir 'matriz-POST.json'
$post | ConvertTo-Json | Set-Content -Path $postPath -Encoding UTF8

$pre = Get-Content (Join-Path $iDir 'matriz-PRE.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$changed = @()
$allKeys = @($pre.PSObject.Properties.Name) + @($post.Keys) | Sort-Object -Unique
foreach ($k in $allKeys) {
    $hv = $pre.PSObject.Properties[$k]
    $pv = $post[$k]
    $preVal = if ($hv) { $hv.Value } else { '<AUSENTE>' }
    $postVal = if ($pv) { $pv } else { '<AUSENTE>' }
    if ($preVal -ne $postVal) { $changed += $k }
}
Write-Output ""
Write-Output ("=== ARCHIVOS CAMBIADOS vs PRE: " + $changed.Count + " ===")
$changed | ForEach-Object { Write-Output ("  " + $_) }
$onlyExpected = ($changed.Count -eq 1 -and $changed[0] -eq 'verify_receipt.py')
Write-Output ("SOLO verify_receipt.py cambio: " + $onlyExpected)
if (-not $onlyExpected) {
    Write-Output "FALLO I.2 - archivos inesperados - ROLLBACK"
    $backupFile = Join-Path $iDir 'backup\verify_receipt.py.orig'
    Copy-Item -Path $backupFile -Destination $target -Force
    Write-Output ("rollback SHA: " + (Get-FileHash -Path $target -Algorithm SHA256).Hash)
    exit 1
}

# Estado Git post-sustitucion
Write-Output ""
Write-Output "=== ESTADO GIT POST ==="
Write-Output ("HEAD: " + (git -C $co rev-parse HEAD).Trim())
Write-Output ("staged: " + (git -C $co diff --cached --name-only | Measure-Object -Line).Lines)
$status = git -C $co status --porcelain
Write-Output ("status lineas: " + ($status | Measure-Object -Line).Lines)
$untracked = @($status | Where-Object { $_ -match '^\?\?' })
$mtr = @($status | Where-Object { $_ -match '^ M' })
Write-Output ("tracked M: " + $mtr.Count + " | untracked: " + $untracked.Count)
Write-Output "I.2 COMPLETADA - proceder a I.3"
exit 0
