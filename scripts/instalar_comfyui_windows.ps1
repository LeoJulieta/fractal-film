# ==============================================================================
# INSTALAR COMFYUI + STABLE VIDEO DIFFUSION EN WINDOWS (GRATIS E ILIMITADO)
# ==============================================================================
# Este script instala todo lo necesario para generar videos con IA localmente
# en tu PC Windows. Costo: $0. Sin límites. Funciona sin internet después de
# la instalación inicial.
#
# Requisitos previos:
#   - Windows 10/11
#   - GPU NVIDIA (recomendado) o CPU (más lento pero funciona)
#   - Al menos 8 GB RAM (16 GB recomendado)
#   - 20 GB espacio libre en disco
#
# Uso:
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\instalar_comfyui_windows.ps1
# ==============================================================================

$ErrorActionPreference = "Stop"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  INSTALANDO COMFYUI + STABLE VIDEO DIFFUSION" -ForegroundColor Cyan
Write-Host "  Generación de video con IA - GRATIS E ILIMITADO" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Verificar Python
Write-Host "[1/5] Verificando Python..." -ForegroundColor Yellow
$pythonPath = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonPath) {
    Write-Host "  Python no encontrado. Instalando Python 3.11..." -ForegroundColor Yellow
    # Descargar e instalar Python
    $url = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
    $installer = "$env:TEMP\python_installer.exe"
    Invoke-WebRequest -Uri $url -OutFile $installer
    Start-Process -FilePath $installer -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1" -Wait
    Write-Host "  Python instalado. Reinicie PowerShell y ejecute este script nuevamente." -ForegroundColor Green
    exit
} else {
    Write-Host "  Python encontrado: $($pythonPath.Version)" -ForegroundColor Green
}

# 2. Verificar Git
Write-Host "[2/5] Verificando Git..." -ForegroundColor Yellow
$gitPath = Get-Command git -ErrorAction SilentlyContinue
if (-not $gitPath) {
    Write-Host "  Git no encontrado. Instalando Git..." -ForegroundColor Yellow
    $url = "https://github.com/git-for-windows/git/releases/download/v2.47.1/Git-2.47.1-64-bit.exe"
    $installer = "$env:TEMP\git_installer.exe"
    Invoke-WebRequest -Uri $url -OutFile $installer
    Start-Process -FilePath $installer -ArgumentList "/VERYSILENT /NORESTART" -Wait
    Write-Host "  Git instalado. Reinicie PowerShell y ejecute este script nuevamente." -ForegroundColor Green
    exit
} else {
    Write-Host "  Git encontrado." -ForegroundColor Green
}

# 3. Crear directorio de ComfyUI
Write-Host "[3/5] Creando directorio de ComfyUI..." -ForegroundColor Yellow
$comfyDir = "$env:USERPROFILE\ComfyUI"
if (-not (Test-Path $comfyDir)) {
    New-Item -ItemType Directory -Path $comfyDir | Out-Null
}
Set-Location $comfyDir

# 4. Clonar ComfyUI
Write-Host "[4/5] Clonando repositorio de ComfyUI..." -ForegroundColor Yellow
if (-not (Test-Path "$comfyDir\.git")) {
    git clone https://github.com/comfyanonymous/ComfyUI.git .
} else {
    Write-Host "  ComfyUI ya está clonado. Actualizando..." -ForegroundColor Yellow
    git pull
}

# 5. Instalar dependencias de Python
Write-Host "[5/5] Instalando dependencias de Python..." -ForegroundColor Yellow
pip install -r requirements.txt

# 6. Instalar nodos personalizados para video
Write-Host "[6/5] Instalando nodos para video..." -ForegroundColor Yellow
$customNodesDir = "$comfyDir\custom_nodes"
if (-not (Test-Path $customNodesDir)) {
    New-Item -ItemType Directory -Path $customNodesDir | Out-Null
}

# ComfyUI-VideoHelperSuite (para manejar video)
if (-not (Test-Path "$customNodesDir\ComfyUI-VideoHelperSuite")) {
    git clone https://github.com/kijai/ComfyUI-VideoHelperSuite.git "$customNodesDir\ComfyUI-VideoHelperSuite"
}

# ComfyUI-AnimateDiff-Efficient (para video a partir de imágenes)
if (-not (Test-Path "$customNodesDir\ComfyUI-AnimateDiff-Efficient")) {
    git clone https://github.com/kijai/ComfyUI-AnimateDiff-Efficient.git "$customNodesDir\ComfyUI-AnimateDiff-Efficient"
}

# Instalar dependencias de los nodos personalizados
foreach ($nodeDir in Get-ChildItem -Path $customNodesDir -Directory) {
    $reqFile = "$($nodeDir.FullName)\requirements.txt"
    if (Test-Path $reqFile) {
        Write-Host "  Instalando dependencias para $($nodeDir.Name)..." -ForegroundColor Yellow
        pip install -r $reqFile
    }
}

# 7. Descargar modelos base (opcional - el usuario puede descargar más después)
Write-Host "[7/5] Descargando modelos base..." -ForegroundColor Yellow
$modelsDir = "$comfyDir\models"
if (-not (Test-Path $modelsDir)) {
    New-Item -ItemType Directory -Path $modelsDir | Out-Null
}

# Modelos de Stable Diffusion 1.5 (base para video)
$sdModelsDir = "$modelsDir\checkpoints"
if (-not (Test-Path $sdModelsDir)) {
    New-Item -ItemType Directory -Path $sdModelsDir | Out-Null
}

# Descargar modelo base SD 1.5 (pequeño, ~4 GB)
$sdModelUrl = "https://huggingface.co/runwayml/stable-diffusion-v1-5/resolve/main/v1-5-pruned-emaonly.safetensors"
$sdModelPath = "$sdModelsDir\v1-5-pruned-emaonly.safetensors"
if (-not (Test-Path $sdModelPath)) {
    Write-Host "  Descargando modelo SD 1.5 (4 GB, puede tardar)..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri $sdModelUrl -OutFile $sdModelPath
}

# Modelos de AnimateDiff
$animateDir = "$modelsDir\annotators"
if (-not (Test-Path $animateDir)) {
    New-Item -ItemType Directory -Path $animateDir | Out-Null
}

# 8. Crear script de inicio rápido
Write-Host "[8/5] Creando script de inicio rápido..." -ForegroundColor Yellow
$startScript = @"
@echo off
cd /d "%USERPROFILE%\ComfyUI"
python main.py --listen 0.0.0.0 --port 8188
"@
$startScript | Out-File -FilePath "$comfyDir\iniciar_comfyui.bat" -Encoding ASCII

# 9. Crear archivo de configuración para el agente de GitHub
Write-Host "[9/5] Creando configuración para el agente de GitHub..." -ForegroundColor Yellow
$configDir = "$env:USERPROFILE\Documents\Proyecto predeterminado\fractal-film\out\comfyui_config"
if (-not (Test-Path $configDir)) {
    New-Item -ItemType Directory -Path $configDir | Out-Null
}

$config = @{
    comfyui_path = $comfyDir
    comfyui_url = "http://127.0.0.1:8188"
    models_dir = "$modelsDir"
    output_dir = "$comfyDir\output"
    custom_nodes_dir = "$customNodesDir"
    python_path = (Get-Command python).Path
    pip_path = (Get-Command pip).Path
} | ConvertTo-Json -Depth 5

$config | Out-File -FilePath "$configDir\config.json" -Encoding UTF8

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  INSTALACIÓN COMPLETADA" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Para iniciar ComfyUI:" -ForegroundColor Yellow
Write-Host "  1. Ejecutar: $comfyDir\iniciar_comfyui.bat" -ForegroundColor Yellow
Write-Host "  2. Abrir en navegador: http://127.0.0.1:8188" -ForegroundColor Yellow
Write-Host ""
Write-Host "Para generar videos con IA:" -ForegroundColor Yellow
Write-Host "  1. Abrir ComfyUI en el navegador" -ForegroundColor Yellow
Write-Host "  2. Cargar un workflow de video (AnimateDiff o Stable Video Diffusion)" -ForegroundColor Yellow
Write-Host "  3. Ingresar el prompt y generar" -ForegroundColor Yellow
Write-Host ""
Write-Host "Configuración para el agente de GitHub:" -ForegroundColor Yellow
Write-Host "  $configDir\config.json" -ForegroundColor Yellow
Write-Host ""
Write-Host "============================================================" -ForegroundColor Green