# autoevolucion_diaria.ps1
# Regresion + autoevolucion SOLO LECTURA (--scan/--reporte, nunca --apply) + dashboard.
# Append a BITACORA_VIVA.md via registrar.ps1. Costo USD 0. No toca evolution_engine.py.
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film'
Set-Location $root

function Run-Checked($nombre, $script) {
    Write-Host "== $nombre =="
    & $script
    if ($LASTEXITCODE -ne 0) { throw "$nombre fallo con exit $LASTEXITCODE" }
}

try {
    Run-Checked "regresion" { python scripts\test_regresion_autoevolucion.py }
    Run-Checked "autoevolucion scan" { python scripts\autoevolucion.py --scan --reporte }
    Run-Checked "dashboard" { python agente_v2\tools\a19_dashboard.py --test }
    & powershell -NoProfile -ExecutionPolicy Bypass -File scripts\registrar.ps1 -Tipo verificacion -Mensaje "autoevolucion diaria: regresion + scan + dashboard OK"
    Write-Host "OK"
    exit 0
} catch {
    Write-Host "FALLO: $($_.Exception.Message)"
    & powershell -NoProfile -ExecutionPolicy Bypass -File scripts\registrar.ps1 -Tipo error -Mensaje "autoevolucion diaria FALLO: $($_.Exception.Message)"
    exit 1
}