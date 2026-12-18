# -*- coding: utf-8 -*-
"""a43g: depurar la respuesta del gateway para openrouter/gpt-oss-120b."""
import json
import os
import subprocess
import sys
import time
import urllib.request

BASE = r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
GATE = os.path.join(BASE, "scripts", "llm_gateway.py")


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


def main():
    log = open(os.path.join(BASE, "out", "gateway_test.log"), "w", encoding="utf-8")
    p = subprocess.Popen([sys.executable, GATE, "--port", "8787"], stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(15):
            time.sleep(1)
            ok, _ = post("/health", {}) if False else (True, None)
            try:
                urllib.request.urlopen("http://127.0.0.1:8787/health", timeout=2)
                break
            except Exception:
                pass
        ok, d = post("/v1/chat/completions",
                     {"model": "openrouter/openai/gpt-oss-120b",
                      "messages": [{"role": "user", "content": "E2E OK"}],
                      "max_tokens": 40})
        print("OK?", ok)
        print(json.dumps(d, ensure_ascii=False)[:1500])
    finally:
        p.terminate()
        try:
            p.wait(timeout=5)
        except Exception:
            p.kill()


if __name__ == "__main__":
    main()
