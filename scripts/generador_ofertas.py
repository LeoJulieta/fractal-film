"""
GENERADOR DE OFERTAS - Crea ofertas completas listas para publicar
==================================================================
Toma un dolor y genera:
  1. Copy de venta (headline, subheadline, bullets, CTA)
  2. Landing page HTML simple
  3. Descripcion para Fiverr/Gumroad/Etsy
  4. Precios sugeridos (3 tiers)
  5. Tags/keywords para SEO

Uso:
    python scripts/generador_ofertas.py --dolor "no tengo tiempo para editar videos"
    python scripts/generador_ofertas.py --dolor "..." --plataforma fiverr
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "ofertas"
OUT.mkdir(parents=True, exist_ok=True)

# Templates de copy por tipo de dolor
TEMPLATES = {
    "edicion": {
        "headline": "Dejo tus videos listos para publicar en {tiempo}",
        "subheadline": "Edicion profesional sin que gastes horas aprendiendo software complicado",
        "bullets": [
            "Cortes, transiciones y ritmo profesional",
            "Color correction y audio limpio",
            "Formato optimizado para YouTube, TikTok o Instagram",
            "Revisiones incluidas hasta que quede perfecto",
        ],
        "cta": "Enviar material ahora",
        "fiverr_title": "I will edit your video professionally in {tiempo}",
        "gumroad_desc": "Servicio de edicion de video rapido y profesional.",
    },
    "traduccion": {
        "headline": "Traduzco tu contenido sin perder el sentido original",
        "subheadline": "ES <-> EN con contexto cultural, no solo palabras cambiadas",
        "bullets": [
            "Traduccion natural, no literal",
            "Subtitulos, documentos o scripts",
            "Entrega rapida con revision incluida",
            "Especializado en contenido digital/tecnico",
        ],
        "cta": "Enviar texto a traducir",
        "fiverr_title": "I will translate your content naturally Spanish English",
        "gumroad_desc": "Traduccion profesional ES-EN con contexto cultural.",
    },
    "automatizacion": {
        "headline": "Automatizo la tarea que te esta quitando horas cada semana",
        "subheadline": "Workflow a medida para que dejes de hacer trabajo repetitivo a mano",
        "bullets": [
            "Diagnostico gratuito de tu proceso actual",
            "Script o workflow listo para usar",
            "Documentacion y soporte post-entrega",
            "Compatible con tus herramientas actuales",
        ],
        "cta": "Contame que necesitas automatizar",
        "fiverr_title": "I will automate your workflow with python or n8n",
        "gumroad_desc": "Automatizacion a medida para pequenos negocios.",
    },
    "debugging": {
        "headline": "Encuentro y arreglo el bug que te esta frenando",
        "subheadline": "Diagnostico claro + fix explicado, sin misterios",
        "bullets": [
            "Revision completa del codigo",
            "Explicacion de que fallaba y por que",
            "Fix funcional + sugerencias de mejora",
            "Garantia: si el bug persiste, reintento gratis",
        ],
        "cta": "Enviar codigo con el problema",
        "fiverr_title": "I will debug and fix your code with explanation",
        "gumroad_desc": "Servicio de debugging con explicacion clara.",
    },
    "clipping": {
        "headline": "Convierto tus streams en shorts que viralizan",
        "subheadline": "Clips de 30-60s con los mejores momentos, listos para publicar",
        "bullets": [
            "Identificacion automatica de momentos clave",
            "Formato vertical optimizado para Shorts/Reels/TikTok",
            "Subtitulos incluidos",
            "Entrega en 24-48h",
        ],
        "cta": "Enviar link del stream",
        "fiverr_title": "I will clip your stream into viral shorts",
        "gumroad_desc": "Servicio de clipping para streamers y podcasters.",
    },
    "contenido": {
        "headline": "Creo contenido que tu audiencia quiere ver",
        "subheadline": "Guion, voz y video listos para publicar sin que aparezcas",
        "bullets": [
            "Guion optimizado para retencion",
            "Voz natural con TTS de alta calidad",
            "Video con imagenes/texto sincronizado",
            "Miniatura profesional incluida",
        ],
        "cta": "Pedir primer video de prueba",
        "fiverr_title": "I will create a full youtube video with voiceover",
        "gumroad_desc": "Videos completos con guion, voz y edicion.",
    },
    "graficos": {
        "headline": "Tu marca se ve profesional desde el primer dia",
        "subheadline": "Banners, thumbnails y graficos listos para usar",
        "bullets": [
            "Diseno moderno y limpio",
            "Formatos para todas las redes",
            "Archivo editable incluido",
            "Revisiones hasta aprobar",
        ],
        "cta": "Pedir diseno de prueba",
        "fiverr_title": "I will design banners and thumbnails for your brand",
        "gumroad_desc": "Packs de graficos profesionales para redes.",
    },
    "guia": {
        "headline": "Aprende en {tiempo} lo que otros te cobran {precio}",
        "subheadline": "Guia practica paso a paso, sin relleno ni teoria inutil",
        "bullets": [
            "Pasos claros con ejemplos reales",
            "Plantillas y recursos descargables",
            "Acceso inmediato tras la compra",
            "Actualizaciones gratis",
        ],
        "cta": "Descargar ahora",
        "fiverr_title": "I will create a comprehensive guide ebook for you",
        "gumroad_desc": "Guia practica paso a paso.",
    },
}


def detectar_categoria(dolor: str) -> str:
    d = dolor.lower()
    if any(w in d for w in ("factura", "cobranz", "impaga", "cobrar", "pago",
                            "scope creep", "propuesta", "conects", "cliente",
                            "follow-up", "captacion", "estafa", "comision")):
        return "guia"
    if any(w in d for w in ("edit", "video", "cortar", "cut")):
        return "edicion"
    if any(w in d for w in ("traduc", "translate", "subtitul")):
        return "traduccion"
    if any(w in d for w in ("automatiz", "workflow", "repetit", "manual")):
        return "automatizacion"
    if any(w in d for w in ("bug", "error", "debug", "codigo roto", "code",
                            "lento", "deploy", "desplegar", "no-code")):
        return "debugging"
    if any(w in d for w in ("clip", "short", "stream", "twitch")):
        return "clipping"
    if any(w in d for w in ("contenido", "youtube", "guion", "voz",
                            "titulo", "miniatura", "thumbnail")):
        return "contenido"
    if any(w in d for w in ("grafic", "banner", "diseñ", "disen")):
        return "graficos"
    if any(w in d for w in ("guia", "ebook", "aprender", "curso", "tutorial")):
        return "guia"
    return "guia"  # fallback general


def generar_oferta(dolor: str, plataforma: str = "general"):
    cat = detectar_categoria(dolor)
    t = TEMPLATES[cat]

    oferta = {
        "dolor": dolor,
        "categoria": cat,
        "plataforma": plataforma,
        "fecha": datetime.now(timezone.utc).isoformat(),
        "copy": {
            "headline": t["headline"].replace("{tiempo}", "48h").replace("{precio}", "$200"),
            "subheadline": t["subheadline"],
            "bullets": t["bullets"],
            "cta": t["cta"],
        },
        "listado": {
            "fiverr": t["fiverr_title"].replace("{tiempo}", "48 hours"),
            "gumroad": t["gumroad_desc"],
        },
        "precios": {
            "basico": {"precio": 10, "descripcion": "Entrega base"},
            "estandar": {"precio": 25, "descripcion": "Entrega + revisiones"},
            "premium": {"precio": 50, "descripcion": "Entrega rapida + soporte 30 dias"},
        },
        "keywords": [
            cat, "servicio", "digital", "freelance", "rapido", "profesional",
            "calidad", "entrega", "barato", "personalizado",
        ],
    }
    return oferta


def generar_landing(oferta: dict) -> str:
    """Genera una landing page HTML simple para la oferta."""
    c = oferta["copy"]
    bullets_html = "\n".join(
        f'            <li>{b}</li>' for b in c["bullets"]
    )
    precios = oferta["precios"]
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{c['headline']}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', sans-serif; background: #0a0a0a; color: #fff; }}
        .hero {{ min-height: 60vh; display: flex; align-items: center; justify-content: center; text-align: center; padding: 2rem; }}
        .hero h1 {{ font-size: 2.5rem; margin-bottom: 1rem; }}
        .hero p {{ font-size: 1.2rem; color: #aaa; margin-bottom: 2rem; }}
        .btn {{ background: #0066ff; color: #fff; padding: 14px 36px; border-radius: 8px; text-decoration: none; font-weight: bold; font-size: 1.1rem; }}
        .btn:hover {{ background: #0052cc; }}
        .features {{ max-width: 600px; margin: 0 auto; padding: 2rem; }}
        .features li {{ list-style: none; padding: 0.5rem 0; color: #ccc; }}
        .features li::before {{ content: "✓ "; color: #0066ff; }}
        .pricing {{ display: flex; justify-content: center; gap: 2rem; padding: 3rem 2rem; flex-wrap: wrap; }}
        .card {{ background: #111; border: 1px solid #333; border-radius: 12px; padding: 2rem; width: 250px; text-align: center; }}
        .card h3 {{ margin-bottom: 0.5rem; }}
        .card .price {{ font-size: 2rem; color: #0066ff; margin: 1rem 0; }}
        .card p {{ color: #888; font-size: 0.9rem; }}
        footer {{ text-align: center; padding: 2rem; color: #555; }}
    </style>
</head>
<body>
    <section class="hero">
        <div>
            <h1>{c['headline']}</h1>
            <p>{c['subheadline']}</p>
            <a href="#precios" class="btn">{c['cta']}</a>
        </div>
    </section>
    <ul class="features">
{bullets_html}
    </ul>
    <section class="pricing" id="precios">
        <div class="card">
            <h3>Basico</h3>
            <div class="price">${precios['basico']['precio']}</div>
            <p>{precios['basico']['descripcion']}</p>
        </div>
        <div class="card">
            <h3>Estandar</h3>
            <div class="price">${precios['estandar']['precio']}</div>
            <p>{precios['estandar']['descripcion']}</p>
        </div>
        <div class="card">
            <h3>Premium</h3>
            <div class="price">${precios['premium']['precio']}</div>
            <p>{precios['premium']['descripcion']}</p>
        </div>
    </section>
    <footer>Oferta generada automaticamente - {datetime.now().strftime('%Y-%m-%d')}</footer>
</body>
</html>"""


def main():
    ap = argparse.ArgumentParser(description="Generador de ofertas completas")
    ap.add_argument("--dolor", type=str, required=True)
    ap.add_argument("--plataforma", type=str, default="general",
                    choices=["general", "fiverr", "gumroad", "etsy"])
    a = ap.parse_args()

    oferta = generar_oferta(a.dolor, a.plataforma)

    # Guardar oferta
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    nombre_safe = "".join(c if c.isalnum() else "_" for c in a.dolor[:30])
    oferta_dir = OUT / f"{oferta['categoria']}_{nombre_safe}_{ts}"
    oferta_dir.mkdir(parents=True, exist_ok=True)

    # JSON
    json_file = oferta_dir / "oferta.json"
    json_file.write_text(json.dumps(oferta, indent=2, ensure_ascii=False), encoding="utf-8")

    # Landing HTML
    landing = generar_landing(oferta)
    html_file = oferta_dir / "landing.html"
    html_file.write_text(landing, encoding="utf-8")

    # Listado Fiverr/Gumroad
    listado_file = oferta_dir / "listado.txt"
    listado = f"""TITULO FIVERR:
{oferta['listado']['fiverr']}

DESCRIPCION GUMROAD:
{oferta['listado']['gumroad']}

KEYWORDS:
{', '.join(oferta['keywords'])}

PRECIOS:
  Basico:   ${oferta['precios']['basico']['precio']} - {oferta['precios']['basico']['descripcion']}
  Estandar: ${oferta['precios']['estandar']['precio']} - {oferta['precios']['estandar']['descripcion']}
  Premium:  ${oferta['precios']['premium']['precio']} - {oferta['precios']['premium']['descripcion']}
"""
    listado_file.write_text(listado, encoding="utf-8")

    # Imprimir resumen
    print("=" * 60)
    print("OFERTA GENERADA")
    print("=" * 60)
    print(f"  Dolor:     {a.dolor}")
    print(f"  Categoria: {oferta['categoria']}")
    print(f"  Headline:  {oferta['copy']['headline']}")
    print(f"  Bullets:   {len(oferta['copy']['bullets'])} puntos")
    print(f"  Precios:   ${oferta['precios']['basico']['precio']} / ${oferta['precios']['estandar']['precio']} / ${oferta['precios']['premium']['precio']}")
    print(f"\n  Archivos:")
    print(f"    - {json_file}")
    print(f"    - {html_file}")
    print(f"    - {listado_file}")


if __name__ == "__main__":
    main()
