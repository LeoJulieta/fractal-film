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


_RE_SRT_TS = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})")


def parse_srt(path):
    """Devuelve [(start_seg, end_seg), ...] de un .srt. [] si no hay cues."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            txt = f.read()
    except Exception:
        return []
    cues = []
    for m in _RE_SRT_TS.finditer(txt):
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        if end > start:
            cues.append((start, end))
    return cues


def _overlap(a1, a2, b1, b2):
    return max(0.0, min(a2, b2) - max(a1, b1))


def verificar_sincronia_subs(srt_path, silences, audio_dur):
    """Validacion TEMPORAL de voz/subtitulo (NO es sincronia acustica).

    Correccion P1 ChatGPT 2026-12-21: esto valida tiempos/rangos/silencios,
    pero NO demuestra que cada palabra aparezca exactamente cuando se
    pronuncia (el TTS puede tardar mas de lo previsto y el cue pasa estos
    controles aun asi). Etiquetas:
      - TEMPORAL_VALIDATED: duracion, rangos y silencios comprobados (esto).
      - ACOUSTIC_SYNC_VALIDATED: alineacion contrastada contra el audio real
        (requiere ASR/alineacion forzada; TODAVIA NO IMPLEMENTADO).
    Nunca afirmar alineacion palabra-audio sin contrastar contra el audio.
    - todos los cues dentro de la duracion del audio (tolerancia 0.3s)
    - fraccion del tiempo de cue caido en silencio <= 50% (pausas entre
      frases son normales; un cue mudo entero = subtitulo desfasado).
    """
    res = {"presente": False, "ok": None, "cues": 0, "cues_fuera_audio": 0,
           "pct_cue_en_silencio": 0.0, "motivo": None,
           "tipo_validacion": "TEMPORAL_VALIDATED",
           "acustico": "NO_VALIDADO"}
    if not srt_path or not os.path.isfile(srt_path):
        res["motivo"] = "SIN_SRT"
        return res
    cues = parse_srt(srt_path)
    res["presente"] = True
    res["cues"] = len(cues)
    if not cues:
        res["ok"] = False
        res["motivo"] = "SRT_SIN_CUES"
        return res
    fuera = 0
    tcue = 0.0
    tsil = 0.0
    for s, e in cues:
        if audio_dur > 0 and (s < -0.3 or e > audio_dur + 0.3):
            fuera += 1
        dur_cue = e - s
        tcue += dur_cue
        for sil in (silences or []):
            tsil += _overlap(s, e, sil.get("start", 0), sil.get("end", 0))
    res["cues_fuera_audio"] = fuera
    res["pct_cue_en_silencio"] = round(tsil / tcue, 4) if tcue > 0 else 1.0
    res["ok"] = (fuera == 0 and res["pct_cue_en_silencio"] <= 0.50)
    if not res["ok"]:
        if fuera:
            res["motivo"] = "%d cue(s) fuera del audio" % fuera
        else:
            res["motivo"] = "%.0f%% del texto en silencio (desfasado)"
            res["motivo"] = res["motivo"] % (res["pct_cue_en_silencio"] * 100)
    return res


def analizar_audio(video_path, duracion_video=None, srt_path=None):
    """Devuelve metrics de audio + subscore 0-40 y detalles.

    srt_path (opcional): si se pasa, valida ademas la sincronia
    voz/subtitulo por contenido (campo info['subs_sync'], gate informativo
    que NO entra en el subscore 0-40)."""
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
        "subs_cues": 0,
        "subs_sync_ok": None,
        "subs_sync": None,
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

    # 4) silencios inesperados: hueco >1.5s EN MEDIO o al inicio. El silencio
    # FINAL (cola) es un end-card intencional (fix E70.2b 2026-12-23: la voz
    # suena una sola vez y la cola la cubre la musica o un silencio limpio) ->
    # NO se penaliza. El total se informa pero solo se penaliza si supera 40%.
    dur = video_dur or info["duracion"] or 1.0
    for s in silences:
        es_cola = s["end"] > dur - 0.5  # silencio que toca el final = end-card
        if es_cola:
            continue
        if s["duration"] > 1.5 or s["start"] < 0.5:
            info["silencio_inesperado"].append(s)
    info["silencio_total_pct"] = round(info["silencio_total"] / dur, 4)
    info["silencio_ok"] = (len(info["silencio_inesperado"]) == 0
                           and info["silencio_total_pct"] <= 0.40)

    # 5) duplicados
    info["sin_duplicados"] = (len(audio_streams) == 1)

    # 6) sincronia voz/subtitulo (solo informativo: gate aparte)
    if srt_path:
        subs = verificar_sincronia_subs(srt_path, silences,
                                        info["duracion"] or video_dur)
        info["subs_sync"] = subs
        info["subs_cues"] = subs.get("cues", 0)
        info["subs_sync_ok"] = subs.get("ok")
        if subs.get("presente"):
            info["detalles"].append(
                "%s: validacion TEMPORAL voz/sub %s (%d cues, %.0f%% en silencio)%s"
                % ("OK" if subs.get("ok") else "FALLA",
                   "correcta" if subs.get("ok") else "incorrecta",
                   subs.get("cues", 0),
                   subs.get("pct_cue_en_silencio", 0) * 100,
                   "" if subs.get("ok")
                   else " [%s]" % subs.get("motivo", "")))
            if subs.get("ok"):
                info["detalles"].append(
                    "INFO: sincronia acustica palabra-audio NO_VALIDADA "
                    "(requiere ASR; no afirmar alineacion exacta)")
        else:
            info["detalles"].append("Validacion temporal voz/sub: SIN_SRT")
    else:
        info["detalles"].append("Validacion temporal voz/sub: no evaluada (sin --srt)")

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
    ap.add_argument("--srt", default=None,
                    help="SRT opcional para validar sincronia voz/subtitulo")
    a = ap.parse_args()
    info = analizar_audio(a.video, srt_path=a.srt)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    if info.get("subs_sync_ok") is False:
        return 2
    return 0 if info["estado"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())