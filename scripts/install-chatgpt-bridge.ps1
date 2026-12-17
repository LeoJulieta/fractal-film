# Instalar ChatGPT Bridge (DrA1ex) + dependencias
# Ejecutar como: powershell.exe -NoProfile -ExecutionPolicy Bypass -File install-chatgpt-bridge.ps1
$ErrorActionPreference = 'Continue'

$bridgeDir = "$env:USERPROFILE\chatgpt-bridge"
$nodeVersion = '20'

Write-Output "=============================================="
Write-Output "INSTALADOR: ChatGPT Bridge (DrA1ex)"
Write-Output "=============================================="
Write-Output ""

# 1. Verificar Node.js
Write-Output "[1/6] Verificando Node.js..."
try {
    $nodeVer = (node --version 2>$null).Trim()
    if ($nodeVer) {
        Write-Output "  Node.js encontrado: $nodeVer"
    } else {
        Write-Output "  Node.js NO encontrado. Instalando..."
        winget install OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements 2>$null
        $nodeVer = (node --version 2>$null).Trim()
        if (-not $nodeVer) {
            Write-Output "  ERROR: No se pudo instalar Node.js. Instalalo manualmente desde https://nodejs.org/"
            exit 1
        }
        Write-Output "  Node.js instalado: $nodeVer"
    }
} catch {
    Write-Output "  ERROR verificando Node.js: $_"
    exit 1
}

# 2. Crear directorio del bridge
Write-Output "[2/6] Creando directorio del bridge..."
if (-not (Test-Path $bridgeDir)) {
    New-Item -ItemType Directory -Force -Path $bridgeDir | Out-Null
}
Write-Output "  Directorio: $bridgeDir"

# 3. Clonar o descargar el bridge
Write-Output "[3/6] Descargando chatgpt-bridge..."
$bridgeRepo = Join-Path $bridgeDir 'chatgpt-bridge'
if (-not (Test-Path $bridgeRepo)) {
    # Intentar git clone
    $cloneResult = git clone https://github.com/DrA1ex/chatgpt-bridge.git $bridgeRepo 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Output "  Git no disponible o falló el clone. Descargando ZIP..."
        $zipPath = Join-Path $env:TEMP 'chatgpt-bridge.zip'
        Invoke-WebRequest -Uri 'https://github.com/DrA1ex/chatgpt-bridge/archive/refs/heads/main.zip' -OutFile $zipPath
        Expand-Archive -Path $zipPath -DestinationPath $bridgeDir -Force
        Rename-Item -Path (Join-Path $bridgeDir 'chatgpt-bridge-main') -NewName $bridgeRepo -ErrorAction SilentlyContinue
        Remove-Item $zipPath -Force -ErrorAction SilentlyContinue
    }
}
Write-Output "  Bridge descargado en: $bridgeRepo"

# 4. Instalar dependencias npm
Write-Output "[4/6] Instalando dependencias npm..."
Set-Location $bridgeRepo
npm install 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Output "  ERROR: npm install falló. Revisá manualmente."
    exit 1
}
Write-Output "  Dependencias instaladas."

# 5. Instalar la extensión del bridge
Write-Output "[5/6] Instalando extensión de Chrome..."
try {
    npm run extension:install 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Output "  Extensión instalada."
    } else {
        Write-Output "  Extensión no se pudo instalar automáticamente. Instalala manualmente:"
        Write-Output "    - Abrí chrome://extensions"
        Write-Output "    - Habilitá 'Modo desarrollador'"
        Write-Output "    - Cargá descomprimida: $bridgeRepo\extension"
    }
} catch {
    Write-Output "  Extensión: instalala manualmente desde $bridgeRepo\extension"
}

# 6. Crear script de inicio del bridge
Write-Output "[6/6] Creando script de inicio..."
$startScript = Join-Path $bridgeDir 'start-bridge.ps1'
$startContent = @"
# Iniciar ChatGPT Bridge
$ErrorActionPreference = 'Continue'
Set-Location '$bridgeRepo'
Write-Output "Iniciando ChatGPT Bridge en http://127.0.0.1:8080..."
npm start
"@
$startContent | Set-Content -Path $startScript -Encoding UTF8

Write-Output ""
Write-Output "=============================================="
Write-Output "INSTALACIÓN COMPLETADA"
Write-Output "=============================================="
Write-Output ""
Write-Output "PRÓXIMOS PASOS (vos los hacés):"
Write-Output "  1. Abrí Chrome y asegurate de estar logueado en https://chatgpt.com"
Write-Output "  2. Abrí chrome://extensions, habilitá 'Modo desarrollador'"
Write-Output "  3. Cargá descomprimida: $bridgeRepo\extension"
Write-Output "  4. En la pestaña de ChatGPT, pegá el BRIDGE_TOKEN que muestra el bridge"
Write-Output "  5. Ejecutá: $startScript"
Write-Output "  6. Verificá: curl http://127.0.0.1:8080/health"
Write-Output ""
Write-Output "Luego avisame y configuro OpenCode para usar el bridge como provider."
