# -*- coding: utf-8 -*-
"""E70.1 -> PROBADO: Kokoro TTS comercialmente seguro (Apache-2.0) reemplazando
Edge TTS (NO APTO comercial, ver docs/E70_1_derechos_voz.md).

Metodo (README oficial onnx-community/Kokoro-82M-v1.0-ONNX):
  - Fonemas con kokoro_onnx.tokenizer (espeak-ng incluido en el paquete).
  - Estilo por voz con voices/<voz>.bin (np.fromfile float32 reshape(-1,1,256),
    ref_s = style[len(tokens)]).
  - Inferencia con onnxruntime puro sobre model_fp16.onnx (163MB, descarga OK).
  - WAV 24000Hz via wave (stdlib).

Requiere descarga previa (scripts/test_kokoro_e70_download o el bloque en la
bitacora): out/e70_1_kokoro/models/onnx_model_fp16.onnx y voices_<voz>.bin.

Uso: python scripts\test_kokoro_e70.py
Exit 0 = PASS (es+pt sintetizados), 1 = FAIL, 2 = error de entorno.
"""
import hashlib
import json
import os
import sys
import wave
from datetime import datetime

import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(BASE, "out", "e70_1_kokoro", "models")
OUT = os.path.join(BASE, "out", "e70_1_kokoro")
os.makedirs(OUT, exist_ok=True)

MODEL = os.path.join(MODELS, "onnx_model_fp16.onnx")

# (voz, idioma espeak, frase de prueba)
PRUEBAS = [
    ("ef_dora", "es", "Hola, esta es una prueba de voz comercial segura para tu negocio."),
    ("em_alex", "es", "Tres automatizaciones con inteligencia artificial ahorran horas cada semana."),
    ("pf_dora", "pt-br", "Ola, esta e uma prova de voz segura para o seu negocio."),
    ("pm_alex", "pt-br", "Tres automatizacoes com inteligencia artificial poupam horas toda semana."),
    ("af_heart", "en-us", "This is a control test for commercial safe voice synthesis."),
]

LANG_FALLBACK = {"es": ["es", "es-419", "es-us"], "pt-br": ["pt-br", "pt", "pt-pt"]}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_wav(path, samples, sr=24000):
    data = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def main():
    ev = {"fecha": datetime.now().isoformat(timespec="seconds"),
          "modelo": "onnx-community/Kokoro-82M-v1.0-ONNX (model_fp16, Apache-2.0)",
          "resultados": []}

    if not os.path.isfile(MODEL):
        print("FAIL: falta modelo", MODEL)
        return 2

    from kokoro_onnx.tokenizer import Tokenizer
    from onnxruntime import InferenceSession
    tok = Tokenizer()
    sess = InferenceSession(MODEL)
    print("tokenizer+session OK")

    npass = 0
    for voz, lang, frase in PRUEBAS:
        r = {"voz": voz, "lang": lang}
        try:
            vbin = os.path.join(MODELS, "voices_%s.bin" % voz)
            if not os.path.isfile(vbin):
                r["error"] = "falta voices_%s.bin" % voz
                ev["resultados"].append(r)
                continue
            # fonemas (con fallback de idioma)
            phon = None
            for l in [lang] + LANG_FALLBACK.get(lang, []):
                try:
                    phon = tok.phonemize(frase, lang=l)
                    r["lang_usada"] = l
                    break
                except Exception:
                    continue
            if not phon:
                r["error"] = "phonemize fallo para %s" % lang
                ev["resultados"].append(r)
                continue
            tokens = tok.tokenize(phon)
            if not tokens or len(tokens) > 500:
                r["error"] = "tokens invalidos (n=%s)" % (len(tokens) if tokens else 0)
                ev["resultados"].append(r)
                continue
            # estilo por voz indexado por largo (README oficial)
            style_all = np.fromfile(vbin, dtype=np.float32).reshape(-1, 1, 256)
            idx = min(len(tokens), style_all.shape[0] - 1)
            ref_s = style_all[idx]
            ids = np.array([[0] + list(tokens) + [0]], dtype=np.int64)
            audio = sess.run(None, {
                "input_ids": ids,
                "style": ref_s,
                "speed": np.ones(1, dtype=np.float32),
            })[0][0]
            out_wav = os.path.join(OUT, "prueba_%s.wav" % voz)
            write_wav(out_wav, audio)
            dur = len(audio) / 24000.0
            r["duracion_s"] = round(dur, 2)
            r["bytes"] = os.path.getsize(out_wav)
            r["sha256"] = sha256(out_wav)
            r["ok"] = dur > 1.0
            npass += 1 if r["ok"] else 0
        except Exception as e:  # noqa: BLE001
            r["error"] = str(e)[:160]
        ev["resultados"].append(r)
        print(voz, r.get("lang_usada", lang), "duracion", r.get("duracion_s"),
              "OK" if r.get("ok") else "FALLO " + str(r.get("error", ""))[:80])

    ev["npass"] = npass
    ev["ntest"] = len(PRUEBAS)
    ev["veredicto"] = "PASS" if npass == len(PRUEBAS) else ("PARCIAL" if npass else "FAIL")
    with open(os.path.join(OUT, "evidencia.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)
    print("VEREDICTO:", ev["veredicto"], "(%d/%d)" % (npass, len(PRUEBAS)))
    return 0 if ev["veredicto"] == "PASS" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print("ERROR_ENTORNO:", str(e)[:200])
        sys.exit(2)
