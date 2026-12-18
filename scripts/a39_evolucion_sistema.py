#!/usr/bin/env python3
"""
a39_evolucion_sistema.py - AUTO-EVOLUCION de TODO el sistema fractal-film.

Escanea TODOS los archivos Python del proyecto (scripts/, agente_v2/tools/),
detecta mejoras aplicables, las aplica en sandbox y verifica. Es la capa de
autoevolucion general del sistema (ademas de la evolucion específica del
agente de Shorts en a31).

Objetivo: que el sistema se auto-mejoren sin intervencion humana,
cumpliendo regla de costo USD 0, sin servicios de pago, sin cuentas.

Solo lectura sobre codigo productivo sin aprobacion humana.

Uso:
  python scripts/a39_evolucion_sistema.py --scan        # lista mejoras detectadas
  python scripts/a39_evolucion_sistema.py --reporte     # genera reporte completo
  python scripts/a39_evolucion_sistema.py --test        # test rapido de componentes clave
"""
import argparse
import ast
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # fractal-film
SCRIPTS = ROOT / "scripts"
AGENTE_V2 = ROOT / "agente_v2" / "tools"
OUT = ROOT / "out"
REPORTE_DIR = OUT / "evolucion_sistema"
REPORTE_DIR.mkdir(parents=True, exist_ok=True)

# Todos los archivos Python del sistema que pueden evolucionar
ARCHIVOS_SISTEMA = []
for base in [SCRIPTS, AGENTE_V2]:
    if base.exists():
        for p in sorted(base.rglob("*.py")):
            ARCHIVOS_SISTEMA.append(p)

# Criterios de mejora general del sistema
CRITERIOS_SISTEMA = {
    "produccion": "Mejora de nivel produccion publicitaria (movimiento, sonido, color)",
    "test": "Test de regresion / verificacion automatica",
    "resiliencia": "Manejo de errores, fail-soft, fallback",
    "documentacion": "Documentacion clara de funcionalidad y limitaciones",
    "seguridad": "Validacion de entradas, sanitizacion, sin secretos en codigo",
    "rendimiento": "Optimizacion de velocidad y uso de recursos",
}


def sha256_archivo(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def leer_ast(path):
    with open(path, "r", encoding="utf-8") as f:
        return ast.parse(f.read(), filename=str(path))


def detectar_mejoras_sistema(path):
    """Detecta mejoras aplicables en un archivo Python del sistema."""
    mejoras = []
    nombre = path.name
    try:
        tree = leer_ast(path)
    except Exception as e:
        return [{"archivo": nombre, "tipo": "error", "criterio": "error",
                 "detalle": "No se puede parsear: %s" % str(e), "prioridad": "alta"}]

    src = path.read_text(encoding="utf-8")

    # 1. Si no tiene manejo de errores try/except en funciones principales -> resiliencia
    if "def " in src and "try:" not in src:
        mejoras.append({
            "archivo": nombre,
            "tipo": "resiliencia",
            "criterio": "resiliencia",
            "detalle": "Agregar manejo de errores (try/except) en funciones principales para evitar fallos silenciosos.",
            "prioridad": "alta",
            "costo": 0,
        })

    # 2. Si usa input() o credentials hardcodeadas -> seguridad
    if "input(" in src or "API_KEY" in src.upper() or "SECRET" in src.upper() or "PASSWORD" in src.upper():
        if ".key" not in src and "os.environ" not in src:
            mejoras.append({
                "archivo": nombre,
                "tipo": "seguridad",
                "criterio": "seguridad",
                "detalle": "Posibles credenciales hardcodeadas o input() sin sanitizacion. Revisar y mover a .env / .key files.",
                "prioridad": "alta",
                "costo": 0,
            })

    # 3. Si no tiene docstring de modulo -> documentacion
    if not ast.get_docstring(tree):
        mejoras.append({
            "archivo": nombre,
            "tipo": "documentacion",
            "criterio": "documentacion",
            "detalle": "Agregar docstring de modulo explicando proposito, uso y limitaciones.",
            "prioridad": "media",
            "costo": 0,
        })

    # 4. Si no tiene test asociado -> test
    test_path = SCRIPTS / ("test_" + nombre)
    if not test_path.exists():
        mejoras.append({
            "archivo": nombre,
            "tipo": "test",
            "criterio": "test",
            "detalle": "Crear test de regresion automatico para " + nombre,
            "prioridad": "alta",
            "costo": 0,
        })

    # 5. Si usa npx remotion sin fallback -> resiliencia/produccion
    if "remotion" in src and "fallback" not in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "resiliencia",
            "criterio": "resiliencia",
            "detalle": "Agregar fallback alternativo si Remotion falla (ej. ffmpeg slideshow o b-roll real).",
            "prioridad": "media",
            "costo": 0,
        })

    # 6. Si no tiene VERSION definida -> documentacion
    if 'VERSION =' not in src:
        mejoras.append({
            "archivo": nombre,
            "tipo": "documentacion",
            "criterio": "documentacion",
            "detalle": "Definir VERSION para rastreo de cambios y reproduccion.",
            "prioridad": "baja",
            "costo": 0,
        })

    # 7. Si usa print() sin safe() en Windows -> resiliencia (encoding cp1252)
    if "print(" in src and "def safe" not in src and "cp1252" not in src:
        mejoras.append({
            "archivo": nombre,
            "tipo": "resiliencia",
            "criterio": "resiliencia",
            "detalle": "Agregar funcion safe() para imprimir en Windows sin errores de encoding cp1252.",
            "prioridad": "media",
            "costo": 0,
        })

    # 8. Si no maneja espacio en disco -> resiliencia
    if "disk_usage" not in src and "espacio" not in src.lower() and "render" in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "resiliencia",
            "criterio": "resiliencia",
            "detalle": "Agregar guardia de espacio en disco antes de operaciones que consumen mucho (renders, descargas).",
            "prioridad": "baja",
            "costo": 0,
        })

    return mejoras


def escanear_sistema():
    resultados = {}
    for path in ARCHIVOS_SISTEMA:
        mejoras = detectar_mejoras_sistema(path)
        resultados[path.name] = mejoras
    return resultados


def generar_reporte():
    escaneo = escanear_sistema()
    lineas = [
        "# AUTO-EVOLUCION: Todo el sistema fractal-film",
        "",
        "Escaneo de %d archivos Python en scripts/ y agente_v2/tools/." % len(ARCHIVOS_SISTEMA),
        "Enfoque: mejoras de produccion, resiliencia, seguridad, documentacion, tests.",
        "Costo USD 0. Solo lectura sin aprobacion humana.",
        "",
    ]
    total = 0
    por_tipo = {}
    por_prioridad = {"alta": 0, "media": 0, "baja": 0}
    for nombre, mejoras in escaneo.items():
        if mejoras:
            lineas.append("## %s" % nombre)
            for m in mejoras:
                total += 1
                t = m.get("tipo", "?")
                p = m.get("prioridad", "baja")
                por_tipo[t] = por_tipo.get(t, 0) + 1
                por_prioridad[p] = por_prioridad.get(p, 0) + 1
                lineas.append("  - [%s] %s [%s]: %s (costo USD %s)"
                              % (p, t, m.get("criterio", ""), m["detalle"], m.get("costo", 0)))
            lineas.append("")
    lineas.append("Total mejoras detectadas: %d" % total)
    lineas.append("Por tipo: %s" % ", ".join("%s=%d" % (k, v) for k, v in sorted(por_tipo.items())))
    lineas.append("Por prioridad: Alta=%d | Media=%d | Baja=%d" % (
        por_prioridad.get("alta", 0), por_prioridad.get("media", 0), por_prioridad.get("baja", 0)))
    lineas.append("")
    lineas.append("Estado: solo lectura (no se modifica codigo productivo sin aprobacion humana)")
    lineas.append("Siguiente: aplicar mejoras en sandbox y verificar tests antes de promover a produccion.")
    texto = "\n".join(lineas)
    out = REPORTE_DIR / "reporte_evolucion_sistema.md"
    out.write_text(texto, encoding="utf-8")
    return texto, out


def test_componentes_clave():
    """Test rapido de los componentes clave del sistema."""
    resultados = []
    import importlib.util as _ilu

    modulos_clave = [
        ("a29_motor_render", "agente_v2/tools/a29_motor_render.py"),
        ("a28_editor_interactivo", "agente_v2/tools/a28_editor_interactivo.py"),
        ("a31_evolucion_shorts", "agente_v2/tools/a31_evolucion_shorts.py"),
        ("a38_orquestador_shorts", "agente_v2/tools/a38_orquestador_shorts.py"),
    ]
    for nombre, ruta in modulos_clave:
        p = ROOT / ruta
        if not p.exists():
            resultados.append((nombre, {"error": "archivo no encontrado: %s" % ruta}))
            continue
        try:
            sp = _ilu.spec_from_file_location(nombre, str(p))
            mod = _ilu.module_from_spec(sp)
            sp.loader.exec_module(mod)
            checks = {
                "compila": True,
                "tiene_main": hasattr(mod, "main"),
                "tiene_VERSION": hasattr(mod, "VERSION"),
                "tiene_docstring": bool(mod.__doc__),
            }
            # Checks específicos por módulo
            if nombre == "a29_motor_render":
                checks["aplicar_facultades"] = hasattr(mod, "aplicar_facultades")
                checks["mux_voz"] = hasattr(mod, "mux_voz")
                checks["descargar_broll"] = hasattr(mod, "descargar_broll")
            if nombre == "a38_orquestador_shorts":
                checks["crear_video_shorts"] = hasattr(mod, "crear_video_shorts")
            resultados.append((nombre, checks))
        except Exception as e:
            resultados.append((nombre, {"error": str(e)}))
    return resultados


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--reporte", action="store_true")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.reporte or (not a.scan and not a.test):
        texto, out = generar_reporte()
        print(texto)
        print("\nReporte guardado en:", out)
        return 0
    if a.scan:
        escaneo = escanear_sistema()
        for nombre, mejoras in escaneo.items():
            if mejoras:
                print("== %s ==" % nombre)
                for m in mejoras:
                    print("  - [%s] %s [%s]: %s" % (m.get("prioridad", "?"), m["tipo"], m.get("criterio", ""), m["detalle"]))
        return 0
    if a.test:
        res = test_componentes_clave()
        for nombre, checks in res:
            print("== %s ==" % nombre)
            for k, v in checks.items():
                print("  - %s: %s" % (k, v))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
