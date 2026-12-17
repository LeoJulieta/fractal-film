"""
ECOSISTEMA MAESTRO - Orquestador de generacion de ganancias desde 1 centavo
============================================================================
Este script coordina todos los modulos del ecosistema. NO ejecuta transacciones
financieras ni se loguea en plataformas de terceros. Tu ejecutas con tus propias
credenciales y cuentas.

Estructura del ecosistema:
  1. opportunity_scanner.py  - Escanea oportunidades por categoría
  2. task_scheduler.py       - Programa tareas (máx 1 cada 20 min)
  3. profit_tracker.py       - Registra ganancias y genera reportes
  4. pipeline_categoria_e.py - Pipeline valor cero capital (microtareas, Fiverr, PromptBase)
  5. gig_generator_fiverr.py - Genera gigs para Fiverr
  6. prompts_generator_promptbase.py - Genera prompts para PromptBase
  7. demo_simulation.py      - Simulación offline sin riesgo

Uso:
    python scripts/ecosistema_maestro.py --modo plan
    python scripts/ecosistema_maestro.py --modo ejecutar --plataforma clickworker
    python scripts/ecosistema_maestro.py --modo reporte
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

LOGS_DIR = Path("logs")
RESULTS_DIR = Path("out")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

ECOSYSTEM_LOG = LOGS_DIR / "ecosistema.jsonl"
STATE_FILE = RESULTS_DIR / "ecosistema_estado.json"


def log_event(modulo: str, accion: str, detalle: str, estado: str = "ok"):
    timestamp = datetime.now(timezone.utc).isoformat()
    record = {
        "timestamp": timestamp,
        "modulo": modulo,
        "accion": accion,
        "detalle": detalle,
        "estado": estado,
    }
    with open(ECOSYSTEM_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"[{estado.upper()}] [{modulo}] {accion}: {detalle}")


def cargar_estado() -> dict:
    if STATE_FILE.exists():
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "modulos_ejecutados": [],
        "ganancia_total_usd": 0.0,
        "primer_centavo_alcanzado": False,
        "fecha_inicio": datetime.now(timezone.utc).isoformat(),
    }


def guardar_estado(estado: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(estado, f, indent=2, ensure_ascii=False)


def mostrar_menu_plan():
    """Muestra el plan completo del ecosistema."""
    print("\n" + "=" * 70)
    print("ECOSISTEMA MAESTRO - Plan de Generación de Ganancias desde 1 Centavo")
    print("=" * 70)
    print("\nMódulos disponibles:")
    modulos = [
        ("1", "opportunity_scanner.py", "Escanea oportunidades de arbitraje y microtareas (categorías A-E)"),
        ("2", "task_scheduler.py", "Programa tareas con límite de 1 cada 20 min (evita alarmas de bot)"),
        ("3", "profit_tracker.py", "Registra cada intento de ganancia y genera reporte consolidado"),
        ("4", "pipeline_categoria_e.py", "Pipeline valor cero capital: diagnóstico, plataformas, planes de acción"),
        ("5", "gig_generator_fiverr.py", "Genera gigs listos para Fiverr (5 tipos de servicios)"),
        ("6", "prompts_generator_promptbase.py", "Genera prompts listos para PromptBase (5 categorías)"),
        ("7", "demo_simulation.py", "Simulación offline sin riesgo financiero para validar lógica"),
    ]
    for num, mod, desc in modulos:
        print(f"  {num}. {mod}")
        print(f"     |-- {desc}")

    print("\n" + "-" * 70)
    print("PLATAFORMAS REALES INVESTIGADAS (datos 2026, sin alucinaciones):")
    plataformas = [
        ("Clickworker", "Microtareas", "$0.02–$0.20/tarea", "€5 retiro", "PayPal", "Sin espera de aprobación"),
        ("UserTesting", "Pruebas web/app", "$10/prueba (15-20 min)", "$0 retiro", "PayPal", "Prueba de ingreso NO paga"),
        ("Fiverr", "Gigs freelance", "$5–$500/gig", "$1 retiro", "PayPal/Banco", "Competencia por precio"),
        ("PromptBase", "Prompts IA", "$2–$50/prompt", "Variable", "Stripe", "Requiere aprobación de prompts"),
        ("Freecash", "Encuestas/ofertas", "Variable", "Bajo", "USDT/USDC/PayPal", "LatAm incluida"),
        ("Toloka", "Clasificación datos", "Variable", "Sin mínimo fijo", "PayPal (parcial)", "Pagos bajos iniciales"),
        ("Microworkers", "Microtareas", "$0.10–$1.50/tarea", "$9 retiro", "PayPal/Payoneer", "Pagos semanales"),
        ("Amazon MTurk", "Microtareas", "Centavos/tarea", "Variable", "Amazon Pay/Banco", "Limitado fuera EEUU"),
    ]
    for nombre, tipo, pago, retiro, metodo, dolor in plataformas:
        print(f"  * {nombre} ({tipo}): {pago} | Retiro {retiro} | {metodo} | Dolor: {dolor}")

    print("\n" + "=" * 70)
    print("ESTRATEGIA RECOMENDADA PARA PRIMER CENTAVO (más rápido):")
    print("  1. Regístrate en Clickworker hoy (sin espera).")
    print("  2. Usa task_scheduler.py antes de cada tarea (límite 20 min).")
    print("  3. Registra ganancias con profit_tracker.py.")
    print("  4. En paralelo, crea gigs en Fiverr para ingresos escalables.")
    print("=" * 70)


def ejecutar_modulo(modulo: str, args: list[str] = None):
    """Ejecuta un script del ecosistema como subprocess."""
    script_path = Path("scripts") / modulo
    if not script_path.exists():
        print(f"[ERROR] El script {modulo} no existe en scripts/")
        return False

    cmd = [sys.executable, str(script_path)]
    if args:
        cmd.extend(args)

    print(f"\n[EJECUTANDO] {modulo} {' '.join(args) if args else ''}")
    print("-" * 60)

    try:
        resultado = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(resultado.stdout)
        if resultado.stderr:
            print("[STDERR]", resultado.stderr)
        log_event("ecosistema_maestro", "ejecutar_modulo", f"{modulo} {' '.join(args) if args else ''}", "ok" if resultado.returncode == 0 else "error")
        return resultado.returncode == 0
    except Exception as e:
        print(f"[ERROR] No se pudo ejecutar {modulo}: {e}")
        log_event("ecosistema_maestro", "ejecutar_modulo", f"{modulo}: {e}", "error")
        return False


def modo_plan():
    mostrar_menu_plan()
    log_event("ecosistema_maestro", "modo_plan", "Plan del ecosistema mostrado")


def modo_ejecutar(plataforma: str):
    """Guía al usuario para ejecutar en una plataforma específica."""
    print("\n" + "=" * 70)
    print(f"MODO EJECUTAR - Plataforma: {plataforma.upper()}")
    print("=" * 70)

    guia = {
        "clickworker": {
            "pasos": [
                "1. Ve a clickworker.com y regístrate con tu email.",
                "2. Completa tu perfil al 100%.",
                "3. Haz los tests de calificación (gramática, lógica).",
                "4. Antes de cada tarea: python scripts/task_scheduler.py --siguiente",
                "5. Toma la tarea en Clickworker.",
                "6. Después: python scripts/task_scheduler.py --registrar --plataforma Clickworker --tarea '<nombre>'",
                "7. Registra ganancia: python scripts/profit_tracker.py --record --strategy Clickworker --category E --asset '<tarea>' --actual-profit <monto> --status success --platform Clickworker",
            ],
            "nota": "Clickworker no requiere espera de aprobación. Puedes empezar hoy mismo.",
        },
        "fiverr": {
            "pasos": [
                "1. Ve a fiverr.com y regístrate como vendedor.",
                "2. Genera tu gig: python scripts/gig_generator_fiverr.py --servicio prompts --personalizar '<tu nicho>'",
                "3. Copia el título, descripción y paquetes al crear el Gig en Fiverr.",
                "4. Publica y espera el primer pedido.",
                "5. Cuando entregues, pide reseña de 5 estrellas.",
                "6. Registra ganancia: python scripts/profit_tracker.py --record --strategy Fiverr --category E --asset '<gig>' --actual-profit <monto> --status success --platform Fiverr",
            ],
            "nota": "Fiverr no garantiza ventas inmediatas, pero el potencial es el más alto a mediano plazo.",
        },
        "promptbase": {
            "pasos": [
                "1. Ve a promptbase.com y regístrate como creador.",
                "2. Genera prompts: python scripts/prompts_generator_promptbase.py --generar --categoria marketing --cantidad 5",
                "3. Sube los prompts para aprobación en PromptBase.",
                "4. Una vez aprobados, fija precios ($2–$50).",
                "5. Registra ganancia por cada venta.",
            ],
            "nota": "PromptBase requiere aprobación de prompts antes de venderse.",
        },
        "usertesting": {
            "pasos": [
                "1. Ve a usertesting.com y regístrate como tester.",
                "2. Completa tu perfil demográfico.",
                "3. Haz la prueba de ingreso (NO se paga).",
                "4. Espera aprobación (3-7 días).",
                "5. Completa pruebas de 15-20 min narrando en voz alta.",
                "6. Recibe $10 por prueba vía PayPal.",
            ],
            "nota": "Pago más alto por hora, pero requiere aprobación previa.",
        },
    }

    clave = plataforma.lower()
    if clave not in guia:
        print(f"[AVISO] No hay guía específica para '{plataforma}'. Usa el modo plan para ver opciones.")
        return

    g = guia[clave]
    for paso in g["pasos"]:
        print(f"  {paso}")
    print(f"\nNota: {g['nota']}")

    log_event("ecosistema_maestro", "modo_ejecutar", f"Guía para {plataforma} mostrada")


def modo_reporte():
    """Genera reporte consolidado del ecosistema."""
    print("\n" + "=" * 70)
    print("REPORTE CONSOLIDADO - ECOSISTEMA MAESTRO")
    print("=" * 70)

    estado = cargar_estado()
    print(f"Fecha de inicio: {estado.get('fecha_inicio', 'N/A')}")
    print(f"Módulos ejecutados: {', '.join(estado.get('modulos_ejecutados', [])) or 'Ninguno'}")
    print(f"Ganancia total registrada: {estado.get('ganancia_total_usd', 0)} USD")
    print(f"¿Primer centavo alcanzado?: {'SI' if estado.get('primer_centavo_alcanzado') else 'NO'}")

    # También mostrar reporte del profit tracker
    try:
        from scripts.profit_tracker import generate_report
        reporte_pt = generate_report()
        print("\n--- Reporte de Profit Tracker ---")
        print(f"Total de intentos: {reporte_pt['total_attempts']}")
        print(f"Ganancia real total: {reporte_pt['total_actual_profit_usd']} USD")
        print(f"Tasa de éxito: {reporte_pt['success_rate_percent']}%")
    except Exception as e:
        print(f"\n[AVISO] No se pudo cargar reporte de Profit Tracker: {e}")

    print("\n" + "=" * 70)
    log_event("ecosistema_maestro", "modo_reporte", "Reporte consolidado generado")


def modo_estado():
    """Muestra el estado actual del ecosistema."""
    estado = cargar_estado()
    print("\n" + "=" * 70)
    print("ESTADO DEL ECOSISTEMA")
    print("=" * 70)
    print(json.dumps(estado, indent=2, ensure_ascii=False))
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(description="Ecosistema Maestro - Generación de ganancias desde 1 centavo")
    parser.add_argument("--modo", choices=["plan", "ejecutar", "reporte", "estado"], default="plan",
                        help="Modo de ejecución (default: plan)")
    parser.add_argument("--plataforma", type=str, help="Plataforma para modo ejecutar (clickworker, fiverr, promptbase, usertesting)")
    parser.add_argument("--modulo", type=str, help="Módulo específico a ejecutar")
    parser.add_argument("--args", type=str, default="", help="Argumentos adicionales para el módulo")
    args = parser.parse_args()

    if args.modo == "plan":
        modo_plan()
    elif args.modo == "ejecutar":
        if not args.plataforma:
            print("[ERROR] Debes especificar --plataforma para modo ejecutar")
            print("Plataformas disponibles: clickworker, fiverr, promptbase, usertesting")
            return
        modo_ejecutar(args.plataforma)
    elif args.modo == "reporte":
        modo_reporte()
    elif args.modo == "estado":
        modo_estado()

    if args.modulo:
        modulo_args = args.args.split() if args.args else []
        ejecutar_modulo(args.modulo, modulo_args)


if __name__ == "__main__":
    main()