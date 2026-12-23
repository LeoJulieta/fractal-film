# -*- coding: utf-8 -*-
"""E70.2b verificacion: analisis cue-por-cue ASR (whisper base) vs SRT.
Contrasta word_timestamps del ASR contra los cues del SRT generado con
la duracion REAL de la voz (fix E70.3) en el re-render con guard de
chunking Kokoro (fix a29). Mide offset por cue, medio, mediana y max abs.
"""
import json
import re
import statistics
import sys
import unicodedata
from difflib import SequenceMatcher

RUN = sys.argv[1] if len(sys.argv) > 1 else \
    r"out\orquestador_shorts\run_20261223_120256_247598"
ASR_JSON = RUN + r"\asr_base_e70_2b_fix.json"
SRT = RUN + r"\subtitulos.srt"


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c)).strip(".,;:!?")


def main():
    r = json.load(open(ASR_JSON, encoding="utf-8"))
    pal = r["palabras"]

    srt = open(SRT, encoding="utf-8").read()
    cues = []
    for bloque in re.split(r"\n\s*\n", srt.strip()):
        lineas = [l for l in bloque.splitlines() if l.strip()]
        if len(lineas) >= 3 and "-->" in lineas[1]:
            ini, fin = [x.strip() for x in lineas[1].split("-->")]

            def a_seg(t):
                h, m, s = t.replace(",", ".").split(":")
                return int(h) * 3600 + int(m) * 60 + float(s)

            cues.append({"ini": a_seg(ini), "fin": a_seg(fin),
                         "txt": " ".join(lineas[2:])})

    print("cue | ini_srt | palabra_buscada | asr_start | offset | match")
    offsets = []
    for i, c in enumerate(cues, 1):
        palabras_cue = [norm(p) for p in c["txt"].split()]
        palabras_cue = [p for p in palabras_cue if len(p) > 3]
        if not palabras_cue:
            continue
        objetivo = palabras_cue[0]
        mejor = None
        for w in pal:
            if abs(w["ini"] - c["ini"]) > 4.0:
                continue
            sim = SequenceMatcher(None, objetivo, norm(w["p"])).ratio()
            if sim > 0.75:
                if mejor is None or sim > mejor[0]:
                    mejor = (sim, w)
        if mejor:
            off = round(mejor[1]["ini"] - c["ini"], 3)
            offsets.append(off)
            print("%2d | %6.2f | %-15s | %6.2f | %+6.3f | %.2f"
                  % (i, c["ini"], objetivo, mejor[1]["ini"], off, mejor[0]))
        else:
            print("%2d | %6.2f | %-15s | SIN MATCH" % (i, c["ini"], objetivo))

    if offsets:
        print()
        print("offsets:", offsets)
        print("medio:", round(statistics.mean(offsets), 3),
              "| mediana:", round(statistics.median(offsets), 3),
              "| max abs:", max(abs(o) for o in offsets))
        # criterio ACOUSTIC_SYNC_VALIDATED conservador: todos los cues
        # con |offset| <= 1.0s (umbral E70.3)
        dentro = sum(1 for o in offsets if abs(o) <= 1.0)
        print("cues con |offset| <= 1.0s: %d/%d" % (dentro, len(offsets)))
        print("VEREDICTO:", "ACOUSTIC_SYNC_VALIDATED"
              if dentro == len(offsets) else "NO_ACOUSTIC_SYNC_VALIDATED")

    print()
    print("=== cola ASR (ultimas 10 palabras) ===")
    for w in pal[-10:]:
        print(" ", w["p"], w["ini"], "-", w["fin"])


if __name__ == "__main__":
    main()
