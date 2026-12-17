# Fase F2 — verificacion post-ejecucion: checkout intacto + entorno descartable
$ErrorActionPreference = 'Stop'
$co = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'

Write-Output "=== CHECKOUT (debe ser IDENTICO al preflight) ==="
Write-Output ("HEAD: " + (git -C $co rev-parse HEAD).Trim())
$staged = (git -C $co diff --cached --name-only | Measure-Object -Line).Lines
Write-Output ("staged: " + $staged)
$status = git -C $co status --porcelain
Write-Output ("status lineas: " + ($status | Measure-Object -Line).Lines)
$m = @($status | Where-Object { $_ -match '^ M' })
$untracked = @($status | Where-Object { $_ -match '^\?\?' })
Write-Output ("tracked modificados: " + $m.Count)
Write-Output ("untracked: " + $untracked.Count)
Write-Output "tracked modificados (detalles):"
$m | ForEach-Object { Write-Output ("  " + $_) }
Write-Output ("verify_receipt.py: " + (Get-FileHash (Join-Path $co 'verify_receipt.py') -Algorithm SHA256).Hash)
Write-Output ("verify_receipt_fixed.py: " + (Get-FileHash (Join-Path $co 'verify_receipt_fixed.py') -Algorithm SHA256).Hash)

Write-Output ""
Write-Output "=== ARTEFACTO EJECUTADO (hash) ==="
Write-Output (Get-FileHash 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27\verify_receipt_fixed.py' -Algorithm SHA256).Hash

Write-Output ""
Write-Output "=== ARCHIVOS CREADOS POR LA EJECUCION (solo en entorno descartable) ==="
$ev = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27\ws\evidence\fasef'
Write-Output ("evidence dir archivos: " + (Get-ChildItem $ev -Recurse -File | Measure-Object -Line).Lines)
