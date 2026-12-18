# -*- coding: utf-8 -*-
"""a43d: probar gpt-oss-120b / deepseek en NVIDIA NIM (endpoints correctos)."""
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
    k = leer_clave("nvidia")
    if not k:
        print("SIN CLAVE NVIDIA")
        return
    url = "https://integrate.api.nvidia.com/v1/chat/completions"
    for m in ["openai/gpt-oss-120b", "deepseek-ai/deepseek-v3.1",
              "qwen/qwen3-30b-a3b", "nvidia/nemotron-3-ultra-550b-a55b"]:
        ok, msg = chat(url, k, m)
        print("[%s] %-55s %s" % ("PASS" if ok else "FAIL", m, safe(msg)[:120]))


if __name__ == "__main__":
    main()
