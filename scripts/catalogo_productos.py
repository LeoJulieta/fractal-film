"""
CATALOGO DE PRODUCTOS DIGITALES - Plantillas para generar ofertas
================================================================
Define todos los tipos de producto digital que se pueden crear
automaticamente o con minima intervencion humana.

Cada tipo tiene: nombre, que genera, herramientas gratis necesarias,
tiempo estimado de creacion, precio sugerido.

Uso:
    python scripts/catalogo_productos.py --listar
    python scripts/catalogo_productos.py --tipo plantilla-web
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)

CATALOGO = {
    # === CONTENIDO / DIGITAL ===
    "plantilla-web": {
        "nombre": "Plantilla de sitio web",
        "genera": "HTML/CSS/JS listo para personalizar",
        "herramientas": ["HTML", "CSS", "JS (vanilla)"],
        "tiempo": "30-60 min",
        "precio_sugerido": "5-25 USD",
        "canales_venta": ["Gumroad", "Fiverr", "Etsy"],
        "scripts_relacionados": [],
    },
    "plantilla-notion": {
        "nombre": "Plantilla de Notion/Notion-like",
        "genera": "Sistema de organizacion en Markdown/JSON",
        "herramientas": ["Markdown", "JSON"],
        "tiempo": "20-40 min",
        "precio_sugerido": "3-15 USD",
        "canales_venta": ["Gumroad", "Notion Marketplace"],
        "scripts_relacionados": [],
    },
    "pack-graficos": {
        "nombre": "Pack de graficos (banners, thumbnails, redes)",
        "genera": "PNG/SVG listos para usar",
        "herramientas": ["Pillow (Python)", "SVG", "GIMP (opcional)"],
        "tiempo": "1-2 horas",
        "precio_sugerido": "5-20 USD",
        "canales_venta": ["Etsy", "Creative Market", "Fiverr"],
        "scripts_relacionados": [],
    },
    "preset-video": {
        "nombre": "Preset/filtros para video",
        "genera": "LUTs, presets Premiere/DaVinci/FFmpeg",
        "herramientas": ["FFmpeg", "DaVinci Resolve (gratis)"],
        "tiempo": "1-3 horas",
        "precio_sugerido": "5-30 USD",
        "canales_venta": ["Etsy", "Gumroad"],
        "scripts_relacionados": [],
    },
    "pack-audio": {
        "nombre": "Pack de audio (SFX, loops, intros)",
        "genera": "WAV/MP3 listos para usar",
        "herramientas": ["Audacity", "FFmpeg", "TTS (Kokoro)"],
        "tiempo": "1-2 horas",
        "precio_sugerido": "5-20 USD",
        "canales_venta": ["Etsy", "Gumroad", "Fiverr"],
        "scripts_relacionados": [],
    },
    "ebook-guia": {
        "nombre": "Ebook/guia corta (PDF)",
        "genera": "PDF profesional de 10-30 paginas",
        "herramientas": ["Markdown", "Pandoc", "Python (reportlab)"],
        "tiempo": "2-4 horas",
        "precio_sugerido": "5-15 USD",
        "canales_venta": ["Gumroad", "Amazon KDP"],
        "scripts_relacionados": [],
    },

    # === SERVICIOS / FREELANCE ===
    "servicio-edicion": {
        "nombre": "Servicio de edicion de video",
        "genera": "Video editado a partir de material del cliente",
        "herramientas": ["DaVinci Resolve (gratis)", "FFmpeg"],
        "tiempo": "Variable",
        "precio_sugerido": "20-100 USD/video",
        "canales_venta": ["Fiverr", "Upwork"],
        "scripts_relacionados": [],
    },
    "servicio-traduccion": {
        "nombre": "Servicio de traduccion",
        "genera": "Traduccion ES<->EN de documentos/subtitulos",
        "herramientas": ["LLM via router :1100", "Python"],
        "tiempo": "Variable",
        "precio_sugerido": "0.01-0.03 USD/palabra",
        "canales_venta": ["Fiverr", "Upwork", "Gengo"],
        "scripts_relacionados": [],
    },
    "servicio-debugging": {
        "nombre": "Servicio de debugging/code review",
        "genera": "Diagnostico + fix de codigo del cliente",
        "herramientas": ["Python", "LLM via router :1100"],
        "tiempo": "Variable",
        "precio_sugerido": "20-80 USD/bug",
        "canales_venta": ["Fiverr", "Upwork"],
        "scripts_relacionados": [],
    },
    "servicio-automatizacion": {
        "nombre": "Servicio de automatizacion/workflows",
        "genera": "Script/workflow que automatiza tarea del cliente",
        "herramientas": ["Python", "n8n (gratis)", "Make (free tier)"],
        "tiempo": "Variable",
        "precio_sugerido": "30-200 USD/workflow",
        "canales_venta": ["Fiverr", "Upwork"],
        "scripts_relacionados": [],
    },
    "servicio-clipping": {
        "nombre": "Servicio de clipping (shorts/Reels/TikTok)",
        "genera": "Videos cortos de 30-60s a partir de streams/podcasts",
        "herramientas": ["FFmpeg", "DaVinci Resolve"],
        "tiempo": "30-60 min/video",
        "precio_sugerido": "5-25 USD/video",
        "canales_venta": ["Fiverr", "Upwork"],
        "scripts_relacionados": [],
    },

    # === CONTENIDO PARA CANALES ===
    "contenido-youtube": {
        "nombre": "Video completo para YouTube",
        "genera": "Guion + voz (TTS) + video + miniatura",
        "herramientas": ["Kokoro TTS", "FFmpeg", "Remotion", "Pillow"],
        "tiempo": "1-3 horas",
        "precio_sugerido": "Monetizacion directa",
        "canales_venta": ["YouTube"],
        "scripts_relacionados": [],
    },
    "contenido-short": {
        "nombre": "Shorts/Reels/TikToks",
        "genera": "Videos verticales 30-60s",
        "herramientas": ["FFmpeg", "TTS"],
        "tiempo": "15-30 min/video",
        "precio_sugerido": "Monetizacion + trafico",
        "canales_venta": ["YouTube Shorts", "TikTok", "Instagram"],
        "scripts_relacionados": [],
    },
    "contenido-blog-seo": {
        "nombre": "Articulo SEO para blog",
        "genera": "Articulo optimizado 800-2000 palabras",
        "herramientas": ["LLM via router :1100"],
        "tiempo": "20-40 min",
        "precio_sugerido": "10-50 USD/articulo (Fiverr)",
        "canales_venta": ["Fiverr", "blog propio"],
        "scripts_relacionados": [],
    },
}


def listar():
    print("=" * 70)
    print("CATALOGO DE PRODUCTOS DIGITALES")
    print("=" * 70)
    for clave, info in CATALOGO.items():
        print(f"\n[{clave}]")
        print(f"  Nombre:    {info['nombre']}")
        print(f"  Genera:    {info['genera']}")
        print(f"  Herram.:   {', '.join(info['herramientas'])}")
        print(f"  Tiempo:    {info['tiempo']}")
        print(f"  Precio:    {info['precio_sugerido']}")
        print(f"  Canales:   {', '.join(info['canales_venta'])}")
    print(f"\nTOTAL: {len(CATALOGO)} tipos de producto")


def por_tipo(clave):
    if clave not in CATALOGO:
        print(f"[ERROR] Tipo '{clave}' no existe. Usa --listar.")
        return
    info = CATALOGO[clave]
    print(json.dumps(info, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--tipo", type=str)
    a = ap.parse_args()

    if a.tipo:
        por_tipo(a.tipo)
    else:
        listar()


if __name__ == "__main__":
    main()
