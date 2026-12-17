# chatgpt-state-tracker.ps1
# Gestiona el estado de directivas de ChatGPT ya procesadas.
# Evita reprocesar la misma directiva dos veces.
# Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/chatgpt-state-tracker.ps1 -Action <list|clear|check> [-Hash <hash>]

$ErrorActionPreference = 'Continue'

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('list','clear','check')]
    [string]$Action,

    [Parameter(Mandatory=$false)]
    [string]$Hash,

    [Parameter(Mandatory=$false)]
    [string]$StateFile = 'C:\Users\Usuario\AppData\Local\Temp\opencode\chatgpt-state.json'
)

if (-not (Test-Path $StateFile)) {
    $state = @{ processed = @{} }
    $state | ConvertTo-Json -Depth 5 | Set-Content -Path $StateFile -Encoding UTF8
    Write-Output "Estado inicial creado en: $StateFile"
    exit 0
}

$state = Get-Content $StateFile -Raw -Encoding UTF8 | ConvertFrom-Json

switch ($Action) {
    'list' {
        Write-Output "Directivas procesadas: $($state.processed.Count)"
        foreach ($k in $state.processed.Keys) {
            Write-Output "  - $k"
        }
    }
    'clear' {
        $state = @{ processed = @{} }
        $state | ConvertTo-Json -Depth 5 | Set-Content -Path $StateFile -Encoding UTF8
        Write-Output "Estado limpiado."
    }
    'check' {
        if (-not $Hash) {
            Write-Output "ERROR: Se requiere -Hash para la acción 'check'"
            exit 1
        }
        if ($state.processed.Contains($Hash)) {
            Write-Output "YA_PROCESADA: $Hash"
            exit 0
        } else {
            Write-Output "NUEVA: $Hash"
            exit 1
        }
    }
}
