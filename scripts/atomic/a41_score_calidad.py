# -*- coding: utf-8 -*-
"""
a41_score_calidad.py — Score de CALIDAD de video (0-100) para el agente de Shorts.
Complementa a a40 (que solo dice valido/invalido). Aqui se puntua:
    resolucion (25) + codec_video (15) + duracion (20) + audio (20)
    + fps (10) + integridad (10) = 100
Uso:
    python a41_score_calidad.py ruta/al/video.mp4 [--json] [--umbral 70] [--sin-medir-audio]
Exit codes: 0=APROBADO (score>=umbral), 1=RECHAZADO, 2=error de entrada.
Salida ASCII-safe (consola cp1252 de Windows, leccion de la bitacora).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

EXIT_OK, EXIT_RECHAZADO, EXIT_ERROR = 0, 1, 2

# --- Pesos (suman 100) ---
P_RESOLUCION, P_CODEC, P_DURACION = 25, 15, 20
P_AUDIO, P_FPS, P_INTEGRIDAD = 20, 10, 10
UMBRAL_APROBACION = 70

CODEC_VIDEO_PUNTOS = {"h264": 15, "hevc": 13, "vp9": 10, "av1": 12,
                      "mpeg4": 6, "mpeg2video": 5}
CODEC_AUDIO_PUNTOS = {"aac": 20, "mp3": 16, "opus": 16, "vorbis": 14}


def _safe_stdout():
    """Evita UnicodeEncodeError cp1252 en consola Windows."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def ffprobe_info(ruta, timeout=60):
    """Dict con format+streams via ffprobe; None si no existe ffprobe."""
    if not shutil.which("ffprobe"):
        return None
    cmd = ["ffprobe", "-v", "error", "-print_format", "json",
           "-show_format", "-show_streams", ruta]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if out.returncode != 0:
        raise RuntimeError((out.stderr or "").strip()[:200] or "ffprobe rc=%d" % out.returncode)
    return json.loads(out.stdout)


def volumedetect_mean_db(ruta, timeout=120):
    """Volumen medio en dB via ffmpeg volumedetect; None si no se puede medir."""
    if not shutil.which("ffmpeg"):
        return None
    cmd = ["ffmpeg", "-hide_banner", "-i", ruta, "-af", "volumedetect",
           "-f", "null", "-"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True,
                             timeout=timeout, errors="replace")
    except Exception:  # noqa: BLE001
        return None
    for linea in (out.stderr or "").splitlines():
        if "mean_volume" in linea:
            try:
                return float(linea.split("mean_volume:")[1].split("dB")[0].strip())
            except (ValueError, IndexError):
                return None
    return None


def _streams(info, tipo):
    return [s for s in info.get("streams", []) if s.get("codec_type") == tipo]


def puntuar(ruta, medir_audio=True):
    """Devuelve dict con score 0-100 y desglose por criterio."""
    resultado = {"archivo": ruta, "criterios": {}, "score": 0,
                 "aprobado": False, "errores": []}

    # --- Integridad (10): existe, tamano razonable, ffprobe parsea ---
    pts = 0
    if os.path.isfile(ruta):
        tam = os.path.getsize(ruta)
        if tam > 100 * 1024:
            pts += 4
        elif tam > 0:
            pts += 2
        resultado["criterios"]["integridad"] = {
            "puntos": pts, "max": P_INTEGRIDAD, "dato": f"{tam} bytes"}
    else:
        resultado["errores"].append("archivo no existe")
        resultado["criterios"]["integridad"] = {
            "puntos": 0, "max": P_INTEGRIDAD, "dato": "no existe"}
        return resultado

    try:
        info = ffprobe_info(ruta)
    except Exception as e:  # noqa: BLE001
        resultado["errores"].append(f"ffprobe: {e}")
        return resultado
    if info is None:
        resultado["errores"].append("ffprobe no disponible")
        return resultado
    # ffprobe parseo OK
    resultado["criterios"]["integridad"]["puntos"] = min(
        resultado["criterios"]["integridad"]["puntos"] + 6, P_INTEGRIDAD)

    vids = _streams(info, "video")
    auds = _streams(info, "audio")

    # --- Resolucion (25): objetivo Shorts = vertical 1080x1920 ---
    if vids:
        w, h = vids[0].get("width") or 0, vids[0].get("height") or 0
        vertical = h >= w
        if vertical and w >= 1080 and h >= 1920:
            p = 25
        elif vertical and w >= 720:
            p = 20
        elif vertical:
            p = 12
        elif w >= 1920 and h >= 1080:
            p = 10  # horizontal Full HD: no适 para Shorts
        elif w >= 1280:
            p = 6
        else:
            p = 3
        resultado["criterios"]["resolucion"] = {
            "puntos": p, "max": P_RESOLUCION, "dato": f"{w}x{h}"}
    else:
        resultado["criterios"]["resolucion"] = {
            "puntos": 0, "max": P_RESOLUCION, "dato": "sin stream de video"}

    # --- Codec de video (15) ---
    if vids:
        cod = (vids[0].get("codec_name") or "").lower()
        p = CODEC_VIDEO_PUNTOS.get(cod, 3)
        resultado["criterios"]["codec_video"] = {
            "puntos": p, "max": P_CODEC, "dato": cod or "?"}
    else:
        resultado["criterios"]["codec_video"] = {
            "puntos": 0, "max": P_CODEC, "dato": "sin video"}

    # --- Duracion (20): ideal Shorts 15-60 s ---
    dur = None
    try:
        dur = float(info.get("format", {}).get("duration") or 0)
    except (TypeError, ValueError):
        dur = 0.0
    if 15 <= dur <= 60:
        p = 20
    elif 5 <= dur < 15 or 60 < dur <= 180:
        p = 14
    elif 2 <= dur < 5 or 180 < dur <= 300:
        p = 8
    else:
        p = 3
    resultado["criterios"]["duracion"] = {
        "puntos": p, "max": P_DURACION, "dato": f"{dur:.1f}s"}

    # --- Audio (20): presence + codec + no silencio ---
    if auds:
        cod_a = (auds[0].get("codec_name") or "").lower()
        p = CODEC_AUDIO_PUNTOS.get(cod_a, 12)
        dato = f"{cod_a or '?'}"
        if medir_audio:
            db = volumedetect_mean_db(ruta)
            if db is not None:
                dato += f" mean={db:.1f}dB"
                if db < -50:  # practicamente silencio
                    p = 0
                    dato += " SILENCIO"
        resultado["criterios"]["audio"] = {"puntos": p, "max": P_AUDIO, "dato": dato}
    else:
        resultado["criterios"]["audio"] = {
            "puntos": 0, "max": P_AUDIO, "dato": "sin audio"}

    # --- FPS (10) ---
    if vids:
        fr = vids[0].get("avg_frame_rate") or "0/0"
        try:
            num, den = fr.split("/")
            fps = float(num) / float(den) if float(den) else 0.0
        except (ValueError, ZeroDivisionError):
            fps = 0.0
        p = 10 if fps >= 24 else (6 if fps >= 15 else 2)
        resultado["criterios"]["fps"] = {
            "puntos": p, "max": P_FPS, "dato": f"{fps:.2f}"}
    else:
        resultado["criterios"]["fps"] = {"puntos": 0, "max": P_FPS, "dato": "?"}

    resultado["score"] = sum(c["puntos"] for c in resultado["criterios"].values())
    return resultado


def main():
    _safe_stdout()
    ap = argparse.ArgumentParser(description="Score de calidad 0-100 de un video.")
    ap.add_argument("archivo")
    ap.add_argument("--json", action="store_true", help="Salida JSON")
    ap.add_argument("--umbral", type=int, default=UMBRAL_APROBACION,
                    help=f"Score minimo para APROBADO (default {UMBRAL_APROBACION})")
    ap.add_argument("--sin-medir-audio", action="store_true",
                    help="No medir volumen (solo presencia/codec)")
    args = ap.parse_args()

    r = puntuar(args.archivo, medir_audio=not args.sin_medir_audio)
    r["aprobado"] = (not r["errores"]) and r["score"] >= args.umbral

    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        for nombre, c in r["criterios"].items():
            marca = "PASS" if c["puntos"] >= c["max"] * 0.7 else ("WARN" if c["puntos"] else "FAIL")
            print(f"[{marca}] {nombre}: {c['puntos']}/{c['max']} ({c['dato']})")
        for e in r["errores"]:
            print(f"[ERROR] {e}")
        print(f"SCORE: {r['score']}/100  UMBRAL: {args.umbral}  "
              f"RESULTADO: {'APROBADO' if r['aprobado'] else 'RECHAZADO'}")

    if r["errores"]:
        return EXIT_ERROR
    return EXIT_OK if r["aprobado"] else EXIT_RECHAZADO


if __name__ == "__main__":
    sys.exit(main())