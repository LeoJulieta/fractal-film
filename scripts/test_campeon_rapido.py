# -*- coding: utf-8 -*-
"""Prueba rapida de Nemotron 550B por gateway/router (campeon). Costo 0."""
import json
import urllib.request

CANDIDATOS = [
    ("http://localhost:8787/v1/chat/completions", "Bearer a44r", "nemotron"),
    ("http://localhost:1100/v1/chat/completions", None, "nemotron"),
    ("http://localhost:1100/v1/chat/completions", None, "qwen/qwen4-35b-a3b"),
]

for url, auth, model in CANDIDATOS:
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = auth
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "responde OK"}],
        "max_tokens": 30,
    }).encode()
    try:
        req = urllib.request.Request(url, data=body, headers=headers)
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        msg = (data.get("choices") or [{}])[0].get("message", {})
        content = msg.get("content") or msg.get("reasoning_content") or ""
        print("OK", url, model, "->", (content or "").strip()[:80])
    except Exception as e:
        print("ERR", url, model, str(e)[:200])