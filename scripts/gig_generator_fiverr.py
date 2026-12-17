"""
Generador de Gigs para Fiverr — Categoría E
Crea borradores de gigs listos para publicar en Fiverr desde cero.

Servicios de cero capital (no requieren compra de materiales):
  - Prompt engineering personalizado
  - Agente de IA y automatización (n8n / Custom GPT) — MEJOR RATIO 2026:
    demanda Claude Code +938%, n8n +125% (Fiverr Business Trends Index),
    competencia mediana 1-2 reviews (GigScope oct-2026)
  - Investigación de productos para dropshipping
  - Transcripción de audio corto
  - Edición de video corto para redes sociales
  - Escritura de artículos SEO cortos
  - Creación de presentaciones en PowerPoint/Google Slides

Uso:
    python scripts/gig_generator_fiverr.py --servicio prompts --cantidad 3
    python scripts/gig_generator_fiverr.py --listar
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

RESULTS_DIR = Path("out")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

GIGS_FILE = RESULTS_DIR / "gigs_fiverr_generados.json"


def listar_servicios():
    """Lista los servicios disponibles para generar gigs."""
    servicios = {
        "prompts": {
            "nombre": "Prompt Engineering Personalizado",
            "categoria_fiverr": "Escritura y Traducción > Asesoramiento",
            "descripcion_base": "Creo prompts optimizados para ChatGPT, Claude o Midjourney adaptados a tu nicho de negocio. Incluye instrucciones de uso y ejemplos prácticos.",
            "paquetes": {
                "Basico": "3 prompts simples + guía de uso — $5",
                "Estandar": "7 prompts + integración en flujo de trabajo — $15",
                "Premium": "15 prompts + asesoría 30 min por videollamada — $30",
            },
            "tiempo_entrega": "2 días",
            "revisiones_incluidas": 1,
            "palabras_clave": ["prompt engineering", "chatgpt", "ia generativa", "prompt personalizado"],
            "dolor_cliente": "No saben cómo escribir prompts que funcionen bien en IA",
        },
        "agente_ia": {
            "nombre": "Agente de IA y Automatización (n8n / Custom GPT)",
            "categoria_fiverr": "Programación y Tecnología > Agentes de IA (verificar árbol al publicar)",
            "descripcion_base": "Diseño agentes de IA y automatizaciones con n8n/Make para tu negocio: atención al cliente, generación de reportes, publicaciones automáticas. Incluyo un Custom GPT entrenado con tus documentos. Demo antes de pagar.",
            "paquetes": {
                "Basico": "1 Custom GPT entrenado con tus documentos — $10",
                "Estandar": "1 automatización n8n (hasta 5 pasos) — $35",
                "Premium": "Agente IA completo + 3 automatizaciones + soporte 14 días — $75",
            },
            "tiempo_entrega": "3 días",
            "revisiones_incluidas": 2,
            "palabras_clave": ["custom gpt", "ai agent", "n8n automation", "automatizacion ia"],
            "dolor_cliente": "Pierden horas en tareas repetitivas que una IA podría hacer sola",
        },
        "investigacion_productos": {
            "nombre": "Investigación de Productos para Tienda Online",
            "categoria_fiverr": "Negocios > Investigación de mercado",
            "descripcion_base": "Busco productos tendencia, analizo competencia y te entrego una lista con proveedores potenciales y márgenes estimados.",
            "paquetes": {
                "Basico": "5 productos investigados — $5",
                "Estandar": "10 productos + análisis de margen — $15",
                "Premium": "20 productos + contacto con 3 proveedores — $30",
            },
            "tiempo_entrega": "3 días",
            "revisiones_incluidas": 1,
            "palabras_clave": ["investigacion productos", "dropshipping", "amazon fba", "shopify"],
            "dolor_cliente": "No saben qué productos vender sin perder dinero en inventario",
        },
        "transcripcion_audio": {
            "nombre": "Transcripción de Audio Corto",
            "categoria_fiverr": "Escritura y Traducción > Transcripción",
            "descripcion_base": "Transcribo archivos de audio o video de hasta 30 minutos con timestamps y identificación de hablantes.",
            "paquetes": {
                "Basico": "10 minutos de audio — $5",
                "Estandar": "20 minutos + timestamps — $10",
                "Premium": "30 minutos + identificación de hablantes — $20",
            },
            "tiempo_entrega": "24 horas",
            "revisiones_incluidas": 2,
            "palabras_clave": ["transcripcion", "audio a texto", "subtitulos", "entrevista"],
            "dolor_cliente": "Necesitan texto de sus grabaciones pero no tienen tiempo para transcribir",
        },
        "edicion_video_corto": {
            "nombre": "Edición de Video Corto para Redes Sociales",
            "categoria_fiverr": "Video y Animación > Video de redes sociales",
            "descripcion_base": "Edito tu material bruto en videos de 15-60 segundos para TikTok, Reels o Shorts con texto, música y transiciones.",
            "paquetes": {
                "Basico": "1 video de 15s con texto — $5",
                "Estandar": "2 videos de 30s + música — $15",
                "Premium": "3 videos de 60s + voz en off — $30",
            },
            "tiempo_entrega": "3 días",
            "revisiones_incluidas": 2,
            "palabras_clave": ["tiktok", "reels", "youtube shorts", "edicion video"],
            "dolor_cliente": "Tienen el video grabado pero no saben editarlo para redes sociales",
        },
        "articulo_seo": {
            "nombre": "Artículo SEO para Blog",
            "categoria_fiverr": "Escritura y Traducción > Artículos y entradas de blog",
            "descripcion_base": "Escribo artículos optimizados para SEO de 500-1000 palabras sobre cualquier nicho, con palabras clave y estructura H1-H3.",
            "paquetes": {
                "Basico": "500 palabras + 1 palabra clave — $10",
                "Estandar": "800 palabras + 3 palabras clave — $20",
                "Premium": "1200 palabras + 5 palabras clave + meta descripción — $35",
            },
            "tiempo_entrega": "3 días",
            "revisiones_incluidas": 2,
            "palabras_clave": ["redaccion seo", "articulo blog", "copywriting", "contenido web"],
            "dolor_cliente": "Necesitan contenido para su blog pero no escriben bien o no tienen tiempo",
        },
    }
    return servicios


def generar_gig(servicio_id: str, personalizacion: str = ""):
    """Genera un gig completo listo para copiar y pegar en Fiverr."""
    servicios = listar_servicios()
    if servicio_id not in servicios:
        print(f"[ERROR] Servicio '{servicio_id}' no disponible.")
        print(f"Servicios disponibles: {', '.join(servicios.keys())}")
        return None

    s = servicios[servicio_id]
    titulo = s["nombre"] + (f" — {personalizacion}" if personalizacion else "")

    gig = {
        "id": servicio_id,
        "titulo": titulo,
        "categoria_fiverr": s["categoria_fiverr"],
        "descripcion": s["descripcion_base"] + (f" {personalizacion}" if personalizacion else ""),
        "paquetes": s["paquetes"],
        "tiempo_entrega": s["tiempo_entrega"],
        "revisiones_incluidas": s["revisiones_incluidas"],
        "palabras_clave": s["palabras_clave"],
        "dolor_cliente": s["dolor_cliente"],
        "fecha_generacion": datetime.now(timezone.utc).isoformat(),
        "instrucciones_publicacion": [
            "1. Ve a fiverr.com e inicia sesión como vendedor.",
            "2. Haz clic en 'Crear un Gig'.",
            "3. Copia el título, descripción y paquetes de este documento.",
            "4. Sube imágenes de ejemplo (puedes usar Canva gratis para hacer mockups).",
            "5. Publica y espera el primer pedido.",
            "6. Cuando entregues, pide al cliente una reseña de 5 estrellas.",
        ],
    }

    # Guardar gig
    gigs_existentes = []
    if GIGS_FILE.exists():
        with open(GIGS_FILE, "r", encoding="utf-8") as f:
            gigs_existentes = json.load(f)
    gigs_existentes.append(gig)
    with open(GIGS_FILE, "w", encoding="utf-8") as f:
        json.dump(gigs_existentes, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print(f"GIG GENERADO: {titulo}")
    print("=" * 60)
    print(f"Categoría: {s['categoria_fiverr']}")
    print(f"Descripción: {s['descripcion_base']}")
    print("\nPaquetes:")
    for nombre, detalle in s["paquetes"].items():
        print(f"  {nombre}: {detalle}")
    print(f"\nTiempo de entrega: {s['tiempo_entrega']}")
    print(f"Revisiones incluidas: {s['revisiones_incluidas']}")
    print(f"\nPalabras clave: {', '.join(s['palabras_clave'])}")
    print(f"\nDolor del cliente: {s['dolor_cliente']}")
    print("\nInstrucciones para publicar en Fiverr:")
    for instruccion in gig["instrucciones_publicacion"]:
        print(f"  {instruccion}")
    print(f"\n[OK] Gig guardado en: {GIGS_FILE}")
    return gig


def main():
    parser = argparse.ArgumentParser(description="Generador de gigs para Fiverr")
    parser.add_argument("--listar", action="store_true", help="Lista servicios disponibles")
    parser.add_argument("--servicio", type=str, help="ID del servicio a generar")
    parser.add_argument("--personalizar", type=str, default="", help="Personalización del título")
    args = parser.parse_args()

    if args.listar:
        servicios = listar_servicios()
        print("\nServicios disponibles para generar gigs:")
        for sid, s in servicios.items():
            print(f"  {sid}: {s['nombre']} — {s['categoria_fiverr']}")
    elif args.servicio:
        generar_gig(args.servicio, args.personalizar)
    else:
        print("Usa --listar para ver servicios o --servicio <id> para generar un gig.")


if __name__ == "__main__":
    main()