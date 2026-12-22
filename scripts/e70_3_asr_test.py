# -*- coding: utf-8 -*-
"""
E70.3 — Prueba REAL de ASR para validacion de sincronia palabra-audio.
Modelo: openai-whisper (local, CPU, gratuito). Mide: tiempo, RAM pico,
transcripcion con word_timestamps, y contraste contra el SRT quemado/guion.

Uso:
  python scripts/e70_3_asr_test.py --audio <wav|mp4> [--modelo tiny|base|small]
  python scripts/e70_3_asr_test.py --demo   (usa Kokoro wav de prueba)

Etapa: PROBADO (prueba real). NO declara ACOUSTIC_SYNC_VALIDATED.
"""
import argparse
import json
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(RAIZ, "out", "e70_3_asr")


def ram_libre_gb():
    try:
        import ctypes
        from ctypes import wintypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", wintypes.DWORD),
                ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        st = MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        return st.ullAvailPhys / (1024 ** 3)
    except Exception:
        return None


def extraer_audio(ruta_media, destino_wav):
    """Extrae audio 16kHz mono WAV (formato que espera whisper)."""
    if ruta_media.lower().endswith(".wav"):
        return ruta_media
    cmd = [
        "ffmpeg", "-y", "-i", ruta_media,
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        destino_wav,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not os.path.exists(destino_wav):
        raise RuntimeError("ffmpeg fallo: " + (r.stderr or "")[-500:])
    return destino_wav


def transcribir(ruta_wav, modelo="tiny"):
    import whisper  # openai-whisper local

    t0 = time.time()
    m = whisper.load_model(modelo, device="cpu")
    t_load = time.time() - t0
    ram1 = ram_libre_gb()

    t1 = time.time()
    res = m.transcribe(ruta_wav, word_timestamps=True, language=None)
    t_inf = time.time() - t1
    ram2 = ram_libre_gb()

    palabras = []
    for seg in res.get("segments", []):
        for w in seg.get("words", []) or []:
            palabras.append({"p": w["word"].strip(), "ini": round(w["start"], 3),
                             "fin": round(w["end"], 3)})
    return {
        "modelo": modelo,
        "idioma_detectado": res.get("language"),
        "texto": (res.get("text") or "").strip(),
        "n_segmentos": len(res.get("segments", [])),
        "n_palabras": len(palabras),
        "palabras": palabras,
        "seg": [
            {"ini": round(s["start"], 3), "fin": round(s["end"], 3),
             "txt": s["text"].strip()}
            for s in res.get("segments", [])
        ],
        "seg_carga_s": round(t_load, 2),
        "seg_inferencia_s": round(t_inf, 2),
        "ram_libre_antes_gb": round(ram1, 2) if ram1 else None,
        "ram_libre_despues_gb": round(ram2, 2) if ram2 else None,
    }


def contrastar_srt(palabras, ruta_srt):
    """Compara primeras palabras del ASR contra cues de un SRT."""
    if not ruta_srt or not os.path.exists(ruta_srt):
        return {"estado": "SRT_NO_DISPONIBLE"}
    with open(ruta_srt, encoding="utf-8", errors="replace") as f:
        crudo = f.read()
    # parse minimo SRT
    import re
    cues = []
    for bloque in re.split(r"\n\s*\n", crudo.strip()):
        lineas = [l for l in bloque.splitlines() if l.strip()]
        if len(lineas) >= 3 and "-->" in lineas[1]:
            ini, fin = [x.strip() for x in lineas[1].split("-->")]

            def a_seg(t):
                h, m, s = t.replace(",", ".").split(":")
                return int(h) * 3600 + int(m) * 60 + float(s)

            cues.append({"ini": a_seg(ini), "fin": a_seg(fin),
                         "txt": " ".join(lineas[2:])})
    if not cues:
        return {"estado": "SRT_VACIO_O_INVALIDO"}
    # desfase: primer cue SRT vs primera palabra ASR
    offset = None
    if palabras:
        offset = round(palabras[0]["ini"] - cues[0]["ini"], 3)
    return {
        "estado": "CONTRASTADO",
        "n_cues_srt": len(cues),
        "offset_primer_cue_s": offset,
        "cues": cues,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", help="wav o mp4 de entrada")
    ap.add_argument("--modelo", default="tiny", choices=["tiny", "base", "small"])
    ap.add_argument("--srt", help="SRT de referencia para contraste")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--salida", help="ruta JSON de salida")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)

    if args.demo:
        # wav Kokoro existente (texto conocido) o primer video_final
        cand = os.path.join(RAIZ, "out", "e70_1_kokoro", "prueba_em_alex.wav")
        if not os.path.exists(cand):
            print("FAIL: no hay wav demo", file=sys.stderr)
            return 2
        args.audio = cand
        args.audio_demo = True

    if not args.audio or not os.path.exists(args.audio):
        print("FAIL: --audio inexistente", file=sys.stderr)
        return 2

    print(f"[1] audio: {args.audio}")
    wav = extraer_audio(args.audio, os.path.join(OUT_DIR, "extracto_16k.wav"))
    print(f"[2] wav 16k: {wav}")
    ram0 = ram_libre_gb()
    print(f"[3] RAM libre antes: {ram0:.2f} GB" if ram0 else "[3] RAM: n/d")

    t0 = time.time()
    r = transcribir(wav, args.modelo)
    total = round(time.time() - t0, 2)
    r["tiempo_total_s"] = total
    r["ram_libre_inicial_gb"] = round(ram0, 2) if ram0 else None

    if args.srt:
        r["contraste_srt"] = contrastar_srt(r["palabras"], args.srt)

    # duracion del audio
    try:
        d = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", wav],
            capture_output=True, text=True, timeout=60)
        r["duracion_audio_s"] = float(d.stdout.strip())
    except Exception:
        r["duracion_audio_s"] = None

    salida = args.salida or os.path.join(
        OUT_DIR, f"asr_{args.modelo}_{int(time.time())}.json")
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)

    print(f"[4] idioma={r['idioma_detectado']} palabras={r['n_palabras']} "
          f"carga={r['seg_carga_s']}s inferencia={r['seg_inferencia_s']}s "
          f"total={total}s")
    print(f"[5] RAM libre despues: {r['ram_libre_despues_gb']} GB")
    print(f"[6] texto: {r['texto'][:200]}")
    print(f"[7] JSON: {salida}")
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
