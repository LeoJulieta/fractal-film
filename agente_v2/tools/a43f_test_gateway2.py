# -*- coding: utf-8 -*-
"""a43f: prueba manual del gateway con arranque controlado."""
import json
import os
import subprocess
import sys
import time
import urllib.request

BASE = r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
GATE = os.path.join(BASE, "scripts", "llm_gateway.py")


def get(path, port=8787, timeout=20):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=timeout) as r:
            return True, json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def post(path, payload, port=8787, timeout=300):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return True, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def main():
    log = open(os.path.join(BASE, "out", "gateway_test.log"), "w", encoding="utf-8")
    p = subprocess.Popen([sys.executable, GATE, "--port", "8787"], stdout=log, stderr=subprocess.STDOUT)
    try:
        up = False
        for _ in range(20):
            time.sleep(1)
            ok, d = get("/health")
            if ok:
                up = True
                break
        print("arranque:", "PASS" if up else "FAIL")
        if not up:
            print(open(os.path.join(BASE, "out", "gateway_test.log"), encoding="utf-8", errors="replace").read()[:1500])
            return
        ok, d = get("/v1/models")
        print("GET /v1/models:", "PASS" if ok else "FAIL", "modelos:", len(d.get("data", [])) if ok else d)
        for m in ["openrouter/openai/gpt-oss-120b",
                  "nim/nvidia/nemotron-3-ultra-550b-a55b",
                  "router"]:
            ok, d = post("/v1/chat/completions",
                         {"model": m, "messages": [{"role": "user", "content": "E2E OK"}],
                          "max_tokens": 300})
            if ok:
                ch = d.get("choices", [{}])[0]
                msg = ch.get("message", {})
                txt = msg.get("content") or msg.get("reasoning") or ""
                print("[PASS] %-55s :: %s" % (m, safe(txt[:80])))
            else:
                print("[FAIL] %-55s :: %s" % (m, safe(str(d)[:150])))
    finally:
        p.terminate()
        try:
            p.wait(timeout=5)
        except Exception:
            p.kill()


if __name__ == "__main__":
    main()
