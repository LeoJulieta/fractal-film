#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P2 — Generador de subtítulos con Whisper (CLI) + burn-in con ffmpeg.
=====================================================================
Toma un video, transcribe con Whisper (CLI instalado, costo USD 0),
genera SRT limpio, y opcionalmente quema los subtítulos en el video.

Uso:
    python subtitulos_whisper.py --video INPUT.mp4
    python subtitulos_whisper.py --video INPUT.mp4 --burn   (quema subs en el video)
    python subtitulos_whisper.py --video INPUT.mp4 --modelo small  (modelo whisper)

Salida (en la misma carpeta del video):
    - <nombre>.srt           : subtítulos transcritos
    - <nombre>_subs.mp4      : video con subtítulos quemados (si --burn)

Costo USD 0. Solo whisper CLI + ffmpeg (ya instalados). Reproducible y verificable.
"""
import argparse
import os
import shutil
import subprocess
import sys

WHISPER = shutil.which("whisper") or r"C:\Users\Usuario\AppData\Local\Programs\Python\Python312\Scripts\whisper.exe"
FFMPEG = shutil.which("ffmpeg") or r"C:\Users\Usuario\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
FFPROBE = shutil.which("ffprobe") or r"C:\Users\Usuario\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffprobe.exe"


def run(cmd, **kw):
    print("  $ " + " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode != 0:
        print("  STDERR:", r.stderr[-500:] if r.stderr else "(vacío)")
    return r


def transcribir(video, modelo="base", idioma="es"):
    carpeta = os.path.dirname(os.path.abspath(video))
    nombre = os.path.splitext(os.path.basename(video))[0]
    srt_esperado = os.path.join(carpeta, nombre + ".srt")
    # whisper CLI escribe .srt en la carpeta de salida
    cmd = [WHISPER, video, "--model", modelo, "--language", idioma,
           "--output_format", "srt", "--output_dir", carpeta]
    r = run(cmd)
    if r.returncode != 0:
        return None, r.stderr
    if not os.path.exists(srt_esperado):
        # whisper puede generar con sufijo de idioma
        candidatos = [f for f in os.listdir(carpeta)
                      if f.startswith(nombre) and f.endswith(".srt")]
        if candidatos:
            srt_esperado = os.path.join(carpeta, sorted(candidatos)[-1])
    return srt_esperado, r.stdout


def _parse_srt(srt_path):
    """Parse SRT file into list of (start, end, text) tuples."""
    subs = []
    with open(srt_path, "r", encoding="utf-8") as f:
        content = f.read()
    blocks = content.strip().split("\n\n")
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) >= 3:
            time_line = lines[1]
            text = " ".join(lines[2:])
            start_str, end_str = time_line.split(" --> ")
            def parse_time(t):
                h, m, s = t.strip().split(":")
                s, ms = s.split(",")
                return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000
            start = parse_time(start_str)
            end = parse_time(end_str)
            subs.append((start, end, text))
    return subs


def quemar_subs(video, srt, salida):
    """Burn subtitles into video using PIL (avoids ffmpeg subtitles filter bug)."""
    import json as _json
    from PIL import Image, ImageDraw, ImageFont

    # Get video info
    probe_cmd = [FFPROBE, "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height,r_frame_rate,duration",
                 "-of", "json", video]
    probe_result = run(probe_cmd)
    if probe_result.returncode != 0:
        print(f"  ERROR: ffprobe failed: {probe_result.stderr}")
        return False
    info = _json.loads(probe_result.stdout)["streams"][0]
    width = int(info["width"])
    height = int(info["height"])
    fps = eval(info["r_frame_rate"])
    duration = float(info["duration"])
    total_frames = int(duration * fps)

    subs = _parse_srt(srt)

    def get_sub_at_time(t):
        for start, end, text in subs:
            if start <= t < end:
                return text
        return None

    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)

    # Extract frames from video (raw rgb24)
    extract_cmd = [FFMPEG, "-i", video, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    extract_proc = subprocess.Popen(extract_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    # Encode output with original audio
    encode_cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                  "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
                  "-i", video, "-map", "0:v", "-map", "1:a",
                  "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                  "-c:a", "copy", salida]
    encode_proc = subprocess.Popen(encode_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    frame_size = width * height * 3
    frame_idx = 0
    while True:
        raw = extract_proc.stdout.read(frame_size)
        if len(raw) < frame_size:
            break
        img = Image.frombytes("RGB", (width, height), raw)
        t = frame_idx / fps
        text = get_sub_at_time(t)
        if text:
            draw = ImageDraw.Draw(img)
            bbox = draw.textbbox((0, 0), text, font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
            x = (width - text_w) // 2
            y = height - text_h - 50
            # Outline
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    draw.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0))
            draw.text((x, y), text, font=font, fill=(255, 255, 0))
        encode_proc.stdin.write(img.tobytes())
        frame_idx += 1

    extract_proc.wait()
    encode_proc.stdin.close()
    encode_proc.wait()
    if encode_proc.returncode != 0:
        print(f"  ERROR: ffmpeg encode failed (rc={encode_proc.returncode})")
        return False
    print(f"  OK: {frame_idx} frames -> {salida}")
    return True


def main():
    ap = argparse.ArgumentParser(description="Subtítulos con Whisper + ffmpeg burn-in")
    ap.add_argument("--video", required=True, help="Ruta al video de entrada")
    ap.add_argument("--burn", action="store_true", help="Quemar subs en el video")
    ap.add_argument("--modelo", default="base", choices=["tiny", "base", "small", "medium", "large"],
                    help="Modelo whisper (default: base)")
    ap.add_argument("--idioma", default="es", help="Idioma (default: es)")
    args = ap.parse_args()

    if not os.path.exists(args.video):
        print(f"ERROR: video no existe: {args.video}")
        return 1
    if not os.path.exists(WHISPER):
        print(f"ERROR: whisper CLI no encontrado en {WHISPER}")
        return 1

    print(f"\n[1] Transcribiendo {os.path.basename(args.video)} con whisper/{args.modelo}...")
    srt, out = transcribir(args.video, args.modelo, args.idioma)
    if not srt:
        print("ERROR: transcripción falló")
        return 1
    print(f"    -> SRT: {srt}")

    if args.burn:
        if not os.path.exists(FFMPEG):
            print(f"ERROR: ffmpeg no encontrado en {FFMPEG}")
            return 1
        carpeta = os.path.dirname(os.path.abspath(args.video))
        nombre = os.path.splitext(os.path.basename(args.video))[0]
        salida = os.path.join(carpeta, f"{nombre}_subs.mp4")
        print(f"\n[2] Quemando subtítulos -> {salida}")
        if quemar_subs(args.video, srt, salida):
            print(f"    OK: {salida} ({os.path.getsize(salida)} bytes)")
        else:
            print("    ERROR al quemar subs")
            return 1

    print("\nOK — subtítulos generados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())