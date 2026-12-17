# -*- coding: utf-8 -*-
"""Genera scripts/kaggle-film.ipynb validando JSON con json.dump (BITACORA_CRITICA.md regla 3).

v3 (2026-11-01): tras diagnostico del run 4 (cancelado a los 90 min con logs mudos):
  - render intenta GPU REAL ('angle-egl' sobre T4) y cae a 'swangle' si falla,
  - sin '| tail' en celdas criticas -> progreso EN VIVO en logs del kernel,
  - sonda nvidia-smi para probar que el T4 esta realmente ahi.
v2 (2026-10-30): notebook AUTONOMO — clona el repo publico de GitHub en vez de esperar
un zip subido manualmente. Pipeline: git clone -> npm install -> render T4 -> film.mp4
en /kaggle/working/ (descargable como output del kernel).
"""
import json
import os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_path = os.path.join(root, "scripts", "kaggle-film.ipynb")

def code_cell(src):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": src.splitlines(keepends=True)}

def md_cell(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.splitlines(keepends=True)}

cells = [
    md_cell(
        "# Fractal Film — Render AUTONOMO en Kaggle (gratis, GPU T4)\n"
        "Sin subidas manuales: clona el repo publico `LeoJulieta/fractal-film` desde GitHub.\n"
        "Disparado por `scripts/kaggle_auto.py` (local) o manualmente con **Run all**.\n"
        "Prioridad: nube gratuita > PC local (REGLAS.md regla 3)."
    ),
    code_cell(
        "# 1. Preflight de red + cloner el repo publico con reintentos\n"
        "#    (run 1: 'Could not resolve host: github.com' — DNS fallo pese a enable_internet=true)\n"
        "!echo '--- probe de red ---'\n"
        "!cat /etc/resolv.conf || true\n"
        "!getent hosts github.com || echo 'DNS github.com FALLO'\n"
        "!curl -sS -m 10 -o /dev/null -w 'HTTP github=%{http_code}\\n' https://github.com || echo 'curl github FALLO'\n"
        "!echo '--- clone (5 intentos) ---'\n"
        "!for i in 1 2 3 4 5; do rm -rf /kaggle/working/fractal-film && git clone --depth 1 https://github.com/LeoJulieta/fractal-film.git /kaggle/working/fractal-film && break || { echo \"intento $i fallo\"; sleep 15; }; done\n"
        "!ls /kaggle/working/fractal-film/src/index.ts || echo 'ERROR: clone fallo tras 5 intentos'"
    ),
    code_cell(
        "# 2. Node.js (incluido en las imagenes de Kaggle)\n"
        "!node --version && npm --version || (apt-get update -qq && apt-get install -y -qq nodejs npm > /dev/null && node --version)"
    ),
    code_cell(
        "# 3. Dependencias del proyecto (requiere internet ON en metadata del kernel)\n"
        "#    SIN '| tail': si npm falla, el error completo debe verse en los logs (diagnostico).\n"
        "!cd /kaggle/working/fractal-film && npm install --no-audit --no-fund"
    ),
    code_cell(
        "# 4. Audio verificado (public/music.wav esta commiteado; staticFile lo lee de public/)\n"
        "!ls -lh /kaggle/working/fractal-film/public/music.wav"
    ),
    code_cell(
        "# 5. Render completo (1350 frames @30fps = 45 s)\n"
        "#    DIAGNOSTICO run 4 (2026-11-01): '--gl=swangle' = SwiftShader (CPU puro) => el T4 NO\n"
        "#    se usaba y 90 min no alcanzaban. Ademas '| tail -n 8' dejo los logs MUDOS 80 min.\n"
        "#    Ahora: 1) sonda de GPU real (T4)  2) intenta angle-egl (GPU por hardware)\n"
        "#           3) si angle-egl falla, cae a swangle (software)  4) SIN tail (log en vivo).\n"
        "!nvidia-smi -L || echo 'nvidia-smi NO disponible'\n"
        "!cd /kaggle/working/fractal-film && (npx remotion render src/index.ts Main out/film.mp4 --gl=angle-egl --concurrency=4 2>&1 || (echo '--- angle-egl FALLO -> fallback swangle (software) ---' && npx remotion render src/index.ts Main out/film.mp4 --gl=swangle --concurrency=4 2>&1))\n"
        "!echo '--- render terminado ---'\n"
        "!ls -lh /kaggle/working/fractal-film/out/film.mp4 || echo 'ERROR: film.mp4 NO generado'"
    ),
    code_cell(
        "# 6. Verificar + dejar film.mp4 en raiz de working (kaggle kernels output lo descarga)\n"
        "!ls -lh /kaggle/working/fractal-film/out/film.mp4\n"
        "!cp /kaggle/working/fractal-film/out/film.mp4 /kaggle/working/film.mp4\n"
        "!echo 'Duracion: 1350 frames @30fps = 45 s'\n"
        "from IPython.display import FileLink, display\n"
        "display(FileLink('/kaggle/working/film.mp4'))"
    ),
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10.12"},
        "accelerator": "GPU",
    },
    "nbformat": 4,
    "nbformat_minor": 4,
}

with open(out_path, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)

# Validacion inmediata (leer lo recien escrito — regla 6)
with open(out_path, "r", encoding="utf-8") as f:
    data = json.load(f)
print("OK notebook v3 autónomo generado y validado:", out_path)
print("Celdas:", len(data["cells"]), "(markdown:", sum(1 for c in data["cells"] if c["cell_type"] == "markdown"),
      "| code:", sum(1 for c in data["cells"] if c["cell_type"] == "code"), ")")
