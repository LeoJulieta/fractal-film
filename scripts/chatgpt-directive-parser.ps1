# chatgpt-directive-parser.ps1
# Extrae directivas de ChatGPT desde un archivo de texto (copiado de la pestaña)
# Valida permisos según REGLAS.md y genera un plan de acción ejecutable localmente.
# Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/chatgpt-directive-parser.ps1 -InputFile <ruta>

$ErrorActionPreference = 'Continue'

param(
    [Parameter(Mandatory=$true)]
    [string]$InputFile,

    [Parameter(Mandatory=$false)]
    [string]$StateFile = 'C:\Users\Usuario\AppData\Local\Temp\opencode\chatgpt-state.json',

    [Parameter(Mandatory=$false)]
    [string]$CheckoutRoot = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
)

# --- Cargar estado previo (directivas ya procesadas) ---
$state = @{ processed = @{} }
if (Test-Path $StateFile) {
    try {
        $state = Get-Content $StateFile -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch { }
}

# --- Leer entrada ---
if (-not (Test-Path $InputFile)) {
    Write-Output "ERROR: No se encontró el archivo de entrada: $InputFile"
    exit 1
}
$text = Get-Content $InputFile -Raw -Encoding UTF8

# --- Detectar directivas ---
$directives = @()
$lines = $text -split "`n"
$currentDirective = $null
$inDirectiveBlock = $false

foreach ($line in $lines) {
    # Detectar inicio de directiva (DIRECTIVA N.º, Fase, Autorizo, etc.)
    if ($line -match 'DIRECTIVA\s*N[uú]mero?\s*\d+' -or $line -match 'Fase\s+[A-Z]+\b' -or $line -match 'Autorizo' -or $line -match 'Directiva\s+N') {
        if ($currentDirective) { $directives += $currentDirective }
        $currentDirective = @{
            header = $line.Trim()
            content = @()
            code = $null
            authorized = $false
            prohibited = $false
        }
        $inDirectiveBlock = $true
        continue
    }

    if ($inDirectiveBlock -and $currentDirective) {
        # Buscar código de comprobación
        if ($line -match 'Código de comprobación:\s*(.+)') {
            $currentDirective.code = $Matches[1].Trim()
        }
        # Buscar autorización
        if ($line -match '(Autorizo|Autorización|AUTORIZO|AUTORIZACIÓN)') {
            $currentDirective.authorized = $true
        }
        # Buscar prohibiciones
        if ($line -match '(Prohibido|PROHIBIDO|No autoriza|NO autoriza|sin autorización)') {
            $currentDirective.prohibited = $true
        }
        $currentDirective.content += $line
    }
}
if ($currentDirective) { $directives += $currentDirective }

# --- Filtrar directivas nuevas (no procesadas) ---
$newDirectives = @()
foreach ($d in $directives) {
    $hash = ($d.header + '|' + ($d.code | Out-String)) | Get-FileHash -Algorithm SHA256 | Select-Object -ExpandProperty Hash
    if (-not $state.processed.Contains($hash)) {
        $d.hash = $hash
        $newDirectives += $d
        $state.processed[$hash] = $true
    }
}

# --- Generar plan de acción ---
Write-Output "=============================================="
Write-Output "CHATGPT DIRECTIVE PARSER - PLAN DE ACCIÓN"
Write-Output "=============================================="
Write-Output "Archivo: $InputFile"
Write-Output "Directivas encontradas: $($directives.Count)"
Write-Output "Directivas nuevas: $($newDirectives.Count)"
Write-Output ""

foreach ($d in $newDirectives) {
    Write-Output "--- Directiva: $($d.header)"
    Write-Output "  Código: $($d.code)"
    Write-Output "  Autorizada: $($d.authorized)"
    Write-Output "  Prohibida: $($d.prohibited)"
    Write-Output "  Hash: $($d.hash)"
    Write-Output ""

    # Evaluar si es ejecutable localmente
    $canExecute = $true
    $reasons = @()

    if ($d.prohibited) {
        $canExecute = $false
        $reasons += "Contiene prohibición explícita"
    }
    if (-not $d.authorized) {
        $canExecute = $false
        $reasons += "Sin autorización explícita"
    }
    # Detectar operaciones prohibidas en el contenido
    $content = ($d.content -join "`n")
    if ($content -match '(push|commit|merge|deploy|despliegue|git\s+push|git\s+commit)') {
        $canExecute = $false
        $reasons += "Contiene operaciones Git de escritura (push/commit/merge)"
    }
    if ($content -match '(red|network|curl|wget|invoke-webrequest|http)') {
        $canExecute = $false
        $reasons += "Contiene operaciones de red"
    }

    if ($canExecute) {
        Write-Output "  [EJECUTABLE] Puede procesarse localmente"
        Write-Output "  Acciones sugeridas:"
        Write-Output "    - Registrar en BITACORA_VIVA.md"
        Write-Output "    - Ejecutar scripts locales del checkout (sin Git write)"
        Write-Output "    - Validar con suites de prueba existentes"
    } else {
        Write-Output "  [BLOQUEADO] No ejecutar localmente"
        foreach ($r in $reasons) { Write-Output "    - $r" }
    }
    Write-Output ""
}

# --- Guardar estado actualizado ---
$state | ConvertTo-Json -Depth 5 | Set-Content -Path $StateFile -Encoding UTF8

Write-Output "Estado guardado en: $StateFile"
Write-Output "Total directivas procesadas hasta ahora: $($state.processed.Count)"

exit 0
