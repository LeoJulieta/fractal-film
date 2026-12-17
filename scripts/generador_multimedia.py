#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
generador_multimedia.py — Subagente 4: Generador Multimedia.
Crea videos cortos, audios con locución (Kokoro TTS / Edge TTS), subtítulos
y publicidades usando herramientas 100% gratis. Todo en modo demo, costo $0.
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
SCRIPTS = ROOT / "scripts"

MULTIMEDIA_DIR = OUT / "multimedia"
MULTIMEDIA_DIR.mkdir(exist_ok=True, parents=True)

# Rutas de herramientas gratuitas en Windows
EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def ejecutar(objeto, root):
    """Genera contenido multimedia para el objeto dado."""
    resultados = {
        "resultado": "creado",
        "objeto": objeto,
        "archivos_generados": [],
        "herramientas_usadas": [],
        "detalle": "",
    }

    # 1. Audio TTS con Kokoro (si está disponible) o Edge TTS
    audio_result = _generar_audio(objeto)
    if audio_result:
        resultados["archivos_generados"].append(audio_result)
        resultados["herramientas_usadas"].append("Kokoro TTS / Edge TTS")

    # 2. Video corto con FFmpeg (si está disponible)
    video_result = _generar_video_corto(objeto)
    if video_result:
        resultados["archivos_generados"].append(video_result)
        resultados["herramientas_usadas"].append("FFmpeg")

    # 3. Subtítulos SRT
    srt_result = _generar_subtitulos(objeto)
    if srt_result:
        resultados["archivos_generados"].append(srt_result)

    # 4. Publicidad / guion de video
    guion_result = _generar_guion_publicidad(objeto)
    if guion_result:
        resultados["archivos_generados"].append(guion_result)

    resultados["detalle"] = f"Se generaron {len(resultados['archivos_generados'])} archivo(s) multimedia para '{objeto}'."
    return resultados


def _generar_audio(objeto):
    """Genera audio con locución usando herramientas gratuitas."""
    archivo_salida = MULTIMEDIA_DIR / f"audio_{objeto.replace(' ', '_')}.wav"

    # Intentar Kokoro TTS primero
    kokoro_script = SCRIPTS / "generate-voices.py"
    if kokoro_script.exists():
        try:
            resultado = subprocess.run(
                [sys.executable, str(kokoro_script), objeto, str(archivo_salida)],
                capture_output=True, text=True, timeout=120,
            )
            if resultado.returncode == 0 and archivo_salida.exists():
                return {
                    "tipo": "audio_locucion",
                    "archivo": str(archivo_salida),
                    "herramienta": "Kokoro TTS",
                    "detalle": "Audio generado con locución de IA gratuita",
                }
        except Exception:  # noqa: BLE001
            pass

    # Fallback: Edge TTS vía PowerShell
    try:
        ps_cmd = f'''
        Add-Type -AssemblyName System.Speech;
        $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer;
        $synth.SetOutputToWaveFile("{archivo_salida}");
        $synth.Speak("{objeto}");
        $synth.Dispose();
        '''
        resultado = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True, text=True, timeout=60,
        )
        if archivo_salida.exists():
            return {
                "tipo": "audio_locucion",
                "archivo": str(archivo_salida),
                "herramienta": "Edge TTS / System.Speech",
                "detalle": "Audio generado con voz del sistema Windows",
            }
    except Exception:  # noqa: BLE001
        pass

    return None


def _generar_video_corto(objeto):
    """Genera un video corto (short) usando FFmpeg si está disponible."""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True, timeout=10)
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None

    archivo_salida = MULTIMEDIA_DIR / f"video_{objeto.replace(' ', '_')}.mp4"
    # Crear video simple con texto y audio si existe
    audio_archivo = MULTIMEDIA_DIR / f"audio_{objeto.replace(' ', '_')}.wav"

    entrada_audio = f"-i {audio_archivo}" if audio_archivo.exists() else "-f lavfi -i anullsrc"
    filtro = f"drawtext=text='{objeto}':fontcolor=white:fontsize=40:x=(w-text_w)/2:y=(h-text_h)/2"

    try:
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:size=1080x1920:duration=10",
             entrada_audio, "-vf", filtro, "-c:a", "copy" if audio_archivo.exists() else "aac",
             "-shortest", str(archivo_salida)],
            capture_output=True, timeout=120,
        )
        if archivo_salida.exists():
            return {
                "tipo": "video_corto",
                "archivo": str(archivo_salida),
                "herramienta": "FFmpeg",
                "detalle": "Video vertical 1080x1920 de 10s con texto superpuesto",
            }
    except Exception:  # noqa: BLE001
        pass

    return None


def _generar_subtitulos(objeto):
    """Genera archivo SRT con subtítulos para el video."""
    archivo_srt = MULTIMEDIA_DIR / f"subtitulos_{objeto.replace(' ', '_')}.srt"
    contenido = f"""1
00:00:00,000 --> 00:00:05,000
{objeto} — Presentación profesional

2
00:00:05,000 --> 00:00:10,000
Descubre cómo podemos ayudar a tu negocio local
"""
    archivo_srt.write_text(contenido, encoding="utf-8")
    return {
        "tipo": "subtitulos_srt",
        "archivo": str(archivo_srt),
        "herramienta": "Generador interno",
        "detalle": "Subtítulos SRT para video publicitario",
    }


def _generar_guion_publicidad(objeto):
    """Genera un guion de publicidad para video."""
    archivo_guion = MULTIMEDIA_DIR / f"guion_{objeto.replace(' ', '_')}.md"
    guion = f"""# Guion de Publicidad — {objeto}

## Escena 1 (0-3s)
**Visual:** Logo del comercio + texto: "¿Tienes un negocio sin web?"
**Audio (locución):** ¿Tienes {objeto} y no apareces en Google?

## Escena 2 (3-7s)
**Visual:** Mockup de la página web + teléfono sonando
**Audio:** Te hacemos una página web GRATIS para que decidas si te sirve.

## Escena 3 (7-10s)
**Visual:** Botón de WhatsApp + CTA "Escríbenos ahora"
**Audio:** Escríbenos por WhatsApp y te la enviamos hoy mismo.

## CTA final
Llamar o escribir por WhatsApp al número del comercio.
"""
    archivo_guion.write_text(guion, encoding="utf-8")
    return {
        "tipo": "guion_publicidad",
        "archivo": str(archivo_guion),
        "herramienta": "Generador interno",
        "detalle": "Guion de video publicitario de 10 segundos",
    }
