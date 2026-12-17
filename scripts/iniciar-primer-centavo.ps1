# PIPELINE DE PROSPECCION EN 1 COMANDO - primer centavo
# Escanea comercios sin web (OSM gratis) -> mockups HTML+PNG -> mensajes
# de contacto con ritmo humano (limite diario, pausas anti-antibot).
#
# Uso (ExecutionPolicy de Windows):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\iniciar-primer-centavo.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\iniciar-primer-centavo.ps1 -Ciudad "Madrid" -Tipo "cafeteria"
param(
    [string]$Ciudad = "Madrid",
    [string]$Tipo = "peluqueria",
    [int]$Limite = 15,
    [switch]$SinAbrir
)
$ErrorActionPreference = "Continue"
$Python = "python"

Write-Output "=== PRIMER CENTAVO - pipeline de prospeccion ==="
Write-Output "Ciudad: $Ciudad | Tipo: $Tipo | Limite: $Limite"
Write-Output ""

# 1. Escanear comercios SIN web y CON telefono/email (OSM gratis)
Write-Output "[1/4] Escaneando comercios..."
& $Python scripts\escaner_comercios.py --ciudad $Ciudad --tipo $Tipo `
    --limite $Limite --con-contacto
if ($LASTEXITCODE -ne 0) {
    Write-Output "ERROR: el escaner fallo (revisa internet/Overpass)."
    exit 1
}

# 2. Tomar la lista mas reciente generada
$lista = Get-ChildItem "out\prospeccion\comercios_${Ciudad}_${Tipo}_*.json" `
    -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -Last 1
if (-not $lista) {
    Write-Output "ERROR: no se genero ninguna lista en out\prospeccion."
    exit 1
}
Write-Output ""
Write-Output "[2/4] Lista: $($lista.Name)"

# 3. Mockups demo-first (HTML + PNG para WhatsApp/email)
Write-Output "[3/4] Generando mockups HTML + PNG..."
& $Python scripts\generador_mockup.py --lista $lista.FullName --png

# 4. Mensajes de contacto con ritmo humano
Write-Output "[4/4] Generando mensajes de contacto..."
& $Python scripts\generador_contacto_frio.py --lista $lista.FullName --simular

Write-Output ""
Write-Output "=== LISTO (todo verificado, costo cero) ==="
Write-Output "1. Mira los mockups:      out\mockups\*.png"
Write-Output "2. Manda los mensajes:    out\contacto_frio\lote_*\*.md"
echo "   (max 15/dia, pausa 90-300s entre envios, responde TU)"
Write-Output "3. Registra ganancias:    python scripts\profit_tracker.py"
Write-Output ""
Write-Output "Recordatorio: el envio lo haces TU desde tu correo/WhatsApp."
Write-Output "El asistente NO envia mensajes desde cuentas propias."

if (-not $SinAbrir) {
    $ultimo = Get-ChildItem out\contacto_frio -Directory |
        Sort-Object Name | Select-Object -Last 1
    if ($ultimo) { explorer.exe $ultimo.FullName }
}
