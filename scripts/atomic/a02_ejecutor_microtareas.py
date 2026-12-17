# -*- coding: utf-8 -*-
"""A02 - Ejecutor de micro-tareas rotativas del chequeo evolutivo (atomico, costo $0).

Reutiliza el patron de a01_diagnostico.py (rutas via Path(__file__).resolve(),
print seguro cp1252, argparse). Lee out/chatgpt_check_state.json (UTF-8-BOM)
y scripts/micro_tareas.json, ejecuta UNA tarea del ciclo rotativo, registra el
resultado en out/atomic/a02_microtareas.jsonl y rota el estado preservando
el BOM UTF-8 y todos los demas campos intactos.

Uso:
    python scripts/atomic/a02_ejecutor_microtareas.py --dry-run   # ver tarea sin tocar nada
    python scripts/atomic/a02_ejecutor_microtareas.py             # ejecutar 1 tarea

Reglas: costo $0, sin push, sin cuentas, sin archivos _registrar_*.ps1,
sin tocar BITACORA_VIVA.md ni opencode.json ni el router :1100.
Nunca devuelve exit != 0: cualquier excepcion se registra en el jsonl y
devuelve 0 para no romper automatizaciones shell.
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Rutas absolutas derivadas del propio script (NUNCA rutas relativas)
BASE = Path(__file__).resolve().parent.parent.parent
STATE = BASE / "out" / "chatgpt_check_state.json"
MICRO_TAREAS = BASE / "scripts" / "micro_tareas.json"
ATOMIC_DIR = BASE / "out" / "atomic"
JSONL = ATOMIC_DIR / "a02_microtareas.jsonl"

TIMEOUT_S = 120  # segundos por tarea shell
BOM = b"\xef\xbb\xbf"


def p(msg):
    """Print seguro en consola Windows cp1252."""
    try:
        sys.stdout.write(str(msg) + "\n")
        sys.stdout.flush()
    except UnicodeEncodeError:
        sys.stdout.buffer.write((str(msg) + "\n").encode("utf-8", errors="replace"))


def cargar_estado():
    """Devuelve (datos, tenia_bom). utf-8-sig tolera el BOM de Windows."""
    raw = STATE.read_bytes()
    tenia_bom = raw.startswith(BOM)
    datos = json.loads(raw.decode("utf-8-sig", errors="replace"))
    return datos, tenia_bom


def guardar_estado(datos, tenia_bom):
    """Reescribe el JSON preservando el BOM UTF-8 original (si existia)."""
    encoded = json.dumps(datos, ensure_ascii=False, indent=4).encode("utf-8")
    if tenia_bom:
        encoded = BOM + encoded
    STATE.write_bytes(encoded)


def append_jsonl(registro):
    """Append de un registro JSON en una linea (UTF-8)."""
    ATOMIC_DIR.mkdir(parents=True, exist_ok=True)
    with open(JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def resumen_de(texto, limite=200):
    """Colapsa espacios y trunca el resumen a <=200 chars (cola = resultado)."""
    t = " ".join(str(texto or "").split())
    if not t:
        return "(sin salida)"
    return t[-limite:] if len(t) > limite else t


def ejecutar_shell(comando):
    """Ejecuta un comando shell con cwd=raiz del proyecto y timeout 120s."""
    try:
        r = subprocess.run(comando, shell=True, cwd=str(BASE),
                           timeout=TIMEOUT_S, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        salida = (r.stdout or "").strip()
        if r.stderr and r.stderr.strip():
            salida = (salida + " | " if salida else "") + r.stderr.strip()
        return r.returncode, resumen_de(salida or "(sin salida)")
    except subprocess.TimeoutExpired:
        return -1, "TIMEOUT %ds al ejecutar comando" % TIMEOUT_S
    except Exception as e:
        return -2, "%s: %s" % (type(e).__name__, e)


def main():
    ap = argparse.ArgumentParser(
        description="A02 ejecutor de micro-tareas rotativas (atomico, costo $0)")
    ap.add_argument("--dry-run", action="store_true",
                    help="muestra la tarea que correria sin ejecutar ni modificar nada")
    args = ap.parse_args()

    # --- 1) Cargar estado y tareas ---
    estado, tenia_bom = cargar_estado()
    doc = json.loads(MICRO_TAREAS.read_text(encoding="utf-8-sig"))
    tareas = doc.get("tareas") or []
    n = len(tareas)
    if n == 0:
        append_jsonl({"fecha": datetime.now().isoformat(timespec="seconds"),
                      "id_tarea": "ERROR", "tipo": "error", "exit_code": 1,
                      "resumen": "micro_tareas.json sin tareas"})
        p("A02: scripts/micro_tareas.json no contiene tareas")
        return 0

    i = int(estado.get("micro_tarea_indice", 0) or 0) % n
    tarea = tareas[i]
    id_tarea = tarea.get("id", "desconocida")
    tipo = tarea.get("tipo", "shell")

    # --- 3) Dry-run: solo informa, NO ejecuta ni modifica nada ---
    if args.dry_run:
        p("=== A02 DRY-RUN (sin ejecutar, sin modificar) ===")
        p("Indice: %d/%d | id: %s | tipo: %s" % (i, n, id_tarea, tipo))
        if tipo == "shell":
            p("Comando: %s" % tarea.get("comando", "(sin comando)"))
        else:
            p("Accion (browse): %s" % resumen_de(tarea.get("accion", ""), 160))
        p("Que hace: %s" % resumen_de(tarea.get("que_hace", ""), 160))
        p("Estado intacto: chequeos_totales=%s micro_tarea_indice=%s"
          % (estado.get("chequeos_totales"), estado.get("micro_tarea_indice")))
        return 0

    # --- 2) Ejecutar UNA tarea ---
    if tipo == "browse":
        exit_code = None
        resumen = "omitida_browse: requiere la extension browse (fuera de este script)"
    else:
        exit_code, resumen = ejecutar_shell(tarea.get("comando", ""))

    append_jsonl({
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "id_tarea": id_tarea,
        "tipo": tipo,
        "exit_code": exit_code,
        "resumen": resumen[:200],
        "indice": i,
    })

    # Rotar indice y sumar chequeo, preservando BOM y demas campos intactos
    estado["micro_tarea_indice"] = (i + 1) % n
    estado["chequeos_totales"] = int(estado.get("chequeos_totales", 0) or 0) + 1
    guardar_estado(estado, tenia_bom)

    p("A02 OK | tarea %d/%d '%s' (tipo=%s) exit=%s -> micro_tarea_indice=%d, chequeos_totales=%d"
      % (i, n, id_tarea, tipo, exit_code, estado["micro_tarea_indice"],
         estado["chequeos_totales"]))
    p("Resumen: %s" % resumen)
    return 0


if __name__ == "__main__":
    # --- 4) try/except global: NUNCA fallar sin avisar, siempre exit 0 ---
    try:
        sys.exit(main())
    except Exception as e:
        try:
            append_jsonl({
                "fecha": datetime.now().isoformat(timespec="seconds"),
                "id_tarea": "ERROR",
                "tipo": "error",
                "exit_code": 1,
                "resumen": resumen_de("%s: %s" % (type(e).__name__, e)),
            })
        except Exception:
            pass
        p("A02 ERROR (registrado en jsonl, exit 0): %s: %s" % (type(e).__name__, e))
        sys.exit(0)
