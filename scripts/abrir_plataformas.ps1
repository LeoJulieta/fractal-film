# abrir_plataformas.ps1 — 1 comando: abre las paginas de registro REALES
# (Clickworker + Fiverr). NO crea cuentas, NO ingresa datos, NO hace transacciones.
# Solo abre el navegador para que el usuario registre su cuenta manualmente.

$paginas = @(
    @{ Nombre = "Clickworker (registro - ruta rapida al primer centavo)"; Url = "https://www.clickworker.com" },
    @{ Nombre = "Fiverr (gig agente_ia $10/$35/$75)";                  Url = "https://www.fiverr.com" }
)

foreach ($p in $paginas) {
    Write-Host ("Abriendo: " + $p.Nombre + " -> " + $p.Url)
    Start-Process $p.Url
}

Write-Host ""
Write-Host "Siguientes pasos manuales:"
Write-Host "  1. Clickworker: registrar cuenta + tests de calificacion (~15-20 min). Plan: out/clickworker_plan.md"
Write-Host "  2. Fiverr: crear cuenta + publicar gig agente_ia. Plan: out/fiverr_plan_agente_ia.md"
Write-Host "  3. Antes de cada tarea Clickworker: python scripts\task_scheduler.py --siguiente"
