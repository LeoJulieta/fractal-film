"""
Task Scheduler — Programador de tareas con límite de frecuencia
===============================================================
Te ayuda a espaciar manualmente tus tareas entre plataformas para no
activar alarmas de detección de bots (máximo 1 tarea cada 20 minutos).

Uso:
    python scripts/task_scheduler.py --registrar --plataforma Clickworker --tarea "Etiquetado de imágenes"
    python scripts/task_scheduler.py --siguiente
    python scripts/task_scheduler.py --reporte
"""

import argparse
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

LOGS_DIR = Path("logs")
RESULTS_DIR = Path("out")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

SCHEDULE_FILE = RESULTS_DIR / "task_schedule.json"
LIMITE_MINUTOS = 20  # Mínimo entre tareas para no activar alarmas


def cargar_historial() -> list[dict]:
    if SCHEDULE_FILE.exists():
        with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def guardar_historial(historial: list[dict]):
    with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
        json.dump(historial, f, indent=2, ensure_ascii=False)


def registrar_tarea(plataforma: str, tarea: str, notas: str = ""):
    """Registra una tarea ejecutada con timestamp."""
    historial = cargar_historial()
    ahora = datetime.now(timezone.utc)

    registro = {
        "timestamp": ahora.isoformat(),
        "plataforma": plataforma,
        "tarea": tarea,
        "notas": notas,
    }

    historial.append(registro)
    guardar_historial(historial)

    print(f"[OK] Tarea registrada: {plataforma} | {tarea}")
    print(f"[OK] Timestamp: {ahora.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"[OK] Próxima tarea disponible después de {LIMITE_MINUTOS} minutos.")
    return registro


def tiempo_hasta_siguiente() -> tuple[bool, int | None]:
    """
    Retorna (puede_ejecutar_ahora, minutos_restantes).
    Si puede_ejecutar_ahora es True, minutos_restantes es None.
    """
    historial = cargar_historial()
    if not historial:
        return True, None

    ultima = historial[-1]
    ultima_hora = datetime.fromisoformat(ultima["timestamp"])
    ahora = datetime.now(timezone.utc)
    transcurrido = ahora - ultima_hora
    minutos_transcurridos = int(transcurrido.total_seconds() / 60)

    if minutos_transcurridos >= LIMITE_MINUTOS:
        return True, None

    minutos_restantes = LIMITE_MINUTOS - minutos_transcurridos
    return False, minutos_restantes


def siguiente_tarea():
    """Indica si se puede ejecutar una tarea ahora o cuánto esperar."""
    puede, minutos = tiempo_hasta_siguiente()

    print("\n" + "=" * 50)
    print("ESTADO DEL PROGRAMADOR DE TAREAS")
    print("=" * 50)

    if puede:
        print("[OK] Puedes ejecutar una tarea AHORA.")
        print(f"[OK] Limite respetado: {LIMITE_MINUTOS} minutos entre tareas.")
    else:
        print(f"[ESPERA] Esperá {minutos} minuto(s) más antes de la próxima tarea.")
        print(f"[ESPERA] Limite: {LIMITE_MINUTOS} minutos entre tareas para no activar alarmas.")

    print("=" * 50)
    return puede, minutos


def reporte():
    """Muestra reporte de tareas ejecutadas."""
    historial = cargar_historial()
    if not historial:
        print("\nNo hay tareas registradas aún.")
        return

    print("\n" + "=" * 60)
    print("REPORTE DE TAREAS EJECUTADAS")
    print("=" * 60)

    por_plataforma: dict[str, int] = {}
    for h in historial:
        p = h["plataforma"]
        por_plataforma[p] = por_plataforma.get(p, 0) + 1

    print(f"Total de tareas: {len(historial)}")
    print("\nPor plataforma:")
    for plataforma, cantidad in sorted(por_plataforma.items()):
        print(f"  {plataforma}: {cantidad} tarea(s)")

    print("\nÚltimas 5 tareas:")
    for h in historial[-5:]:
        ts = datetime.fromisoformat(h["timestamp"])
        print(f"  {ts.strftime('%Y-%m-%d %H:%M UTC')} | {h['plataforma']} | {h['tarea']}")

    puede, minutos = tiempo_hasta_siguiente()
    print("\n" + "-" * 60)
    if puede:
        print("Próxima tarea: PUEDE EJECUTARSE AHORA")
    else:
        print(f"Próxima tarea: en {minutos} minuto(s)")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Programador de tareas con límite de 20 min")
    parser.add_argument("--registrar", action="store_true", help="Registrar una tarea ejecutada")
    parser.add_argument("--plataforma", type=str, default="N/A", help="Plataforma donde se hizo la tarea")
    parser.add_argument("--tarea", type=str, default="Tarea sin nombre", help="Descripción de la tarea")
    parser.add_argument("--notas", type=str, default="", help="Notas adicionales")
    parser.add_argument("--siguiente", action="store_true", help="Ver si se puede ejecutar una tarea ahora")
    parser.add_argument("--reporte", action="store_true", help="Ver reporte de tareas")
    args = parser.parse_args()

    if args.registrar:
        puede, minutos = tiempo_hasta_siguiente()
        if not puede:
            print(f"\n[ADVERTENCIA] Faltan {minutos} minuto(s) para la próxima tarea.")
            print(f"[ADVERTENCIA] Respeta el límite de {LIMITE_MINUTOS} minutos para no activar alarmas.")
            respuesta = input("\n¿Registrar igual? (s/n): ").strip().lower()
            if respuesta != "s":
                print("Registro cancelado.")
                return
        registrar_tarea(args.plataforma, args.tarea, args.notas)

    if args.siguiente:
        siguiente_tarea()

    if args.reporte or (not args.registrar and not args.siguiente and not args.reporte):
        reporte()


if __name__ == "__main__":
    main()