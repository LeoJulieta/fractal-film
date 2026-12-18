# Deploy del Worker proxy en Cloudflare (gratis). Ejecutar con:
# powershell -NoProfile -ExecutionPolicy Bypass -File scripts\deploy_gateway_cloudflare.ps1
#
# Requiere cuenta Cloudflare (crear en dashboard, sin tarjeta) y Node.js 18+.
# Los secretos NO se guardan en el repo: se hacen secretos del Worker.
# GATEWAY_TOKEN se genera aqui y se guarda en .keys/gateway_token.txt (gitignore).

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location -Path $root

Write-Host "== 0. herramientas =="
$node = node -v 2>$null
if (-not $node) { Write-Host "FALTA NODE. Instala Node.js 18+ (winget install OpenJS.NodeJS.LTS)." -ForegroundColor Red; exit 1 }
Write-Host "Node: $node"

Write-Host "== 1. login Cloudflare (si es la primera vez) =="
Write-Host "Si nunca has hecho login: npx wrangler login (abre navegador)."
$ans = Read-Host "¿Ya hiciste login? (s/n)"
if ($ans -ne "s") { Write-Host "Saliendo. Haz 'npx wrangler login' y reejecuta."; exit 1 }

Write-Host "== 2. secretos =="
$keysDir = Join-Path $root ".keys"
if (-not (Test-Path $keysDir)) { New-Item -ItemType Directory -Path $keysDir | Out-Null }
$tokenFile = Join-Path $keysDir "gateway_token.txt"

if (Test-Path $tokenFile) {
  $gatewayToken = (Get-Content $tokenFile -Raw).Trim()
} else {
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  $buf = New-Object byte[] 32
  $rng.GetBytes($buf)
  $gatewayToken = ([System.BitConverter]::ToString($buf) -replace "-", "").ToLower()
  Set-Content -Path $tokenFile -Value $gatewayToken -Encoding ASCII
  Write-Host "GATEWAY_TOKEN generado y guardado en .keys/gateway_token.txt (NO versionar)."
}

$accountId = Read-Host "Cloudflare Account ID (dashboard > Right sidebar)"
$apiToken  = Read-Host "Cloudflare API Token (scopes: Workers:Write, Workers AI:Read/Write, Account:Read)"

function Set-Secret($name, $value) {
  # wrangler secret put lee el valor de stdin cuando no es TTY
  $proc = Start-Process npx -ArgumentList "wrangler","secret","put",$name -PassThru -NoNewWindow
  $proc.StandardInput.WriteLine($value)
  $proc.StandardInput.Close()
  $proc.WaitForExit()
  if ($proc.ExitCode -ne 0) { Write-Host "FAIL secret $name (exit $($proc.ExitCode))" -ForegroundColor Red; return $false }
  Write-Host "PASS secret $name"
  return $true
}

$ok = $true
$ok = (Set-Secret "CLOUDFLARE_ACCOUNT_ID" $accountId) -and $ok
$ok = (Set-Secret "CLOUDFLARE_API_TOKEN"  $apiToken)  -and $ok
$ok = (Set-Secret "GATEWAY_TOKEN"          $gatewayToken) -and $ok
if (-not $ok) { Write-Host "Algun secreto fallo. Revisa scopes del token API." -ForegroundColor Red; exit 1 }

Write-Host "== 3. deploy =="
npx wrangler deploy
if ($LASTEXITCODE -ne 0) { Write-Host "FALLO EL DEPLOY. Revisa secretos y scopes." -ForegroundColor Red; exit 1 }

Write-Host "DEPLOY OK. URL: https://llm-gateway.<subdominio>.workers.dev"
Write-Host "Prueba: curl <URL>/health"
Write-Host "Con el token: -H ""Authorization: Bearer <GATEWAY_TOKEN>"" "