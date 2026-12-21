#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audio_validacion.py - Validacion de audio POR CONTENIDO (no solo existencia).

Verifica con ffprobe/ffmpeg:
  - numero de streams de audio (1 esperado: sin duplicados)
  - codec, sample rate, canales, bitrate, duracion y start_time
  - volumen medio/maximo y samples cortados (astats)
  - silencios (silencedetect) y los clasifica: normales entre frases vs
    inesperados (inicio, final o hueco > 1.5s)
  - cobertura audio/video y sincronizacion (offset inicial y hueco final)

Uso como modulo:  from audio_validacion import validar_audio
CLI:              python scripts/audio_validacion.py --video ruta.mp4

Costo USD 0. Solo lectura. No modifica el video.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def run(cmd, timeout=180):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, errors="replace")
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT"
    except Exception as e:
        return 1, "%s: %s" % (type(e).__name__, e)


def ffprobe_streams(video_path):
    rc, out = run([
        "ffprobe", "-v", "error",
        "-show_entries",
        "stream=index,codec_type,codec_name,sample_rate,channels,bit_rate,duration,start_time",
        "-of", "json", video_path,
    ], timeout=60)
    if rc != 0 or not out.strip().startswith("{"):
        return []
    try:
        return json.loads(out).get("streams", [])
    except Exception:
        return []


def _num(v, default=0.0):
    try:
        return float(v)
    except Exception:
        return default


def analizar_audio(video_path, duracion_video=None):
    """Devuelve metrics de audio + subscore 0-40 y detalles."""
    info = {
        "existe": os.path.isfile(video_path),
        "tiene_audio": False,
        "num_streams_audio": 0,
        "codec": None,
        "sample_rate": 0,
        "channels": 0,
        "bitrate": 0,
        "duracion": 0.0,
        "start_time": 0.0,
        "volumen_mean_db": None,
        "volumen_max_db": None,
        "clipped_samples": 0,
        "silencios": [],
        "silencio_total": 0.0,
        "silencio_longest": 0.0,
        "silencio_total_pct": 0.0,
        "silencio_inesperado": [],
        "cobertura": 0.0,
        "offset_inicio": 0.0,
        "hueco_final": 0.0,
        "formato_ok": False,
        "sin_clipping": False,
        "silencio_ok": False,
        "sincronizado": False,
        "sin_duplicados": False,
        "subscore": 0,
        "estado": "FALLA",
        "detalles": [],
    }
    if not info["existe"]:
        info["detalles"].append("FALLA: archivo no existe")
        return info

    streams = ffprobe_streams(video_path)
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    video_dur = _num(duracion_video)
    if video_dur <= 0:
        for s in streams:
            if s.get("codec_type") == "video":
                video_dur = _num(s.get("duration"))
                break
    info["num_streams_audio"] = len(audio_streams)
    if not audio_streams:
        info["detalles"].append("FALLA: no hay pista de audio")
        return info

    a = audio_streams[0]
    info["tiene_audio"] = True
    info["codec"] = a.get("codec_name")
    info["sample_rate"] = int(_num(a.get("sample_rate")))
    info["channels"] = int(_num(a.get("channels")))
    info["bitrate"] = int(_num(a.get("bit_rate")))
    info["duracion"] = _num(a.get("duration"))
    info["start_time"] = _num(a.get("start_time"))
    if info["duracion"] <= 0:
        # fallback: duracion del formato
        rc, out = run(["ffprobe", "-v", "error", "-show_entries",
                       "format=duration", "-of", "csv=p=0", video_path], timeout=60)
        info["duracion"] = _num((out or "").strip().splitlines()[0])
    if video_dur <= 0:
        video_dur = info["duracion"]

    # ---- analisis de contenido en una pasada ----
    rc, out = run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", video_path,
        "-af", "volumedetect,silencedetect=noise=-35dB:d=0.8,"
               "astats=metadata=1:reset=0",
        "-f", "null", "-",
    ], timeout=300)
    txt = out or ""

    m = re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB", txt)
    if m:
        info["volumen_mean_db"] = float(m.group(1))
    m = re.search(r"max_volume:\s*(-?[\d.]+)\s*dB", txt)
    if m:
        info["volumen_max_db"] = float(m.group(1))

    # astats: "Number of clipped samples: N" (puede repetirse por canal)
    clipped = 0
    for mm in re.finditer(r"Number of clipped samples:\s*(\d+)", txt):
        clipped += int(mm.group(1))
    info["clipped_samples"] = clipped

    # silencedetect: pares start/end; si el archivo termina en silencio,
    # ffmpeg no emite silence_end -> cerrar al final del audio.
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", txt)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*(-?[\d.]+)", txt)]
    if len(ends) < len(starts):
        ends.append(info["duracion"] or video_dur)
    silences = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else (info["duracion"] or video_dur)
        if e < s:
            e = s
        silences.append({"start": round(s, 3), "end": round(e, 3),
                         "duration": round(max(0.0, e - s), 3)})
    info["silencios"] = silences
    info["silencio_total"] = round(sum(s["duration"] for s in silences), 3)
    info["silencio_longest"] = round(max([s["duration"] for s in silences] or [0]), 3)

    # ---- reglas ----
    # 1) cobertura y sincronizacion
    if video_dur > 0:
        info["cobertura"] = round(info["duracion"] / video_dur, 4)
        info["offset_inicio"] = round(abs(info["start_time"]), 3)
        info["hueco_final"] = round(max(0.0, video_dur - (info["start_time"] + info["duracion"])), 3)
    info["sincronizado"] = (info["cobertura"] >= 0.90
                            and info["offset_inicio"] <= 0.5
                            and info["hueco_final"] <= 0.5)

    # 2) formato aceptable (voz: AAC/MP3, >=24 kHz, 1-2 canales)
    info["formato_ok"] = (info["codec"] in ("aac", "mp3", "pcm_s16le", "opus")
                          and info["sample_rate"] >= 24000
                          and info["channels"] in (1, 2))

    # 3) clipping (astats) y max_volume en 0 dB
    info["sin_clipping"] = (clipped == 0
                            and not (info["volumen_max_db"] is not None
                                     and info["volumen_max_db"] > 0.0))

    # 4) silencios inesperados: >1.5s, o al inicio/final. El total se
    # informa pero solo se penaliza si supera 40% (pausas entre frases
    # normales no invalidan la voz).
    dur = video_dur or info["duracion"] or 1.0
    for s in silences:
        if (s["duration"] > 1.5
                or s["start"] < 0.5
                or s["end"] > dur - 0.5):
            info["silencio_inesperado"].append(s)
    info["silencio_total_pct"] = round(info["silencio_total"] / dur, 4)
    info["silencio_ok"] = (len(info["silencio_inesperado"]) == 0
                           and info["silencio_total_pct"] <= 0.40)

    # 5) duplicados
    info["sin_duplicados"] = (len(audio_streams) == 1)

    # ---- subscore 0-40 ----
    score = 0
    det = info["detalles"]
    # presencia 5
    score += 5
    det.append("Pista de audio presente (%s %s Hz, %d canal(es))"
               % (info["codec"], info["sample_rate"], info["channels"]))
    # cobertura 10
    if info["cobertura"] >= 0.95:
        score += 10
        det.append("Cobertura audio/video %.1f%% (%.2fs / %.2fs)"
                   % (info["cobertura"] * 100, info["duracion"], video_dur))
    elif info["cobertura"] >= 0.90:
        score += 8
        det.append("Cobertura parcial %.1f%% (umbral 90%%)"
                   % (info["cobertura"] * 100))
    else:
        det.append("FALLA: cobertura audio/video %.1f%% (voz truncada)"
                   % (info["cobertura"] * 100))
    # formato 5
    if info["formato_ok"]:
        score += 5
        det.append("Formato aceptable (codec %s, %s Hz, %d canal(es))"
                   % (info["codec"], info["sample_rate"], info["channels"]))
    else:
        det.append("FALLA: formato no aceptable (codec=%s, %s Hz, %d canales)"
                   % (info["codec"], info["sample_rate"], info["channels"]))
    # clipping 5
    if info["sin_clipping"]:
        score += 5
        det.append("Sin clipping (max %.1f dB, samples cortados 0)"
                   % (info["volumen_max_db"] if info["volumen_max_db"] is not None else -999))
    else:
        det.append("FALLA: clipping detectado (%d samples cortados, max %s dB)"
                   % (clipped, info["volumen_max_db"]))
    # silencio 5
    if info["silencio_ok"]:
        score += 5
        det.append("Sin silencios inesperados (total %.2fs = %.1f%%, mas largo %.2fs)"
                   % (info["silencio_total"], info["silencio_total_pct"] * 100,
                      info["silencio_longest"]))
    else:
        det.append("FALLA: silencio inesperado o total >40%% (%s)"
                   % json.dumps(info["silencio_inesperado"][:3], ensure_ascii=False))
    # sincronizacion/duplicados 10 (5 + 5)
    if info["sincronizado"]:
        score += 5
        det.append("Sincronizacion OK (offset %.2fs, hueco final %.2fs)"
                   % (info["offset_inicio"], info["hueco_final"]))
    else:
        det.append("FALLA: sincronizacion (offset %.2fs, hueco final %.2fs, cobertura %.1f%%)"
                   % (info["offset_inicio"], info["hueco_final"], info["cobertura"] * 100))
    if info["sin_duplicados"]:
        score += 5
        det.append("Sin pistas de audio duplicadas (1 stream)")
    else:
        det.append("FALLA: %d pistas de audio (posible duplicacion en mux)"
                   % len(audio_streams))

    info["subscore"] = max(0, min(40, score))
    if info["subscore"] >= 36:
        info["estado"] = "OK"
    elif info["subscore"] >= 24:
        info["estado"] = "REVISAR"
    else:
        info["estado"] = "FALLA"
    return info


def validar_audio(video_path, duracion_video=None):
    return analizar_audio(video_path, duracion_video)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    a = ap.parse_args()
    info = analizar_audio(a.video)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0 if info["estado"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())