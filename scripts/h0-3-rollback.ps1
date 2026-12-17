# H0.3 - Drill de rollback en la replica + prueba de control
$ErrorActionPreference = 'Stop'
$h0 = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-h0-2026-11-27'
$replica = Join-Path $h0 'replica'
$backupFile = Join-Path $h0 'backup\verify_receipt.py.orig'
$target = Join-Path $replica 'verify_receipt.py'
$origSha = 'ED7ED15C5600EF2BE533B60BABD37309195FE212CBE7C350A89B25C8F5C566E0'

Write-Output "=== H0.3 ROLLBACK ==="

# 1. Restaurar desde backup externo verificado
Copy-Item -Path $backupFile -Destination $target -Force

# 2. Verificar SHA restaurado
$restoredSha = (Get-FileHash -Path $target -Algorithm SHA256).Hash
Write-Output ("SHA restaurado : " + $restoredSha)
Write-Output ("esperado       : " + $origSha)
if ($restoredSha -ne $origSha) {
    Write-Output "FALLO H0.3 - SHA restaurado no coincide - detenerse"
    exit 1
}
Write-Output "ROLLBACK VERIFICADO (SHA exacto del original)"

# 3. Matriz POST-rollback de la replica completa
$postRb = @{}
Get-ChildItem -Path $replica -Recurse -File -Force | ForEach-Object {
    $rel = $_.FullName.Substring($replica.Length + 1)
    $postRb[$rel] = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
}
$rbPath = Join-Path $h0 'matriz-POST-rollback.json'
$postRb | ConvertTo-Json | Set-Content -Path $rbPath -Encoding UTF8

# 4. Comparar contra matriz PRE: DEBE ser identica celda por celda
$pre = Get-Content (Join-Path $h0 'matriz-PRE.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$diffs = @()
$allKeys = @($pre.PSObject.Properties.Name) + @($postRb.Keys) | Sort-Object -Unique
foreach ($k in $allKeys) {
    $hv = $pre.PSObject.Properties[$k]
    $pv = $postRb[$k]
    $preVal = if ($hv) { $hv.Value } else { '<AUSENTE>' }
    $postVal = if ($pv) { $pv } else { '<AUSENTE>' }
    if ($preVal -ne $postVal) { $diffs += $k }
}
Write-Output ""
Write-Output ("=== MATRIZ POST-ROLLBACK vs PRE: " + $diffs.Count + " diferencias ===")
$diffs | ForEach-Object { Write-Output ("  " + $_) }
if ($diffs.Count -ne 0) {
    Write-Output "FALLO H0.3 - la replica no volvio al estado PRE - detenerse"
    exit 1
}
Write-Output "REPLICA IDENTICA AL ESTADO PRE (rollback completo)"
exit 0
