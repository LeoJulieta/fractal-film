# H0.2 - comparacion h0sim vs fixed-revalidate (G4)
$ErrorActionPreference = 'Stop'
$new = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27\ws\evidence\h0sim\raw-results.json'
$old = 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25\ws\evidence\fixed-revalidate\raw-results.json'

$a = Get-Content $new -Raw -Encoding UTF8 | ConvertFrom-Json
$b = Get-Content $old -Raw -Encoding UTF8 | ConvertFrom-Json

$diffs = 0
foreach ($t in $a) {
    $o = $b | Where-Object { $_.id -eq $t.id } | Select-Object -First 1
    if (-not $o) { Write-Output ("{0}: SIN PAR" -f $t.id); $diffs++; continue }
    $sameExit = ($t.exit_code -eq $o.exit_code)
    $sameVerdict = ($t.verdict -eq $o.verdict)
    $sameFind = (($t.findings -join '|') -eq ($o.findings -join '|'))
    if (-not ($sameExit -and $sameVerdict -and $sameFind)) {
        $diffs++
        Write-Output ("{0}: DIF exit {1}->{2} v {3}->{4}" -f $t.id, $o.exit_code, $t.exit_code, $o.verdict, $t.verdict)
        Write-Output ("   old: " + ($o.findings -join ' ; '))
        Write-Output ("   new: " + ($t.findings -join ' ; '))
    }
}
Write-Output ("diferencias totales: " + $diffs)
if ($diffs -eq 0) { Write-Output "G4 OK: h0sim IDENTICO a fixed-revalidate en los 23 tests" }

Write-Output ""
Write-Output "=== Resumen veredictos h0sim ==="
$a | Group-Object verdict | ForEach-Object { Write-Output ("  " + $_.Name + ": " + $_.Count) }
Write-Output ("tests: " + $a.Count)
