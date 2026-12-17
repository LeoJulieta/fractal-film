$m = "CHEQUEO CHATGPT (aut_234abd227001VpoCMi7SbQ023D, cada 20min): sesion 'Auditoria del preflight (15)' revisada - no hay mensajes nuevos desde el chequeo previo (08:15). Directiva H ya ejecutada previamente (04:45). Sin nueva directiva para ejecutar. 13 chequeos consecutivos sin novedad."
Add-Content -Path BITACORA_VIVA.md -Value ("- [2026-12-02 08:35] [verificacion] CHATGPT CHECK: sin novedad - " + $m) -Encoding UTF8
Write-Output "REGISTRADO en BITACORA_VIVA.md"
