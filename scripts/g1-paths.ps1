# G1/G2 — revisa estilo de rutas de los manifests (solo lectura)
$ErrorActionPreference = 'Continue'
$co = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
foreach ($name in @('mission_pack.json', 'mission_pack_integrity.json')) {
    $p = Join-Path $co $name
    if (-not (Test-Path $p)) { continue }
    $j = Get-Content $p -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Output ("=== " + $name + " (mission_id=" + $j.mission_id + ", entries=" + $j.file_manifest.Count + ") ===")
    foreach ($e in $j.file_manifest) {
        $flags = @()
        if ([System.IO.Path]::IsPathRooted($e.path)) { $flags += 'ABSOLUTE' }
        if ($e.path -match '\.\.') { $flags += 'DOTDOT' }
        $tag = if ($flags.Count) { ' [' + ($flags -join ',') + ']' } else { ' relativa' }
        Write-Output ("  " + $e.path + $tag)
    }
}
