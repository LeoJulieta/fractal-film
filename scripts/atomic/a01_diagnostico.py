# -*- coding: utf-8 -*-
"""A01 - Herramienta de accion atomica autoevolutiva: diagnostico de sistema.

Costo $0. Reutilizable: comprueba router LLM, endpoints, estado de chequeos,
paquete comercial y ultima entrada de bitacora; escribe reporte JSON.

Uso:
    python scripts/atomic/a01_diagnostico.py            # reporte completo
    python scripts/atomic/a01_diagnostico.py --quiet    # solo exit code + resumen
"""
import argparse
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

# Rutas absolutas derivadas del propio script (NUNCA import.meta.url / rutas relativas)
BASE = Path(__file__).resolve().parent.parent.parent
OUT = BASE / "out"
ATOMIC_DIR = OUT / "atomic"
BITACORA = BASE / "BITACORA_VIVA.md"

ROUTER_HEALTH = "http://localhost:1100/health"
ROUTER_TIMEOUT = 4  # segundos (timeout corto)


def p(msg):
    """Print seguro en consola Windows cp1252."""
    try:
        sys.stdout.write(str(msg) + "\n")
        sys.stdout.flush()
    except UnicodeEncodeError:
        sys.stdout.buffer.write((str(msg) + "\n").encode("utf-8", errors="replace"))


def check_router():
    try:
        req = urllib.request.Request(ROUTER_HEALTH, method="GET")
        with urllib.request.urlopen(req, timeout=ROUTER_TIMEOUT) as r:
            body = r.read(2048).decode("utf-8", errors="replace").strip()
            ok = r.status == 200
            return {"nombre": "router_llm_health", "ok": ok,
                    "detalle": "HTTP %s" % r.status + (" | " + body[:200] if body else "")}
    except Exception as e:
        return {"nombre": "router_llm_health", "ok": False,
                "detalle": "%s: %s" % (type(e).__name__, e)}


def check_file(nombre, relpath, expect=None):
    path = OUT / relpath if not relpath.startswith("BITACORA") else BITACORA
    if not path.exists():
        return {"nombre": nombre, "ok": False, "detalle": "no existe: %s" % path}
    try:
        if expect:
            # utf-8-sig tolera BOM de Windows (chatgpt_check_state.json lo trae)
            data = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
            vals = {k: data.get(k) for k in expect}
            ok = all(v is not None for v in vals.values())
            return {"nombre": nombre, "ok": ok,
                    "detalle": "exists | " + json.dumps(vals, ensure_ascii=False)}
        return {"nombre": nombre, "ok": True, "detalle": "existe: %s" % path.name}
    except Exception as e:
        return {"nombre": nombre, "ok": False, "detalle": "error lectura: %s" % e}


def check_paquete_comercial():
    d = OUT / "paquete_comercial_louan"
    if not d.exists():
        return {"nombre": "paquete_comercial_louan", "ok": False,
                "detalle": "no existe: %s" % d}
    archivos = [f for f in d.rglob("*") if f.is_file()]
    ok = len(archivos) >= 1
    return {"nombre": "paquete_comercial_louan", "ok": ok,
            "detalle": "%d archivos en %s" % (len(archivos), d.name)}


def check_ultima_bitacora():
    if not BITACORA.exists():
        return {"nombre": "bitacora_ultima_entrada", "ok": False,
                "detalle": "no existe: %s" % BITACORA}
    ultima = None
    try:
        with open(BITACORA, "r", encoding="utf-8", errors="replace") as f:
            for linea in f:
                if linea.startswith("- ["):
                    ultima = linea.rstrip("\n")
        if ultima:
            return {"nombre": "bitacora_ultima_entrada", "ok": True,
                    "detalle": ultima[:220]}
        return {"nombre": "bitacora_ultima_entrada", "ok": False,
                "detalle": "sin lineas que empiecen por '- ['"}
    except Exception as e:
        return {"nombre": "bitacora_ultima_entrada", "ok": False,
                "detalle": "error lectura: %s" % e}


def main():
    ap = argparse.ArgumentParser(description="A01 diagnostico de sistema (atomico, costo $0)")
    ap.add_argument("--quiet", action="store_true", help="solo resumen y exit code")
    args = ap.parse_args()

    checks = [
        check_router(),
        check_file("oci_endpoint_json", "oci_endpoint.json"),
        check_file("llm_endpoint_json", "llm-endpoint.json"),
        check_file("chatgpt_check_state", "chatgpt_check_state.json",
                   expect=["chequeos_totales", "sin_novedad_consecutivos"]),
        check_paquete_comercial(),
        check_ultima_bitacora(),
    ]

    ok_n = sum(1 for c in checks if c["ok"])
    fail_n = len(checks) - ok_n

    reporte = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "checks": checks,
        "resumen": {"checks_ok": ok_n, "checks_fail": fail_n},
    }

    ATOMIC_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    salida = ATOMIC_DIR / ("a01_reporte_%s.json" % stamp)
    salida.write_text(json.dumps(reporte, ensure_ascii=False, indent=2),
                      encoding="utf-8")

    if args.quiet:
        p("A01 ok=%d fail=%d -> %s" % (ok_n, fail_n, salida.name))
    else:
        p("=== A01 DIAGNOSTICO DE SISTEMA ===")
        p("Base: %s" % BASE)
        for c in checks:
            p("[%s] %s - %s" % ("OK " if c["ok"] else "FAIL", c["nombre"], c["detalle"]))
        p("Resumen: %d ok, %d fail" % (ok_n, fail_n))
        p("Reporte: %s" % salida)

    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
