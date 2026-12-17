# G1 — comparacion original (pristine) vs fixed (fixed-revalidate) - solo lectura
$ErrorActionPreference = 'Stop'
$pris = 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25\ws\evidence\pristine-revalidate\raw-results.json'
$fix  = 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25\ws\evidence\fixed-revalidate\raw-results.json'

$a = Get-Content $pris -Raw -Encoding UTF8 | ConvertFrom-Json
$b = Get-Content $fix -Raw -Encoding UTF8 | ConvertFrom-Json

Write-Output ("pristine(original): {0} tests | fixed: {1} tests" -f $a.Count, $b.Count)
Write-Output ""
Write-Output "=== DIFERENCIAS exit/verdict/findings entre ORIGINAL y FIXED ==="
foreach ($t in $b) {
    $o = $a | Where-Object { $_.id -eq $t.id } | Select-Object -First 1
    if (-not $o) { Write-Output ("{0}: sin par pristine" -f $t.id); continue }
    $sameExit = ($t.exit_code -eq $o.exit_code)
    $sameVerdict = ($t.verdict -eq $o.verdict)
    $sameFind = (($t.findings -join '|') -eq ($o.findings -join '|'))
    if (-not ($sameExit -and $sameVerdict -and $sameFind)) {
        Write-Output ("--- {0}: exit {1}->{2}  verdict {3}->{4}" -f $t.id, $o.exit_code, $t.exit_code, $o.verdict, $t.verdict)
        Write-Output ("    ORIGINAL: {0}" -f (($o.findings | ForEach-Object { $_.Split(':')[0] }) -join ', '))
        Write-Output ("    FIXED   : {0}" -f (($t.findings | ForEach-Object { $_.Split(':')[0] }) -join ', '))
    }
}
Write-Output ""
Write-Output "=== RESUMEN VEREDICTOS ==="
Write-Output ("ORIGINAL: " + (($a | Group-Object verdict | ForEach-Object { $_.Name + '=' + $_.Count }) -join ', '))
Write-Output ("FIXED   : " + (($b | Group-Object verdict | ForEach-Object { $_.Name + '=' + $_.Count }) -join ', '))
