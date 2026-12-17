# I.4 - Integridad final del checkout tras la integracion
$ErrorActionPreference = 'Stop'
$co = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
$iDir = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-i-2026-11-27'
$origSha = 'ED7ED15C5600EF2BE533B60BABD37309195FE212CBE7C350A89B25C8F5C566E0'
$fixedSha = '697C630FBE8DFA7192BB0F1B62CE3020976B51361D8BCD70BE96BCC8F4EF4301'
$head = '3b9fe34af90c97a033d8bc146b5e76592a469931'

# 1. Estado Git
$actualHead = (git -C $co rev-parse HEAD).Trim()
$staged = (git -C $co diff --cached --name-only | Measure-Object -Line).Lines
$status = git -C $co status --porcelain
$mt = @($status | Where-Object { $_ -match '^ M' })
$un = @($status | Where-Object { $_ -match '^\?\?' })
Write-Output "=== I.4.1 ESTADO GIT ==="
Write-Output ("HEAD == esperado : " + ($actualHead -eq $head) + " (" + $actualHead + ")")
Write-Output ("staged == 0      : " + ($staged -eq 0))
Write-Output ("tracked M == 3   : " + ($mt.Count -eq 3) + " (" + ($mt -join ', ') + ")")
Write-Output ("untracked == 31  : " + ($un.Count -eq 31))

# 2. SHA de los archivos criticos
Write-Output ""
Write-Output "=== I.4.2 SHA ARCHIVOS CRITICOS ==="
$vr = (Get-FileHash (Join-Path $co 'verify_receipt.py') -Algorithm SHA256).Hash
$vrf = (Get-FileHash (Join-Path $co 'verify_receipt_fixed.py') -Algorithm SHA256).Hash
Write-Output ("verify_receipt.py == 697C630F (integrado) : " + ($vr -eq $fixedSha))
Write-Output ("verify_receipt_fixed.py == 697C630F       : " + ($vrf -eq $fixedSha))

# 3. Matriz final vs PRE: solo verify_receipt.py
$pre = Get-Content (Join-Path $iDir 'matriz-PRE.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$now = @{}
Get-ChildItem -Path $co -Recurse -File -Force | Where-Object { $_.FullName -notmatch '\\\.git\\' } | ForEach-Object {
    $rel = $_.FullName.Substring($co.Length + 1)
    $now[$rel] = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
}
$changed = @()
$allKeys = @($pre.PSObject.Properties.Name) + @($now.Keys) | Sort-Object -Unique
foreach ($k in $allKeys) {
    $hv = $pre.PSObject.Properties[$k]
    $pv = $now[$k]
    $preVal = if ($hv) { $hv.Value } else { '<AUSENTE>' }
    $nowVal = if ($pv) { $pv } else { '<AUSENTE>' }
    if ($preVal -ne $nowVal) { $changed += $k }
}
Write-Output ""
Write-Output "=== I.4.3 MATRIZ FINAL vs PRE ==="
$preCount = @($pre.PSObject.Properties).Count
Write-Output ("archivos pre: " + $preCount + " | ahora: " + $now.Count)
Write-Output ("cambios: " + $changed.Count)
$changed | ForEach-Object { Write-Output ("  " + $_) }
$matrixOk = ($changed.Count -eq 1 -and $changed[0] -eq 'verify_receipt.py' -and $now.Count -eq $preCount)
Write-Output ("MATRIZ OK (solo verify_receipt.py, sin altas/bajas): " + $matrixOk)

$allOk = ($actualHead -eq $head) -and ($staged -eq 0) -and ($mt.Count -eq 3) -and ($un.Count -eq 31) -and ($vr -eq $fixedSha) -and $matrixOk
Write-Output ""
Write-Output ("=== I.4 TODO OK: " + $allOk + " ===")
exit $(if ($allOk) { 0 } else { 1 })
