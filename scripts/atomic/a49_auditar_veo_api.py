#!/usr/bin/env python3
"""a49_auditar_veo_api.py - E73/estrategia: audita (solo lectura) que modelos
de video Veo estan disponibles con la GEMINI_API_KEY existente (AI Studio).

NO imprime la clave nunca. Solo lista modelos veo + metadata publica.
USD 0. Uso: python a49_auditar_veo_api.py
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def get_key():
    for cand in (os.path.join(ROOT, ".env"),):
        if os.path.isfile(cand):
            with open(cand, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.startswith("GEMINI_API_KEY="):
                        k = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if k and not k.startswith("TU_"):
                            return k
    return None


def main():
    key = get_key()
    if not key or len(key) < 20:
        print(safe("KEY_ABSENT: no hay GEMINI_API_KEY utilizable en .env"))
        return 1
    print(safe("KEY_PRESENT: OK (len=%d, no se muestra)" % len(key)))
    url = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200"
    req = urllib.request.Request(url, headers={"x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
    except Exception as e:
        print(safe("API_ERROR: %s" % str(e)[:200]))
        return 2
    models = data.get("models", [])
    veo = [m for m in models if "veo" in (m.get("name", "") + " " +
           " ".join(m.get("supportedGenerationMethods", []))).lower()]
    print(safe("TOTAL_MODELS: %d" % len(models)))
    print(safe("VEO_MODELS: %d" % len(veo)))
    for m in veo:
        print(safe("  - %s | metodos=%s" % (
            m.get("name", "?"),
            ",".join(m.get("supportedGenerationMethods", [])))))
    out = os.path.join(ROOT, "out", "veo_api_audit_20261229.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"total_models": len(models),
                   "veo_models": [{"name": m.get("name"),
                                   "methods": m.get("supportedGenerationMethods", [])}
                                  for m in veo]}, f, ensure_ascii=False, indent=2)
    print(safe("AUDIT_SAVED: %s" % out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
