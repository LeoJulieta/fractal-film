"""
Generador de videos cortos automáticamente con herramientas GRATIS locales.

Herramientas usadas (todas gratis):
- Pillow: imágenes de fondo y texto
- System.Speech (Windows): TTS / locución
- FFmpeg (si está disponible): ensamblaje de video
- Edge headless (si está disponible): capturas de pantalla

Si FFmpeg no está disponible, genera assets para ensamblaje externo gratuito (CapCut, Canva, etc.).

Uso:
    python scripts\generador_videos_automatico.py --tema "tema del video" --duracion 30
    python scripts\generador_videos_automatico.py --lote 5 --tema "video para comercio"
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "videos_generados"
OUT.mkdir(parents=True, exist_ok=True)

ASSETS = ROOT / "out" / "videos_generados" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def generar_guion_corto(tema: str, duracion: int) -> str:
    """Genera un guion corto para video de duracion dada."""
    frases_por_segundo = 2.5
    num_frases = max(1, int(duracion * frases_por_segundo / 8))
    guion = f"Hola. Te presento informacion sobre {tema}.\n"
    for i in range(num_frases):
        guion += f"Punto {i+1}: Este es un dato importante sobre {tema} que debes saber.\n"
    guion += f"Gracias por ver este video sobre {tema}. Suscribete para mas contenido."
    return guion


def generar_imagen_fondo(nombre_archivo: str, ancho: int = 1080, alto: int = 1920) -> str:
    """Genera una imagen de fondo con Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        safe_print("  [AVISO] Pillow no instalado. Creando imagen placeholder vacia.")
        img_path = ASSETS / nombre_archivo
        img_path.write_text("")
        return str(img_path)

    img = Image.new("RGB", (ancho, alto), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Degradado simple
    for y in range(0, alto, 4):
        color = int(255 * (1 - y / alto))
        draw.rectangle([0, y, ancho, y + 4], fill=(color // 3, color // 2, color))

    # Texto centrado
    try:
        font = ImageFont.truetype("arial.ttf", 60)
    except Exception:
        font = ImageFont.load_default()

    texto = "VIDEO GENERADO CON IA\nGRATIS E ILIMITADO"
    bbox = draw.textbbox((0, 0), texto, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((ancho - tw) / 2, (alto - th) / 2), texto, font=font, fill=(255, 255, 255))

    ruta = ASSETS / nombre_archivo
    img.save(ruta, "PNG")
    safe_print(f"  [OK] Imagen generada: {ruta} ({ruta.stat().st_size} bytes)")
    return str(ruta)


def generar_audio_tts(texto: str, nombre_archivo: str) -> str:
    """Genera audio con System.Speech TTS de Windows."""
    try:
        import win32com.client
        speaker = win32com.client.Dispatch("SAPI.SpVoice")
        ruta = ASSETS / nombre_archivo
        # Guardar a archivo usando Stream
        stream = win32com.client.Dispatch("SAPI.SpFileStream")
        stream.Open(str(ruta), 3)  # 3 = SSFMCreateForWrite
        speaker.AudioOutputStream = stream
        speaker.Speak(texto)
        stream.Close()
        safe_print(f"  [OK] Audio generado: {ruta} ({ruta.stat().st_size} bytes)")
        return str(ruta)
    except ImportError:
        # Fallback: crear archivo de texto con el guion para TTS externo
        ruta = ASSETS / nombre_archivo.replace(".wav", ".txt")
        ruta.write_text(texto, encoding="utf-8")
        safe_print(f"  [AVISO] win32com no disponible. Guion guardado en: {ruta}")
        return str(ruta)
    except Exception as e:
        safe_print(f"  [AVISO] Error TTS: {e}. Creando archivo de texto.")
        ruta = ASSETS / nombre_archivo.replace(".wav", ".txt")
        ruta.write_text(texto, encoding="utf-8")
        return str(ruta)


def generar_subtitulos(guion: str, nombre_archivo: str, duracion: int) -> str:
    """Genera archivo SRT con subtitulos."""
    lineas = [l for l in guion.split("\n") if l.strip()]
    tiempo_por_linea = duracion / max(1, len(lineas))
    srt_lines = []
    for i, linea in enumerate(lineas):
        start = i * tiempo_por_linea
        end = (i + 1) * tiempo_por_linea
        srt_lines.append(str(i + 1))
        srt_lines.append(f"{formato_tiempo(start)} --> {formato_tiempo(end)}")
        srt_lines.append(linea)
        srt_lines.append("")
    ruta = ASSETS / nombre_archivo
    ruta.write_text("\n".join(srt_lines), encoding="utf-8")
    safe_print(f"  [OK] Subtitulos generados: {ruta}")
    return str(ruta)


def formato_tiempo(segundos: float) -> str:
    h = int(segundos // 3600)
    m = int((segundos % 3600) // 60)
    s = int(segundos % 60)
    ms = int((segundos % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ensamblar_video(imagen: str, audio: str, subtitulos: str, nombre_salida: str) -> str:
    """Intenta ensamblar video con ffmpeg. Si no hay ffmpeg, devuelve ruta de assets."""
    ruta_salida = OUT / nombre_salida
    try:
        import subprocess
        resultado = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, text=True, timeout=10
        )
        if resultado.returncode == 0:
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1", "-i", imagen,
                "-i", audio,
                "-c:v", "libx264", "-t", "30",
                "-pix_fmt", "yuv420p",
                "-vf", "scale=1080:1920",
                "-c:a", "aac",
                "-shortest",
                str(ruta_salida)
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if ruta_salida.exists():
                safe_print(f"  [OK] Video ensamblado: {ruta_salida} ({ruta_salida.stat().st_size} bytes)")
                return str(ruta_salida)
    except Exception:
        pass
    # Fallback: devolver assets para ensamblaje externo
    safe_print(f"  [AVISO] ffmpeg no disponible. Assets listos en: {ASSETS}")
    return str(ASSETS)


def generar_video(tema: str, duracion: int = 30, indice: int = 1) -> dict:
    """Genera un video completo: guion, imagen, audio, subtitulos, ensamblaje."""
    safe_print(f"\n[VIDEO {indice}] Tema: {tema} | Duracion: {duracion}s")

    guion = generar_guion_corto(tema, duracion)
    imagen = generar_imagen_fondo(f"fondo_{indice}.png")
    audio = generar_audio_tts(guion, f"audio_{indice}.wav")
    subtitulos = generar_subtitulos(guion, f"subtitulos_{indice}.srt", duracion)
    salida = ensamblar_video(imagen, audio, subtitulos, f"video_{indice}.mp4")

    return {
        "indice": indice,
        "tema": tema,
        "duracion": duracion,
        "guion": guion,
        "imagen": imagen,
        "audio": audio,
        "subtitulos": subtitulos,
        "salida": salida,
        "timestamp": datetime.now().isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generador de videos automatico gratis")
    parser.add_argument("--tema", type=str, default="video generado con IA", help="Tema del video")
    parser.add_argument("--duracion", type=int, default=30, help="Duracion en segundos")
    parser.add_argument("--lote", type=int, default=1, help="Numero de videos a generar")
    args = parser.parse_args()

    resultados = []
    for i in range(1, args.lote + 1):
        tema_i = f"{args.tema} - Video {i}" if args.lote > 1 else args.tema
        resultado = generar_video(tema_i, args.duracion, i)
        resultados.append(resultado)

    # Guardar indice JSON
    indice_path = OUT / "indice_videos.json"
    indice_path.write_text(json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8")
    safe_print(f"\n[OK] Indice guardado: {indice_path}")
    safe_print(f"[OK] Total videos generados: {len(resultados)}")
    safe_print(f"[OK] Assets en: {ASSETS}")


if __name__ == "__main__":
    main()