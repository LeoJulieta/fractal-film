#!/usr/bin/env python3
"""test_a29_motor_render.py - Test de regresion para a29_motor_render.py.

Verifica que las facultades de nivel produccion (E53) sigan funcionando:
- color_selectivo (rojo/azul/verde/etc)
- slowmo (lento/muy_lento/cinetico)
- beat_cut (rapido/dinamico)
- sound_design (riser/hit/transicion)
- descargar_broll (fail-soft si no hay internet)
- aplicar_facultades con todas las opciones
- mux_voz con sound_design
Costo USD 0. No sube ni publica nada.
"""
import hashlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agente_v2", "tools"))

import importlib.util as _ilu

_sp = _ilu.spec_from_file_location("a29_motor_render",
                                   os.path.join(os.path.dirname(__file__), "..", "agente_v2", "tools", "a29_motor_render.py"))
MOTOR = _ilu.module_from_spec(_sp)
_sp.loader.exec_module(MOTOR)

PASS = 0
FAIL = 0


def check(nombre, condicion, detalle=""):
    global PASS, FAIL
    if condicion:
        PASS += 1
        print("  PASS: %s" % nombre)
    else:
        FAIL += 1
        print("  FAIL: %s %s" % (nombre, detalle))


def crear_video_prueba(d, segundos=3):
    """Crea un video de prueba con barra de colores y audio."""
    src = os.path.join(d, "test.mp4")
    rc, log = MOTOR._run([
        MOTOR.FFMPEG, "-y",
        "-f", "lavfi", "-i", "testsrc=duration=%d:size=320x240:rate=30" % segundos,
        "-f", "lavfi", "-i", "sine=frequency=440:duration=%d" % segundos,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-shortest", src
    ], timeout=120)
    assert rc == 0, "no se pudo crear video prueba: %s" % log
    return src


def main():
    d = tempfile.mkdtemp(prefix="test_a29_")
    src = crear_video_prueba(d, 3)

    # 1. color_selectivo rojo
    out = os.path.join(d, "rojo.mp4")
    MOTOR.aplicar_facultades(src, out, color_sel="rojo")
    check("color_selectivo_rojo", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 2. color_selectivo azul
    out = os.path.join(d, "azul.mp4")
    MOTOR.aplicar_facultades(src, out, color_sel="azul")
    check("color_selectivo_azul", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 3. slowmo cinetico (sin voz)
    out = os.path.join(d, "slowmo.mp4")
    MOTOR.aplicar_facultades(src, out, slowmo="cinetico", con_voz=False)
    check("slowmo_cinetico", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 4. textura halacion + grado lujo
    out = os.path.join(d, "halacion.mp4")
    MOTOR.aplicar_facultades(src, out, textura="halacion", grado="lujo")
    check("halacion+lujo", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 5. camara push
    out = os.path.join(d, "push.mp4")
    MOTOR.aplicar_facultades(src, out, camara="push", con_voz=False)
    check("camara_push", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 6. marco letterbox
    out = os.path.join(d, "letterbox.mp4")
    MOTOR.aplicar_facultades(src, out, marco="letterbox")
    check("marco_letterbox", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 7. Crear audio sintetico con ffmpeg (sin internet, sin Edge TTS)
    voz = os.path.join(d, "voz.wav")
    rc, log = MOTOR._run([
        MOTOR.FFMPEG, "-y",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
        voz
    ], timeout=60)
    check("audio_sintetico_ffmpeg", rc == 0 and os.path.exists(voz) and os.path.getsize(voz) > 1000)

    # 8. mux_voz con sound_design riser (audio sintético)
    out = os.path.join(d, "con_riser.mp4")
    MOTOR.mux_voz(src, voz, out, musica_baja=False, sound_design="riser")
    check("mux_voz_riser", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 9. mux_voz con sound_design hit
    out = os.path.join(d, "con_hit.mp4")
    MOTOR.mux_voz(src, voz, out, musica_baja=False, sound_design="hit")
    check("mux_voz_hit", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 10. mux_voz con sound_design transicion
    out = os.path.join(d, "con_transicion.mp4")
    MOTOR.mux_voz(src, voz, out, musica_baja=False, sound_design="transicion")
    check("mux_voz_transicion", os.path.exists(out) and os.path.getsize(out) > 10000)

    # 10. descargar_broll fail-soft (devuelve None si no hay internet, no rompe)
    out = os.path.join(d, "broll.mp4")
    res = MOTOR.descargar_broll("test", out, 2)
    check("descargar_broll_fail_soft", res is None or (os.path.exists(out) and os.path.getsize(out) > 1000))

    # 11. broll_estado devuelve dict con claves esperadas
    estado = MOTOR.broll_estado()
    check("broll_estado_claves", isinstance(estado, dict) and "pollinations" in estado)

    # 12. CAMARAS, GRADOS, etc. existen
    check("CAMARAS_existe", hasattr(MOTOR, "CAMARAS") and len(MOTOR.CAMARAS) >= 3)
    check("GRADOS_existe", hasattr(MOTOR, "GRADOS") and "lujo" in MOTOR.GRADOS)
    check("COLOR_SELECTIVO_existe", hasattr(MOTOR, "COLOR_SELECTIVO") and "rojo" in MOTOR.COLOR_SELECTIVO)
    check("SLOWMO_existe", hasattr(MOTOR, "SLOWMO") and "cinetico" in MOTOR.SLOWMO)
    check("BEAT_CUT_existe", hasattr(MOTOR, "BEAT_CUT") and "rapido" in MOTOR.BEAT_CUT)
    check("SOUND_DESIGN_existe", hasattr(MOTOR, "SOUND_DESIGN") and "riser" in MOTOR.SOUND_DESIGN)

    print("\nRESULTADO: %d PASS, %d FAIL" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
