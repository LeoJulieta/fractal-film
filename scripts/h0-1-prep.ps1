# H0.1 - Preparacion: replica descartable + backup externo + matriz PRE (ASCII puro)
$ErrorActionPreference = 'Stop'
$co = 'C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check'
$h0 = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-h0-2026-11-27'
$replica = Join-Path $h0 'replica'
$backupDir = Join-Path $h0 'backup'
$origSha = 'ED7ED15C5600EF2BE533B60BABD37309195FE212CBE7C350A89B25C8F5C566E0'

if (Test-Path $replica) { Remove-Item $replica -Recurse -Force }
if (Test-Path $backupDir) { Remove-Item $backupDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $replica | Out-Null
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

# 1. Copiar TODO el checkout (excepto .git) a la replica - sin .git = sin git ops posibles
Get-ChildItem -Path $co -Force | Where-Object { $_.Name -ne '.git' } | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination $replica -Recurse -Force
}

# 2. Backup del verifier original FUERA de la replica
$srcOrig = Join-Path $co 'verify_receipt.py'
$backupFile = Join-Path $backupDir 'verify_receipt.py.orig'
Copy-Item -Path $srcOrig -Destination $backupFile -Force

Write-Output "=== H0.1 RUTAS ==="
Write-Output ("checkout original  : " + $co)
Write-Output ("replica descartable: " + $replica)
Write-Output ("backup externo     : " + $backupFile)
Write-Output ("rollback destino   : " + (Join-Path $replica 'verify_receipt.py'))

# 3. Verificar SHA del backup vs SHA original registrado
$backupSha = (Get-FileHash -Path $backupFile -Algorithm SHA256).Hash
$replicaVerifierSha = (Get-FileHash -Path (Join-Path $replica 'verify_receipt.py') -Algorithm SHA256).Hash
Write-Output ""
Write-Output "=== H0.1 VERIFICACION BACKUP ==="
Write-Output ("backup SHA     : " + $backupSha)
Write-Output ("esperado       : " + $origSha)
Write-Output ("replica SHA    : " + $replicaVerifierSha)
$okBackup = ($backupSha -eq $origSha)
$okReplica = ($replicaVerifierSha -eq $origSha)
Write-Output ("backup VALIDO  : " + $okBackup)
Write-Output ("replica VALIDA : " + $okReplica)
if (-not ($okBackup -and $okReplica)) {
    Write-Output "PRECONDICION FALLIDA - detenerse"
    exit 1
}

# 4. Matriz PRE de hashes de TODOS los archivos de la replica
$pre = @{}
Get-ChildItem -Path $replica -Recurse -File -Force | ForEach-Object {
    $rel = $_.FullName.Substring($replica.Length + 1)
    $pre[$rel] = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
}
$prePath = Join-Path $h0 'matriz-PRE.json'
$pre | ConvertTo-Json | Set-Content -Path $prePath -Encoding UTF8
Write-Output ""
Write-Output ("=== MATRIZ PRE: " + $pre.Count + " archivos en " + $prePath + " ===")
Write-Output ("verify_receipt.py PRE = " + $pre['verify_receipt.py'])
Write-Output ("verify_receipt_fixed.py PRE = " + $pre['verify_receipt_fixed.py'])
exit 0
