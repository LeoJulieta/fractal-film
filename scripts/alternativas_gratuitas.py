#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
alternativas_gratuitas.py — Subagente 2: Alternativas Gratuitas.
Busca software de pago popular y genera una alternativa gratuita equivalente
lista para revender. Todo en modo demo, costo $0.
"""
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"

# Catálogo de software de pago con alternativa gratuita conocida
ALTERNATIVAS = {
    "canva": {
        "pago": "Canva Pro (~$15/mes)",
        "gratuita": "Photopea (photopea.com) + GIMP + Canva free tier",
        "uso": "Edición de imágenes, diseños para redes, mockups",
        "venta": "Ofrecés diseños por encargo usando herramientas gratuitas",
    },
    "clickfunnels": {
        "pago": "ClickFunnels (~$97/mes)",
        "gratuita": "HTML estático + Netlify/Vercel (gratis) + Carrd (free tier)",
        "uso": "Landing pages y embudos de venta",
        "venta": "Construís landing pages por $50-$200 cada una",
    },
    "shopify": {
        "pago": "Shopify (~$39/mes)",
        "gratuita": "WordPress + WooCommerce + hosting gratuito (GitHub Pages + Netlify functions)",
        "uso": "Tienda online",
        "venta": "Armás tiendas online para comercios locales",
    },
    "midjourney": {
        "pago": "Midjourney (~$10/mes)",
        "gratuita": "Stable Diffusion local + ComfyUI + Krita",
        "uso": "Generación de imágenes por IA",
        "venta": "Generás imágenes para clientes por encargo",
    },
    "adobe premiere": {
        "pago": "Adobe Premiere Pro (~$23/mes)",
        "gratuita": "DaVinci Resolve (gratis) + CapCut (gratis)",
        "uso": "Edición de video",
        "venta": "Edición de videos cortos para redes sociales",
    },
    "adobe photoshop": {
        "pago": "Adobe Photoshop (~$23/mes)",
        "gratuita": "GIMP + Photopea (navegador)",
        "uso": "Retoque fotográfico",
        "venta": "Retoque de fotos para ecommerce y redes",
    },
    "notion": {
        "pago": "Notion Plus (~$10/mes)",
        "gratuita": "Notion free tier + Obsidian + Logseq",
        "uso": "Organización y notas",
        "venta": "Plantillas de Notion/Obsidian para nichos específicos",
    },
    "mailchimp": {
        "pago": "Mailchimp (~$20/mes)",
        "gratuita": "Brevo (free tier) + MailerLite (free tier)",
        "uso": "Email marketing",
        "venta": "Campañas de email para pymes",
    },
    "calendly": {
        "pago": "Calendly (~$12/mes)",
        "gratuita": "Calendly free tier + Cal.com (auto-hosted gratis)",
        "uso": "Agendamiento de citas",
        "venta": "Sistema de turnos para comercios locales",
    },
}


def ejecutar(objeto, root):
    """Busca alternativas gratuitas para el objeto dado."""
    objeto_lower = objeto.lower()
    resultados = {
        "resultado": "creado",
        "objeto": objeto,
        "alternativas_encontradas": [],
        "detalle": "",
    }

    # Buscar coincidencias en el catálogo
    coincidencias = []
    for software_pago, info in ALTERNATIVAS.items():
        if software_pago in objeto_lower or any(p in objeto_lower for p in [software_pago]):
            coincidencias.append((software_pago, info))

    if coincidencias:
        for software, info in coincidencias[:5]:
            resultados["alternativas_encontradas"].append({
                "software_pago": software,
                "costo_pago": info["pago"],
                "alternativa_gratuita": info["gratuita"],
                "uso_sugerido": info["uso"],
                "estrategia_venta": info["venta"],
            })
    else:
        # Alternativa genérica si no hay coincidencia directa
        resultados["alternativas_encontradas"].append({
            "software_pago": objeto,
            "costo_pago": "Variable (suscripción mensual)",
            "alternativa_gratuita": "Buscar equivalente de código abierto en GitHub/OSS",
            "uso_sugerido": "Identificar el dolor que resuelve y ofrecerlo como servicio",
            "estrategia_venta": "Cobrar por el servicio, no por el software",
        })

    # Generar archivo de alternativa si hay hallazgos
    if resultados["alternativas_encontradas"]:
        _guardar_alternativas(resultados)

    resultados["detalle"] = f"Se identificaron {len(resultados['alternativas_encontradas'])} alternativa(s) gratuita(s) para '{objeto}'."
    return resultados


def _guardar_alternativas(resultados):
    """Guarda las alternativas en un archivo Markdown."""
    archivo = OUT / "alternativas_gratuitas.md"
    lineas = ["# Alternativas Gratuitas a Software de Pago", ""]
    for alt in resultados["alternativas_encontradas"]:
        lineas.append(f"## {alt['software_pago']}")
        lineas.append(f"- **Costo de pago:** {alt['costo_pago']}")
        lineas.append(f"- **Alternativa gratuita:** {alt['alternativa_gratuita']}")
        lineas.append(f"- **Uso sugerido:** {alt['uso_sugerido']}")
        lineas.append(f"- **Estrategia de venta:** {alt['estrategia_venta']}")
        lineas.append("")

    archivo.write_text("\n".join(lineas), encoding="utf-8")
