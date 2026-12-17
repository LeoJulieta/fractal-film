# Wrapper para automatizacion del monitor de YouTube (refresca PATH y corre el ciclo).
$env:Path = [System.Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path','User')
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
python scripts\youtube_monitor_ciclo.py --max 2
exit $LASTEXITCODE
