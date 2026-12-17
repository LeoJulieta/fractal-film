# Fase F1 — reestructura: ws/ + original/ dentro del entorno descartable
$ErrorActionPreference = 'Stop'
$base = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27'
$audit = 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25'

$wsDir = Join-Path $base 'ws'
New-Item -ItemType Directory -Force -Path $wsDir | Out-Null

# Mover run_tests.py y cases/ dentro de ws/ (el harness los resuelve relativos a su propia ruta)
Move-Item -Path (Join-Path $base 'run_tests.py') -Destination $wsDir -Force
if (Test-Path (Join-Path $base 'cases')) {
    Move-Item -Path (Join-Path $base 'cases') -Destination (Join-Path $wsDir 'cases') -Force
}

# Copiar original/ (par mission_pack+receipt del checkpoint) como hermano de ws/
Copy-Item -Path (Join-Path $audit 'original') -Destination (Join-Path $base 'original') -Recurse -Force

Write-Output "=== ESTRUCTURA phase-f-2026-11-27 ==="
Get-ChildItem -Path $base | ForEach-Object { Write-Output ("  " + $_.Name) }
Write-Output "=== ws/ ==="
Get-ChildItem -Path $wsDir | ForEach-Object { Write-Output ("  " + $_.Name) }
Write-Output "=== original/ ==="
Get-ChildItem -Path (Join-Path $base 'original') -File | ForEach-Object { Write-Output ("  " + $_.Name + " " + $_.Length) }
Write-Output "=== HASHES CLAVE ==="
Write-Output ("subject: " + (Get-FileHash (Join-Path $base 'verify_receipt_fixed.py') -Algorithm SHA256).Hash)
Write-Output ("harness: " + (Get-FileHash (Join-Path $wsDir 'run_tests.py') -Algorithm SHA256).Hash)
