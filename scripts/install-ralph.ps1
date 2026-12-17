# Instalar Ralph (loop autónomo para OpenCode)
# Ejecutar como: powershell.exe -NoProfile -ExecutionPolicy Bypass -File install-ralph.ps1
$ErrorActionPreference = 'Continue'

Write-Output "=============================================="
Write-Output "INSTALADOR: Ralph (loop autónomo para OpenCode)"
Write-Output "=============================================="
Write-Output ""

# 1. Verificar Go (Ralph está escrito en Go)
Write-Output "[1/4] Verificando Go..."
try {
    $goVer = (go version 2>$null).Trim()
    if ($goVer) {
        Write-Output "  Go encontrado: $goVer"
    } else {
        Write-Output "  Go NO encontrado. Instalando via winget..."
        winget install Golang.Go --silent --accept-package-agreements --accept-source-agreements 2>$null
        $goVer = (go version 2>$null).Trim()
        if (-not $goVer) {
            Write-Output "  ERROR: No se pudo instalar Go. Instalalo manualmente desde https://golang.org/dl/"
            exit 1
        }
        Write-Output "  Go instalado: $goVer"
    }
} catch {
    Write-Output "  ERROR verificando Go: $_"
    exit 1
}

# 2. Instalar Ralph via go install
Write-Output "[2/4] Instalando Ralph..."
try {
    go install github.com/kylemclaren/ralph/cmd/ralph@latest 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Output "  ERROR: go install falló. Probando clonar y compilar..."
        $ralphDir = "$env:USERPROFILE\ralph"
        if (-not (Test-Path $ralphDir)) {
            git clone https://github.com/kylemclaren/ralph.git $ralphDir 2>$null
        }
        Set-Location $ralphDir
        go build -o ralph.exe ./cmd/ralph 2>$null
        if ($LASTEXITCODE -ne 0) {
            Write-Output "  ERROR: No se pudo compilar Ralph."
            exit 1
        }
        Write-Output "  Ralph compilado en: $ralphDir\ralph.exe"
        Write-Output "  Agregalo a tu PATH manualmente."
    } else {
        Write-Output "  Ralph instalado via go install."
    }
} catch {
    Write-Output "  ERROR instalando Ralph: $_"
    exit 1
}

# 3. Verificar instalación
Write-Output "[3/4] Verificando instalación..."
$ralphVer = (ralph version 2>$null).Trim()
if ($ralphVer) {
    Write-Output "  Ralph versión: $ralphVer"
} else {
    Write-Output "  ADVERTENCIA: ralph no está en el PATH. Agregá el directorio de Go bin a tu PATH."
    Write-Output "  Go bin típicamente está en: $env:USERPROFILE\go\bin"
}

# 4. Inicializar Ralph en el proyecto sandbox
Write-Output "[4/4] Inicializando Ralph en opencode-sandbox..."
$sandboxDir = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
if (Test-Path $sandboxDir) {
    Set-Location $sandboxDir
    ralph init 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Output "  Ralph inicializado en el sandbox."
    } else {
        Write-Output "  Ralph init falló (puede estar ya inicializado)."
    }
} else {
    Write-Output "  Directorio sandbox no encontrado: $sandboxDir"
}

Write-Output ""
Write-Output "=============================================="
Write-Output "INSTALACIÓN COMPLETADA"
Write-Output "=============================================="
Write-Output ""
Write-Output "PRÓXIMOS PASOS:"
Write-Output "  1. Agregá el bin de Go a tu PATH si no está: $env:USERPROFILE\go\bin"
Write-Output "  2. Verificá: ralph version"
Write-Output "  3. Creá un PRD con tus tareas: ralph add -t 'Tarea 1' ..."
Write-Output "  4. Ejecutá el loop: ralph run --agent opencode"
Write-Output ""
Write-Output "Cada iteración de Ralph activará un turno de OpenCode (yo),"
Write-output "que leerá el PRD, ejecutará las tareas y reportará de vuelta."
