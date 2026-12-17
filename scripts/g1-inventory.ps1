# G1/G2 — inventario de pares mission_pack/receipt en el checkout (solo lectura)
$ErrorActionPreference = 'Continue'
$co = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
Write-Output "=== Archivos mission_pack / receipt en raiz del checkout ==="
Get-ChildItem -Path $co -File | Where-Object { $_.Name -match 'mission_pack|receipt' } | ForEach-Object {
    Write-Output ("  " + $_.Name + "  " + $_.Length + " bytes")
}
Write-Output ""
Write-Output "=== mission_id en pack vs receipt (raiz) ==="
$packPath = Join-Path $co 'mission_pack.json'
$receiptPath = Join-Path $co 'mission_pack.receipt.json'
if ((Test-Path $packPath) -and (Test-Path $receiptPath)) {
    $pack = Get-Content $packPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $receipt = Get-Content $receiptPath -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Output ("pack mission_id   = " + $pack.mission_id)
    Write-Output ("receipt mission_id= " + $receipt.mission_id)
    Write-Output ("coinciden         = " + ($pack.mission_id -eq $receipt.mission_id))
    Write-Output ("manifest entries  = " + $pack.file_manifest.Count)
    Write-Output ("receipt files     = " + $receipt.files.Count)
    Write-Output ("receipt keys      = " + (($receipt.PSObject.Properties.Name) -join ','))
} else {
    Write-Output "  (par mission_pack.json + mission_pack.receipt.json NO presente en raiz)"
}
Write-Output ""
Write-Output "=== ¿Algun receipt con mission_id faltante en el checkout? ==="
Get-ChildItem -Path $co -File -Filter '*.json' | ForEach-Object {
    try {
        $j = Get-Content $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($j.PSObject.Properties.Name -contains 'overall_status') {
            $hasMission = ($j.PSObject.Properties.Name -contains 'mission_id')
            Write-Output ("  " + $_.Name + " : mission_id=" + $(if ($hasMission) { $j.mission_id } else { 'AUSENTE' }))
        }
    } catch { }
}
