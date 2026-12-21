# Auditoria autoevolucion - 2026-12-21

## a) Estado de la regresion
- Comando: `python scripts\test_regresion_autoevolucion.py`
- Resultado: **40/40 PASS, 0 FAIL** (exit 0)
- Cobertura: 11 modulos compilan, 19 facultades E53, control de calidad (valido >=70, sin audio <70), estructura llm_router con Nemotron campeon.

## b) Watchdogs activos conocidos (segun tarea, no verificados en esta auditoria acotada)
1. pipeline-auto-arbitraje - cada 1h aprox.
2. watchdog-llm-kaggle - cada 6h aprox.
3. bybit-estrategias cada 20min
4. youtube-monitor
5. autoevolucion_diaria 09:00 (schtasks fractal_autoevolucion_diaria)

## c) 3 mejoras propuestas priorizadas
1. P1 - `scripts/test_regresion_autoevolucion.py`: agregar chequeo de staleness de salidas de watchdogs (timestamp ultimo run < umbral por watchdog) para detectar fallos silenciosos; imprimir WARN sin romper el 40/40.
2. P1 - `scripts/llm_router.py` (solo lectura aqui): documentar en cabecera que Nimble/Nemotron puede timear >300s y que el failover a Groq qwen3.8-27b es el camino esperado; verificar `salud()` tras reinicio.
3. P2 - `out/autoevolucion/`: agregar regla de rotacion/retencion (ej. conservar ultimas 30 auditorias) y generar esta auditoria desde `scripts/autoevolucion_diaria.ps1` para no depender de ejecucion manual.

## d) 2 riesgos de fallo silencioso
1. Watchdog que sigue "activo" en el scheduler pero su script falla al inicio (cuota ETAPA3, DNS Kaggle, venv ausente): el scheduler registra exito de programa sin salida util; mitigacion: exit code + archivo de estado con timestamp y alerta si no avanza.
2. Tarea diaria schtasks que no corre si la PC esta apagada/suspendida a las 09:00 y no tiene "run as soon as possible": se pierde el dia sin evidencia; mitigacion: habilitarcatch-up al iniciar sesion + heartbeat en `out/autoevolucion/estado.json`.

Costo USD 0. Sin push. Sin tocar evolution_engine.py ni codigo productivo.
