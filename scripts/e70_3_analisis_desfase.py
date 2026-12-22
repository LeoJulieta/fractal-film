# -*- coding: utf-8 -*-
"""E70.3 - Analisis cue-por-cue: desfase SRT vs voz real (ASR con timestamps).

Lee out/e70_3_asr/asr_base_e69.json (ASR whisper base, word_timestamps) y el
subtitulos.srt del run E69, y calcula por cue:
  - offset = inicio real de la palabra (ASR) - inicio del cue en el SRT
  - palabras del cue encontradas en su ventana temporal
Salida: out/e70_3_asr/analisis_desfase.json + resumen por consola.
Uso: python scripts/e70_3_analisis_desfase.py [--asr F] [--srt F] [--salida F]
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ASR_DEF = BASE / "out" / "e70_3_asr" / "asr_base_e69.json"
SRT_DEF = (BASE / "out" / "orquestador_shorts" / "run_20261222_014737_c3a8ec"
           / "subtitulos.srt")
OUT_DEF = BASE / "out" / "e70_3_asr" / "analisis_desfase.json"


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _ts_a_s(t: str) -> float:
    """'00:00:04,280' o '00:00:04.280' -> segundos."""
    t = t.strip().replace(",", ".")
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse_srt(ruta):
    """Devuelve [{'i':1,'start':0.0,'end':4.28,'texto':...}]"""
    cues, cur = [], {}
    for linea in Path(ruta).read_text(encoding="utf-8-sig", errors="replace").splitlines():
        l = linea.strip()
        if re.match(r"^\d+$", l) and not cur:
            cur = {"i": int(l)}
        elif "-->" in l:
            a, b = l.split("-->")
            cur["start"] = _ts_a_s(a)
            cur["end"] = _ts_a_s(b)
        elif l == "" and "start" in cur:
            cues.append(cur); cur = {}
        elif l and "start" in cur:
            cur["texto"] = (cur.get("texto", "") + " " + l).strip()
    if "start" in cur:
        cues.append(cur)
    return cues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--asr", default=str(ASR_DEF))
    ap.add_argument("--srt", default=str(SRT_DEF))
    ap.add_argument("--salida", default=str(OUT_DEF))
    a = ap.parse_args()

    asr = json.loads(Path(a.asr).read_text(encoding="utf-8"))
    cues = parse_srt(a.srt)
    # claves del JSON del ASR: palabras=[{p,ini,fin}], duracion_audio_s
    words = [{"text": w["p"], "start": w["ini"], "end": w["fin"]}
             for w in (asr.get("palabras") or [])]

    informe = {"asr_archivo": a.asr, "srt_archivo": a.srt,
               "palabras_asr": len(words), "cues_srt": len(cues),
               "duracion_asr_s": round(asr.get("duracion_audio_s", 0), 2),
               "texto_asr": asr.get("texto", ""),
               "cues": []}

    # construir entradas de cue a partir del SRT parseado
    for sc in cues:
        informe["cues"].append({
            "cue": sc["i"], "srt_start": sc["start"], "srt_end": sc["end"],
            "texto": sc.get("texto", ""),
        })

    # alineacion secuencial: para cada cue, localizar su 1a palabra en la
    # secuencia ASR (avanzando el puntero) y comparar contra el inicio del cue
    offs = []
    ptr = 0
    for c in informe["cues"]:
        toks = _norm(c["texto"]).split()
        primero = None
        if toks:
            objetivo = toks[0]
            for k in range(ptr, len(words)):
                if _norm(words[k]["text"]).split() == [objetivo] or \
                   objetivo in _norm(words[k]["text"]).split():
                    primero = words[k]
                    ptr = k
                    break
        en_ventana = [w for w in words
                      if w["start"] >= c["srt_start"] - 0.05
                      and w["end"] <= c["srt_end"] + 0.05]
        c.update({
            "palabras_en_ventana": len(en_ventana),
            "primera_palabra_asr": primero["text"] if primero else None,
            "primera_palabra_t": primero["start"] if primero else None,
            "offset_s": (round(primero["start"] - c["srt_start"], 2)
                         if primero else None),
        })
        if primero is not None:
            offs.append(c["offset_s"])

    if offs:
        informe["offset_min_s"] = min(offs)
        informe["offset_max_s"] = max(offs)
        informe["offset_medio_s"] = round(sum(offs) / len(offs), 2)
        informe["offset_abs_max_s"] = max(abs(o) for o in offs)
    informe["veredicto"] = ("SIN_DEFASE" if offs and max(abs(o) for o in offs) <= 1.0
                            else "DEFASE_CONFIRMADO")

    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.salida).write_text(json.dumps(informe, ensure_ascii=False, indent=2),
                              encoding="utf-8")

    print(f"ASR: {informe['palabras_asr']} palabras, "
          f"{informe['duracion_asr_s']}s | SRT: {informe['cues_srt']} cues")
    for c in informe["cues"]:
        print(f"  cue{c['cue']:>2} SRT[{c['srt_start']:>5.2f}-{c['srt_end']:>5.2f}] "
              f"offset={c['offset_s']!s:>6}s "
              f"ventana={c['palabras_en_ventana']:>2} texto={c['texto'][:38]!r}")
    if offs:
        print(f"OFFSET: min={informe['offset_min_s']}s max={informe['offset_max_s']}s "
              f"medio={informe['offset_medio_s']}s -> {informe['veredicto']}")
    print(f"-> {a.salida}")


if __name__ == "__main__":
    main()
