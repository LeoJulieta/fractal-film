"""Fija qwen3:32b en memoria del Ollama de Kaggle (keep_alive=-1).

Ollama descarga el modelo a los 5 min de inactividad (default) -> la primera
peticion del router tardaba >25s recargando. Con keep_alive=-1 queda fijo
mientras viva el kernel (12h). Se hace via /api/generate del tunel (el proxy
auth reenvia todas las rutas a localhost:11434). Sin nuevo push.
"""
import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, "scripts")
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("wd", "scripts/llm-watchdog.py")
m = importlib.util.module_from_spec(spec)
sys.modules["wd"] = m
spec.loader.exec_module(m)

url, model, token = m.fetch_marker("leosedassi/fractal-film-llm-server")
if not url or not token:
    print("ERROR: sin endpoint/token del kernel")
    sys.exit(1)
print("endpoint:", url)
print("model:", model)

body = json.dumps({"model": model or "qwen3:32b",
                   "keep_alive": -1}).encode()
req = urllib.request.Request(
    url + "/api/generate", data=body, method="POST",
    headers={"Content-Type": "application/json",
             "Authorization": "Bearer " + token})
try:
    r = urllib.request.urlopen(req, timeout=300)
    data = json.loads(r.read().decode("utf-8"))
    print("KEEP_ALIVE_FIJADO OK ->", str(data)[:200])
except Exception as e:  # noqa: BLE001
    print("ERROR:", type(e).__name__, e)
    sys.exit(1)
