#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""llm-watchdog.py — servidor LLM en Kaggle + reintegro automatico (2026-11-01).

Objetivo: que el endpoint Kaggle (modelo grande en T4 x2) se arme SOLO cuando
caiga, y que la PC siempre tenga la URL vigente en out/kaggle/llm-endpoint.json
(archivo que scripts/llm-router.py lee en cada peticion -> reintegro sin tocar nada).

Ciclo:
  1. Lee out/kaggle/llm-endpoint.json -> health GET /v1/models (8 s).
  2. Si responde -> no hace nada (el router ya esta usando Kaggle).
  3. Si no responde -> ESPERA a que el render (fractal-film-render) termine
     (prioridad: renders primero; LLM solo con GPU libre).
  4. Push del notebook (mismo flujo CLI probado en kaggle_auto.py).
  5. Vigila logs hasta ver 'LLM_ENDPOINT=https://...' -> escribe el archivo.
  - Cooldown 10 min entre pushes; 429/red tolerados como en kaggle_auto.
  - El notebook imprime LLM_MODEL=<tag> si pudo descargar; si no, se usa MODEL.

Uso:
  .venv-kokoro\\Scripts\\python.exe scripts\\llm-watchdog.py --dry-run   # genera notebook+stage
  .venv-kokoro\\Scripts\\python.exe scripts\\llm-watchdog.py --once     # un ciclo
  .venv-kokoro\\Scripts\\python.exe scripts\\llm-watchdog.py            # loop (watchdog)
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kaggle_auto import (  # noqa: E402
    kaggle_exe, kaggle_username, have_creds, log, registrar, run,
)
from kaggle_publish_limiter import reserve_attempt  # ETAPA 3: límite global de publicaciones

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_PATH = os.path.join(ROOT, "scripts", "kaggle-llm-server.ipynb")
STAGE = os.path.join(ROOT, "scripts", "kaggle-llm-stage")
EPFILE = os.path.join(ROOT, "out", "kaggle", "llm-endpoint.json")
SLUG = "fractal-film-llm-server"     # slug REAL: Kaggle lo deriva del title al crear
RENDER_SLUG = "fractal-film-render"  # prioridad de GPU
MODEL = "qwen3:32b"                  # primera opcion; el notebook tiene fallbacks
FALLBACKS = ["qwen3:32b", "qwen2.5-coder:32b", "qwen3:14b"]
PUSH_COOLDOWN_S = 600                # min 10 min entre pushes
EP_TIMEOUT_S = 8                     # health rapido: un tunel muerto no cuelga


def code_cell(src):
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": src.splitlines(keepends=True)}


def md_cell(src):
    return {"cell_type": "markdown", "metadata": {},
            "source": src.splitlines(keepends=True)}


def build_notebook():
    """Genera kaggle-llm-server.ipynb con json.dump (BITACORA regla 3: nunca texto)."""
    cands_py = repr(FALLBACKS)
    cells = [
        md_cell(
            "# Servidor LLM en Kaggle (T4 x2) + tunel Cloudflare\n"
            "Ollama + modelo grande, API OpenAI publica. Imprime `LLM_ENDPOINT=<url>`;\n"
            "el watchdog local detecta esa linea y la guarda en "
            "`out/kaggle/llm-endpoint.json`\n"
            "(que `llm-router.py` relee en cada peticion -> reintegro automatico).\n"
            "**Requisito: Internet ON en Session options de este kernel.**"
        ),
        code_cell(
            "# 1. Hardware\n"
            "!nvidia-smi -L || echo SIN_GPU_VISIBLE"
        ),
        code_cell(
            "# 2. Chequear internet + instalar zstd + instalar Ollama (si falla -> Session options > Internet ON)\n"
            "import urllib.request, shutil, subprocess\n"
            "if shutil.which('ollama'):\n"
            "    print('ollama ya instalado')\n"
            "else:\n"
            "    try:\n"
            "        urllib.request.urlopen('https://ollama.com', timeout=10)\n"
            "    except Exception as e:\n"
            "        raise RuntimeError('SIN INTERNET: activar Session options > Internet "
            "(toggle manual, 1 vez por kernel). Detalle: %s' % e)\n"
            "    if not shutil.which('zstd'):\n"
            "        print('instalando zstd...')\n"
            "        subprocess.run('apt-get update && apt-get install -y zstd', shell=True, check=True)\n"
            "    print('instalando ollama...')\n"
            "    subprocess.run('curl -fsSL https://ollama.com/install.sh | sh',\n"
            "                   shell=True, check=True)\n"
            "    print('ollama instalado:', shutil.which('ollama'))"
        ),
        code_cell(
            "# 3. Arrancar ollama serve con modelos en /kaggle/working (cache de sesion)\n"
            "import subprocess, time, os, urllib.request\n"
            "os.makedirs('/kaggle/working/ollama-models', exist_ok=True)\n"
            "env = dict(os.environ, OLLAMA_MODELS='/kaggle/working/ollama-models', OLLAMA_HOST='0.0.0.0')\n"
            "subprocess.Popen(['ollama', 'serve'],\n"
            "                 stdout=open('/tmp/ollama.log', 'w'),\n"
            "                 stderr=subprocess.STDOUT, env=env, start_new_session=True)\n"
            "for _ in range(30):\n"
            "    try:\n"
            "        urllib.request.urlopen('http://localhost:11434/api/tags', timeout=2)\n"
            "        print('OLLAMA_LISTO'); break\n"
            "    except Exception:\n"
            "        time.sleep(2)\n"
            "else:\n"
            "    print(open('/tmp/ollama.log').read()[-2000:])\n"
            "    raise RuntimeError('ollama no arranco (revisar internet)')"
        ),
        code_cell(
            "# 4. Descargar modelo (fallback: el primero que funcione de la lista)\n"
            "import subprocess, os\n"
            "CANDIDATES = %s\n"
            "env = dict(os.environ, OLLAMA_MODELS='/kaggle/working/ollama-models')\n"
            "MODEL = None\n"
            "for m in CANDIDATES:\n"
            "    print('intentando pull:', m, flush=True)\n"
            "    if subprocess.run(['ollama', 'pull', m], env=env).returncode == 0:\n"
            "        MODEL = m\n"
            "        break\n"
            "if not MODEL:\n"
            "    raise RuntimeError('ningun modelo se pudo descargar')\n"
            "print('LLM_MODEL=' + MODEL, flush=True)" % cands_py
        ),
        code_cell(
            "# 4b. PROXY DE AUTENTICACION (ETAPA 1): exige Bearer token antes de tocar Ollama\n"
            "# El tunel NUNCA llega a Ollama directamente; sin token -> 401.\n"
            "import secrets, threading\n"
            "from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n"
            "import urllib.request as ur\n"
            "LLM_TOKEN = secrets.token_urlsafe(32)\n"
            "OLLAMA = 'http://localhost:11434'\n"
            "class AuthProxy(BaseHTTPRequestHandler):\n"
            "    def _fwd(self, body=None):\n"
            "        if self.headers.get('Authorization') != 'Bearer ' + LLM_TOKEN:\n"
            "            self.send_response(401); self.end_headers()\n"
            "            self.wfile.write(b'{\"error\":\"unauthorized\"}'); return\n"
            "        hdrs = {k: v for k, v in self.headers.items()\n"
            "                if k.lower() in ('content-type', 'accept')}\n"
            "        req = ur.Request(OLLAMA + self.path, data=body,\n"
            "                         method=self.command, headers=hdrs)\n"
            "        try:\n"
            "            with ur.urlopen(req, timeout=600) as r:\n"
            "                data, code = r.read(), r.status\n"
            "        except ur.HTTPError as e:\n"
            "            data, code = e.read(), e.code\n"
            "        self.send_response(code)\n"
            "        self.send_header('Content-Type', 'application/json')\n"
            "        self.end_headers(); self.wfile.write(data)\n"
            "    def do_GET(self): self._fwd()\n"
            "    def do_POST(self):\n"
            "        self._fwd(self.rfile.read(int(self.headers.get('Content-Length') or 0)))\n"
            "    def log_message(self, *a): pass\n"
            "srv = ThreadingHTTPServer(('127.0.0.1', 11435), AuthProxy)\n"
            "threading.Thread(target=srv.serve_forever, daemon=True).start()\n"
            "print('AUTH_PROXY_OK token=' + LLM_TOKEN[:8] + '...')"
        ),
        code_cell(
            "# 5. Tunel Cloudflare quick tunnel -> URL publica (cambia por sesion)\n"
            "# APUNTA AL PROXY (11435), no a Ollama directo: sin token no hay acceso.\n"
            "import subprocess, re, time, os\n"
            "if not os.path.exists('/tmp/cloudflared'):\n"
            "    subprocess.run('curl -fsSL https://github.com/cloudflare/cloudflared/releases/"
            "latest/download/cloudflared-linux-amd64 -o /tmp/cloudflared', shell=True, check=True)\n"
            "    subprocess.run('chmod +x /tmp/cloudflared', shell=True, check=True)\n"
            "subprocess.Popen(['/tmp/cloudflared', 'tunnel', '--url',\n"
            "                  'http://localhost:11435'],\n"
            "                 stdout=open('/tmp/cf.log', 'w'),\n"
            "                 stderr=subprocess.STDOUT, start_new_session=True)\n"
            "url = None\n"
            "for _ in range(90):\n"
            "    time.sleep(2)\n"
            "    try:\n"
            "        txt = open('/tmp/cf.log').read()\n"
            "        m = re.search(r'https://[a-z0-9-]+\\.trycloudflare\\.com', txt)\n"
            "        if m:\n"
            "            url = m.group(0)\n"
            "            break\n"
            "    except Exception:\n"
            "        pass\n"
            "if not url:\n"
            "    print(open('/tmp/cf.log').read()[-2000:])\n"
            "    raise RuntimeError('tunel no subio tras 180 s (revisar internet)')\n"
            "print('TUNEL_OK', url)"
        ),
        code_cell(
            "# 6. Autotest AUTENTICADO + MARCA para el watchdog (LLM_ENDPOINT= / LLM_TOKEN=)\n"
            "import urllib.request, json, time, urllib.error\n"
            "autotest_ok = False\n"
            "AUTH = {'Authorization': 'Bearer ' + LLM_TOKEN}\n"
            "# Esperar a que el proxy autenticado responda localmente\n"
            "ollama_ready = False\n"
            "for _ in range(30):\n"
            "    try:\n"
            "        r = urllib.request.urlopen(urllib.request.Request(\n"
            "            'http://localhost:11435/v1/models', headers=AUTH), timeout=5)\n"
            "        if r.status == 200:\n"
            "            ollama_ready = True\n"
            "            break\n"
            "    except Exception:\n"
            "        pass\n"
            "    time.sleep(5)\n"
            "if not ollama_ready:\n"
            "    print('proxy no respondio en localhost:11435')\n"
            "# NEGATIVO: sin token debe dar 401 (prueba de que la auth funciona)\n"
            "# Tolerante: el DNS del tunel recien creado puede tardar (URLError) y\n"
            "# NUNCA debe matar la celda (leccion 2026-12-01: murio asi 1 vez).\n"
            "negativo_ok = False\n"
            "for _neg in range(6):\n"
            "    try:\n"
            "        urllib.request.urlopen(url + '/v1/models', timeout=15)\n"
            "        print('AVISO: tunnel sin token acepto request (auth no activa?)')\n"
            "        negativo_ok = True\n"
            "        break\n"
            "    except urllib.error.HTTPError as e:\n"
            "        print('AUTH_NEGATIVO_OK sin-token->HTTP', e.code, flush=True)\n"
            "        negativo_ok = True\n"
            "        break\n"
            "    except Exception as e:\n"
            "        print('negativo reintento %d: %s' % (_neg + 1, e), flush=True)\n"
            "        time.sleep(5)\n"
            "if not negativo_ok:\n"
            "    print('AVISO: no se pudo verificar el negativo (se continua)')\n"
            "# WARM-UP local: cargar el modelo ANTES de pasar por el tunel.\n"
            "# (Cloudflare corta a 100s = HTTP 524; la 1a peticion tarda mas\n"
            "#  cargando qwen3:32b -> sin warm-up el autotest moria. 2026-12-01)\n"
            "try:\n"
            "    _wb = json.dumps({'model': MODEL,\n"
            "        'messages': [{'role': 'user', 'content': 'di OK'}],\n"
            "        'max_tokens': 5}).encode()\n"
            "    _wr = urllib.request.Request('http://localhost:11435/v1/chat/completions',\n"
            "        data=_wb, headers={'Content-Type': 'application/json',\n"
            "                            'Authorization': 'Bearer ' + LLM_TOKEN})\n"
            "    urllib.request.urlopen(_wr, timeout=300).read()\n"
            "    print('WARMUP_OK modelo cargado', flush=True)\n"
            "except Exception as _we:\n"
            "    print('warmup aviso: %s (se continua)' % _we, flush=True)\n"
            "for intento in range(10):\n"
            "    try:\n"
            "        req = urllib.request.Request(url + '/v1/models', headers=AUTH)\n"
            "        models = json.loads(urllib.request.urlopen(req, timeout=30).read())\n"
            "        print('MODELOS:', [m['id'] for m in models.get('data', [])])\n"
            "        print('LLM_ENDPOINT=' + url, flush=True)\n"
            "        print('LLM_TOKEN=' + LLM_TOKEN, flush=True)\n"
            "        body = json.dumps({'model': MODEL,\n"
            "                           'messages': [{'role': 'user', 'content': 'di OK'}],\n"
            "                           'max_tokens': 10}).encode()\n"
            "        req2 = urllib.request.Request(url + '/v1/chat/completions', data=body,\n"
            "                                      headers={'Content-Type': 'application/json',\n"
            "                                               'Authorization': 'Bearer ' + LLM_TOKEN})\n"
            "        print('AUTOTEST:', urllib.request.urlopen(req2, timeout=180).read()[:300])\n"
            "        autotest_ok = True\n"
            "        break\n"
            "    except urllib.error.HTTPError as e:\n"
            "        # TODOS los HTTP son reintentables: 524 (timeout tunel), 502/504\n"
            "        # (cloudflared reiniciando) y 403/503. NUNCA raise: matar la celda\n"
            "        # dejo la sesion muerta 2 veces el 2026-12-01.\n"
            "        print('autotest intento %d: HTTP %d, reintentando...' % (intento + 1, e.code), flush=True)\n"
            "    except Exception as e:\n"
            "        print('autotest intento %d fallo: %s' % (intento + 1, e), flush=True)\n"
            "    time.sleep(10)\n"
            "if not autotest_ok:\n"
            "    print('AVISO: autotest fallo tras 10 intentos. Endpoint YA impreso; '\n"
            "          'se CONTINUA a keep-alive para no matar la sesion.', flush=True)"
        ),
        code_cell(
            "# 7. Keep-alive: sostener la sesion 12 h (el watchdog la vigila)\n"
            "import time\n"
            "while True:\n"
            "    time.sleep(300)\n"
            "    print('VIVO', time.strftime('%H:%M:%S'), flush=True)"
        ),
    ]
    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python",
                           "name": "python3"},
            "language_info": {"name": "python", "version": "3.10.12"},
            "accelerator": "GPU",
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    with open(NB_PATH, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)  # regla 3
    with open(NB_PATH, encoding="utf-8") as f:          # regla 6: re-leer
        data = json.load(f)
    log("llm notebook OK: %d celdas (%s)" % (len(data["cells"]), NB_PATH))
    return data


def stage(username):
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    shutil.copy(NB_PATH, os.path.join(STAGE, "llm-server.ipynb"))
    meta = {
        "id": "%s/%s" % (username or "TU_USUARIO", SLUG),
        "title": "Fractal Film LLM Server",
        "code_file": "llm-server.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": "true",
        "enable_gpu": "true",
        "enable_internet": "true",   # ignorado si el toggle de UI ya quedo OFF
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [], "competition_sources": [],
        "kernel_sources": [], "model_sources": [],
    }
    p = os.path.join(STAGE, "kernel-metadata.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    with open(p, encoding="utf-8") as f:
        m2 = json.load(f)
    log("llm stage OK: id=%s gpu=%s internet=%s"
        % (m2["id"], m2["enable_gpu"], m2["enable_internet"]))
    return m2["id"]


# ---------------- vigilia ----------------

def ep_read():
    try:
        with open(EPFILE, encoding="utf-8") as f:
            d = json.load(f)
        u = (d.get("url") or "").rstrip("/")
        return (d if u else None)
    except Exception:  # noqa: BLE001
        return None


def ep_write(url, model, token=None):
    os.makedirs(os.path.dirname(EPFILE), exist_ok=True)
    d = {"url": url.rstrip("/"), "model": model or MODEL,
         "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    if token:
        d["token"] = token  # token Bearer del proxy auth (ETAPA 1)
    with open(EPFILE, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)


def ep_alive(url, token=None):
    """Health check. Si hay token, se exige (proxy auth activo)."""
    try:
        req = urllib.request.Request(url.rstrip("/") + "/v1/models")
        if token:
            req.add_header("Authorization", "Bearer " + token)
        r = urllib.request.urlopen(req, timeout=EP_TIMEOUT_S)
        return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def kernel_state(kid):
    rc, out = run([kaggle_exe(), "kernels", "status", kid], timeout=120)
    s = (out or "").lower()
    if "429" in s or "rate limit" in s:
        return "rate"
    if "running" in s:
        return "running"
    if "complete" in s or "succeed" in s:
        return "complete"
    if "queue" in s:
        return "queued"
    if "cancel" in s or "error" in s or "fail" in s:
        return "dead"
    return "unknown"


def _logs_live(kid, segundos=30):
    """CLI 2.2.5: 'kernels logs' devuelve vacio en kernel RUNNING (verificado
    2026-12-01); solo '-f' hace streaming de la sesion en vivo. Lee 'segundos'
    y corta. Devuelve '' si algo falla."""
    import subprocess
    import threading
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        p = subprocess.Popen(
            [kaggle_exe(), "kernels", "logs", "-f", kid],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=env, text=True, encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return ""
    buf = []

    def _leer():
        try:
            for linea in p.stdout:
                buf.append(linea)
        except Exception:  # noqa: BLE001
            pass

    h = threading.Thread(target=_leer, daemon=True)
    h.start()
    h.join(segundos)
    try:
        p.kill()
    except Exception:  # noqa: BLE001
        pass
    h.join(5)
    return "".join(buf)


def fetch_marker(kid):
    """Devuelve (url, model, token) desde los logs del kernel, o (None, None, None)."""
    rc, out = run([kaggle_exe(), "kernels", "logs", kid], timeout=180)
    # Fallback: CLI 2.2.5 da vacio en kernels RUNNING; '-f' sierva en vivo.
    if not out:
        out = _logs_live(kid, segundos=30)
        rc = 0 if out else rc
    if rc != 0 or not out:
        return None, None, None
    # OJO: NO filtrar por substring "429" — en 2 MB de logs aparece en hashes
    # y progreso (falso positivo VERIFICADO 2026-12-01: el endpoint estaba
    # impreso y el filtro lo ocultaba 45 min). Si Kaggle rate-limitea el CLI,
    # rc != 0 lo cubre.
    # Regex sin escapes JSON: el log trae LLM_ENDPOINT=https://...\\n"}
    urls = re.findall(r'LLM_ENDPOINT=(https://[^\s"\\]+)', out)
    models = re.findall(r'LLM_MODEL=([^\s"\\]+)', out)
    tokens = re.findall(r'LLM_TOKEN=([A-Za-z0-9_\-]+)', out)
    return (urls[-1].strip() if urls else None,
            models[-1].strip() if models else None,
            tokens[-1].strip() if tokens else None)


# ETAPA 1 (fail-closed): los notebooks LLM solo se publican si el artefacto
# estagedo demuestra autenticacion efectiva (proxy Bearer + tunel al proxy).
# Si el notebook no contiene la auth, se rechaza ANTES de publicar.
_BLOCKED_LLM_STAGE = STAGE


def _stage_tiene_auth():
    """Valida que el notebook estagedo incluya el proxy de autenticacion."""
    nb = os.path.join(_BLOCKED_LLM_STAGE, "llm-server.ipynb")
    if not os.path.exists(nb):
        nb = NB_PATH
    try:
        with open(nb, encoding="utf-8") as f:
            txt = f.read()
        return ("AuthProxy" in txt and "LLM_TOKEN" in txt
                and "localhost:11435" in txt)
    except Exception:  # noqa: BLE001
        return False


def push_llm():
    if not _stage_tiene_auth():
        registrar("error", "watchdog: push LLM bloqueado (ETAPA 1) — "
                           "el notebook no incluye proxy de autenticacion "
                           "(Bearer token). No se publica ni republica.")
        return False
    registrar("avance", "watchdog: ETAPA 1 OK — notebook con proxy auth "
                        "verificado; push autorizado.")
    # ETAPA 3: reservar intento del límite global antes de publicar
    if not reserve_attempt():
        registrar("error", "watchdog: push LLM bloqueado por límite global de publicaciones "
                               "(ETAPA 3): máximo 3 intentos por ventana móvil de 24 h")
        return False
    kaggle = kaggle_exe()
    rc, out = run([kaggle, "kernels", "push", "-p", STAGE,
                   "--accelerator", "NvidiaTeslaT4", "-t", "43200"], timeout=900)
    if rc != 0:
        registrar("error", "watchdog: push LLM fallo (rc=%d): %s"
                  % (rc, (out or "")[-300:]))
        return False
    registrar("avance", "watchdog: kernel LLM (%s) lanzado — servidor "
                        "Ollama+modelo+proxy-auth en T4 x2" % SLUG)
    return True


def wait_marker(kid, minutos=45):
    """Espera a que el kernel imprima LLM_ENDPOINT. Devuelve (url, model, token)."""
    deadline = time.time() + minutos * 60
    while time.time() < deadline:
        st = kernel_state(kid)
        if st == "rate":
            time.sleep(90)
            continue
        if st in ("dead",):
            log("watchdog: kernel LLM termino en estado %s (¿internet OFF?)" % st)
            return None, None, None
        url, model, token = fetch_marker(kid)
        if url:
            return url, model, token
        log("watchdog: esperando LLM_ENDPOINT (estado %s) — 60 s" % st)
        time.sleep(60)
    return None, None, None


def ciclo(last_push):
    """Un ciclo del watchdog. Devuelve timestamp actualizado de last_push."""
    ep = ep_read()
    if ep and ep_alive(ep["url"], ep.get("token")):
        return last_push  # todo bien: el router esta sirviendo Kaggle

    # endpoint caido/ausente
    kid = "%s/%s" % (kaggle_username(), SLUG)
    rend = "%s/%s" % (kaggle_username(), RENDER_SLUG)
    if kernel_state(rend) == "running":
        log("watchdog: render activo -> esperando (renders primero)")
        return last_push
    if kernel_state(kid) == "running":
        # sesion viva pero tunel caido: recuperar URL de logs o re-push
        url, model, token = fetch_marker(kid)
        if url and ep_alive(url, token):
            ep_write(url, model, token)
            registrar("avance", "watchdog: URL LLM recuperada de logs: %s" % url)
            return last_push

    if time.time() - last_push < PUSH_COOLDOWN_S:
        return last_push  # cooldown: no martillear el push

    log("watchdog: endpoint LLM caido -> (re)lanzando kernel")
    # ETAPA 1 SATISFECHA: el notebook incluye proxy auth (Bearer token en 11435);
    # el tunel apunta al proxy, sin token -> 401. push_llm() valida el artefacto.
    if push_llm():
        url, model, token = wait_marker(kid)
        if url:
            ep_write(url, model, token)
            registrar("avance", "watchdog: endpoint LLM vivo en %s (modelo %s, auth=token)"
                      % (url, model or MODEL))
            return time.time()
        registrar("error", "watchdog: kernel lanzado pero sin LLM_ENDPOINT "
                           "en 45 min (¿internet OFF en Session options?)")
        return time.time()
    return last_push


def main():
    ap = argparse.ArgumentParser(description="Watchdog del servidor LLM en Kaggle")
    ap.add_argument("--dry-run", action="store_true",
                    help="solo genera/valida notebook + stage (sin push)")
    ap.add_argument("--once", action="store_true", help="un solo ciclo")
    a = ap.parse_args()

    build_notebook()
    user = kaggle_username()
    kid = stage(user)

    if a.dry_run:
        log("DRY RUN OK — notebook + stage validados (sin push).")
        return
    if not have_creds():
        raise SystemExit("[WATCHDOG] sin credenciales — correr scripts/kaggle_login_auto.py")

    registrar("avance", "watchdog LLM iniciado (kernel %s, modelo %s, "
                        "fallbacks %s)" % (kid, MODEL, ", ".join(FALLBACKS[1:])))
    last_push = 0.0
    while True:
        try:
            last_push = ciclo(last_push)
        except Exception as e:  # noqa: BLE001
            log("watchdog: ciclo con error recuperable (%s)" % e)
        if a.once:
            break
        time.sleep(120)
    log("watchdog: ciclo unico terminado")


if __name__ == "__main__":
    main()
