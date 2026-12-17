$ErrorActionPreference = "Continue"
$conn = Get-NetTCPConnection -LocalPort 1100 -State Listen -ErrorAction SilentlyContinue
if ($conn) {
    Write-Output "Router activo: PID $($conn[0].OwningProcess)"
} else {
    Write-Output "Router NO activo - levantando..."
    Start-Process python -ArgumentList "scripts\llm-router.py --port 1100" -WorkingDirectory "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film" -WindowStyle Hidden
    Start-Sleep -Seconds 4
    $conn = Get-NetTCPConnection -LocalPort 1100 -State Listen -ErrorAction SilentlyContinue
    if ($conn) { Write-Output "Router levantado: PID $($conn[0].OwningProcess)" } else { Write-Output "ERROR: no se pudo levantar el router" }
}
