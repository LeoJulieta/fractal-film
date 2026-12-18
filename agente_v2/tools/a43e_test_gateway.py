# -*- coding: utf-8 -*-
"""a43e: prueba end-to-end del gateway llm_gateway.py con OpenRouter y NIM."""
import json
import os
import subprocess
import sys
import time
import urllib.request

BASE = r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
GATE = os.path.join(BASE, "scripts", "llm_gateway.py")


def post(path, payload, port=8787):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            return True, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def main():
    logf = open(os.path.join(BASE, "out", "gateway_test.log"), "w", encoding="utf-8")
    p = subprocess.Popen([sys.executable, GATE, "--port", "8787"],
                         stdout=logf, stderr=subprocess.STDOUT)
    try:
        time.sleep(4)
        ok, d = post("/v1/models", {})
        if not ok:
            print("GATEWAY NO ARRANCÓ. Log:")
            print(open(os.path.join(BASE, "out", "gateway_test.log"), encoding="utf-8", errors="replace").read()[:2000])
            return
        print("GET /v1/models:", "PASS" if ok else "FAIL", "modelos:", len(d.get("data", [])) if ok else d)

        pruebas = [
            ("openrouter/openai/gpt-oss-120b", "E2E gateway openrouter OK"),
            ("nim/nvidia/nemotron-3-ultra-550b-a55b", "E2E gateway NIM OK"),
            ("router", "E2E gateway router OK"),
        ]
        for m, prompt in pruebas:
            ok, d = post("/v1/chat/completions",
                         {"model": m, "messages": [{"role": "user", "content": prompt}],
                          "max_tokens": 60})
            if ok:
                txt = d.get("choices", [{}])[0].get("message", {}).get("content", "")
                print("[PASS] %-55s :: %s" % (m, txt[:80]))
            else:
                print("[FAIL] %-55s :: %s" % (m, str(d)[:150]))
    finally:
        p.terminate()
        try:
            p.wait(timeout=5)
        except Exception:
            p.kill()


if __name__ == "__main__":
    main()
