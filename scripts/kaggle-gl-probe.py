#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Sonda GPU para Kaggle (2026-11-01) — barata: prueba 5 modos --gl con SOLO 2 frames.

Motivo: en run 5 el T4 existia (nvidia-smi: 2x Tesla T4) pero --gl=angle-egl fallo
("WebGL2 no disponible" en src/lib/gl.ts:150) y el render cayo a swangle (software,
6.7 h). Esta sonda descubre QUE modo GL logra contexto WebGL2 real en el contenedor.

Coste: ~1 kernel de 15 min (clone + npm + 5 intentos de 2 frames). NO renderiza 1350
frames. Usa su propio kernel id (fractal-film-gl-probe) para no colisionar con el
kernel de render (un kernel nuevo arrancaria sin internet).

Uso:
  .venv-kokoro\\Scripts\\python.exe scripts\\kaggle-gl-probe.py            # push + watch + veredicto
  .venv-kokoro\\Scripts\\python.exe scripts\\kaggle-gl-probe.py --dry-run  # solo stage/validacion
"""
import argparse
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kaggle_auto import (  # noqa: E402  (reutiliza log/registrar/run/kaggle_exe)
    kaggle_exe, kaggle_username, have_creds, log, registrar, run,
)
from kaggle_publish_limiter import reserve_attempt  # ETAPA 3: límite global de publicaciones

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(ROOT, "scripts", "kaggle-probe-stage")
NB_PATH = os.path.join(ROOT, "scripts", "kaggle-probe.ipynb")
OUT_DIR = os.path.join(ROOT, "out", "kaggle")
SLUG = "fractal-film-gl-probe"  # SLUG propio: no colisiona con el kernel de render
GL_MODES = ["angle-egl", "egl", "angle", "vulkan", "swangle"]


def code_cell(src):
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": src.splitlines(keepends=True)}


def md_cell(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.splitlines(keepends=True)}


def build_notebook():
    """Genera el .ipynb con json.dump (BITACORA_CRITICA.md regla 3: nunca texto plano)."""
    gl_line = ("!cd /kaggle/working/probe && for GL in %s; do rm -f /tmp/p_$GL.mp4; "
               "if timeout 240 npx remotion render src/index.ts Main /tmp/p_$GL.mp4 "
               "--gl=$GL --frames=0-1 > /tmp/log_$GL 2>&1; then echo \"GL_PROBE $GL: PASS\"; "
               "else echo \"GL_PROBE $GL: FAIL\"; "
               "grep -iE 'error|WebGL|EGL|vulkan|gl_context|context' /tmp/log_$GL | tail -n 3; "
               "fi; done") % " ".join(GL_MODES)
    cells = [
        md_cell(
            "# Sonda GL — qué modo --gl da WebGL2 real en el T4 (run 5: angle-egl falló)\n"
            "Prueba 5 modos con **2 frames** cada uno (~minutos, NO el render completo).\n"
            "Resultado esperado en logs: líneas `GL_PROBE <modo>: PASS|FAIL`."
        ),
        code_cell(
            "# 1. Clone + deps (mismo flujo probado en run 5)\n"
            "!for i in 1 2 3; do rm -rf /kaggle/working/probe && "
            "git clone --depth 1 https://github.com/LeoJulieta/fractal-film.git "
            "/kaggle/working/probe && break || { echo \"intento $i fallo\"; sleep 10; }; done\n"
            "!cd /kaggle/working/probe && npm install --no-audit --no-fund 2>&1 | tail -n 2"
        ),
        code_cell(
            "# 2. Diagnostico de hardware + libs del sistema\n"
            "!nvidia-smi -L || echo 'nvidia-smi NO disponible'\n"
            "!ls -la /dev/dri 2>/dev/null || echo '/dev/dri NO existe (normal en contenedores)'\n"
            "!ldconfig -p 2>/dev/null | grep -iE 'libEGL|libGLX|libGLESv2|nvidia' | head -n 20 "
            "|| echo 'sin libs EGL/GL visibles'"
        ),
        code_cell(
            "# 3. PROBE: cada modo con --frames=0-1 (2 frames). Imprime GL_PROBE <gl>: PASS/FAIL\n"
            + gl_line
        ),
        code_cell(
            "# 4. Veredicto agregado (una linea parseable desde la PC)\n"
            "!echo '=== VEREDICTO ===' && grep -h 'GL_PROBE' /tmp/log_* 2>/dev/null | sort | uniq"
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
    with open(NB_PATH, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)
    # Validacion inmediata (regla 6): releer lo recien escrito
    with open(NB_PATH, encoding="utf-8") as f:
        data = json.load(f)
    log("probe notebook OK: %d celdas (%s)" % (len(data["cells"]), NB_PATH))
    return data


def stage(username):
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    shutil.copy(NB_PATH, os.path.join(STAGE, "fractal-film.ipynb"))
    meta = {
        "id": "%s/%s" % (username or "TU_USUARIO", SLUG),
        "title": "Fractal Film Render",
        "code_file": "fractal-film.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": "true",
        "enable_gpu": "true",
        "enable_internet": "true",
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [], "competition_sources": [],
        "kernel_sources": [], "model_sources": [],
    }
    meta_path = os.path.join(STAGE, "kernel-metadata.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    with open(meta_path, encoding="utf-8") as f:
        m2 = json.load(f)
    log("probe stage OK: id=%s gpu=%s internet=%s" % (m2["id"], m2["enable_gpu"], m2["enable_internet"]))
    return m2["id"]


def watch(kernel_id, timeout_min=25):
    """Poll resiliente (mismo criterio que kaggle_auto): red / 429 / estados terminales."""
    kaggle = kaggle_exe()
    deadline = time.time() + timeout_min * 60
    fallos_red = 0
    while time.time() < deadline:
        rc, st = run([kaggle, "kernels", "status", kernel_id], timeout=120)
        st1 = (st or "").lower()
        if "429" in st1 or "rate limit" in st1:
            time.sleep(90); continue
        if "kernelworkerstatus" not in st1 and any(
                m in st1 for m in ("max retries", "connecttimeouterror", "timed out",
                                   "failed to establish", "getaddrinfo")):
            fallos_red += 1
            log("aviso: red local caida (%d/10)" % fallos_red)
            if fallos_red >= 10:
                raise SystemExit("[PROBE] red caida — reintentar mas tarde (sin push si el kernel sigue)")
            time.sleep(60); continue
        fallos_red = 0
        if "complete" in st1 or "succeed" in st1:
            log("probe kernel COMPLETADO"); return True
        if "cancel" in st1 or ("kernelworkerstatus" in st1 and
                               ("error" in st1 or "fail" in st1)):
            log("probe kernel termino en estado: %s" % (st or "").strip()); return False
        log("estado: %s — 30 s" % (st or "(sin dato)"))
        time.sleep(30)
    log("probe timeout de espera"); return False


def fetch_and_report(kernel_id):
    kaggle = kaggle_exe()
    rc, out = run([kaggle, "kernels", "logs", kernel_id], timeout=180)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "kernel-logs-probe.txt")
    with open(path, "w", encoding="utf-8", errors="replace") as f:
        f.write(out or "")
    log("logs probe guardados: %s (%d chars, rc=%d)" % (path, len(out or ""), rc))
    # Extraer veredictos GL_PROBE
    resultados = {}
    for linea in (out or "").splitlines():
        for gl in GL_MODES:
            if "GL_PROBE %s: PASS" % gl in linea:
                resultados[gl] = "PASS"
            elif "GL_PROBE %s: FAIL" % gl in linea and resultados.get(gl) != "PASS":
                resultados[gl] = "FAIL"
    return resultados, path


def main():
    ap = argparse.ArgumentParser(description="Sonda GL en Kaggle (5 modos, 2 frames c/u)")
    ap.add_argument("--dry-run", action="store_true", help="solo genera/valida el notebook y stage")
    a = ap.parse_args()

    build_notebook()
    user = kaggle_username()
    kernel_id = stage(user)

    if a.dry_run:
        log("DRY RUN OK — notebook + stage validados (sin push).")
        return
    if not have_creds():
        raise SystemExit("[PROBE] sin credenciales — correr scripts/kaggle_login_auto.py")
    if not user:
        raise SystemExit("[PROBE] no se pudo leer username de Kaggle")

    registrar("avance", "Sonda GL Kaggle lanzada (5 modos angle-egl/egl/angle/vulkan/swangle, "
                        "2 frames c/u, kernel %s)" % kernel_id)
    # ETAPA 3: reservar intento del límite global antes de publicar
    if not reserve_attempt():
        registrar("error", "kaggle-gl-probe: push bloqueado por límite global de publicaciones "
                               "(ETAPA 3): máximo 3 intentos por ventana móvil de 24 h")
        raise SystemExit("[PROBE] límite global de publicaciones agotado")
    kaggle = kaggle_exe()
    rc, out = run([kaggle, "kernels", "push", "-p", STAGE,
                   "--accelerator", "NvidiaTeslaT4", "-t", "900"], timeout=900)
    if rc != 0:
        registrar("error", "push de sonda fallo (rc=%d): %s" % (rc, (out or "")[-300:]))
        raise SystemExit("[PROBE] push fallo:\n" + (out or ""))
    log("push OK — sonda en cola/ejecucion")

    ok = watch(kernel_id, timeout_min=25)
    resultados, path = fetch_and_report(kernel_id)

    ganadores = [g for g, r in resultados.items() if r == "PASS"]
    hardware = [g for g in ganadores if g != "swangle"]
    log("RESULTADOS: %s" % (resultados or "(sin lineas GL_PROBE en logs)"))
    if hardware:
        msg = ("Sonda GL: modo(s) con WebGL2 REAL en T4 = %s (hardware). "
               "Usar en el render: --gl=%s. Logs: %s"
               % (", ".join(hardware), hardware[0], path))
        registrar("avance", msg)
        log("VEREDICTO: GPU REAL posible con --gl=%s" % hardware[0])
    elif "swangle" in resultados:
        registrar("decision", "Sonda GL: solo swangle PASS (software) — el T4 no da WebGL2 "
                              "via angle/egl/vulkan en este contenedor. Mantener swangle y "
                              "aceptar ~6.7h, o investigar flags Chrome (--enable-gpu, "
                              "--ignore-gpu-blocklist). Logs: %s" % path)
        log("VEREDICTO: solo software (swangle)")
    else:
        registrar("error", "Sonda GL sin resultados parseables — revisar %s" % path)
        log("VEREDICTO: indeterminado (revisar logs)")


if __name__ == "__main__":
    main()
