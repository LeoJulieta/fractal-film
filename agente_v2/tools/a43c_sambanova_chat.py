# -*- coding: utf-8 -*-
"""a43c: probar los 4 modelos gratis de SambaNova (GLM-5.3, MiniMax-M3.1-Flash,
gemma-4-31B-it, gpt-oss-120b) con chat completions reales."""
import json, os, urllib.request, urllib.error

BASE = r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
KEYS = os.path.join(BASE, ".keys")


def leer_clave(nombre):
    p = os.path.join(KEYS, nombre + ".key")
    return open(p, encoding="utf-8").read().strip() if os.path.isfile(p) else None


def chat(url, key, model, prompt="Responde solo OK", timeout=120):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": 100}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
            return True, d.get("choices", [{}])[0].get("message", {}).get("content", "")[:100]
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:250].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def main():
    k = leer_clave("sambanova")
    if not k:
        print("SIN CLAVE SAMBADATA")
        return
    url = "https://api.sambanova.ai/v1/chat/completions"
    resultados = []
    for m in ["GLM-5.3", "MiniMax-M3.1-Flash", "gemma-4-31B-it", "gpt-oss-120b"]:
        ok, msg = chat(url, k, m)
        print("[%s] %-28s %s" % ("PASS" if ok else "FAIL", m, safe(msg)[:120]))
        resultados.append((m, ok))
    okc = sum(1 for _, ok in resultados if ok)
    print("\nPASS %d/%d" % (okc, len(resultados)))
    with open(os.path.join(BASE, "out", "a43_sambanova_modelos.json"), "w", encoding="utf-8") as f:
        json.dump([{"modelo": m, "pass": ok} for m, ok in resultados], f,
                  ensure_ascii=False, indent=2)
    return 0 if okc else 1


if __name__ == "__main__":
    raise SystemExit(main())
