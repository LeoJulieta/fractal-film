#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
conector_github.py — Subagente 6: Conector GitHub.
Explora repositorios públicos de GitHub relacionados con IA/automatización
y anexa código útil al proyecto. Todo en modo demo, costo $0, sin autenticación.
"""
import json
import urllib.request
import urllib.parse
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
GITHUB_DIR = OUT / "github_anexos"
GITHUB_DIR.mkdir(exist_ok=True, parents=True)


def ejecutar(objeto, root):
    """Busca en GitHub repositorios relevantes al objeto."""
    resultados = {
        "resultado": "analizado",
        "objeto": objeto,
        "repositorios_encontrados": [],
        "codigo_anexado": [],
        "detalle": "",
    }

    # Búsqueda en GitHub API pública (sin autenticación, rate limited pero funcional)
    consulta = urllib.parse.quote(objeto)
    url = f"https://api.github.com/search/repositories?q={consulta}&sort=updated&order=desc&per_page=5"

    try:
        req = urllib.request.Request(
            url,
            headers={"Accept": "application/vnd.github.v3+json", "User-Agent": "fractal-film-bot/1.0"},
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            datos = json.loads(r.read())

        for item in datos.get("items", [])[:5]:
            resultados["repositorios_encontrados"].append({
                "nombre": item["full_name"],
                "descripcion": item.get("description") or "Sin descripción",
                "url": item["html_url"],
                "estrellas": item["stargazers_count"],
                "lenguaje": item.get("language") or "No especificado",
                "actualizado": item["updated_at"],
            })

    except Exception as e:  # noqa: BLE001
        resultados["repositorios_encontrados"].append({
            "nombre": "Error de conexión",
            "descripcion": f"No se pudo consultar GitHub API: {e}",
            "url": "",
            "estrellas": 0,
            "lenguaje": "",
            "actualizado": "",
        })

    # Generar archivo de anexos
    _guardar_anexos(resultados)

    resultados["detalle"] = f"Se encontraron {len(resultados['repositorios_encontrados'])} repositorio(s) de GitHub para '{objeto}'."
    return resultados


def _guardar_anexos(resultados):
    """Guarda los repositorios encontrados en un archivo Markdown."""
    archivo = GITHUB_DIR / f"anexos_{resultados['objeto'].replace(' ', '_')}.md"
    lineas = [f"# Repositorios GitHub Anexionados — {resultados['objeto']}", ""]
    for repo in resultados["repositorios_encontrados"]:
        lineas.append(f"## [{repo['nombre']}]({repo['url']})")
        lineas.append(f"- **Descripción:** {repo['descripcion']}")
        lineas.append(f"- **Estrellas:** {repo['estrellas']} | **Lenguaje:** {repo['lenguaje']}")
        lineas.append(f"- **Actualizado:** {repo['actualizado']}")
        lineas.append("")
    archivo.write_text("\n".join(lineas), encoding="utf-8")
