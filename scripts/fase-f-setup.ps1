# Fase F1 — entorno descartable aislado (fuera del checkout original)
$ErrorActionPreference = 'Stop'
$dst = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27'
$ws  = 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25\ws'
$co  = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'

New-Item -ItemType Directory -Force -Path $dst | Out-Null

# Copiar artefacto DESDE el checkout (como lo manda la autorizacion)
Copy-Item -Path (Join-Path $co 'verify_receipt_fixed.py') -Destination $dst -Force
# Copiar harness y fixtures del ws de auditoria
Copy-Item -Path (Join-Path $ws 'run_tests.py') -Destination $dst -Force
if (Test-Path (Join-Path $ws 'cases')) {
    Copy-Item -Path (Join-Path $ws 'cases') -Destination $dst -Recurse -Force
}

Write-Output "=== CONTENIDO DEL ENTORNO DESCARTABLE ==="
Get-ChildItem -Path $dst -Recurse -File | ForEach-Object {
    $h = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
    Write-Output ("{0}  {1}  {2}" -f $h.Substring(0,12), $_.Length, $_.FullName.Substring($dst.Length+1))
}

Write-Output "=== HASH ARTEFACTO EN ENTORNO ==="
Write-Output (Get-FileHash -Path (Join-Path $dst 'verify_receipt_fixed.py') -Algorithm SHA256).Hash

Write-Output "=== VERIFICACION CHECKOUT ORIGEN (debe seguir intacto) ==="
Write-Output ("HEAD: " + (git -C $co rev-parse HEAD).Trim())
Write-Output ("staged: " + (git -C $co diff --cached --name-only | Measure-Object -Line).Lines)
Write-Output ("status: " + (git -C $co status --porcelain | Measure-Object -Line).Lines + " lineas")
Write-Output ("verify_receipt.py: " + (Get-FileHash -Path (Join-Path $co 'verify_receipt.py') -Algorithm SHA256).Hash)
