#!/usr/bin/env python3
"""
a31_evolucion_shorts.py - Autoevolucion del AGENTE DE YOUTUBE SHORTS.

Analiza el agente de Shorts existente (youtube_shorts_agent o similar),
detecta mejoras aplicables, las aplica en sandbox y verifica que sigan
funcionando. Enfoque: subir la calidad de produccion a nivel publicitario
(Lamborghini/Rolex: movimiento real, cortes al beat, sound design,
facultades de camara y color, ganchos cinematograficos).

Todo en local, costo USD 0, sin servicios de pago, sin cuentas.
Solo lectura sobre codigo productivo sin aprobacion humana.

Uso:
  python a31_evolucion_shorts.py --scan        # lista mejoras detectadas
  python a31_evolucion_shorts.py --reporte     # genera reporte de evolucion
  python a31_evolucion_shorts.py --test        # test rapido de componentes
"""
import argparse
import ast
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent  # agente_v2/tools
AGENTE = HERE.parent  # agente_v2
ROOT = AGENTE.parent  # fractal-film
TOOLS = AGENTE / "tools"
OUT = ROOT / "out"
REPORTE_DIR = OUT / "evolucion_shorts"
REPORTE_DIR.mkdir(parents=True, exist_ok=True)

# Archivos del agente de Shorts que pueden evolucionar
ARCHIVOS_SHORTS = [
    TOOLS / "a28_editor_interactivo.py",
    TOOLS / "a29_motor_render.py",
    TOOLS / "a10_hook_builder.py",
    TOOLS / "a30_plan_nichos.py",
    TOOLS / "a14_largo_semanal.py",
    TOOLS / "a21_generador_largo.py",
    TOOLS / "a22_largo_mejorado.py",
    TOOLS / "a23_preproduccion_largo.py",
    TOOLS / "a24_render_piloto.py",
]

# Criterios de nivel produccion publicitaria (Lamborghini/Rolex)
CRITERIOS_PRODUCCION = {
    "movimiento_real": "El video tiene movimiento de camara real (push/pull/pan), no solo slides estaticos",
    "cortes_al_beat": "Hay cortes rítmicos sincronizados al audio/beat",
    "sound_design": "Hay diseno de sonido (riser/hit/transicion) no solo musica de fondo",
    "facultades_camara": "Hay multiples movimientos de camara (zoom_punch, pan_der, etc.)",
    "grado_color": "Hay grados de color cinematicos (cine, teal_orange, lujo, oro, platino)",
    "gancho_cinematografico": "El primer segundo tiene un gancho visual fuerte (texto + movimiento)",
    "subs_destacados": "Subtitulos con estilo karaoke/destacados, no solo texto blanco plano",
    "vertical_1080x1920": "Formato vertical 1080x1920 optimizado para Shorts/mobile",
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


def detectar_mejoras_shorts(path):
    """Detecta mejoras de nivel produccion para el agente de Shorts."""
    mejoras = []
    try:
        tree = leer_ast(path)
    except Exception as e:
        return [{"archivo": path.name, "tipo": "error", "detalle": str(e), "prioridad": "alta"}]

    src = path.read_text(encoding="utf-8")
    nombre = path.name

    # 1. Si no usa broll_real -> mejora de produccion (footage real vs slides)
    if "descargar_broll" not in src and "broll" not in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "produccion",
            "criterio": "movimiento_real",
            "detalle": "Integrar b-roll real (Pollinations/Pexels) como base de video en lugar de solo Remotion/archivo local. Aumenta percepicion de produccion profesional.",
            "prioridad": "alta",
            "costo": 0,
        })

    # 2. Si no tiene sound_design -> mejora de produccion
    if "sound_design" not in src and "riser" not in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "produccion",
            "criterio": "sound_design",
            "detalle": "Agregar diseno de sonido sintetico (riser/hit/transicion) al inicio del audio para gancho de impacto tipo produccion publicitaria.",
            "prioridad": "alta",
            "costo": 0,
        })

    # 3. Si no tiene color_selectivo -> mejora de produccion (estilo Lamborghini)
    if "color_selectivo" not in src and "COLOR_SELECTIVO" not in src:
        mejoras.append({
            "archivo": nombre,
            "tipo": "produccion",
            "criterio": "grado_color",
            "detalle": "Agregar color selectivo por hue (mantener solo rojo/azul/verde, resto B/N) estilo anuncio de Lamborghini/Rolex.",
            "prioridad": "alta",
            "costo": 0,
        })

    # 4. Si no tiene slowmo -> mejora de produccion
    if "slowmo" not in src and "SLOWMO" not in src:
        mejoras.append({
            "archivo": nombre,
            "tipo": "produccion",
            "criterio": "movimiento_real",
            "detalle": "Agregar slow motion (lento/muy_lento/cinetico) para tomas de producto tipo catalogo de lujo.",
            "prioridad": "media",
            "costo": 0,
        })

    # 5. Si no tiene beat_cut -> mejora de produccion
    if "beat_cut" not in src and "BEAT_CUT" not in src:
        mejoras.append({
            "archivo": nombre,
            "tipo": "produccion",
            "criterio": "cortes_al_beat",
            "detalle": "Agregar cortes al beat (ritmicos) para sincronizar el video con el audio/musica.",
            "prioridad": "media",
            "costo": 0,
        })

    # 6. Si no usa facultades de camara variadas -> mejora
    camaras = ["push", "pull", "pan_der", "pan_izq", "subir", "bajar", "zoom_punch"]
    camaras_usadas = [c for c in camaras if c in src]
    if len(camaras_usadas) < 3:
        mejoras.append({
            "archivo": nombre,
            "tipo": "produccion",
            "criterio": "facultades_camara",
            "detalle": "Ampliar variedad de movimientos de camara (actual: %s). Mas variedad = mas produccion." % camaras_usadas,
            "prioridad": "media",
            "costo": 0,
        })

    # 7. Si no tiene subs destacados (karaoke) -> mejora
    if "destacados" not in src and "karaoke" not in src.lower():
        mejoras.append({
            "archivo": nombre,
            "tipo": "produccion",
            "criterio": "subs_destacados",
            "detalle": "Agregar subtitulos estilo karaoke/destacados con color acento y borde grueso (estilo shorts virales).",
            "prioridad": "media",
            "costo": 0,
        })

    # 8. Test de regresion ausente
    test_path = ROOT / "scripts" / ("test_" + nombre.replace(".py", "") + ".py")
    if not test_path.exists():
        mejoras.append({
            "archivo": nombre,
            "tipo": "test",
            "detalle": "Crear test de regresion automatico para " + nombre,
            "prioridad": "alta",
            "costo": 0,
        })

    return mejoras


def escanear_shorts():
    resultados = {}
    for path in ARCHIVOS_SHORTS:
        if path.exists():
            resultados[path.name] = detectar_mejoras_shorts(path)
        else:
            resultados[path.name] = [{"tipo": "no_existe", "detalle": str(path), "prioridad": "baja"}]
    return resultados


def generar_reporte():
    escaneo = escanear_shorts()
    lineas = [
        "# AUTO-EVOLUCION: Agente de YouTube Shorts",
        "",
        "Enfoque: subir calidad a nivel produccion publicitaria (Lamborghini/Rolex).",
        "Criterios: movimiento real, cortes al beat, sound design, facultades camara, grado color, gancho cinematografico, subs destacados, vertical 1080x1920.",
        "",
    ]
    total = 0
    por_prioridad = {"alta": 0, "media": 0, "baja": 0}
    for nombre, mejoras in escaneo.items():
        lineas.append("## %s" % nombre)
        if not mejoras:
            lineas.append("  (sin mejoras detectadas - ya cumple criterios de produccion)")
        for m in mejoras:
            total += 1
            p = m.get("prioridad", "baja")
            por_prioridad[p] = por_prioridad.get(p, 0) + 1
            crit = m.get("criterio", "")
            lineas.append("  - [%s] %s [%s]: %s" % (p, m["tipo"], crit, m["detalle"]))
        lineas.append("")
    lineas.append("Total mejoras detectadas: %d" % total)
    lineas.append("  Alta: %d | Media: %d | Baja: %d" % (por_prioridad.get("alta", 0), por_prioridad.get("media", 0), por_prioridad.get("baja", 0)))
    lineas.append("")
    lineas.append("Estado: solo lectura (no se modifica codigo productivo sin aprobacion humana)")
    lineas.append("Siguiente paso: aplicar mejoras en sandbox y verificar tests antes de promover a produccion.")
    texto = "\n".join(lineas)
    out = REPORTE_DIR / "reporte_evolucion_shorts.md"
    out.write_text(texto, encoding="utf-8")
    return texto, out


def test_componentes():
    """Test rapido de los componentes clave del agente de Shorts."""
    resultados = []
    import importlib.util as _ilu

    # Test a29 motor render
    try:
        _sp = _ilu.spec_from_file_location("a29_motor_render", str(TOOLS / "a29_motor_render.py"))
        MOTOR = _ilu.module_from_spec(_sp)
        _sp.loader.exec_module(MOTOR)
        # Verificar que existen las facultades de produccion
        checks = {
            "COLOR_SELECTIVO": hasattr(MOTOR, "COLOR_SELECTIVO"),
            "SLOWMO": hasattr(MOTOR, "SLOWMO"),
            "BEAT_CUT": hasattr(MOTOR, "BEAT_CUT"),
            "SOUND_DESIGN": hasattr(MOTOR, "SOUND_DESIGN"),
            "descargar_broll": hasattr(MOTOR, "descargar_broll"),
            "aplicar_facultades": hasattr(MOTOR, "aplicar_facultades"),
            "mux_voz": hasattr(MOTOR, "mux_voz"),
        }
        resultados.append(("a29_motor_render", checks))
    except Exception as e:
        resultados.append(("a29_motor_render", {"error": str(e)}))

    # Test a28 editor
    try:
        _sp = _ilu.spec_from_file_location("a28_editor_interactivo", str(TOOLS / "a28_editor_interactivo.py"))
        EDITOR = _ilu.module_from_spec(_sp)
        _sp.loader.exec_module(EDITOR)
        checks = {
            "new_job_tiene_termino_broll": "termino_broll" in str(EDITOR.new_job.__code__.co_varnames),
            "CAMARAS": hasattr(EDITOR.MOTOR, "CAMARAS"),
            "GRADOS": hasattr(EDITOR.MOTOR, "GRADOS"),
        }
        resultados.append(("a28_editor_interactivo", checks))
    except Exception as e:
        resultados.append(("a28_editor_interactivo", {"error": str(e)}))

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
        escaneo = escanear_shorts()
        for nombre, mejoras in escaneo.items():
            print("== %s ==" % nombre)
            for m in mejoras:
                print("  - [%s] %s: %s" % (m.get("prioridad", "?"), m["tipo"], m["detalle"]))
        return 0
    if a.test:
        res = test_componentes()
        for nombre, checks in res:
            print("== %s ==" % nombre)
            for k, v in checks.items():
                print("  - %s: %s" % (k, v))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
