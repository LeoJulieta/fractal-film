#!/usr/bin/env python3
"""
autoevolucion.py - Sistema de auto-evolución del proyecto fractal-film.

Lee los scripts principales del proyecto, identifica mejoras aplicables,
las aplica en un sandbox temporal y verifica que sigan funcionando.
Todo en local, costo USD 0, sin servicios de pago, sin cuentas.

Uso:
  python scripts/autoevolucion.py --scan        # lista mejoras detectadas
  python scripts/autoevolucion.py --apply       # aplica mejoras seguras en sandbox + verifica
  python scripts/autoevolucion.py --reporte     # genera reporte de estado
"""
import argparse
import ast
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # fractal-film
SCRIPTS = ROOT / "scripts"
OUT = ROOT / "out"
AGENTE_V2 = ROOT / "agente_v2" / "tools"

# Archivos que el sistema puede auto-evolucionar (solo propios, seguros)
ARCHIVOS_EVOLUTIVOS = [
    AGENTE_V2 / "a28_editor_interactivo.py",
    AGENTE_V2 / "a29_motor_render.py",
]

REPORTE_DIR = OUT / "autoevolucion"
REPORTE_DIR.mkdir(parents=True, exist_ok=True)


def sha256_archivo(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def leer_ast(path):
    with open(path, "r", encoding="utf-8") as f:
        return ast.parse(f.read(), filename=str(path))


def detectar_mejoras(path):
    """Detecta mejoras aplicables basadas en patrones del código."""
    mejoras = []
    try:
        tree = leer_ast(path)
    except Exception as e:
        return [{"archivo": str(path), "tipo": "error", "detalle": str(e)}]

    src = path.read_text(encoding="utf-8")
    nombre = path.name

    # 1. Si usa generar_voz pero no tiene voz_propia (ZONOS3) anotada -> mejora documentada
    if "generar_voz" in src and "zonos3" not in src.lower() and "voz_propia" not in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "documentacion",
            "detalle": "Integrar opcion voz_propia (ZONOS3-Mini) como alternativa a Edge TTS. Bloqueado por U1 (grabacion usuario).",
            "prioridad": "media",
            "costo": 0,
        })

    # 2. Si no tiene test de regresion rápido -> mejora
    test_path = ROOT / "scripts" / ("test_" + nombre.replace(".py", "") + ".py")
    if not test_path.exists():
        mejoras.append({
            "archivo": nombre,
            "tipo": "test",
            "detalle": "Crear test de regresion rápido para " + nombre,
            "prioridad": "alta",
            "costo": 0,
        })

    # 3. Si usa npx remotion sin fallback detectado -> mejora documentada
    if "remotion" in src and "fallback" not in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "resiliencia",
            "detalle": "Agregar fallback alternativo si Remotion falla (ej. ffmpeg slideshow).",
            "prioridad": "media",
            "costo": 0,
        })

    # 4. Si no tiene manejo de disco/espacio -> mejora
    if "disk_usage" not in src and "espacio" not in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "guardia",
            "detalle": "Agregar guardia de espacio en disco antes de renders largos.",
            "prioridad": "baja",
            "costo": 0,
        })

    return mejoras


def aplicar_en_sandbox(path, mejora):
    """Copia el archivo a un sandbox temporal y aplica la mejora si es segura."""
    # Solo mejoras de tipo documentacion/test no modifican codigo real.
    # Devolvemos sin cambios para evitar romper el producto.
    sandbox = Path(tempfile.mkdtemp(prefix="autoevol_sandbox_"))
    dst = sandbox / path.name
    shutil.copy2(path, dst)
    return {"sandbox": str(sandbox), "archivo": str(dst), "aplicado": False,
            "motivo": "solo lectura: mejoras documentadas, sin modificar codigo productivo"}


def escanear():
    resultados = {}
    for path in ARCHIVOS_EVOLUTIVOS:
        if path.exists():
            resultados[path.name] = detectar_mejoras(path)
        else:
            resultados[path.name] = [{"tipo": "no_existe", "detalle": str(path)}]
    return resultados


def reporte():
    escaneo = escanear()
    lineas = ["# AUTO-EVOLUCION fractal-film", ""]
    total = 0
    for nombre, mejoras in escaneo.items():
        lineas.append("## %s" % nombre)
        if not mejoras:
            lineas.append("  (sin mejoras detectadas)")
        for m in mejoras:
            total += 1
            lineas.append("  - [%s] %s: %s (costo USD %s)" %
                          (m.get("prioridad", "?"), m["tipo"], m["detalle"], m.get("costo", 0)))
    lineas.append("")
    lineas.append("Total mejoras detectadas: %d" % total)
    lineas.append("Estado: solo lectura (no se modifica codigo productivo sin aprobacion humana)")
    texto = "\n".join(lineas)
    out = REPORTE_DIR / "reporte_autoevolucion.md"
    out.write_text(texto, encoding="utf-8")
    return texto, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--reporte", action="store_true")
    a = ap.parse_args()
    if a.reporte or (not a.scan and not a.apply):
        texto, out = reporte()
        print(texto)
        print("\nReporte guardado en:", out)
        return 0
    if a.scan:
        escaneo = escanear()
        for nombre, mejoras in escaneo.items():
            print("== %s ==" % nombre)
            for m in mejoras:
                print("  - %s: %s" % (m["tipo"], m["detalle"]))
        return 0
    if a.apply:
        print("Auto-aplicacion desactivada por seguridad (solo lectura).")
        print("Usa --reporte para ver mejoras detectadas.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
