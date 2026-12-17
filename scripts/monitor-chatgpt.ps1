# monitor-chatgpt.ps1 - Registro de chequeos cada 5 minutos (automatizacion OpenCode)
# LIMITACION: este script se ejecuta en contexto de shell (sin modelo LLM activo).
# No puede leer el DOM de la pestaña de ChatGPT (eso requiere tools.browse en un turno activo).
# Solo registra fecha/hora de cada disparo y deja constancia para el proximo turno del modelo.

$ErrorActionPreference = 'Continue'
$logDir = 'C:\Users\Usuario\AppData\Local\Temp\opencode\chatgpt-monitor'
$logFile = Join-Path $logDir 'chatgpt-log.txt'
$stateFile = Join-Path $logDir 'estado-monitor.json'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$fecha = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$linea = "[$fecha] === CHEQUEO AUTOMATIZADO (cada 5 min) ==="

# Verificar si existe alguna pestaña de Chrome con ChatGPT (solo constancia, no lectura de contenido)
$linea += " | Modo: registro de disparo (sin lectura de contenido de mensaje)"
$linea += " | Requiere turno activo del modelo para leer la pestaña con tools.browse"

try {
    Add-Content -Path $logFile -Value $linea
    Add-Content -Path $logFile -Value ""

    $estado = @{
        ultimoChequeo       = $fecha
        disparaCada         = '5 minutos'
        script              = 'monitor-chatgpt.ps1'
        logFile             = $logFile
        metodo              = 'automation.create (shell, sin modelo LLM activo)'
        lecturaContenido    = false
        nota                = 'El modelo LLM solo corre durante turnos activos. Esta automatizacion solo registra disparos.'
        proximoDisparo      = 'cada 5 minutos mientras la automatizacion este activa'
    }
    $estado | ConvertTo-Json -Depth 5 | Set-Content -Path $stateFile -Encoding UTF8

    Write-Output "Monitor OK: $fecha"
}
catch {
    $err = "[$fecha] ERROR: $($_.Exception.Message)"
    Add-Content -Path $logFile -Value $err
    Write-Output $err
}
