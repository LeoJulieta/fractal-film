#!/usr/bin/env python3
"""
browse_framework.py — Marco de automatización sobre la extensión browse (OpenCode).
Aprovecha al máximo: navigate, snapshot, click, fill, press, console, eval, tabs, status.
Sin modificar el código fuente de la extensión; solo construye flujos sobre ella.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Estas funciones se ejecutan dentro de execute() de OpenCode, llamando a tools["browse"][*].
# Se incluyen aquí como referencia y como plantilla para copiar-pegar en scripts de automatización.

BROWSE_OPS = {
    "navigate": "Abrir una URL en una pestaña nueva o existente",
    "snapshot": "Leer el árbol de accesibilidad con refs (ej. e2, e3)",
    "click": "Hacer clic en link, botón, input por ref o selector CSS",
    "fill": "Escribir texto en un campo (input, textarea, contenteditable)",
    "press": "Enviar teclas (Enter, Tab, Escape, etc.)",
    "console_start": "Iniciar captura de logs de consola de una pestaña",
    "console_read": "Leer entradas de consola bufferizadas",
    "eval": "Ejecutar JavaScript arbitrario en la página",
    "tabs": "Abrir, listar, cerrar pestañas",
    "status": "Verificar relay, extensión, navegador conectados",
}

def browse_status_check() -> dict:
    """Verifica que browse esté operativo antes de cualquier flujo."""
    raise NotImplementedError("Llamar tools['browse']['status']() desde execute()")

def browse_safe_snapshot(tab_id: int) -> str:
    """Toma snapshot de una pestaña y retorna el texto del árbol de accesibilidad."""
    raise NotImplementedError("Llamar tools['browse']['snapshot']({'tab': tab_id})")

def browse_find_ref(snapshot_text: str, keyword: str) -> Optional[str]:
    """Busca un ref (ej. 'e12') asociado a una palabra clave en el snapshot."""
    import re
    # Buscar líneas que contengan la keyword y extraer el ref
    for line in snapshot_text.splitlines():
        if keyword.lower() in line.lower():
            m = re.search(r"\[ref=(e\d+)\]", line)
            if m:
                return m.group(1)
    return None

if __name__ == "__main__":
    print("Marco de automatización browse listo. Importar y usar desde execute().")
    print("Operaciones disponibles:", ", ".join(BROWSE_OPS.keys()))
