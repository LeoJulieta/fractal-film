$ErrorActionPreference = "Continue"
Write-Output "=== Deteniendo router en :1100 ==="
$conn = Get-NetTCPConnection -LocalPort 1100 -State Listen -ErrorAction SilentlyContinue
if ($conn) {
    Stop-Process -Id $conn[0].OwningProcess -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    Write-Output "Router viejo detenido (PID $($conn[0].OwningProcess))"
} else {
    Write-Output "No hay router activo"
}
Start-Sleep -Seconds 1
$conn = Get-NetTCPConnection -LocalPort 1100 -State Listen -ErrorAction SilentlyContinue
if (-not $conn) { Write-Output "Puerto 1100 libre" }

Write-Output ""
Write-Output "=== Levantando router ==="
