# -*- coding: utf-8 -*-
"""E70.1 -> PROBADO: prueba real de Kokoro TTS (Apache-2.0, CPU) como voz
comercialmente segura para reemplazar Edge TTS (NO APTO comercial, ver
out/E70_1_derechos_voz.md).

Pasos: instala kokoro-onnx (si falta), lista voces es/pt, sintetiza una frase
de prueba en cada idioma, verifica WAV no vacio, y escribe evidencia JSON.
Exit 0 = PASS, 1 = FAIL, 2 = error de entorno.
Uso: python scripts\test_kokoro_e70.py
"""
import json
import os
import subprocess
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "out", "e70_1_kokoro")
os.makedirs(OUT, exist_ok=True)

FRASE = "Hola, esta es una prueba de voz comercial segura para tu negocio."
FRASE_PT = "Ola, esta e uma prova de voz segura para o seu negocio."


def run(cmd, timeout=1800):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       errors="replace", shell=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def main():
    evidencia = {"fecha": datetime.now().isoformat(timespec="seconds"),
                 "pasos": []}

    # 1. instalacion (idempotente)
    rc, log = run(sys.executable + " -m pip install --quiet kokoro-onnx soundfile")
    evidencia["pasos"].append({"paso": "pip_install_kokoro_onnx", "rc": rc,
                                "log_tail": log[-200:]})
    if rc != 0:
        evidencia["veredicto"] = "FAIL_INSTALACION"
        json.dump(evidencia, open(os.path.join(OUT, "evidencia.json"), "w",
                                  encoding="utf-8"), ensure_ascii=False, indent=2)
        print("FAIL instalacion:", log[-300:])
        return 1

    # 2. sintetizar (kokoro-onnx descarga el modelo en el primer uso;
    #    Kokoro() constructor simple: baja modelo automaticamente)
    script = f'''
import os, wave
os.chdir(r"{OUT}")
from kokoro_onnx import Kokoro
k = Kokoro()
import numpy as np
voces = [v for v in k.get_voices() if v[:2] in ("e", "p")]
print("VOCES_ES_PT:", voces[:12])
out_es = os.path.join(r"{OUT}", "prueba_es.wav")
samples, sr = k.create("{FRASE}", voice="ef_dora", speed=1.0)
with wave.open(out_es, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr))
    w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
print("ES_OK", os.path.getsize(out_es))
out_pt = os.path.join(r"{OUT}", "prueba_pt.wav")
try:
    samples, sr = k.create("{FRASE_PT}", voice="pm_sky", speed=1.0)
    with wave.open(out_pt, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr))
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    print("PT_OK", os.path.getsize(out_pt))
except Exception as e:
    print("PT_FAIL", str(e)[:120])
'''
    open(os.path.join(OUT, "_synth.py"), "w", encoding="utf-8").write(script)
    rc, log = run(sys.executable + os.path.join(OUT, "_synth.py"), timeout=2400)
    evidencia["pasos"].append({"paso": "sintesis", "rc": rc, "log": log[-800:]})

    ok_es = os.path.isfile(os.path.join(OUT, "prueba_es.wav")) and \
        os.path.getsize(os.path.join(OUT, "prueba_es.wav")) > 10000
    evidencia["es_ok"] = ok_es
    evidencia["pt_ok"] = "PT_OK" in log
    evidencia["veredicto"] = "PASS" if (rc == 0 and ok_es) else "FAIL"
    json.dump(evidencia, open(os.path.join(OUT, "evidencia.json"), "w",
                              encoding="utf-8"), ensure_ascii=False, indent=2)
    print("VEREDICTO:", evidencia["veredicto"], "| es_ok:", ok_es,
          "| pt_ok:", evidencia["pt_ok"])
    print(log[-400:])
    return 0 if evidencia["veredicto"] == "PASS" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print("ERROR_ENTORNO:", str(e)[:200])
        sys.exit(2)
