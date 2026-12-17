# Compara resultados fasef vs fixed-revalidate (validacion previa)
$ErrorActionPreference = 'Stop'
$new = 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27\ws\evidence\fasef\raw-results.json'
$old = 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25\ws\evidence\fixed-revalidate\raw-results.json'

$a = Get-Content $new -Raw -Encoding UTF8 | ConvertFrom-Json
$b = Get-Content $old -Raw -Encoding UTF8 | ConvertFrom-Json

Write-Output ("nuevo: {0} tests  |  previo: {1} tests" -f $a.Count, $b.Count)

$diffs = 0
foreach ($t in $a) {
    $o = $b | Where-Object { $_.id -eq $t.id } | Select-Object -First 1
    if (-not $o) { Write-Output ("{0}: SIN PAR EN PREVIO" -f $t.id); $diffs++; continue }
    $sameExit = ($t.exit_code -eq $o.exit_code)
    $sameVerdict = ($t.verdict -eq $o.verdict)
    $sameFindings = (($t.findings -join '|') -eq ($o.findings -join '|'))
    if (-not ($sameExit -and $sameVerdict -and $sameFindings)) {
        $diffs++
        Write-Output ("{0}: DIFERENCIA exit {1}->{2} verdict {3}->{4}" -f $t.id, $o.exit_code, $t.exit_code, $o.verdict, $t.verdict)
        Write-Output ("   previo:  {0}" -f ($o.findings -join ' ; '))
        Write-Output ("   nuevo :  {0}" -f ($t.findings -join ' ; '))
    }
}
if ($diffs -eq 0) { Write-Output "IDENTICO: exit/verdict/findings iguales en los 23 tests" }

Write-Output ""
Write-Output "=== B-0 hallazgos (nuevo) ==="
$b0 = $a | Where-Object { $_.id -eq 'B-0' } | Select-Object -First 1
Write-Output ("exit={0} verdict={1}" -f $b0.exit_code, $b0.verdict)
$b0.findings | ForEach-Object { Write-Output ("  " + $_) }

Write-Output ""
Write-Output "=== Conteos por veredicto (nuevo) ==="
$a | Group-Object verdict | ForEach-Object { Write-Output ("  {0}: {1}" -f $_.Name, $_.Count) }
