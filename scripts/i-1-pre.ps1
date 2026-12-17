# I.1 - Precondiciones de la integracion real (checkout objetivo)
$ErrorActionPreference = 'Stop'
$co = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
$iDir = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-i-2026-11-27'
$origSha = 'ED7ED15C5600EF2BE533B60BABD37309195FE212CBE7C350A89B25C8F5C566E0'
$fixedSha = '697C630FBE8DFA7192BB0F1B62CE3020976B51361D8BCD70BE96BCC8F4EF4301'
$head = '3b9fe34af90c97a033d8bc146b5e76592a469931'

New-Item -ItemType Directory -Force -Path $iDir | Out-Null
$backupDir = Join-Path $iDir 'backup'
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

Write-Output "=== I.1.1 HEAD Y ESTADO GIT ==="
$actualHead = (git -C $co rev-parse HEAD).Trim()
$staged = (git -C $co diff --cached --name-only | Measure-Object -Line).Lines
Write-Output ("HEAD: " + $actualHead)
Write-Output ("staged: " + $staged)
$headOk = ($actualHead -eq $head)
$stagedOk = ($staged -eq 0)
Write-Output ("HEAD esperado: " + $headOk)
Write-Output ("staged 0: " + $stagedOk)

Write-Output ""
Write-Output "=== I.1.2 SHA ORIGINAL Y CANDIDATO ==="
$srcOrig = Join-Path $co 'verify_receipt.py'
$srcFixed = Join-Path $co 'verify_receipt_fixed.py'
$origActual = (Get-FileHash -Path $srcOrig -Algorithm SHA256).Hash
$fixedActual = (Get-FileHash -Path $srcFixed -Algorithm SHA256).Hash
Write-Output ("original: " + $origActual)
Write-Output ("candidato: " + $fixedActual)
$origOk = ($origActual -eq $origSha)
$fixedOk = ($fixedActual -eq $fixedSha)
Write-Output ("original esperado: " + $origOk)
Write-Output ("candidato esperado: " + $fixedOk)

Write-Output ""
Write-Output "=== I.1.3 DESTINO EXACTO ==="
Write-Output ("destino: " + $srcOrig)
$destOk = ((Split-Path $srcOrig -Leaf) -eq 'verify_receipt.py' -and (Split-Path (Split-Path $srcOrig -Parent) -Leaf) -eq 'opencode-sandbox-execution-hardening-2026-11-16-check')
Write-Output ("destino confirmado: " + $destOk)

Write-Output ""
Write-Output "=== I.1.4 BACKUP EXTERNO AL CHECKOUT ==="
$backupFile = Join-Path $backupDir 'verify_receipt.py.orig'
Copy-Item -Path $srcOrig -Destination $backupFile -Force
$backupSha = (Get-FileHash -Path $backupFile -Algorithm SHA256).Hash
Write-Output ("backup: " + $backupFile)
Write-Output ("backup SHA: " + $backupSha)
$backupOk = ($backupSha -eq $origSha)
Write-Output ("backup == original: " + $backupOk)

Write-Output ""
Write-Output "=== I.1.5 MATRIZ PRE DEL CHECKOUT (sin .git) ==="
$pre = @{}
Get-ChildItem -Path $co -Recurse -File -Force | Where-Object { $_.FullName -notmatch '\\\.git\\' } | ForEach-Object {
    $rel = $_.FullName.Substring($co.Length + 1)
    $pre[$rel] = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
}
$prePath = Join-Path $iDir 'matriz-PRE.json'
$pre | ConvertTo-Json | Set-Content -Path $prePath -Encoding UTF8
Write-Output ("archivos PRE: " + $pre.Count + " -> " + $prePath)

Write-Output ""
Write-Output "=== I.1.6 PROCESOS CONCURRENTES ==="
$procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*opencode-sandbox-execution-hardening-2026-11-16-check*' -and $_.ProcessId -ne $PID }
if ($procs) {
    $procs | ForEach-Object { Write-Output ("  PID " + $_.ProcessId + ": " + $_.Name + " / " + $_.CommandLine.Substring(0, [Math]::Min(150, $_.CommandLine.Length))) }
    Write-Output "PROCESOS CONCURRENTES DETECTADOS - detenerse"
    exit 1
}
Write-Output "sin procesos concurrentes que referencien el checkout"

Write-Output ""
Write-Output "=== I.1.7 RESUMEN PRECONDICIONES ==="
$allOk = $headOk -and $stagedOk -and $origOk -and $fixedOk -and $destOk -and $backupOk
Write-Output ("TODAS LAS PRECONDICIONES OK: " + $allOk)
if (-not $allOk) {
    Write-Output "PRECONDICION FALLIDA - detenerse"
    exit 1
}
Write-Output "PRECONDICIONES CUMPLIDAS - proceder a I.2"
exit 0
