#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""llm-router.py — proxy local OpenAI-compatible con FAILOVER multi-backend y rotacion de modelos gratis.

Objetivo: la PC solo ve UNA URL estable (http://localhost:1100/v1). Detras, el router
prueba backends y pools de modelos gratuitos en orden hasta que uno responde:

  1. kaggle     — servidor LLM en T4 x2 via tunel Cloudflare (out/kaggle/llm-endpoint.json).
  2. groq       — pool multi-modelo gratis (200K TPD por modelo). Requiere GROQ_API_KEY.
  3. openrouter — pool de modelos :free verificados (campeon nemotron-ultra-550b; E66: particle-1 y ernie-5.5 retirados, ya no existen en OpenRouter 2026-12-21).
                  Requiere OPENROUTER_API_KEY (20 RPM / 50 req/dia sin creditos).
  4. nvidia     — NVIDIA NIM free tier (40 RPM). Requiere NVIDIA_API_KEY.
  5. gemini     — Google AI Studio multi-modelo gratis. Requiere GEMINI_API_KEY.
  6. colab      — servidor dinamico Colab si existe out/colab/llm-endpoint.json.
  7. omniroute  — proxy local opcional en http://localhost:20128/v1 si esta activo.
  8. ollama     — coder-rapido local (fallback SIEMPRE disponible, sin internet).

Reglas de failover:
  - 429 / 5xx / timeout / error de conexion / cuota / rate limit -> rota al siguiente
    modelo del pool o al siguiente backend.
  - 4xx de validacion pura del cliente (ej. payload malformado) -> se devuelve tal cual.
  - Streaming (SSE) reenviado chunk a chunk.
  - Health-cache de 30 s por backend y por par (backend, modelo).
"""
import argparse
import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KAGGLE_ENDPOINT_FILE = os.path.join(ROOT, "out", "kaggle", "llm-endpoint.json")
COLAB_ENDPOINT_FILE = os.path.join(ROOT, "out", "colab", "llm-endpoint.json")
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llm-router-config.json")
HEALTH_TTL = 30  # segundos entre re-validaciones de un backend/modelo


def load_dotenv(path=None):
    """Carga variables de .env (raiz del proyecto) sin pisar las ya definidas."""
    path = path or os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return
    try:
        with open(path, "r", encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                k, v = linea.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception as e:
        print(f"[router] aviso: no se pudo leer .env: {e}")


load_dotenv()

BACKENDS = [
    {
        "name": "kaggle",
        "kind": "dynamic",
        "endpoint_file": KAGGLE_ENDPOINT_FILE,
        "model": "qwen",
        "timeout": 120,
        "enabled": True,
    },
    {
        "name": "groq",
        "kind": "openai",
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "model": "openai/gpt-oss-120b",
        "models": [
            "openai/gpt-oss-120b",
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-20b",
        ],
    },
    {
        "name": "openrouter",
        "kind": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "models": [
            "nvidia/nemotron-3-ultra-550b-a55b:free",
            "nvidia/nemotron-3.5-lightning:free",
            "nvidia/nemotron-3.5-super-vl:free",
            "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
            "google/gemma-4-31b-it:free",
            "recursive/flint-v1.1:free",
            "liquid/lfm-3-1.7b:free",
        ],
        "headers": {
            "HTTP-Referer": "https://github.com/fractal-film",
            "X-Title": "fractal-film-router",
        },
    },
    {
        "name": "nvidia",
        "kind": "openai",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "api_key_env": "NVIDIA_API_KEY",
        "model": "nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b",
        "models": [
            "nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b",
        ],
    },
    {
        "name": "gemini",
        "kind": "openai",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "api_key_env": "GEMINI_API_KEY",
        "model": "gemini-3.8-flash",
        "models": [
            "gemini-3.8-flash",
            "gemini-3.6-flash",
            "gemma-4-26b-a4b-it",
        ],
    },
    {
        "name": "colab",
        "kind": "dynamic",
        "endpoint_file": COLAB_ENDPOINT_FILE,
        "model": "qwen",
        "timeout": 25,
        "api_key_env": "COLAB_API_KEY",
    },
    {
        "name": "omniroute",
        "kind": "openai",
        "base_url": "http://localhost:20128/v1",
        "api_key": "local",
        "model": "omniroute-flash",
        "timeout": 8,
    },
    {
        "name": "ollama",
        "kind": "openai",
        "base_url": "http://localhost:11434/v1",
        "model": "coder-rapido",
    },
]

_health = {}  # name -> {"ok": bool, "ts": float}
_model_health = {}  # (name, model) -> {"ok": bool, "ts": float}
_lock = threading.Lock()


def log(msg):
    print("[ROUTER] %s" % msg, flush=True)


def load_config():
    """Config externa opcional (misma forma que BACKENDS) para editar sin tocar codigo."""
    global BACKENDS
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and data:
                BACKENDS = data
                log("config externa cargada: %s" % CONFIG_FILE)
        except Exception as e:  # noqa: BLE001
            log("aviso: config externa ilegible (%s) — usando defaults" % e)


def resolve_key(b):
    if b.get("api_key_env"):
        return os.environ.get(b["api_key_env"], "")
    return b.get("api_key", "")


def backend_models(b, dynamic_model=""):
    """Devuelve lista ordenada de modelos candidatos para el backend."""
    if dynamic_model:
        return [dynamic_model]
    pool = b.get("models")
    if isinstance(pool, list) and pool:
        return [m for m in pool if m]
    single = b.get("model", "")
    return [single] if single else [""]


def _endpoint_vigente(data, max_horas=12):
    """E68 (directiva ChatGPT 22-dic): NO asumir que Kaggle/Colab funciona.
    Un endpoint dinamico solo vale si el archivo trae 'ts' parseable y con
    antiguedad <= max_horas. Sin ts o muy viejo -> no vigente (sin-url).
    Realidad medida 2026-12-22: tunel trycloudflare del 21-dic 00:10 muerto
    (DNS fail) con health diciendo 'listo' -> exactamente lo que esto evita."""
    from datetime import datetime
    ts = (data.get("ts") or "").strip()
    if not ts:
        return False
    t = None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            t = datetime.strptime(ts, fmt)
            break
        except ValueError:
            continue
    if t is None:
        return False
    delta_h = (datetime.now() - t).total_seconds() / 3600.0
    return delta_h <= max_horas


def backend_target(b):
    """(base_url, model, token) efectivos de un backend. None si no esta listo."""
    if b["kind"] == "dynamic":
        try:
            with open(b["endpoint_file"], encoding="utf-8") as f:
                data = json.load(f)
            url = (data.get("url") or "").rstrip("/")
            if url and _endpoint_vigente(data):
                if not url.endswith("/v1"):
                    url += "/v1"
                return (
                    url,
                    (data.get("model") or b.get("model") or ""),
                    data.get("token") or "",
                )
        except Exception:  # noqa: BLE001
            pass
        return None
    return (b.get("base_url", "").rstrip("/"), b.get("model", ""), "")


def backend_healthy(name):
    with _lock:
        h = _health.get(name)
        if h and time.time() - h["ts"] < HEALTH_TTL:
            return h["ok"]
    return None


def model_healthy(name, model):
    with _lock:
        h = _model_health.get((name, model))
        if h and time.time() - h["ts"] < HEALTH_TTL:
            return h["ok"]
    return None


def mark(name, ok, model=None):
    now = time.time()
    with _lock:
        _health[name] = {"ok": ok, "ts": now}
        if model is not None:
            _model_health[(name, model)] = {"ok": ok, "ts": now}


_ERRORES_REINTENTABLES = (
    "too large",
    "token limit",
    "tokens per minute",
    "itpm",
    "request too large",
    "input tokens",
    "output tokens",
    "maximum context",
    "context length",
    "rate limit",
    "quota",
    "exceeded",
    "model not found",
    "overloaded",
    "capacity",
)


def _cuerpo_http_error(e):
    """Lee y cachea el cuerpo de un HTTPError para inspeccionar sin perderlo."""
    try:
        raw = e.read() or b""
        return raw, raw.decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return b"", ""


def _es_error_reintenable(code, cuerpo_str):
    """True si el error indica limite transitorio, cuota o modelo no disponible.

    E67 (fix bug real 2026-12-22): 401/403 SIEMPRE reintenable. Antes un 403
    con cuerpo sin patron conocido se PROXEABA al cliente y cortaba el failover
    (sintoma: pipeline 'IA=no disponible: HTTP 403' con router health OK).
    Un fallo de auth significa que ese backend no sirve -> siguiente backend.
    """
    if code in (429,) or code >= 500:
        return True
    if code in (401, 403):
        return True
    if code in (400, 402, 404):
        low = cuerpo_str.lower()
        return any(patron in low for patron in _ERRORES_REINTENTABLES)
    return False


def _try_single_model(b, base, model, dyn_token, key, payload, timeout):
    """Ejecuta POST /chat/completions contra un (backend, modelo) concreto.

    Retorna ("ok", (status, headers, stream)), ("retry", None) o ("client_error", resp).
    """
    body = dict(payload)
    if model:
        body["model"] = model
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream, application/json",
    }
    extra_headers = b.get("headers") or {}
    for hk, hv in extra_headers.items():
        headers[hk] = hv
    if key:
        headers["Authorization"] = "Bearer %s" % key
    elif dyn_token:
        headers["Authorization"] = "Bearer %s" % dyn_token

    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers=headers,
    )
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        mark(b["name"], True, model=model)
        return "ok", (r.status, dict(r.headers.items()), r)
    except urllib.error.HTTPError as e:
        raw, cuerpo = _cuerpo_http_error(e)
        if _es_error_reintenable(e.code, cuerpo):
            mark(b["name"], False, model=model)
            log(
                "backend %s [%s]: HTTP %d (reintenable) -> siguiente | %s"
                % (b["name"], model or "-", e.code, cuerpo[:160].replace("\n", " "))
            )
            return "retry", None
        mark(b["name"], True, model=model)
        hdrs = dict(e.headers.items()) if e.headers else {}
        return "client_error", (e.code, hdrs, iter([raw]))
    except Exception as e:  # noqa: BLE001
        mark(b["name"], False, model=model)
        log("backend %s [%s]: conexion fallo (%s)" % (b["name"], model or "-", type(e).__name__))
        return "retry", None


def try_backend(b, payload, timeout=None):
    """Intenta un backend rotando por su pool de modelos sanos.

    Devuelve (status, headers, stream_iter) o None si todos los modelos fallan.
    """
    if timeout is None:
        timeout = b.get("timeout", 180)
    tgt = backend_target(b)
    if not tgt:
        return None
    base, dyn_model, dyn_token = tgt
    key = resolve_key(b)
    requires_auth = bool(b.get("api_key_env") or b.get("api_key"))
    if requires_auth and not key:
        mark(b["name"], False)
        return None

    models = backend_models(b, dyn_model if b["kind"] == "dynamic" else "")
    healthy_models = [m for m in models if model_healthy(b["name"], m) is not False]
    if not healthy_models:
        healthy_models = models

    for model in healthy_models:
        status_kind, resp = _try_single_model(
            b, base, model, dyn_token, key, payload, timeout
        )
        if status_kind in ("ok", "client_error"):
            return resp

    mark(b["name"], False)
    return None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def handle(self):
        try:
            super().handle()
        except (ConnectionError, BrokenPipeError):
            pass

    def _json(self, code, obj):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            models = []
            for b in BACKENDS:
                if not b.get("enabled", True):
                    continue
                tgt = backend_target(b)
                if not tgt:
                    continue
                has_auth = (
                    b["kind"] == "dynamic"
                    or bool(resolve_key(b))
                    or not b.get("api_key_env")
                )
                if not has_auth:
                    continue
                dyn_m = tgt[1] if b["kind"] == "dynamic" else ""
                for mid in backend_models(b, dyn_m):
                    models.append(
                        {"id": mid or b["name"], "object": "model", "owned_by": b["name"]}
                    )
            self._json(200, {"object": "list", "data": models})
        elif self.path in ("/", "/health"):
            estado = {}
            modelos_por_backend = {}
            for b in BACKENDS:
                if not b.get("enabled", True):
                    estado[b["name"]] = "bloqueado"
                    continue
                tgt = backend_target(b)
                if not tgt:
                    estado[b["name"]] = "sin-url"
                elif b.get("api_key_env") and not resolve_key(b):
                    estado[b["name"]] = "sin-clave"
                else:
                    estado[b["name"]] = "listo"
                    dyn_m = tgt[1] if b["kind"] == "dynamic" else ""
                    modelos_por_backend[b["name"]] = backend_models(b, dyn_m)
            self._json(
                200,
                {
                    "status": "ok",
                    "backends": estado,
                    "models": modelos_por_backend,
                },
            )
        else:
            self._json(404, {"error": "no existe"})

    def do_POST(self):
        if not self.path.rstrip("/").endswith("/chat/completions"):
            self._json(404, {"error": "no existe"})
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:  # noqa: BLE001
            self._json(400, {"error": "body invalido"})
            return

        candidatos = [
            b
            for b in BACKENDS
            if b.get("enabled", True) and backend_healthy(b["name"]) is not False
        ]
        if not candidatos:
            candidatos = [b for b in BACKENDS if b.get("enabled", True)]

        elegido = None
        resultado = None
        for b in candidatos:
            resultado = try_backend(b, payload)
            if resultado:
                elegido = b["name"]
                break
        if not resultado:
            self._json(
                503,
                {
                    "error": "todos los backends caidos (%s)"
                    % "/".join(b["name"] for b in BACKENDS)
                },
            )
            return

        status, headers, stream = resultado
        log("request atendido por backend: %s" % elegido)

        self.send_response(status)
        ct = headers.get("Content-Type", "application/json")
        if payload.get("stream"):
            ct = "text/event-stream"
        self.send_header("Content-Type", ct)
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            while True:
                chunk = stream.read(4096) if hasattr(stream, "read") else next(stream, b"")
                if not chunk:
                    break
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
        except BrokenPipeError:
            pass


def main():
    ap = argparse.ArgumentParser(description="Router LLM local con failover gratis")
    ap.add_argument("--port", type=int, default=1100)
    a = ap.parse_args()
    load_config()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    log(
        "router escuchando en http://localhost:%d/v1 (failover: %s)"
        % (a.port, " -> ".join(b["name"] for b in BACKENDS))
    )
    log("OpenCode: provider con baseURL http://localhost:%d/v1 y cualquier api key" % a.port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("router detenido")


if __name__ == "__main__":
    main()
