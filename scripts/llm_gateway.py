# -*- coding: utf-8 -*-
"""
llm_gateway.py - Gateway OpenAI-compatible para modelos gratis en VPS gratuito.

Sirve POST /v1/chat/completions y GET /v1/models con formato OpenAI, reenvia
a proveedores gratis (sin tarjeta) segun el prefijo del modelo:

  openrouter/<modelo>  -> api.openrouter.ai
  nim/<modelo>         -> integrate.api.nvidia.com
  groq/<modelo>        -> api.groq.com/openai/v1 (clave gratis sin tarjeta)
  workers-ai/<modelo>  -> Cloudflare Workers AI REST (requiere
                         CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN)
  router               -> llm-router.py local (fallover automatico)

Autenticacion propia del gateway: Bearer GATEWAY_TOKEN (si se define).
Uso:  python scripts/llm_gateway.py [--port 8787]
Costo USD 0. Solo lectura, no crea cuentas.
"""
import argparse
import json
import os
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = os.path.join(ROOT, ".keys")


def leer_clave(nombre, env_name=None):
    if env_name and os.environ.get(env_name):
        return os.environ[env_name].strip()
    p = os.path.join(KEYS, nombre + ".key")
    if os.path.isfile(p):
        return open(p, encoding="utf-8").read().strip()
    return None


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def reenviar(url, clave, payload, timeout=180):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    # Algunos proveedores (Groq/Cloudflare) devuelven 1010 sin User-Agent de navegador
    req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    if clave:
        req.add_header("Authorization", "Bearer " + clave)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return True, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def chat_workers_ai(acct, token, modelo, payload, timeout=180):
    url = "https://api.cloudflare.com/client/v4/accounts/%s/ai/run/%s" % (acct, modelo)
    p = dict(payload)
    p.setdefault("max_tokens", 512)
    ok, d = reenviar(url, token, p, timeout)
    if not ok:
        return False, d
    if not d.get("success"):
        return False, safe(json.dumps(d.get("errors", []))[:300])
    res = d.get("result", {})
    # Workers AI devuelve {"response": "texto"} -> normalizar a formato OpenAI
    if isinstance(res, dict) and "response" in res:
        return True, {"choices": [{"message": {"role": "assistant",
                                               "content": res["response"]}}]}
    return True, {"choices": [{"message": {"role": "assistant",
                                           "content": safe(json.dumps(res))[:4000]}}]}


MANIFESTO_MODELOS = {
    "openrouter": ["openai/gpt-oss-120b", "qwen/qwen3-8b", "meta-llama/llama-3.3-70b-instruct"],
    "nim": ["nvidia/nemotron-3-ultra-550b-a55b", "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "qwen/qwen4-35b-a3b"],
    "groq": ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"],
    "workers-ai": ["@hf/meta-llama/Llama-3.3-70B-Instruct",
                   "@nvidia/Llama-3.3-Nemotron-Super-49B-v1.5",
                   "@qwen/qwen3-30b-a3b-instruct-2507"],
}


def listar_modelos():
    out = {"object": "list", "data": []}
    for pref, ms in MANIFESTO_MODELOS.items():
        for m in ms:
            out["data"].append({"id": "%s/%s" % (pref, m), "object": "model",
                               "owned_by": pref})
    return out


def manejo_chat(payload):
    modelo = payload.get("model", "router")
    mensajes = payload.get("messages", [])
    if isinstance(mensajes, str):
        mensajes = [{"role": "user", "content": mensajes}]
    base = {k: v for k, v in payload.items()
            if k in ("max_tokens", "temperature", "top_p", "stream", "tools",
                     "tool_choice", "response_format")}
    base["messages"] = mensajes

    if modelo == "router" or "/" not in modelo:
        # ruta al router local (fallover multi-proveedor)
        try:
            sys_path = os.path.join(ROOT, "agente_v2")
            if sys_path not in __import__("sys").path:
                __import__("sys").path.insert(0, sys_path)
            import llm_router
            r = llm_router.chat(mensajes, max_tokens=int(base.get("max_tokens") or 800))
            if r.get("ok"):
                return True, {"choices": [{"message": {"role": "assistant",
                                                       "content": r.get("content", "")}}]}
            return False, safe(r.get("error", "router fallo"))[:300]
        except Exception as e:
            return False, "router: %s" % safe(str(e))[:300]

    pref, _, mid = modelo.partition("/")
    if pref == "openrouter":
        k = leer_clave("openrouter", "OPENROUTER_API_KEY")
        ok, d = reenviar("https://openrouter.ai/api/v1/chat/completions", k,
                         dict(base, model=mid))
    elif pref == "nim":
        k = leer_clave("nvidia", "NVIDIA_API_KEY")
        ok, d = reenviar("https://integrate.api.nvidia.com/v1/chat/completions", k,
                         dict(base, model=mid))
    elif pref == "groq":
        k = leer_clave("groq", "GROQ_API_KEY")
        ok, d = reenviar("https://api.groq.com/openai/v1/chat/completions", k,
                         dict(base, model=mid))
    elif pref == "workers-ai":
        acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
        tok = leer_clave("cloudflare", "CLOUDFLARE_API_TOKEN")
        if not acct or not tok:
            return False, "workers-ai: faltan CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN"
        ok, d = chat_workers_ai(acct, tok, mid, base)
    else:
        return False, "modelo desconocido: %s (usar openrouter/ nim/ groq/ workers-ai/ router)" % modelo

    if not ok:
        return False, d[:300]
    # Normalizar: modelos de razonamiento (gpt-oss, nemotron, qwen4) pueden
    # devolver content vacio y el texto en reasoning_content/reasoning. Si el
    # cliente ve content vacio le devolvemos el reasoning como content.
    ch = (d.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    if not (msg.get("content") or "").strip():
        norm = msg.get("reasoning_content") or msg.get("reasoning") or ""
        if norm:
            msg["content"] = norm
    return True, d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    a = ap.parse_args()

    try:
        from http.server import BaseHTTPRequestHandler, HTTPServer
    except ImportError:
        print("sin http.server")
        return 1

    token = os.environ.get("GATEWAY_TOKEN", "")

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _env(self, code, obj):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/v1/models":
                self._env(200, listar_modelos())
            elif self.path == "/health":
                self._env(200, {"ok": True, "proveedores": list(MANIFESTO_MODELOS)})
            else:
                self._env(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                self._env(404, {"error": "not found"})
                return
            if token:
                auth = self.headers.get("Authorization", "")
                if auth != "Bearer " + token:
                    self._env(401, {"error": "no autorizado"})
                    return
            try:
                ln = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(ln).decode("utf-8"))
            except Exception:
                self._env(400, {"error": "json invalido"})
                return
            ok, d = manejo_chat(payload)
            if ok:
                self._env(200, d)
            else:
                self._env(502, {"error": {"message": d}})

    HTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    raise SystemExit(main())
