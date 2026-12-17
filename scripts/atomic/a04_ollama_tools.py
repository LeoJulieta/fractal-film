# -*- coding: utf-8 -*-
"""A04 - Arsenal de herramientas reutilizables para Ollama (motor IA local), costo $0.

Subcomandos (mutuamente excluyentes):
    --health      : GET :11434/api/tags + GET :1100/health -> reporta OK/FALLA
    --warm [m]    : POST :11434/api/generate keep_alive=-1 (mantiene modelo cargado)
    --chat "q"    : POST :1100/v1/chat/completions (modelo coder-rapido) ->
                    guarda out/atomic/a04_chat.json; fallback Ollama /api/chat
    --benchmark   : 1 chat corto vs el router -> out/atomic/a04_benchmark.json

Reglas: Path(__file__).resolve(); impresion cp1252-safe (errors='replace');
try/except global que reporta error y devuelve exit 0 (salvo --help).
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

# Rutas absolutas derivadas del propio script (NUNCA import.meta.url / relativas)
BASE = Path(__file__).resolve().parent.parent.parent
OUT = BASE / "out"
ATOMIC_DIR = OUT / "atomic"

OLLAMA_TAGS = "http://localhost:11434/api/tags"
OLLAMA_GENERATE = "http://localhost:11434/api/generate"
OLLAMA_CHAT = "http://localhost:11434/api/chat"
ROUTER_HEALTH = "http://localhost:1100/health"
ROUTER_CHAT = "http://localhost:1100/v1/chat/completions"

DEFAULT_MODEL = "coder-rapido"
TAGS_TIMEOUT = 5
WARM_TIMEOUT = 30
CHAT_TIMEOUT = 60
BENCH_QUERY = "Hola"


def p(msg):
    """Print seguro en consola Windows cp1252."""
    try:
        sys.stdout.write(str(msg) + "\n")
        sys.stdout.flush()
    except UnicodeEncodeError:
        sys.stdout.buffer.write((str(msg) + "\n").encode("utf-8", errors="replace"))


def http_get(url, timeout):
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def http_post_json(url, payload, timeout):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def ollama_tags():
    """Devuelve (ok, modelos[], detalle)."""
    try:
        status, body = http_get(OLLAMA_TAGS, TAGS_TIMEOUT)
        data = json.loads(body) if body.strip() else {}
        modelos = [m.get("name") for m in data.get("models", []) if m.get("name")]
        return True, modelos, "HTTP %d - %d modelo(s)" % (status, len(modelos))
    except Exception as e:
        return False, [], "%s: %s" % (type(e).__name__, e)


def router_health():
    """Devuelve (ok, detalle_json_o_str)."""
    try:
        status, body = http_get(ROUTER_HEALTH, TAGS_TIMEOUT)
        return True, "HTTP %d | %s" % (status, body.strip()[:300])
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, e)


def cmd_health():
    ok_t, modelos, det_t = ollama_tags()
    ok_r, det_r = router_health()
    p("=== A04 OLLAMA TOOLS - HEALTH ===")
    p("Ollama :11434/api_tags -> %s | %s" % ("OK" if ok_t else "FALLA", det_t))
    if ok_t:
        for m in modelos:
            p("  modelo instalado: %s" % m)
        if not modelos:
            p("  (sin modelos instalados)")
    p("Router :1100/health   -> %s | %s" % ("OK" if ok_r else "FALLA", det_r))
    return 0


def cmd_warm(modelo):
    ok_t, modelos, det_t = ollama_tags()
    if not ok_t:
        p("WARM: no se pudieron leer tags de Ollama -> %s" % det_t)
        return 0
    if not modelos:
        p("WARM: no hay modelos instalados en Ollama (saliendo con codigo 0)")
        return 0
    target = modelo if modelo else modelos[0]
    try:
        status, body = http_post_json(
            OLLAMA_GENERATE,
            {"model": target, "keep_alive": -1, "stream": False},
            WARM_TIMEOUT,
        )
        p("WARM: modelo '%s' cargado con keep_alive=-1 -> HTTP %d | %s"
          % (target, status, body.strip()[:200]))
    except Exception as e:
        p("WARM: FALLA cargando '%s' -> %s: %s" % (target, type(e).__name__, e))
    return 0


def chat_router(pregunta):
    """Intenta chat por el router :1100. Devuelve (ok, contenido, detalle)."""
    try:
        status, body = http_post_json(
            ROUTER_CHAT,
            {
                "model": DEFAULT_MODEL,
                "messages": [{"role": "user", "content": pregunta}],
                "stream": False,
            },
            CHAT_TIMEOUT,
        )
        data = json.loads(body) if body.strip() else {}
        contenido = ""
        choices = data.get("choices", [])
        if choices:
            msg = choices[0].get("message", {})
            contenido = msg.get("content", "") or ""
        if not contenido:
            contenido = body.strip()
        return True, contenido, "HTTP %d" % status
    except Exception as e:
        return False, "", "%s: %s" % (type(e).__name__, e)


def chat_ollama(pregunta, modelo):
    """Fallback: chat directo contra Ollama /api/chat."""
    try:
        status, body = http_post_json(
            OLLAMA_CHAT,
            {
                "model": modelo,
                "messages": [{"role": "user", "content": pregunta}],
                "stream": False,
            },
            CHAT_TIMEOUT,
        )
        data = json.loads(body) if body.strip() else {}
        msg = data.get("message", {}) or {}
        contenido = msg.get("content", "") or body.strip()
        return True, contenido, "HTTP %d (fallback Ollama)" % status
    except Exception as e:
        return False, "", "%s: %s" % (type(e).__name__, e)


def cmd_chat(pregunta):
    ok_t, modelos, det_t = ollama_tags()
    modelo_ollama = modelos[0] if modelos else DEFAULT_MODEL
    ok, contenido, detalle = chat_router(pregunta)
    endpoint_usado = "router :1100"
    if not ok:
        p("CHAT: router fallo (%s), probando Ollama directo :11434..." % detalle)
        ok, contenido, detalle = chat_ollama(pregunta, modelo_ollama)
        endpoint_usado = "ollama :11434"
    ATOMIC_DIR.mkdir(parents=True, exist_ok=True)
    salida = ATOMIC_DIR / "a04_chat.json"
    registro = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "pregunta": pregunta,
        "endpoint_usado": endpoint_usado,
        "ok": ok,
        "detalle": detalle,
        "respuesta": contenido,
    }
    salida.write_text(json.dumps(registro, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    if ok:
        p("CHAT: respuesta obtenida via %s -> guardado en %s"
          % (endpoint_usado, salida))
        p("  contenido: %s" % contenido[:200].replace("\n", " "))
    else:
        p("CHAT: FALLA en ambos endpoints -> %s | guardado en %s"
          % (detalle, salida))
    return 0


def cmd_benchmark():
    n = 1
    latencias = []
    modelo_usado = DEFAULT_MODEL
    ok = False
    error = ""
    try:
        status, body = http_post_json(
            ROUTER_CHAT,
            {
                "model": DEFAULT_MODEL,
                "messages": [{"role": "user", "content": BENCH_QUERY}],
                "stream": False,
            },
            CHAT_TIMEOUT,
        )
        ok = True
        data = json.loads(body) if body.strip() else {}
        modelo_usado = data.get("model", DEFAULT_MODEL) or DEFAULT_MODEL
        t_ms = _extract_latency_ms(body, data)
        latencias.append(t_ms)
    except Exception as e:
        ok = False
        error = "%s: %s" % (type(e).__name__, e)

    if latencias:
        mn = min(latencias); md = sum(latencias) / len(latencias); mx = max(latencias)
    else:
        mn = md = mx = None

    ATOMIC_DIR.mkdir(parents=True, exist_ok=True)
    salida = ATOMIC_DIR / "a04_benchmark.json"
    registro = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "endpoint": "router :1100/v1/chat/completions",
        "n": n,
        "ok": ok,
        "latencia_ms": {"min": mn, "media": md, "max": mx},
        "modelo_usado": modelo_usado,
        "error": error,
    }
    salida.write_text(json.dumps(registro, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    if ok:
        p("BENCHMARK: n=%d latencia_ms min=%.1f media=%.1f max=%.1f modelo=%s -> %s"
          % (n, mn, md, mx, modelo_usado, salida))
    else:
        p("BENCHMARK: FALLA router (%s) -> registrado en %s (sin romper)"
          % (error, salida))
    return 0


def _extract_latency_ms(body, data):
    """Intenta extraer latencia de la respuesta (Ollama a veces la trae)."""
    try:
        if isinstance(data, dict):
            for k in ("total_duration", "prompt_eval_duration", "eval_duration"):
                v = data.get(k)
                if isinstance(v, (int, float)):
                    return v / 1_000_000.0
    except Exception:
        pass
    return 0.0


def main():
    ap = argparse.ArgumentParser(
        description="A04 arsenal de herramientas para Ollama (costo $0)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--health", action="store_true", help="estado :11434 y :1100")
    g.add_argument("--warm", nargs="?", const=None, default=None,
                   help="mantener modelo cargado (opcional nombre de modelo)")
    g.add_argument("--chat", metavar="PREGUNTA",
                   help="enviar pregunta y guardar respuesta en a04_chat.json")
    g.add_argument("--benchmark", action="store_true",
                   help="medir latencia de 1 chat vs el router")
    args = ap.parse_args()

    try:
        if args.health:
            return cmd_health()
        if args.warm is not None:
            return cmd_warm(args.warm)
        if args.chat is not None:
            return cmd_chat(args.chat)
        if args.benchmark:
            return cmd_benchmark()
    except Exception as e:
        p("A04 ERROR: %s: %s" % (type(e).__name__, e))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
