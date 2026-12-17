$ErrorActionPreference = "Continue"
Write-Output "=== ROUTER HEALTH ==="
$h = Invoke-RestMethod -Uri "http://localhost:1100/health" -TimeoutSec 10 | ConvertTo-Json -Compress
Write-Output $h

Write-Output ""
Write-Output "=== CHAT COMPLETION via router (forzando Gemini) ==="
$body = @{
    model = "gemini-3.8-flash"
    messages = @(@{
        role = "user"
        content = "Di solo: GEMINIOK"
    })
    max_tokens = 50
    stream = $false
} | ConvertTo-Json -Depth 5

$t0 = Get-Date
try {
    $r = Invoke-RestMethod -Uri "http://localhost:1100/v1/chat/completions" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 120
    $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
    Write-Output "RESPUESTA en ${dt}s:"
    Write-Output "  Modelo: $($r.model)"
    Write-Output "  Contenido: $($r.choices[0].message.content)"
} catch {
    $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
    Write-Output "ERROR tras ${dt}s: $($_.Exception.Message)"
    if ($_.ErrorDetails) { Write-Output "  Detalle: $($_.ErrorDetails)" }
}
