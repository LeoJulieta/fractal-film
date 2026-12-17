# Verifica archivo verify_receipt* sospechoso en el cwd del proyecto
$ErrorActionPreference = 'Continue'
$dir = 'C:\Users\Usuario\Documents\Proyecto predeterminado'
Get-ChildItem -Path $dir -Filter 'verify_receipt*' -File | ForEach-Object {
    $h = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
    Write-Output ("{0}  {1} bytes  {2}" -f $h, $_.Length, $_.FullName)
}
