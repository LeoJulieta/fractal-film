#!/usr/bin/env python3
"""
data_extraction.py — Extracción de datos estructurados de páginas web usando browse.
Extrae: tablas, listas, enlaces, texto de elementos específicos.
"""
from __future__ import annotations

EXTRACTION_OPS = [
    "navigate", "snapshot", "eval", "tabs", "status",
]

def build_extraction_flow(url: str, selector: str) -> list:
    """Construye flujo para extraer datos de una página."""
    flow = [
        {"op": "navigate", "url": url},
        {"op": "snapshot", "tab": None},
        {"op": "eval", "expression": f"Array.from(document.querySelectorAll('{selector}')).map(e=>e.innerText)"},
        {"op": "snapshot", "tab": None},
    ]
    return flow

if __name__ == "__main__":
    print("Script de extracción de datos listo.")
    print("Operaciones:", ", ".join(EXTRACTION_OPS))
