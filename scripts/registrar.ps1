# Registra una entrada en BITACORA_VIVA.md (registro perpetuo, REGLAS.md).
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\registrar.ps1 -Tipo avance -Mensaje "descripcion"
# FIX 2026-12-01: verifica la escritura ANTES de imprimir "REGISTRADO" (antes fallaba silencioso).
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('avance', 'decision', 'error', 'verificacion')]
    [string]$Tipo,

    [Parameter(Mandatory = $true)]
    [string]$Mensaje
)

$log = Join-Path (Split-Path -Parent $PSScriptRoot) 'BITACORA_VIVA.md'
$fecha = Get-Date -Format 'yyyy-MM-dd HH:mm'
$line = "- [$fecha] [$Tipo] $Mensaje"

# Escritura UTF8 sin BOM via .NET (mas fiable que Add-Content en PS 5.1)
$ok = $false
try {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::AppendAllText($log, $line + "`r`n", $utf8NoBom)
    # Verificar que la linea quedo escrita
    $tail = [System.IO.File]::ReadAllLines($log, [System.Text.Encoding]::UTF8)
    if ($tail.Count -gt 0 -and $tail[-1] -eq $line) { $ok = $true }
} catch {
    Write-Output ("FALLO al escribir: " + $_.Exception.Message)
}

if ($ok) {
    Write-Output "REGISTRADO en BITACORA_VIVA.md:"
    Write-Output $line
    exit 0
} else {
    Write-Output "ERROR: la entrada NO quedo en BITACORA_VIVA.md. Copia manualmente:"
    Write-Output $line
    exit 1
}
