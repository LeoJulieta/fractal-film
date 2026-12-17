"""
GENERADOR DE CONTENIDO - Activos digitales reales con herramientas gratis
==========================================================================
Genera de verdad (no solo plantillas):

  1. grafico   -> banner/thumbnail PNG real (Pillow)
  2. audio     -> voz TTS a WAV (Kokoro si esta, si no silencio guia)
  3. subtitulos-> archivo SRT desde texto
  4. short     -> video vertical MP4 (FFmpeg, si esta instalado)
  5. articulo  -> texto SEO largo (via router :1100 si responde)

Uso:
    python scripts/generador_contenido.py --tipo grafico --texto "Mi Titulo"
    python scripts/generador_contenido.py --tipo subtitulos --archivo entrada.txt
    python scripts/generador_contenido.py --tipo articulo --texto "tema del articulo"
"""
import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "contenido"
OUT.mkdir(parents=True, exist_ok=True)


def buscar_ffmpeg():
    p = shutil.which("ffmpeg")
    if p:
        return p
    # Rutas comunes en Windows
    for cand in [r"C:\ffmpeg\bin\ffmpeg.exe",
                 r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"]:
        if Path(cand).exists():
            return cand
    return None


def buscar_kokoro():
    """Indica si el TTS Kokoro esta disponible."""
    try:
        import kokoro  # noqa
        return True
    except ImportError:
        return False


def gen_grafico(texto: str, estilo: str = "banner"):
    from PIL import Image, ImageDraw, ImageFont
    if estilo == "thumbnail":
        w, h, bg = 1280, 720, (25, 8, 8)
    elif estilo == "short":
        w, h, bg = 1080, 1920, (10, 10, 25)
    else:
        w, h, bg = 1200, 630, (10, 10, 30)

    img = Image.new("RGB", (w, h), color=bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, w - 20, h - 20], outline=(0, 102, 255), width=4)

    try:
        font = ImageFont.truetype("arial.ttf", size=int(h / 10))
    except Exception:
        font = ImageFont.load_default()

    # Ajuste simple: partir texto en lineas de max 18 chars
    palabras, lineas, actual = texto.split(), [], ""
    for p in palabras:
        if len(actual + " " + p) > 18:
            lineas.append(actual)
            actual = p
        else:
            actual = (actual + " " + p).strip()
    if actual:
        lineas.append(actual)

    y = h // 2 - len(lineas) * int(h / 16)
    for linea in lineas:
        draw.text((w // 2, y), linea, fill="white", font=font, anchor="mm")
        y += int(h / 12)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    f = OUT / f"grafico_{estilo}_{ts}.png"
    img.save(str(f))
    return [str(f)]


def gen_subtitulos(texto: str):
    """Convierte texto (parrafos o lineas) a SRT con tiempos estimados."""
    lineas = [l.strip() for l in texto.splitlines() if l.strip()]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    f = OUT / f"subtitulos_{ts}.srt"

    def fmt(seg):
        h = int(seg // 3600)
        m = int((seg % 3600) // 60)
        s = int(seg % 60)
        return f"{h:02d}:{m:02d}:{s:02d},000"

    contenido = []
    t = 0.0
    for i, linea in enumerate(lineas, 1):
        # ~15 chars por segundo de lectura
        dur = max(1.5, len(linea) / 15)
        contenido.append(f"{i}\n{fmt(t)} --> {fmt(t + dur)}\n{linea}\n")
        t += dur

    f.write_text("\n".join(contenido), encoding="utf-8")
    return [str(f)]


def gen_audio(texto: str):
    """Genera audio TTS. Kokoro si esta disponible."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    if buscar_kokoro():
        try:
            from kokoro import KPipeline
            import soundfile as sf
            pipeline = KPipeline(lang_code="a")
            f = OUT / f"audio_{ts}.wav"
            audio = b"".join(
                (audio_chunk for _, _, audio_chunk in pipeline(texto)))
            sf.write(str(f), audio, 24000)
            return [str(f)]
        except Exception as e:
            print(f"  [aviso] Kokoro fallo: {e}")

    # Fallback: generar .md con guion listo para TTS externo
    f = OUT / f"guion_tts_{ts}.md"
    f.write_text(
        f"# Guion para TTS\n\nTexto listo para voz (Kokoro/Edge-TTS):\n\n> "
        + texto.replace("\n", "\n> ") + "\n",
        encoding="utf-8")
    print("  [aviso] Kokoro no instalado -> guion .md generado")
    return [str(f)]


def gen_short(texto: str):
    """Genera video vertical MP4 con FFmpeg (fondo + texto estatico)."""
    ff = buscar_ffmpeg()
    if not ff:
        print("  [aviso] FFmpeg no encontrado -> solo guion")
        return gen_subtitulos(texto)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    f = OUT / f"short_{ts}.mp4"
    # Fondo de color solido 1080x1920, 5 segundos, texto via drawtext (fallback: sin texto)
    safe = texto.replace("'", "").replace(":", "")[:30]
    cmd = [
        ff, "-y",
        "-f", "lavfi", "-i", "color=c=0x0a0a1e:s=1080x1920:d=5",
        "-vf", f"drawtext=text='{safe}':fontcolor=white:fontsize=64:x=(w-text_w)/2:y=(h-text_h)/2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(f),
    ]
    try:
        subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        return [str(f)]
    except Exception as e:
        print(f"  [aviso] FFmpeg fallo: {e}")
        return gen_subtitulos(texto)


def gen_articulo(tema: str):
    """Genera articulo SEO via router :1100 si responde."""
    try:
        import urllib.request
        payload = json.dumps({
            "model": "coder-rapido",
            "messages": [{"role": "user",
                          "content": (
                              f"Escribe un articulo SEO de 800 palabras en espanol "
                              f"sobre: {tema}. Incluye introduccion, 3 secciones con "
                              f"subtitulos H2, y conclusion. Solo el texto.")}],
            "max_tokens": 2000, "stream": False,
        }).encode("utf-8")
        req = urllib.request.Request(
            "http://localhost:1100/v1/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer auto"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        texto = msg.get("content") or msg.get("reasoning") or ""
        if texto.strip():
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            f = OUT / f"articulo_{ts}.md"
            f.write_text(f"# {tema}\n\n{texto}", encoding="utf-8")
            return [str(f)]
    except Exception as e:
        print(f"  [aviso] Router no respondio: {e}")

    # Fallback: esquema del articulo
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    f = OUT / f"articulo_esquema_{ts}.md"
    f.write_text(
        f"# {tema}\n\n## Introduccion\n\n## Seccion 1\n\n## Seccion 2\n\n"
        f"## Seccion 3\n\n## Conclusion\n",
        encoding="utf-8")
    print("  [aviso] IA no disponible -> esquema generado")
    return [str(f)]


def main():
    ap = argparse.ArgumentParser(description="Generador de contenido digital real")
    ap.add_argument("--tipo", required=True,
                    choices=["grafico", "subtitulos", "audio", "short", "articulo"])
    ap.add_argument("--texto", required=True)
    ap.add_argument("--estilo", default="banner",
                    choices=["banner", "thumbnail", "short"])
    a = ap.parse_args()

    print(f"\nGenerando {a.tipo}...")
    generadores = {
        "grafico": lambda: gen_grafico(a.texto, a.estilo),
        "subtitulos": lambda: gen_subtitulos(a.texto),
        "audio": lambda: gen_audio(a.texto),
        "short": lambda: gen_short(a.texto),
        "articulo": lambda: gen_articulo(a.texto),
    }
    archivos = generadores[a.tipo]()

    print(f"[OK] Generado:")
    for f in archivos:
        print(f"  - {f}")

    # Log
    log = ROOT / "logs" / "contenido_generado.jsonl"
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "tipo": a.tipo, "texto": a.texto[:80],
            "archivos": archivos,
            "fecha": datetime.now(timezone.utc).isoformat(),
        }, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
