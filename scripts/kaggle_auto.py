#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Render AUTONOMO en Kaggle — equivalente a GitHub Actions para la Ruta A.

Flujo (independiente del usuario, regla 10 de REGLAS.md):
  1. stage   : copia kaggle-film.ipynb + escribe kernel-metadata.json (json.dump, regla 3)
  2. push    : `kaggle kernels push` -> sube y EJECUTA el kernel con GPU T4
  3. poll    : `kaggle kernels status` cada 60 s hasta complete/fail/cancel/timeout.
               RESILIENTE (2026-11-01): distingue caida de MI red, rate-limit 429 y
               estados terminales del kernel (COMPLETE / FAIL / CANCEL_ACKNOWLEDGED).
  4. output  : `kaggle kernels output --file-pattern film.mp4` -> descarga solo el mp4
               (reintentos con backoff ante 429)
  5. verify  : existe y tamanio razonable (1-100 MB) — regla 6 sandbox
  6. bitacora: registra cada paso en BITACORA_VIVA.md — regla 7

Uso:
  .venv-kokoro\\Scripts\\python.exe scripts\\kaggle_auto.py --dry-run    # stagueo+validacion sin credenciales
  .venv-kokoro\\Scripts\\python.exe scripts\\kaggle_auto.py             # ejecucion completa (push + espera + descarga)
  .venv-kokoro\\Scripts\\python.exe scripts\\kaggle_auto.py --watch-only # SOLO vigilar kernel ya corriendo (sin push!)

Credenciales: YA CONFIGURADAS (2026-10-30) via OAuth — login autonomo hecho con
scripts/kaggle_login_auto.py -> ~/.kaggle/credentials.json (username leosedassi).
Si se pierden: reejecutar ese script (0 clics) o generar token manual en
https://www.kaggle.com/settings (pestana "API Tokens" -> "Generate New Token")
y guardarlo en ~/.kaggle/access_token.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime

from kaggle_publish_limiter import reserve_attempt  # ETAPA 3: límite global de publicaciones

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(ROOT, "scripts", "kaggle-stage")
NB_SRC = os.path.join(ROOT, "scripts", "kaggle-film.ipynb")
OUT_DIR = os.path.join(ROOT, "out", "kaggle")
SLUG = "fractal-film-render"
_KID = None  # kernel id completo (username/slug), se fija en main()


def log(msg):
    print("[KAGGLE] " + msg, flush=True)


def registrar(tipo, msg):
    """Registra en BITACORA_VIVA.md (regla 7)."""
    path = os.path.join(ROOT, "BITACORA_VIVA.md")
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
    # Una sola linea: un mensaje de CLI multi-linea (con \\r\\n y barras de progreso)
    # ensucio la bitacora en el run 5 — se colapsan los espacios y se limita el largo.
    msg = " ".join(str(msg).split())[:600]
    line = "- [%s] [%s] %s\n" % (fecha, tipo, msg)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
    log("bitacora: " + msg)


def kaggle_exe():
    cand = os.path.join(os.path.dirname(sys.executable), "kaggle.exe")
    if os.path.exists(cand):
        return cand
    return shutil.which("kaggle") or "kaggle"


def kaggle_username():
    """Username de Kaggle desde credenciales locales — NUNCA imprime secretos.

    Orden (CLI 2.2.5): kaggle.json (legacy) -> credentials.json (OAuth, login
    via scripts/kaggle_login_auto.py) -> env KAGGLE_USERNAME.
    """
    home = os.path.expanduser("~")
    p = os.path.join(home, ".kaggle", "kaggle.json")
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                u = json.load(f).get("username")
                if u:
                    return u
        except Exception:
            pass
    c = os.path.join(home, ".kaggle", "credentials.json")
    if os.path.exists(c):
        try:
            with open(c, encoding="utf-8") as f:
                u = json.load(f).get("username")
                if u:
                    return u
        except Exception:
            pass
    return os.environ.get("KAGGLE_USERNAME")


def have_creds():
    """Cualquiera de las 3 formas de auth del CLI 2.2.5 (verificadas en su fuente):
    OAuth credentials.json, kaggle.json legacy, access_token file o env vars."""
    home = os.path.expanduser("~")
    kdir = os.path.join(home, ".kaggle")
    for name in ("credentials.json", "kaggle.json", "access_token"):
        if os.path.exists(os.path.join(kdir, name)):
            return True
    return bool(os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY")) or bool(
        os.environ.get("KAGGLE_API_TOKEN")
    )


def run(cmd, timeout=None):
    log("$ " + " ".join(cmd))
    # PYTHONUTF8=1: el CLI kaggle (Python) crashea con "charmap codec can't encode
    # character" si la consola Windows toca un unicode raro (pasó en run 5 con \u2819
    # de las barras de progreso al pedir logs). Con UTF-8 no falla.
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT local del comando"
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()


def stage(username):
    if not os.path.exists(NB_SRC):
        raise SystemExit("[KAGGLE] Falta scripts/kaggle-film.ipynb — correr build-kaggle-nb.py primero")
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    shutil.copy(NB_SRC, os.path.join(STAGE, "fractal-film.ipynb"))
    kernel_id = "%s/%s" % (username or "TU_USUARIO", SLUG)
    meta = {
        "id": kernel_id,
        "title": "Fractal Film Render",
        "code_file": "fractal-film.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": "true",
        "enable_gpu": "true",
        "enable_internet": "true",   # git clone + npm install lo necesitan
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    meta_path = os.path.join(STAGE, "kernel-metadata.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    # Validacion post-escritura (regla 6): releer ambos archivos
    with open(meta_path, encoding="utf-8") as f:
        m2 = json.load(f)
    with open(NB_SRC, encoding="utf-8") as f:
        nb = json.load(f)
    log("stage OK: id=%s gpu=%s internet=%s" % (m2["id"], m2["enable_gpu"], m2["enable_internet"]))
    log("notebook %d celdas | metadata JSON valido" % len(nb["cells"]))
    return kernel_id


_MARCAS_RED = ("max retries", "connecttimeouterror", "newconnectionerror",
               "connectionerror", "connectionerror", "readtimeout", "proxyerror",
               "sslerror", "temporary failure in name resolution",
               "failed to establish a new connection", "timed out",
               "getaddrinfo failed", "network is unreachable")

def _es_fallo_de_red(texto):
    """Distingue 'mi PC perdio la red' de 'el kernel fallo' (2026-11-01).
    Leccion aprendida: 'ConnectTimeoutError' contiene la palabra 'error' y
    el bucle viejo lo confundia con un fallo del kernel."""
    t = (texto or "").lower()
    return any(m in t for m in _MARCAS_RED)


def push_and_watch(kernel_id, timeout_min, watch_only=False):
    kaggle = kaggle_exe()
    if watch_only:
        log("MODO OBSERVADOR: sin push (el kernel ya esta corriendo en Kaggle)")
    else:
        # ETAPA 3: reservar intento del límite global antes de publicar
        if not reserve_attempt():
            registrar("error", "kaggle_auto: push bloqueado por límite global de publicaciones "
                               "(ETAPA 3): máximo 3 intentos por ventana móvil de 24 h")
            raise SystemExit("[KAGGLE] límite global de publicaciones agotado")
        rc, out = run([kaggle, "kernels", "push", "-p", STAGE,
                       "--accelerator", "NvidiaTeslaT4", "-t", str(timeout_min * 60)], timeout=900)
        if rc != 0:
            registrar("error", "kaggle kernels push fallo (rc=%d): %s" % (rc, out[-300:]))
            raise SystemExit("[KAGGLE] push fallo:\n" + out)
        registrar("avance", "Push Kaggle OK — kernel %s enviado y ejecutandose con GPU T4" % kernel_id)
    deadline = time.time() + timeout_min * 60 + 600
    fallos_red = 0
    fallos_rl = 0
    while time.time() < deadline:
        rc, st = run([kaggle, "kernels", "status", kernel_id], timeout=120)
        st1 = (st or "").lower()
        # 0) Rate limit de la API de Kaggle (429) — espera larga, NO es fallo del kernel
        if "429" in st1 or "rate limit" in st1 or "too many requests" in st1:
            fallos_rl += 1
            log("aviso: rate-limit de Kaggle API (%d/10) — espera 120 s" % fallos_rl)
            if fallos_rl >= 10:
                registrar("error", "Kaggle API rate-limit persistente; el kernel sigue en Kaggle. "
                          "Reanudar con --watch-only en unos minutos.")
                raise SystemExit("[KAGGLE] rate-limit — reanudar con --watch-only")
            time.sleep(120)
            continue
        fallos_rl = 0
        # 1) ¿Es un fallo de MI red (transitorio) y no del kernel?
        if "kernelworkerstatus" not in st1 and _es_fallo_de_red(st):
            fallos_red += 1
            log("aviso: perdida de red local consultando estado (%d/10) — reintento en 60 s"
                % fallos_red)
            if fallos_red >= 10:
                registrar("error", "10 fallos de red seguidos viglando el kernel (el kernel "
                          "sigue corriendo en Kaggle; reanudar con --watch-only)")
                raise SystemExit("[KAGGLE] red local caida — reanudar con: "
                                 "python scripts/kaggle_auto.py --watch-only")
            time.sleep(60)
            continue
        fallos_red = 0
        # 2) Estados reales del kernel
        if "complete" in st1 or "succeed" in st1:
            log("kernel COMPLETADO")
            return
        # CANCEL_ACKNOWLEDGED / CANCELLED = ESTADO TERMINAL (2026-11-01: el run 4 quedo
        # ahi y el bucle viejo siguio sondeando hasta agotar el timeout sin avisar).
        if "cancel" in st1:
            registrar("error", "Kernel Kaggle CANCELADO (estado: %s). Causa tipica: timeout "
                      "-t del push agotado (render no termino) o cancelacion manual. Ver logs: "
                      "kernels logs." % (st or "").strip())
            raise SystemExit("[KAGGLE] kernel CANCELADO: " + st)
        if "kernelworkerstatus" in st1 and ("error" in st1 or "fail" in st1):
            registrar("error", "Kernel Kaggle fallo: %s" % st[:300])
            raise SystemExit("[KAGGLE] kernel fallo: " + st)
        log("estado: %s — esperando 60 s" % (st or "(sin dato rc=%d)" % rc))
        time.sleep(60)
    registrar("error", "Timeout (%d min) esperando kernel Kaggle" % timeout_min)
    raise SystemExit("[KAGGLE] timeout de espera")


def download():
    os.makedirs(OUT_DIR, exist_ok=True)
    kaggle = kaggle_exe()
    destino = os.path.join(OUT_DIR, "film.mp4")

    def film_ok():
        return os.path.exists(destino) and os.path.getsize(destino) > 1_000_000

    # Reintentos con backoff: Kaggle devuelve 429 (rate limit) si se pide output
    # muy pronto o tras muchas consultas (pasado en runs 4 y 5, 2026-11-01).
    # CLAVE run 5: el CLI descarga el archivo COMPLETO y luego falla con 429 en una
    # llamada de listado posterior -> rc!=0 pero el archivo SI esta en disco. Por eso
    # se comprueba el archivo tras CADA intento antes de declarar fallo.
    out = ""
    for intento in range(1, 7):
        rc, out = run([kaggle, "kernels", "output", _KID,
                       "-p", OUT_DIR, "-o", "--file-pattern", r"film\.mp4$"], timeout=600)
        # Senal directa del CLI: imprime "Output file downloaded to ..." al terminar
        # la bajada. Asi se distingue "descargo y luego 429" (run 5) de "429 antes
        # de descargar" (nunca aceptar un archivo viejo por error).
        descargado = "output file downloaded" in (out or "").lower()
        if rc == 0 or (descargado and film_ok()):
            log("film.mp4 descargado: %.2f MB" % (os.path.getsize(destino) / 1024 / 1024))
            return
        if "429" in (out or "").lower() or "rate limit" in (out or "").lower() or \
           "too many requests" in (out or "").lower():
            espera = 60 * intento
            log("aviso: 429 rate-limit en descarga — reintento %d/6 en %d s" % (intento, espera))
            time.sleep(espera)
            continue
        break
    if film_ok():
        log("film.mp4 descargado (tras reintentos): %.2f MB"
            % (os.path.getsize(destino) / 1024 / 1024))
        return
    registrar("error", "Descarga de output fallo: %s" % (out or ""))
    fetch_logs()
    raise SystemExit("[KAGGLE] output fallo:\n" + (out or ""))


def fetch_logs():
    """Captura los logs del kernel cuando algo falla (diagnostico automatico)."""
    os.makedirs(OUT_DIR, exist_ok=True)
    kaggle = kaggle_exe()
    rc, out = run([kaggle, "kernels", "logs", _KID], timeout=180)
    logs_path = os.path.join(OUT_DIR, "kernel-logs.txt")
    with open(logs_path, "w", encoding="utf-8", errors="replace") as f:
        f.write(out or "")
    tail = (out or "").strip()[-500:]
    registrar("error", "Logs del kernel capturados en out/kaggle/kernel-logs.txt (rc=%d). Tail: %s"
              % (rc, tail))
    return logs_path


def verify():
    p = os.path.join(OUT_DIR, "film.mp4")
    if not os.path.exists(p):
        registrar("error", "film.mp4 NO encontrado tras descarga de output Kaggle")
        fetch_logs()
        raise SystemExit("[KAGGLE] falta " + p)
    sz = os.path.getsize(p)
    if sz < 1_000_000 or sz > 100_000_000:
        registrar("error", "film.mp4 con tamanio sospechoso: %d bytes" % sz)
        raise SystemExit("[KAGGLE] tamanio fuera de rango: %d bytes" % sz)
    log("VERIFICADO: out/kaggle/film.mp4 = %.2f MB" % (sz / 1024 / 1024))
    return sz


def main():
    global _KID
    ap = argparse.ArgumentParser(description="Render autonomo en Kaggle (Ruta A automatica)")
    ap.add_argument("--dry-run", action="store_true",
                    help="solo stagueo + validacion JSON (sin credenciales ni red)")
    ap.add_argument("--timeout-min", type=int, default=480,
                    help="espera maxima del kernel en minutos (default 480 = 8 h; "
                         "cubre el render swangle ~5 h. Con GPU real angle-egl termina mucho antes)")
    ap.add_argument("--watch-only", action="store_true",
                    help="NO hacer push: solo vigilar el kernel que ya esta corriendo en Kaggle "
                         "(reanudar tras una caida de red local)")
    a = ap.parse_args()

    log("ROOT=" + ROOT)
    user = kaggle_username()
    kernel_id = stage(user)
    _KID = kernel_id

    if a.dry_run:
        log("DRY RUN OK — stage validado (notebook + metadata JSON releidos).")
        log("Sin credenciales requeridas. Comando real: python scripts/kaggle_auto.py")
        return

    if not have_creds():
        registrar("verificacion",
                  "kaggle_auto.py sin credenciales: falta ~/.kaggle/credentials.json. "
                  "Solucion: ejecutar scripts/kaggle_login_auto.py (login OAuth autonomo).")
        raise SystemExit("[KAGGLE] Sin credenciales.\n"
                         "  1) Ejecutar: python scripts\\kaggle_login_auto.py  (login OAuth)\n"
                         "     o manual: https://www.kaggle.com/settings -> pestaña API Tokens\n"
                         "     -> Generate New Token -> guardar token en ~/.kaggle/access_token\n"
                         "  2) Reejecutar este script")
    if not user:
        raise SystemExit("[KAGGLE] No pude leer el username de kaggle.json")

    if not a.watch_only:
        registrar("avance", "Render Kaggle AUTONOMO iniciado (kernel %s, GPU T4)" % kernel_id)
    push_and_watch(kernel_id, a.timeout_min, watch_only=a.watch_only)
    download()
    sz = verify()
    registrar("avance", "Render Kaggle COMPLETADO y verificado: out/kaggle/film.mp4 (%.2f MB)" % (sz / 1024 / 1024))
    log("LISTO: " + os.path.join(OUT_DIR, "film.mp4"))


if __name__ == "__main__":
    main()
