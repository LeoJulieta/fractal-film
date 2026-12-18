#!/usr/bin/env python3
"""
test_regresion_autoevolucion.py - Tests de regresión para autoevolución del sistema.

Verifica que los cambios en el sistema no rompan la funcionalidad existente.
Se ejecuta automáticamente después de cada cambio para asegurar estabilidad.

Costo USD 0. Todo en local.
"""
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agente_v2", "tools"))

import importlib.util as _ilu


def _load(nombre, ruta):
    sp = _ilu.spec_from_file_location(nombre, ruta)
    mod = _ilu.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


# Ruta raíz del proyecto fractal-film (un nivel arriba de scripts/)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PASS = 0
FAIL = 0
ERRORES = []


def check(nombre, condicion, detalle=""):
    global PASS, FAIL
    if condicion:
        PASS += 1
        print("  PASS: %s" % nombre)
    else:
        FAIL += 1
        ERRORES.append("%s: %s" % (nombre, detalle))
        print("  FAIL: %s %s" % (nombre, detalle))


def test_modulos_compilan():
    """Verifica que todos los módulos principales compilen."""
    modulos = [
        ("a29_motor_render", "agente_v2/tools/a29_motor_render.py"),
        ("a28_editor_interactivo", "agente_v2/tools/a28_editor_interactivo.py"),
        ("a31_evolucion_shorts", "agente_v2/tools/a31_evolucion_shorts.py"),
        ("a32_director_creativo", "agente_v2/tools/a32_director_creativo.py"),
        ("a33_director_fotografia", "agente_v2/tools/a33_director_fotografia.py"),
        ("a34_director_montaje", "agente_v2/tools/a34_director_montaje.py"),
        ("a35_director_sonido", "agente_v2/tools/a35_director_sonido.py"),
        ("a36_colorista", "agente_v2/tools/a36_colorista.py"),
        ("a37_control_calidad", "agente_v2/tools/a37_control_calidad.py"),
        ("a38_orquestador_shorts", "agente_v2/tools/a38_orquestador_shorts.py"),
        ("llm_router", "agente_v2/llm_router.py"),
    ]
    for nombre, ruta_rel in modulos:
        ruta = os.path.join(RAIZ, ruta_rel)
        if not os.path.isfile(ruta):
            check("compila: %s" % nombre, False, "archivo no encontrado")
            continue
        try:
            py_compile = __import__("py_compile")
            py_compile.compile(ruta, doraise=True)
            check("compila: %s" % nombre, True)
        except Exception as e:
            check("compila: %s" % nombre, False, str(e)[:100])


def test_motor_render_facultades():
    """Verifica que las facultades E53 funcionen correctamente."""
    MOTOR = _load("a29_motor_render_test",
                  os.path.join(RAIZ, "agente_v2/tools/a29_motor_render.py"))

    d = tempfile.mkdtemp(prefix="regresion_e53_")
    src = os.path.join(d, "test.mp4")

    # Crear video de prueba
    rc, log = MOTOR._run([
        MOTOR.FFMPEG, "-y",
        "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=30",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-shortest", src
    ], timeout=120)
    if rc != 0:
        check("motor: crear video prueba", False, "no se pudo crear")
        return

    # Test cada facultad
    tests = [
        ("camara: push", {"camara": "push", "con_voz": False}),
        ("camara: pull", {"camara": "pull", "con_voz": False}),
        ("camara: pan_der", {"camara": "pan_der", "con_voz": False}),
        ("camara: zoom_punch", {"camara": "zoom_punch", "con_voz": False}),
        ("grado: cine", {"grado": "cine"}),
        ("grado: lujo", {"grado": "lujo"}),
        ("grado: oro", {"grado": "oro"}),
        ("grado: platino", {"grado": "platino"}),
        ("grado: teal_orange", {"grado": "teal_orange"}),
        ("textura: suave", {"textura": "suave"}),
        ("textura: fuerte", {"textura": "fuerte"}),
        ("textura: halacion", {"textura": "halacion"}),
        ("marco: letterbox", {"marco": "letterbox"}),
        ("marco: bars_suaves", {"marco": "bars_suaves"}),
        ("color_sel: rojo", {"color_sel": "rojo"}),
        ("color_sel: azul", {"color_sel": "azul"}),
        ("color_sel: verde", {"color_sel": "verde"}),
        ("slowmo: lento", {"slowmo": "lento", "con_voz": False}),
        ("slowmo: cinetico", {"slowmo": "cinetico", "con_voz": False}),
    ]

    for nombre, kwargs in tests:
        out = os.path.join(d, "test_%s.mp4" % nombre.replace(": ", "_").replace(" ", "_"))
        try:
            MOTOR.aplicar_facultades(src, out, **kwargs)
            check("facultad: %s" % nombre, os.path.exists(out) and os.path.getsize(out) > 1000)
        except Exception as e:
            check("facultad: %s" % nombre, False, str(e)[:100])


def test_control_calidad():
    """Verifica que el control de calidad funcione correctamente."""
    MOTOR_TEST = _load("a29_motor_render_test2",
                       os.path.join(RAIZ, "agente_v2/tools/a29_motor_render.py"))
    CALIDAD = _load("a37_control_calidad_test",
                    os.path.join(RAIZ, "agente_v2/tools/a37_control_calidad.py"))

    d = tempfile.mkdtemp(prefix="regresion_calidad_")
    video_valido = os.path.join(d, "valido.mp4")
    video_sin_audio = os.path.join(d, "sin_audio.mp4")

    # Crear video válido
    rc, log = MOTOR_TEST._run([
        MOTOR_TEST.FFMPEG, "-y",
        "-f", "lavfi", "-i", "testsrc=duration=5:size=1080x1920:rate=30",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=5",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-shortest", video_valido
    ], timeout=120)

    # Crear video sin audio
    rc2, log2 = MOTOR_TEST._run([
        MOTOR_TEST.FFMPEG, "-y",
        "-f", "lavfi", "-i", "testsrc=duration=5:size=1080x1920:rate=30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-an", video_sin_audio
    ], timeout=120)

    if rc == 0 and rc2 == 0:
        informe1, _ = CALIDAD.evaluar(video_valido)
        check("calidad: video válido >= 70", informe1["puntuacion"] >= 70,
              "obtuvo %d" % informe1["puntuacion"])

        informe2, _ = CALIDAD.evaluar(video_sin_audio)
        check("calidad: video sin audio < 70", informe2["puntuacion"] < 70,
              "obtuvo %d" % informe2["puntuacion"])

        check("calidad: video válido listo para publicar", informe1["listo_para_publicar"] == True)
        check("calidad: video sin audio NO listo", informe2["listo_para_publicar"] == False)
    else:
        check("calidad: crear videos de prueba", False, "ffmpeg falló")


def test_llm_router_estructura():
    """Verifica que el llm_router tenga la estructura correcta."""
    ROUTER = _load("llm_router_test", os.path.join(RAIZ, "agente_v2/llm_router.py"))

    check("router: tiene BACKENDS", hasattr(ROUTER, "BACKENDS"))
    check("router: tiene chat", hasattr(ROUTER, "chat"))
    check("router: tiene chat_campeon", hasattr(ROUTER, "chat_campeon"))
    check("router: tiene salud", hasattr(ROUTER, "salud"))

    # Verificar que Nemotron esté como campeón
    campeon = [b for b in ROUTER.BACKENDS if b.get("campeon")]
    check("router: tiene modelo campeón", len(campeon) == 1)
    if campeon:
        check("router: campeón es Nemotron",
              "nemotron" in campeon[0]["name"].lower() or "550b" in campeon[0]["name"].lower())


def main():
    print("=== TESTS DE REGRESIÓN PARA AUTOEVOLUCIÓN ===\n")

    print("\n--- Test 1: Módulos compilan ---")
    test_modulos_compilan()

    print("\n--- Test 2: Motor render facultades E53 ---")
    test_motor_render_facultades()

    print("\n--- Test 3: Control de calidad ---")
    test_control_calidad()

    print("\n--- Test 4: LLM Router estructura ---")
    test_llm_router_estructura()

    print("\n=== RESULTADO: %d PASS, %d FAIL ===" % (PASS, FAIL))
    if ERRORES:
        print("\nErrores:")
        for e in ERRORES:
            print("  - %s" % e)

    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    import py_compile
    raise SystemExit(main())