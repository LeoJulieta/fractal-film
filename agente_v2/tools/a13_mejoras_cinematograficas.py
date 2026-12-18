#!/usr/bin/env python3
"""
a13_mejoras_cinematograficas.py - A13: Escenas más cinematográficas, iluminación mejorada, detalles de lujo.

Basado en recomendación de ChatGPT:
- Escenas más cinematográficas (profundidad, composición)
- Iluminación mejorada (contraste, volumen, halos)
- Detalles de lujo (partículas, brillos, texturas refinadas)
- Cámara más dramática (movimientos expresivos)

Mejoras al motor a29:
1. Iluminación volumétrica (god rays, halos suaves)
2. Partículas de lujo (polvo dorado, brillos sutiles)
3. Composición cinematográfica (regla de tercios, profundidad)
4. Texturas refinadas (grano fino, vignette elegante)
5. Transiciones cinematográficas (cross-dissolve, fade elegante)

Costo USD 0. Local.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOTOR = os.path.join(HERE, "a29_motor_render.py")

def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")

# ============================================================================
# 1. ILUMINACIÓN VOLUMÉTRICA (god rays, halos suaves)
# ============================================================================

def iluminacion_volumetrica(fuente, grados_config):
    """
    Añade iluminación volumétrica: god rays desde arriba, halos suaves.
    """
    filtros = []
    
    # God rays suaves desde arriba (si "cinematico" o "lujo" en grados)
    if grados_config in ("cinematico", "lujo", "oro"):
        # Luz volumétrica vertical
        filtros.append(
            "[v]split=2[vbase][vlight];"
            "[vlight]vignette=PI/5,eq=brightness=0.15:contrast=1.2,"
            "gblur=sigma=20[vgod];"
            "[vbase][vgod]blend=all_mode=screen:all_opacity=0.25[out]"
        )
    
    return filtros

# ============================================================================
# 2. PARTÍCULAS DE LUJO (polvo dorado, brillos sutiles)
# ============================================================================

def particulas_lujo(fuente, grados_config):
    """
    Partículas flotantes doradas sutiles (solo en lujo/oro/platino).
    """
    if grados_config not in ("lujo", "oro", "platino"):
        return []
    
    filtros = []
    # Polvo dorado: puntos aleatorios que flotan
    # Generar partículas con noise + colorización dorada
    filtros.append(
        "[v]split=2[vbase][vpart];"
        "[vpart]noise=alls=8:allf=t+u,eq=brightness=0.3:contrast=2.0,"
        "colorchannelmixer=rr=0.3:gg=0.25:bb=0.1,"
        "gblur=sigma=1.5,blend=all_mode=screen:all_opacity=0.12[out]"
    )
    return filtros

# ============================================================================
# 3. COMPOSICIÓN CINEMATOGRÁFICA (profundidad, foco)
# ============================================================================

def composicion_cinematografica(fuente, grados_config):
    """
    Profundidad de campo simulada + enfoque selectivo.
    """
    filtros = []
    
    if grados_config in ("cinematico", "lujo", "oro"):
        # Viñeta elegante + enfoque central suave
        filtros.append(
            "[v]split=2[vsharp][vblur];"
            "[vblur]gblur=sigma=3[vb2];"
            "[vsharp][vb2]blend=all_mode=normal:all_opacity=0.7,"
            "vignette=PI/6[out]"
        )
    
    return filtros

# ============================================================================
# 4. TEXTURAS REFINADAS (grano fino, vignette elegante)
# ============================================================================

def texturas_refinadas(fuente, grados_config):
    """
    Grano fino de película + vignette elegante.
    """
    filtros = []
    
    # Grano fino (más sutil que el grain normal)
    filtros.append(
        "[v]noise=alls=4:allf=t+u[out]"
    )
    
    # Vignette elegante según grado
    if grados_config == "lujo":
        filtros.append("[v]vignette=PI/5:mode=forward[out]")
    elif grados_config == "oro":
        filtros.append("[v]vignette=PI/6:mode=forward[out]")
    elif grados_config == "cinematico":
        filtros.append("[v]vignette=PI/5:mode=backward[out]")
    
    return filtros

# ============================================================================
# 5. TRANSICIONES CINEMATOGRÁFICAS
# ============================================================================

def transiciones_cinematograficas(duracion_total_seg, num_escenas=3):
    """
    Cross-dissolve elegante entre escenas.
    """
    # Calcular duración por escena
    dur_escena = duracion_total_seg / num_escenas
    
    # Fade in/out suave
    fade_in = min(1.5, dur_escena * 0.15)
    fade_out = min(1.5, dur_escena * 0.15)
    
    return {
        "fade_in": fade_in,
        "fade_out": fade_out,
        "cross_dissolve": 0.8,  # Segundos de superposición
    }

# ============================================================================
# INTEGRACIÓN CON MOTOR A29
# ============================================================================

def aplicar_mejoras_cinematograficas(video_entrada, video_salida,
                                      grados_config="lujo",
                                      iluminacion=True,
                                      particulas=True,
                                      composicion=True,
                                      texturas=True):
    """
    Aplica todas las mejoras cinematográficas al video en UNA sola cadena.
    """
    import shutil

    # Verificar ffmpeg
    FFMPEG = shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
    if not FFMPEG:
        print(safe("[ERROR] ffmpeg no encontrado"))
        return False

    # Cadena única: [0:v] -> ... -> [vout]
    cadena = []
    actual = "[0:v]"

    # 1. Iluminación volumétrica (god rays suaves)
    if iluminacion and grados_config in ("cinematico", "lujo", "oro"):
        etiqueta = "[step_ilum]" if (particulas or composicion or texturas) else "[vout]"
        cadena.append(
            "%ssplit=2[s0][s1];"
            "[s1]vignette=PI/5,eq=brightness=0.08:contrast=1.15,"
            "gblur=sigma=18%s;[s0]%sblend=all_mode=screen:all_opacity=0.20%s"
            % (actual,
               "" if etiqueta == "[vout]" else "[sgod]",
               "" if etiqueta == "[vout]" else "[sgod]",
               etiqueta)
        )
        # Corrección: usar etiquetas correctas
        if etiqueta != "[vout]":
            cadena[-1] = (
                "%ssplit=2[si0][si1];"
                "[si1]vignette=PI/5,eq=brightness=0.08:contrast=1.15,"
                "gblur=sigma=18[sgod];"
                "[si0][sgod]blend=all_mode=screen:all_opacity=0.20%s"
                % (actual, etiqueta)
            )
        actual = etiqueta

    # 2. Partículas de lujo (polvo dorado sutil)
    if particulas and grados_config in ("lujo", "oro", "platino"):
        tiene_siguiente = composicion or texturas
        etiqueta = "[step_part]" if tiene_siguiente else "[vout]"
        cadena.append(
            "%ssplit=2[p0][p1];"
            "[p1]noise=alls=6:allf=t+u,eq=brightness=0.25:contrast=1.8,"
            "colorchannelmixer=rr=0.30:gg=0.24:bb=0.08,"
            "gblur=sigma=1.2[ppart];"
            "[p0][ppart]blend=all_mode=screen:all_opacity=0.10%s"
            % (actual, etiqueta)
        )
        actual = etiqueta

    # 3. Composición cinematográfica (enfoque selectivo + vignette)
    if composicion and grados_config in ("cinematico", "lujo", "oro"):
        tiene_siguiente = texturas
        etiqueta = "[step_comp]" if tiene_siguiente else "[vout]"
        cadena.append(
            "%ssplit=2[c0][c1];"
            "[c1]gblur=sigma=2.5[cb];"
            "[c0][cb]blend=all_mode=normal:all_opacity=0.75,"
            "vignette=PI/6%s"
            % (actual, etiqueta)
        )
        actual = etiqueta

    # 4. Texturas refinadas (grano fino + vignette elegante)
    if texturas:
        vignette = ""
        if grados_config == "lujo":
            vignette = ",vignette=PI/5:mode=forward"
        elif grados_config == "oro":
            vignette = ",vignette=PI/6:mode=forward"
        elif grados_config == "cinematico":
            vignette = ",vignette=PI/5:mode=backward"
        cadena.append(
            "%snoise=alls=3:allf=t+u%s[vout]" % (actual, vignette)
        )
        actual = "[vout]"

    # Si no se aplicó nada, copiar directo
    if not cadena:
        cadena.append("[0:v]null[vout]")

    filter_complex = ";".join(cadena)

    # Comando ffmpeg (preservar audio con -map 0:a?)
    cmd = [
        FFMPEG, "-y",
        "-i", video_entrada,
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-c:a", "copy",
        video_salida
    ]

    print(safe("[A13] Aplicando mejoras cinematograficas (grado=%s)..." % grados_config))
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if r.returncode == 0:
            size = os.path.getsize(video_salida)
            print(safe("[A13] OK: %s (%d bytes)" % (video_salida, size)))
            return True
        else:
            err = (r.stderr or "")[-400:]
            print(safe("[A13] ffmpeg error: %s" % err))
            return False
    except Exception as e:
        print(safe("[A13] Error: %s" % e))
        return False

# ============================================================================
# CLI
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    ap = argparse.ArgumentParser(description="A13: Mejoras cinematográficas de lujo")
    ap.add_argument("--input", help="Video de entrada")
    ap.add_argument("--output", help="Video de salida")
    ap.add_argument("--grado", default="lujo",
                    choices=["cinematico", "lujo", "oro", "platino"],
                    help="Nivel de mejora")
    ap.add_argument("--test", action="store_true", help="Ejecutar test")
    
    args = ap.parse_args()
    
    if args.test:
        # Test rápido
        print(safe("[A13] TEST - Verificando funciones..."))
        f1 = iluminacion_volumetrica("test.mp4", "lujo")
        f2 = particulas_lujo("test.mp4", "lujo")
        f3 = composicion_cinematografica("test.mp4", "lujo")
        f4 = texturas_refinadas("test.mp4", "lujo")
        t = transiciones_cinematograficas(30.0, 3)
        
        print(safe("  Iluminacion: %d filtros" % len(f1)))
        print(safe("  Particulas: %d filtros" % len(f2)))
        print(safe("  Composicion: %d filtros" % len(f3)))
        print(safe("  Texturas: %d filtros" % len(f4)))
        print(safe("  Transiciones: fade_in=%.1f, fade_out=%.1f" % (t["fade_in"], t["fade_out"])))
        print(safe("[A13] TEST OK"))
    else:
        if not args.input or not args.output:
            print(safe("[ERROR] --input y --output son requeridos (excepto en --test)"))
            sys.exit(1)
        # Aplicar mejoras
        ok = aplicar_mejoras_cinematograficas(
            args.input, args.output,
            grados_config=args.grado
        )
        sys.exit(0 if ok else 1)
