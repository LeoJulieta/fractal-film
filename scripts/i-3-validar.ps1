# I.3 - comparacion postint vs fixed-revalidate y h0sim + flips vs pristine
$ErrorActionPreference = 'Stop'
$post = Get-Content 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27\ws\evidence\postint\raw-results.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$fixedRev = Get-Content 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25\ws\evidence\fixed-revalidate\raw-results.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$h0sim = Get-Content 'C:\Users\Usuario\AppData\Local\Temp\opencode\phase-f-2026-11-27\ws\evidence\h0sim\raw-results.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$pris = Get-Content 'C:\Users\Usuario\AppData\Local\Temp\opencode\audit-verify-receipt-2026-11-25\ws\evidence\pristine-revalidate\raw-results.json' -Raw -Encoding UTF8 | ConvertFrom-Json

function Compare-Suites($a, $b, $label) {
    $diffs = 0
    foreach ($t in $a) {
        $o = $b | Where-Object { $_.id -eq $t.id } | Select-Object -First 1
        if (-not $o) { Write-Host ("  {0}: SIN PAR" -f $t.id); $diffs++; continue }
        $same = ($t.exit_code -eq $o.exit_code) -and ($t.verdict -eq $o.verdict) -and (($t.findings -join '|') -eq ($o.findings -join '|'))
        if (-not $same) {
            $diffs++
            Write-Host ("  {0}: DIF exit {1}->{2} v {3}->{4}" -f $t.id, $o.exit_code, $t.exit_code, $o.verdict, $t.verdict)
        }
    }
    Write-Host ("  " + $label + " diferencias: " + $diffs)
    return $diffs
}

Write-Output "=== I.3.1 postint vs fixed-revalidate (esperado: 1 dif = ruta A-5) ==="
$d1 = Compare-Suites $post $fixedRev 'postint/fixed-revalidate'
Write-Output "=== I.3.2 postint vs h0sim (drill H0, esperado: 0) ==="
$d2 = Compare-Suites $post $h0sim 'postint/h0sim'

Write-Output ""
Write-Output "=== I.3.3 FLIPS postint vs pristine (esperados 6) ==="
$flips = @()
foreach ($t in $post) {
    $o = $pris | Where-Object { $_.id -eq $t.id } | Select-Object -First 1
    if ($o -and ($t.verdict -ne $o.verdict)) { $flips += ($t.id + " " + $o.verdict + "->" + $t.verdict) }
}
Write-Output ("flips: " + $flips.Count)
$flips | ForEach-Object { Write-Output ("  " + $_) }
$expected = @('A-2 ACCEPT->REJECT','A-4 ACCEPT->REJECT','A-5 ACCEPT->REJECT','A-6b ACCEPT->REJECT','A-8 ACCEPT->REJECT','A-11a ACCEPT->REJECT')
$flipsOk = (($flips | Sort-Object) -join '|') -eq (($expected | Sort-Object) -join '|')
Write-Output ("flips == esperados: " + $flipsOk)

Write-Output ""
Write-Output "=== I.3.4 Regresiones preservadas ==="
$h0 = $post | Where-Object { $_.id -eq 'H-0' }
$a10c = $post | Where-Object { $_.id -eq 'A-10c' }
$a12a = $post | Where-Object { $_.id -eq 'A-12a' }
$b0 = $post | Where-Object { $_.id -eq 'B-0' }
Write-Output ("H-0 : exit=" + $h0.exit_code + " verdict=" + $h0.verdict + " (esperado 0/ACCEPT)")
Write-Output ("A-10c: exit=" + $a10c.exit_code + " verdict=" + $a10c.verdict + " (esperado 0/ACCEPT)")
Write-Output ("A-12a: exit=" + $a12a.exit_code + " (esperado 1)")
Write-Output ("B-0 : exit=" + $b0.exit_code + " verdict=" + $b0.verdict + " findings=" + $b0.findings.Count + " (esperado 2/REJECT, anomalia preexistente)")
$regsOk = ($h0.exit_code -eq 0 -and $h0.verdict -eq 'ACCEPT' -and $a10c.exit_code -eq 0 -and $a10c.verdict -eq 'ACCEPT' -and $a12a.exit_code -eq 1 -and $b0.exit_code -eq 2 -and $b0.verdict -eq 'REJECT')
Write-Output ("regresiones OK: " + $regsOk)

$d1Ok = ($d1 -le 1)  # unico permitido: mensaje A-5 con ruta workspace distinta (audit ws vs phase-f ws)
$allOk = ($d1Ok -and $d2 -eq 0 -and $flipsOk -and $regsOk -and $post.Count -eq 23)
Write-Output ""
Write-Output ("=== I.3 TODO OK: " + $allOk + " ===")
exit $(if ($allOk) { 0 } else { 1 })
