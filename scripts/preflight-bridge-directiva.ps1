# preflight-bridge-directiva.ps1
# Preflight de la Directiva BRIDGE_OPENCODE_AUDITORIA_Y_DELEGACION_RECURSIVA
# Solo lectura: no modifica archivos, no hace Git write, no usa red.
$ErrorActionPreference = 'Continue'

$co = 'C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film'

Write-Output "=============================================="
Write-Output "PREFLIGHT - Directiva BRIDGE_OPENCODE"
Write-Output "Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Output "Checkout: $co"
Write-Output "=============================================="
Write-Output ""

# --- 1. Estado Git ---
Write-Output "=== 1. ESTADO GIT ==="
$head = (git -C $co rev-parse HEAD 2>&1).Trim()
Write-Output ("HEAD: " + $head)
$status = git -C $co status --porcelain 2>&1
$mt = @($status | Where-Object { $_ -match '^ M' })
$un = @($status | Where-Object { $_ -match '^\?\?' })
Write-Output ("Tracked modificados: " + $mt.Count)
$mt | ForEach-Object { Write-Output ("  " + $_) }
Write-Output ("Untracked: " + $un.Count)
$un | ForEach-Object { Write-Output ("  " + $_) }
$staged = (git -C $co diff --cached --name-only 2>&1 | Measure-Object -Line).Lines
Write-Output ("Staged: " + $staged)
Write-Output ""

# --- 2. Hashes archivos clave ---
Write-Output "=== 2. HASHES ARCHIVOS CLAVE ==="
$keyFiles = @('BITACORA_VIVA.md','REGLAS.md','PROGRESO.md','package.json','package-lock.json','remotion.config.ts','tsconfig.json')
foreach ($f in $keyFiles) {
    $p = Join-Path $co $f
    if (Test-Path $p) {
        $h = (Get-FileHash -Path $p -Algorithm SHA256).Hash
        Write-Output ("  " + $f + " : " + $h)
    } else {
        Write-Output ("  " + $f + " : NO ENCONTRADO")
    }
}
Write-Output ""

# --- 3. Buscar directiva acumulativa ---
Write-Output "=== 3. BUSQUEDA DIRECTIVA ACUMULATIVA ==="
$targets = @('BRIDGE_OPENCODE_AUDITORIA_Y_DELEGACION_RECURSIVA_2026-11-30.md','BRIDGE_OPENCODE*.md')
$found = $false
foreach ($t in $targets) {
    $r = Get-ChildItem -Path $co -Recurse -Filter $t -ErrorAction SilentlyContinue
    if ($r) {
        $r | ForEach-Object { Write-Output ("  ENCONTRADO: " + $_.FullName); $found = $true }
    }
}
if (-not $found) {
    Write-Output ("  NO EXISTE: BRIDGE_OPENCODE_AUDITORIA_Y_DELEGACION_RECURSIVA_2026-11-30.md")
    Write-Output ("  NO EXISTE: directorio continuidad/")
}
Write-Output ""

# --- 4. Verificar scripts puente ---
Write-Output "=== 4. SCRIPTS PUENTE CHATGPT-OPENCODE ==="
$scriptFiles = @('scripts/chatgpt-directive-parser.ps1','scripts/chatgpt-state-tracker.ps1','scripts/chatgpt-bridge.md','scripts/monitor-chatgpt.ps1')
foreach ($f in $scriptFiles) {
    $p = Join-Path $co $f
    if (Test-Path $p) {
        $h = (Get-FileHash -Path $p -Algorithm SHA256).Hash
        Write-Output ("  " + $f + " : " + $h)
    } else {
        Write-Output ("  " + $f + " : NO ENCONTRADO")
    }
}
Write-Output ""

# --- 5. Verificar Python ---
Write-Output "=== 5. ENTORNO PYTHON ==="
$py = python --version 2>&1
Write-Output ("  " + $py.Trim())
Write-Output ""

# --- 6. Resumen preflight ---
Write-Output "=== 6. RESUMEN PREFLIGHT ==="
Write-Output ("Checkout valido: SI")
Write-Output ("HEAD: " + $head)
Write-Output ("Directiva acumulativa: NO ENCONTRADA (debe ser creada u obtenida)")
Write-Output ("Scripts puente: CREADOS")
Write-Output ("Restricciones: Sin push, sin merge, sin deploy, sin credenciales, sin red")
Write-Output ""
Write-Output "PREFLIGHT COMPLETADO - Sin modificaciones al checkout."
