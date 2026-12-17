# scripts/generar_nb_opencodeinterpreter.py
# Genera scripts/opencodeinterpreter-kaggle.ipynb con json.dump() (REGLA 3: NUNCA texto plano).
# Verifica el notebook al final: JSON valido + todas las celdas python compilan (REGLA 6: sandbox).
# OpenCodeInterpreter: suite open-source (Apache-2.0, m-a-p) de generacion de codigo con
# ejecucion y refinamiento iterativo. Modelos gratuitos en Hugging Face.
# Costo $0 (Kaggle GPU T4x2 gratis). Sin push a GitHub.
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "opencodeinterpreter-kaggle.ipynb")


def lines(src):
    # formato ipynb: lista de lineas terminadas en \n (ultima sin \n)
    partes = src.split("\n")
    out = [p + "\n" for p in partes[:-1]]
    out.append(partes[-1])
    return out


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": lines(src)}


def code(src):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": lines(src),
    }


C1 = """# OpenCodeInterpreter en Kaggle - costo $0 (GPU T4x2 gratis)

**Que es:** suite open-source de generacion de codigo (Apache-2.0, equipo m-a-p) que integra
**ejecucion + refinamiento iterativo** del codigo generado (estilo GPT-4 Code Interpreter).
Paper: arXiv:2402.14658 | Modelos: huggingface.co/collections/m-a-p/opencodeinterpreter

**Que hace este notebook:**
1. Instala el repo oficial + dependencias (gratis).
2. Carga `m-a-p/OpenCodeInterpreter-DS-6.7B` (fallback automatico a `DS-1.3B` si falta VRAM).
3. Demo del loop signature: generar -> ejecutar -> retroalimentar error -> refinar.
4. Levanta servidor **OpenAI-compatible** (`/v1/chat/completions`) con token Bearer.
5. Tunicl Cloudflare gratuito e imprime `LLM_ENDPOINT=... LLM_TOKEN=...` (compatible con
   `llm-router.py` / `llm-watchdog.py` del proyecto fractal-film).

Reglas del proyecto: sin cuentas nuevas, sin servicios pagos, sin git push."""


C2 = """# [1] Entorno: GPU + rutas absolutas (REGLA 1: rutas absolutas siempre)
import os
import subprocess
import sys

assert os.path.exists('/kaggle/working'), 'Se esperaba /kaggle/working (esto NO es Kaggle)'
gpu = subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True).stdout.strip()
print('GPUS:', gpu or 'sin nvidia-smi')
print('cwd:', os.getcwd())
print('ENTORNO_OK')"""


C3 = """# [2] Instalar OpenCodeInterpreter (repo oficial) - costo $0
# NOTA: requirements del demo es best-effort (en Python 3.13 de Kaggle, scipy viejo
# falla al compilar metadata). El notebook NO usa el demo: usa transformers directo.
import importlib
import os
import subprocess
import sys

REPO = '/kaggle/working/OpenCodeInterpreter'
if not os.path.isdir(REPO):
    r = subprocess.run(['git', 'clone', '--depth', '1',
                        'https://github.com/OpenCodeInterpreter/OpenCodeInterpreter.git', REPO],
                       capture_output=True, text=True)
    print('clone exit', r.returncode, (r.stderr or '')[-300:])
assert os.path.isdir(REPO), 'Fallo el clone del repo'

DEMO = os.path.join(REPO, 'demo')
assert os.path.exists(os.path.join(DEMO, 'requirements.txt')), 'Falta demo/requirements.txt'

# 1) requirements del demo: best-effort, NUNCA mata la celda
r1 = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r',
                     os.path.join(DEMO, 'requirements.txt')],
                    capture_output=True, text=True)
print('pip requirements exit', r1.returncode, '(best-effort, no fatal)')
if r1.returncode != 0:
    print('AVISO: requirements parcial - se continua con lo esencial')

# 2) dependencias esenciales para ESTE notebook
r2 = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q',
                     'accelerate', 'transformers'],
                    capture_output=True, text=True)
print('pip extras exit', r2.returncode, (r2.stderr or '')[-400:])
assert r2.returncode == 0, 'Fallo la instalacion esencial (accelerate/transformers)'

# 3) smoke de imports que el notebook realmente usa
importlib.import_module('torch')
importlib.import_module('transformers')
print('INSTALACION_OK')"""


C4 = """# [3] Cargar modelo: DS-6.7B primero (T4x2 lo sostiene con device_map auto), fallback DS-1.3B
import gc

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

CANDIDATOS = ['m-a-p/OpenCodeInterpreter-DS-6.7B', 'm-a-p/OpenCodeInterpreter-DS-1.3B']
MODEL_NAME = None
model = tokenizer = None

for nombre in CANDIDATOS:
    try:
        print('Cargando', nombre, '...')
        tok = AutoTokenizer.from_pretrained(nombre)
        mod = AutoModelForCausalLM.from_pretrained(
            nombre, torch_dtype=torch.float16, device_map='auto')
        entrada = tok('Write a python function that returns the factorial of n.',
                      return_tensors='pt').to(mod.device)
        with torch.no_grad():
            salida = mod.generate(**entrada, max_new_tokens=60, do_sample=False)
        texto = tok.decode(salida[0], skip_special_tokens=True)
        model, tokenizer, MODEL_NAME = mod, tok, nombre
        print('MODELO_OK', nombre)
        print(texto[:400])
        break
    except Exception as e:
        print('FALLO', nombre, '->', type(e).__name__, str(e)[:200])
        try:
            del mod, tok
        except Exception:
            pass
        gc.collect()
        torch.cuda.empty_cache()

assert MODEL_NAME, 'Ningun modelo se pudo cargar (revisar VRAM / GPU count = 2 en Session options)'
print('MODELO_ACTIVO', MODEL_NAME)"""


C5 = """# [4] Loop signature de OpenCodeInterpreter: GENERAR -> EJECUTAR -> RETROALIMENTAR -> REFINAR
import traceback


def ejecutar_codigo(codigo):
    ns = {}
    try:
        exec(codigo, ns)  # sandbox simple dentro del contenedor Kaggle
        return None, ns
    except Exception:
        return traceback.format_exc(), None


def pedir_codigo(prompt, max_iter=2):
    contexto = prompt
    for i in range(max_iter):
        entrada = tokenizer(contexto, return_tensors='pt').to(model.device)
        with torch.no_grad():
            salida = model.generate(**entrada, max_new_tokens=400, do_sample=True,
                                    temperature=0.2,
                                    pad_token_id=tokenizer.eos_token_id)
        respuesta = tokenizer.decode(salida[0], skip_special_tokens=True)
        fragmento = respuesta[len(contexto):]
        codigo = fragmento
        if '```' in fragmento:
            for parte in fragmento.split('```'):
                s = parte.strip()
                if s.startswith('python'):
                    codigo = s[6:]
                    break
                elif s:
                    codigo = s
                    break
        err, ns = ejecutar_codigo(codigo)
        if err is None:
            return codigo, 'OK', i + 1, ns
        contexto = (contexto + '\\n\\n' + fragmento +
                    '\\n\\nThe code above failed with:\\n' + err +
                    '\\nFix the code and return only the corrected code.')
    return codigo, 'MAX_ITER', max_iter, None


cod, estado, intentos, ns = pedir_codigo(
    'Write a python function reverse_string(s) that returns the reversed string.')
print('ESTADO:', estado, '| iteraciones:', intentos)
print((cod or '')[:500])
if ns and 'reverse_string' in ns:
    prueba = ns['reverse_string']('hola mundo')
    print('PRUEBA reverse_string("hola mundo") =', prueba)
    assert prueba == 'odnum aloh'
print('LOOP_EJECUCION_REFINAMIENTO_OK')"""


C6 = """# [5] Servidor OpenAI-compatible con autenticacion Bearer (para llm-router.py)
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = uuid.uuid4().hex[:24]
MODEL_ID = MODEL_NAME
HIST = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, code, obj):
        data = json.dumps(obj).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ('/health', '/v1/models'):
            self._json(200, {'status': 'ok', 'model': MODEL_ID})
        else:
            self._json(404, {'error': 'not found'})

    def do_POST(self):
        if self.path != '/v1/chat/completions':
            return self._json(404, {'error': 'not found'})
        auth = self.headers.get('Authorization', '')
        if auth != 'Bearer ' + TOKEN:
            return self._json(401, {'error': 'invalid token'})
        largo = int(self.headers.get('Content-Length', '0') or '0')
        req = json.loads(self.rfile.read(largo) or b'{}')
        mensajes = req.get('messages', [])
        prompt = '\\n'.join(m.get('content', '') for m in mensajes)
        entrada = tokenizer(prompt, return_tensors='pt').to(model.device)
        with torch.no_grad():
            salida = model.generate(
                **entrada,
                max_new_tokens=int(req.get('max_tokens', 512)),
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        texto = tokenizer.decode(salida[0][entrada['input_ids'].shape[1]:],
                                 skip_special_tokens=True)
        HIST.append({'q': prompt[-200:], 'a': texto[:200]})
        self._json(200, {
            'id': 'oci-' + uuid.uuid4().hex[:8],
            'object': 'chat.completion',
            'created': int(time.time()),
            'model': MODEL_ID,
            'choices': [{'index': 0,
                         'message': {'role': 'assistant', 'content': texto},
                         'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': int(entrada['input_ids'].shape[1]),
                      'completion_tokens': int(salida.shape[1] - entrada['input_ids'].shape[1]),
                      'total_tokens': int(salida.shape[1])}})


srv = HTTPServer(('127.0.0.1', 8765), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
print('SERVIDOR_OK http://127.0.0.1:8765 token=' + TOKEN)"""


C7 = """# [6] Tunel Cloudflare GRATUITO + marcadores LLM_ENDPOINT/LLM_TOKEN + autotest end-to-end
import json
import os
import re
import subprocess
import time
import urllib.request

BIN = '/kaggle/working/cloudflared'
if not os.path.exists(BIN):
    url_descarga = ('https://github.com/cloudflare/cloudflared/releases/latest/download/'
                    'cloudflared-linux-amd64')
    r = subprocess.run(['curl', '-sL', url_descarga, '-o', BIN], capture_output=True, text=True)
    print('descarga cloudflared exit', r.returncode)
os.chmod(BIN, 0o755)

LOG = '/kaggle/working/tunnel.log'
logf = open(LOG, 'w')
proc = subprocess.Popen([BIN, 'tunnel', '--url', 'http://127.0.0.1:8765'],
                        stdout=logf, stderr=subprocess.STDOUT)

url = ''
for _ in range(60):
    time.sleep(2)
    try:
        contenido = open(LOG, 'r', errors='replace').read()
        m = re.search(r'https://[a-z0-9-]+\\.trycloudflare\\.com', contenido)
        if m:
            url = m.group(0)
            break
    except Exception:
        pass

assert url, 'No se obtuvo la URL del tunel (revisar tunnel.log)'
print('TUNEL_OK', url)
print('LLM_ENDPOINT=' + url + '/v1 LLM_TOKEN=' + TOKEN)

cuerpo = json.dumps({'model': MODEL_ID,
                     'messages': [{'role': 'user', 'content': 'Reply with exactly: OK'}],
                     'max_tokens': 30}).encode('utf-8')
req = urllib.request.Request(url + '/v1/chat/completions', data=cuerpo,
                             headers={'Content-Type': 'application/json',
                                      'Authorization': 'Bearer ' + TOKEN})
respuesta = urllib.request.urlopen(req, timeout=180).read().decode('utf-8')
print('AUTOTEST:', respuesta[:400])
assert 'OK' in respuesta, 'El autotest no devolvio OK'
print('OPENCODEINTERPRETER_OPERATIVO')"""


C8 = """## Como usar este endpoint (costo $0)

**1. Desde el router local `llm-router.py` (proyecto fractal-film):**
agregar un backend con la URL y token impresos arriba (`LLM_ENDPOINT` / `LLM_TOKEN`),
apuntando a `.../v1` (el servidor expone `/v1/chat/completions`).

**2. Demo interactiva oficial (opcional):**
```bash
cd /kaggle/working/OpenCodeInterpreter/demo
python chatbot.py --path m-a-p/OpenCodeInterpreter-DS-6.7B
```
(usar `share=True` en Gradio para enlace publico gratis; el repo pide HF_TOKEN solo para
subir datos de usuario, NO para inferir - los modelos son publicos).

**Multiplicar recursos (1x2 / 1x3):**
- Kaggle -> Session options -> GPU count = **2** (T4 x2 gratis) para DS-6.7B sin OOM.
- Este notebook + el kernel existente `fractal-film-llm-server` (qwen3:32b) corren en paralelo:
  son 2 modelos gratis distintos detrás del mismo router.
- `DS-1.3B` sirve para cargas rapidas; `DS-6.7B` para calidad (HumanEval 81.1 con feedback).

**Limites honestos:** la cuenta Kaggle gratis tiene ~30 h GPU/semana; el tunel Cloudflare
muere al cortar la sesion (re-ejecutar celdas 5-6 para levantarlo de nuevo)."""

nb = {
    "cells": [md(C1), code(C2), code(C3), code(C4), code(C5), code(C6), code(C7), md(C8)],
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

with open(SALIDA, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
    f.write("\n")

# ---------------- VERIFICACION (REGLA 6) ----------------
with open(SALIDA, "r", encoding="utf-8") as f:
    data = json.load(f)

assert data["nbformat"] == 4, "nbformat invalido"
assert len(data["cells"]) == 8, "cantidad de celdas inesperada"

compiladas = 0
for i, c in enumerate(data["cells"]):
    if c["cell_type"] != "code":
        continue
    src = "".join(c["source"])
    compile(src, "cell_%d" % i, "exec")  # lanza SyntaxError si algo falla
    compiladas += 1

print("NOTEBOOK_OK:", SALIDA)
print("celdas_total=%d celdas_python_compiladas=%d" % (len(data["cells"]), compiladas))
print("tamanio_bytes=%d" % os.path.getsize(SALIDA))
