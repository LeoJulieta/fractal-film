# -*- coding: utf-8 -*-
"""a43b: listar modelos disponibles en SambaNova y probar IDs de NVIDIA NIM."""
import json, os, urllib.request, urllib.error

BASE = r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
KEYS = os.path.join(BASE, ".keys")


def leer_clave(nombre):
    p = os.path.join(KEYS, nombre + ".key")
    return open(p, encoding="utf-8").read().strip() if os.path.isfile(p) else None


def get_json(url, key=None, timeout=60):
    req = urllib.request.Request(url, method="GET")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return True, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def chat(url, key, model, prompt="Responde solo OK", timeout=90):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": 40}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
            return True, d.get("choices", [{}])[0].get("message", {}).get("content", "")[:60]
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:200].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def main():
    kn = leer_clave("sambanova")
    print("== SambaNova: /v1/models ==")
    if kn:
        ok, d = get_json("https://api.sambanova.ai/v1/models", kn)
        if ok:
            data = d.get("data", [])
            print("modelos:", len(data))
            for m in data[:40]:
                print("  -", m.get("id"))
        else:
            print("FAIL:", safe(d)[:300])
    else:
        print("SIN CLAVE")

    print("\n== NVIDIA NIM: mas IDs ==")
    knv = leer_clave("nvidia")
    if knv:
        for m in ["qwen/qwen3-32b", "deepseek-ai/deepseek-v3.1",
                  "nvidia/qwen3-30b-a3b", "qwen/qwen3-30b-a3b-2507",
                  "meta/llama-3.3-70b-instruct"]:
            ok, msg = chat("https://integrate.api.nvidia.com/v1/chat/completions",
                          knv, m)
            print("[%s] %-55s %s" % ("PASS" if ok else "FAIL", m, safe(msg)[:100]))
    else:
        print("SIN CLAVE NVIDIA")


if __name__ == "__main__":
    main()
