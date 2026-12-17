# H0.2 - Simulacion de integracion en la replica (solo descartable)
$ErrorActionPreference = 'Stop'
$h0 = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-h0-2026-11-27'
$replica = Join-Path $h0 'replica'
$fixedSrc = Join-Path $replica 'verify_receipt_fixed.py'
$target = Join-Path $replica 'verify_receipt.py'
$fixedSha = '697C630FBE8DFA7192BB0F1B62CE3020976B51361D8BCD70BE96BCC8F4EF4301'

# 1. Sustituir verify_receipt.py por el candidato fixed (SOLO en la replica)
Copy-Item -Path $fixedSrc -Destination $target -Force

# 2. Verificar hash exacto post-sustitucion
$postSha = (Get-FileHash -Path $target -Algorithm SHA256).Hash
Write-Output ("post-sustitucion SHA : " + $postSha)
Write-Output ("esperado             : " + $fixedSha)
if ($postSha -ne $fixedSha) {
    Write-Output "FALLO H0.2 - hash post-sustitucion no coincide - detenerse"
    exit 1
}
Write-Output "SUSTITUCION VERIFICADA"

# 3. Matriz POST-simulacion de TODOS los archivos de la replica
$post = @{}
Get-ChildItem -Path $replica -Recurse -File -Force | ForEach-Object {
    $rel = $_.FullName.Substring($replica.Length + 1)
    $post[$rel] = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
}
$postPath = Join-Path $h0 'matriz-POST-sim.json'
$post | ConvertTo-Json | Set-Content -Path $postPath -Encoding UTF8

# 4. Diferencias vs PRE: solo verify_receipt.py puede haber cambiado
$pre = Get-Content (Join-Path $h0 'matriz-PRE.json') -Raw -Encoding UTF8 | ConvertFrom-Json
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
    Write-Output "FALLO H0.2 - archivos inesperados modificados - detenerse"
    exit 1
}
Write-Output "MATRIZ POST-SIMULACION VALIDA"
exit 0
