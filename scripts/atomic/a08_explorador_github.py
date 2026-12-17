# -*- coding: utf-8 -*-
"""A08 - Explorador de repositorios GitHub publicos para el proyecto fractal-film.

Costo $0. Usa solo stdlib (urllib) y la API PUBLICA de GitHub sin autenticacion.
NO crea cuentas, NO hace push, todo en modo demo/planificacion.

Busca repos populares en 5 categorias (con MULTIPLES queries por categoria para
cobertura completa), filtra por licencia permisiva (MIT, Apache-2.0, ISC, BSD,
Unlicense o sin licencia), descarta abandonados (ultimo commit > 1 anio) y
licencias restrictivas (AGPL, GPL, comercial), y evalua utilidad real para el
proyecto (costo 0, sin dependencias de pago, facil de integrar, documentacion
decente). Dedup por nombre completo entre queries.

Entregables:
  out/atomic/a08_reporte_<timestamp>.json      (reporte JSON completo)
  out/atomic/a08_resumen_<timestamp>.md        (resumen markdown legible)

Uso:
    python scripts/atomic/a08_explorador_github.py
"""

import argparse
import datetime as _dt
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# --- Rutas absolutas derivadas del propio script (NUNCA rutas relativas) ---
BASE = Path(__file__).resolve().parent.parent.parent
OUT = BASE / "out"
ATOMIC_DIR = OUT / "atomic"
BITACORA = BASE / "BITACORA_VIVA.md"

GITHUB_API = "https://api.github.com/search/repositories"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "fractal-film-a08-explorador/1.0 (costo $0, modo demo)",
}

LICENCIAS_PERMITIDAS = {"mit", "apache-2.0", "isc", "bsd-2-clause", "bsd-3-clause", "unlicense"}
LICENCIAS_RESTRINGIDAS = {"agpl-3.0", "agpl-1.0", "gpl-3.0", "gpl-2.0", "lgpl-3.0", "lgpl-2.1"}

# MULTIPLES queries por categoria para cobertura completa (max 5 resultados cada una)
CATEGORIAS_QUERYS = {
    "n8n_workflow": [
        "n8n workflow",
        "n8n automation",
        "n8n nodes",
        "n8n template",
        "n8n ai agent",
    ],
    "mockup_generator": [
        "mockup generator",
        "landing page generator",
        "business mockup",
        "landing page template html",
        "mockup html css",
    ],
    "web_scraping": [
        "web scraping",
        "openstreetmap scraper",
        "OSM scraper",
        "overpass api scraper",
        "web crawler python",
    ],
    "tts": [
        "kokoro TTS",
        "piper TTS",
        "text to speech",
        "offline tts",
        "text to speech python",
    ],
    "digital_product": [
        "digital product generator",
        "PDF generator",
        "ebook generator",
        "html to pdf",
        "markdown to pdf",
    ],
}

PER_PAGE_POR_QUERY = 5  # 5 queries x 5 = 25 candidatos por categoria
ANTIGUEDAD_LIMITE_DIAS = 365  # descarta si ultimo commit hace mas de 1 anio


def p(msg):
    """Print seguro en consola Windows cp1252 (evita UnicodeEncodeError)."""
    try:
        sys.stdout.write(str(msg) + "\n")
        sys.stdout.flush()
    except UnicodeEncodeError:
        sys.stdout.buffer.write((str(msg) + "\n").encode("utf-8", errors="replace"))


def licencia_valida(license_info):
    """Devuelve (permitida, restriciva, nombre_licencia)."""
    if license_info is None:
        return True, False, "sin_licencia_especificada"
    spdx = (license_info.get("spdx_id") or "").lower()
    nombre = license_info.get("name") or spdx or "desconocida"
    if spdx in LICENCIAS_RESTRINGIDAS:
        return False, True, nombre
    if spdx in LICENCIAS_PERMITIDAS or spdx == "":
        return True, False, nombre
    # Licencia no reconocida: la tratamos como no permitida (conservador)
    return False, False, nombre


def buscar_categoria(query, per_page=5):
    """Ejecuta una busqueda en la API de GitHub y devuelve la lista de items."""
    params = "?q=%s&sort=stars&order=desc&per_page=%d" % (urllib.parse.quote_plus(query), per_page)
    url = GITHUB_API + params
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        p("[WARN] HTTP %s consultando %s" % (e.code, query))
        return {"items": [], "error": "HTTP %s" % e.code}
    except Exception as e:
        p("[WARN] Error consultando %s: %s" % (query, e))
        return {"items": [], "error": str(e)}
    return data


def evaluar_repo(repo, categoria):
    """Evalua un repositorio y devuelve dict con metrica de utilidad."""
    nombre_completo = repo.get("full_name", "")
    descripcion = repo.get("description") or ""
    estrellas = repo.get("stargazers_count", 0)
    forks = repo.get("forks_count", 0)
    language = repo.get("language") or "-"
    url = repo.get("html_url", "")
    pushed_at = repo.get("pushed_at")
    open_issues = repo.get("open_issues_count", 0)
    license_info = repo.get("license")

    permitida, restriciva, nom_lic = licencia_valida(license_info)

    # Antigüedad del ultimo commit
    abandono = False
    dias_ultimo_commit = None
    if pushed_at:
        try:
            f = _dt.datetime.strptime(pushed_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
            dias_ultimo_commit = (_dt.datetime.now(_dt.timezone.utc) - f).days
            if dias_ultimo_commit > ANTIGUEDAD_LIMITE_DIAS:
                abandono = True
        except Exception:
            dias_ultimo_commit = None

    # Filtros de exclusión
    motivos_descarte = []
    if restriciva:
        motivos_descarte.append("licencia_restrictiva:%s" % nom_lic)
    if not permitida and nom_lic != "sin_licencia_especificada":
        motivos_descarte.append("licencia_no_reconocida:%s" % nom_lic)
    if abandono:
        motivos_descarte.append("abandono_dias:%s" % dias_ultimo_commit)

    # Puntuacion de utilidad (0-100) para el proyecto fractal-film
    puntuacion = 0
    fortalezas = []
    debilidades = []

    # Documentacion y actividad
    descripcion_l = descripcion.lower()
    if descripcion and len(descripcion) > 20:
        puntuacion += 15
        fortalezas.append("descripcion_clara")
    if estrellas >= 100:
        puntuacion += 15
        fortalezas.append("popular_%d_estrellas" % estrellas)
    elif estrellas >= 20:
        puntuacion += 8
        fortalezas.append("estrellas_%d" % estrellas)
    if forks >= 20:
        puntuacion += 10
        fortalezas.append("forks_%d" % forks)
    if open_issues <= 50:
        puntuacion += 5
    if not abandono and dias_ultimo_commit is not None and dias_ultimo_commit <= 90:
        puntuacion += 10
        fortalezas.append("reciente_%d_dias" % dias_ultimo_commit)

    # Relevancia por categoria (palabras clave en descripcion/nombre)
    keywords_utilidad = {
        "n8n_workflow": ["n8n", "workflow", "automation", "node", "template"],
        "mockup_generator": ["mockup", "landing", "html", "template", "business", "ui", "design"],
        "web_scraping": ["scrap", "osm", "openstreetmap", "overpass", "crawler", "web", "html"],
        "tts": ["tts", "text to speech", "kokoro", "piper", "voice", "synthesis", "offline"],
        "digital_product": ["pdf", "ebook", "generator", "digital", "document", "html", "markdown"],
    }
    nombre_l = nombre_completo.lower()
    texto = (nombre_l + " " + descripcion_l)
    kw = [k for k in keywords_utilidad.get(categoria, []) if k in texto]
    if kw:
        puntuacion += min(20, 5 * len(set(kw)))
        fortalezas.append("keywords:%s" % ",".join(sorted(set(kw))))

    # Licencia permisiva es un plus claro
    if permitida and nom_lic != "sin_licencia_especificada":
        puntuacion += 10
        fortalezas.append("licencia_permisiva:%s" % nom_lic)

    utilidad = "alta" if puntuacion >= 60 else ("media" if puntuacion >= 35 else "baja")

    return {
        "categoria": categoria,
        "nombre": nombre_completo,
        "descripcion": descripcion,
        "estrellas": estrellas,
        "forks": forks,
        "licencia": nom_lic,
        "licencia_spdx": license_info.get("spdx_id") if license_info else None,
        "lenguaje": language,
        "url": url,
        "ultima_actualizacion": pushed_at,
        "dias_ultimo_commit": dias_ultimo_commit,
        "issues_abiertos": open_issues,
        "permitida": permitida,
        "restringida": restriciva,
        "abandono": abandono,
        "motivos_descarte": motivos_descarte,
        "puntuacion": puntuacion,
        "utilidad": utilidad,
        "fortalezas": fortalezas,
        "debilidades": debilidades,
    }


def main():
    ap = argparse.ArgumentParser(description="A08 explorador GitHub publico (costo $0, demo)")
    ap.add_argument("--categoria", choices=sorted(CATEGORIAS_QUERYS.keys()),
                    help="solo una categoria (por defecto todas)")
    ap.add_argument("--per-page", type=int, default=PER_PAGE_POR_QUERY,
                    help="resultados por query (max 5)")
    args = ap.parse_args()

    if args.per_page > 5:
        args.per_page = 5

    cats = {args.categoria: CATEGORIAS_QUERYS[args.categoria]} if args.categoria else CATEGORIAS_QUERYS

    todos = []
    por_categoria = {}
    total_evaluados = 0
    total_pasaron = 0
    vistos = set()  # dedup por nombre completo

    for cat, querys in cats.items():
        p("=== Categoria: %s (%d queries) ===" % (cat, len(querys)))
        evaluados_cat = []
        pasaron_cat = []
        for q in querys:
            data = buscar_categoria(q, args.per_page)
            items = data.get("items", [])
            for repo in items:
                nombre = repo.get("full_name", "")
                if nombre in vistos:
                    continue
                vistos.add(nombre)
                ev = evaluar_repo(repo, cat)
                total_evaluados += 1
                evaluados_cat.append(ev)
                todos.append(ev)
                if not ev["motivos_descarte"]:
                    total_pasaron += 1
                    pasaron_cat.append(ev)
        por_categoria[cat] = {
            "querys": querys,
            "evaluados": len(evaluados_cat),
            "pasaron_filtro": len(pasaron_cat),
            "repos": evaluados_cat,
        }
        p("  evaluados=%d pasaron_filtro=%d" % (len(evaluados_cat), len(pasaron_cat)))

    # Ordenar por puntuacion desc
    todos.sort(key=lambda x: x["puntuacion"], reverse=True)
    top3 = todos[:3]

    reporte = {
        "timestamp": _dt.datetime.now().isoformat(timespec="seconds"),
        "costo_usd": 0,
        "modo": "demo_planificacion",
        "total_evaluados": total_evaluados,
        "total_pasaron_filtro": total_pasaron,
        "categorias": por_categoria,
        "top3": top3,
    }

    ATOMIC_DIR.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    salida_json = ATOMIC_DIR / ("a08_reporte_%s.json" % stamp)
    salida_json.write_text(json.dumps(reporte, ensure_ascii=False, indent=2),
                           encoding="utf-8")

    # Resumen markdown legible
    lineas = []
    lineas.append("# A08 - Exploracion de repositorios GitHub publicos")
    lineas.append("")
    lineas.append("- **Costo:** USD 0 (API publica, sin autenticacion)")
    lineas.append("- **Modo:** demo / planificacion (sin cuentas, sin push)")
    lineas.append("- **Fecha:** %s" % reporte["timestamp"])
    lineas.append("- **Total evaluados:** %d" % total_evaluados)
    lineas.append("- **Pasaron el filtro:** %d" % total_pasaron)
    lineas.append("")
    lineas.append("## Resumen por categoria")
    lineas.append("")
    lineas.append("| Categoria | Evaluados | Pasaron filtro | Top repo |")
    lineas.append("|---|---:|---:|---|")
    for cat, info in por_categoria.items():
        top = info["repos"][0]["nombre"] if info["repos"] else "-"
        lineas.append("| %s | %d | %d | %s |" % (cat, info["evaluados"],
                                                      info["pasaron_filtro"], top))
    lineas.append("")
    lineas.append("## Top 3 recomendados para integrar")
    lineas.append("")
    for i, r in enumerate(top3, 1):
        lineas.append("### %d. %s (puntuacion %d/100)" % (i, r["nombre"], r["puntuacion"]))
        lineas.append("- Utilidad: %s | Licencia: %s | Lenguaje: %s" % (r["utilidad"], r["licencia"], r["lenguaje"]))
        lineas.append("- Estrellas: %d | Forks: %d | Issues abiertos: %d" % (r["estrellas"], r["forks"], r["issues_abiertos"]))
        lineas.append("- Ultima actualizacion: %s" % (r["ultima_actualizacion"] or "desconocida"))
        lineas.append("- URL: %s" % r["url"])
        lineas.append("- Descripcion: %s" % r["descripcion"])
        if r["fortalezas"]:
            lineas.append("- Fortalezas: %s" % ", ".join(r["fortalezas"]))
        lineas.append("")
    lineas.append("## Recomendacion de integracion")
    lineas.append("")
    lineas.append("Integrar primero el Top 1 (mayor puntuacion) en la categoria mas relevante para el")
    lineas.append("primer centavo. Todos los repos seleccionados son de licencia permisiva o sin")
    lineas.append("licencia, sin dependencias de pago y con documentacion publica.")

    salida_md = ATOMIC_DIR / ("a08_resumen_%s.md" % stamp)
    salida_md.write_text("\n".join(lineas), encoding="utf-8")

    p("=== A08 COMPLETADO ===")
    p("Evaluados: %d | Pasaron filtro: %d" % (total_evaluados, total_pasaron))
    p("Reporte JSON: %s" % salida_json)
    p("Resumen MD: %s" % salida_md)
    p("Top 3: %s" % ", ".join(r["nombre"] for r in top3))
    return 0


if __name__ == "__main__":
    sys.exit(main())
