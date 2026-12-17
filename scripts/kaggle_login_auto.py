#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Login AUTONOMO en Kaggle (OAuth del CLI) — cero clics del usuario.

Flujo (REGLAS.md regla 10 — autonomia creciente):
  1. Intercepta webbrowser.open -> guarda la URL OAuth en archivo temporal
     (no abre el navegador del usuario).
  2. Ejecuta `kaggle auth login` (levanta servidor local 127.0.0.1:8000-9000
     y espera el callback — modo que en Windows siempre esta activo).
  3. El agente abre esa URL en el navegador INTERNO de OpenCode (ya logueado
     en Kaggle), aprueba el consentimiento si aparece, y el redirect a
     localhost completa el intercambio de token SIN intervencion del usuario.
  4. Credenciales guardadas en ~/.kaggle/credentials.json (username + tokens),
     que el CLI y scripts/kaggle_auto.py usan automaticamente.

Uso:
  .venv-kokoro\\Scripts\\python.exe scripts\\kaggle_login_auto.py

Verificado contra: kagglesdk/kaggle_oauth.py (_run_oauth_flow, _can_open_browser
=> True en Windows) y kaggle/api/kaggle_api_extended.py (auth_login_cli).
"""
import os
import sys
import tempfile

URL_FILE = os.path.join(tempfile.gettempdir(), "opencode", "kaggle-oauth.url")
os.makedirs(os.path.dirname(URL_FILE), exist_ok=True)
if os.path.exists(URL_FILE):
    os.remove(URL_FILE)

import webbrowser  # noqa: E402  (importar despues de preparar rutas)


def _capture(url, *args, **kwargs):
    with open(URL_FILE, "w", encoding="utf-8") as fh:
        fh.write(url)
    print("[LOGIN] URL OAuth capturada -> " + URL_FILE, flush=True)
    print("[LOGIN] URL = " + url, flush=True)
    return True


webbrowser.open = _capture  # monkeypatch: no abrir navegador externo

from kaggle.api.kaggle_api_extended import KaggleApi  # noqa: E402

api = KaggleApi()
print("[LOGIN] Iniciando flujo OAuth de Kaggle (servidor local esperando callback)...", flush=True)
api.auth_login_cli()  # imprime "You are now logged in as [username]" al terminar
print("[LOGIN] OK — credenciales en ~/.kaggle/credentials.json", flush=True)
