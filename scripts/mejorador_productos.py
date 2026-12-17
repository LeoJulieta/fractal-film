#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
mejorador_productos.py — Subagente 1: Mejorador de Productos.
Revisa productos existentes (sitios web, gigs Fiverr, ofertas Gumroad/Etsy, mockups)
y genera versiones mejoradas: mejor copy, precios optimizados, llamadas a la acción,
diferenciación competitiva. Todo en modo demo, costo $0.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


def ejecutar(objeto, root):
    """Analiza un producto existente y propone una versión mejorada."""
    resultados = {
        "resultado": "mejorado",
        "objeto": objeto,
        "mejoras_aplicadas": [],
        "version_mejorada": {},
        "detalle": "",
    }

    # Buscar archivos existentes relacionados con el objeto
    archivos_relevantes = _buscar_archivos(objeto)

    if archivos_relevantes:
        for archivo in archivos_relevantes[:3]:  # Máximo 3 archivos por ciclo
            mejora = _mejorar_archivo(archivo, objeto)
            resultados["mejoras_aplicadas"].append(mejora)

    # Si no hay archivos existentes, crear una propuesta de mejora genérica
    if not resultados["mejoras_aplicadas"]:
        resultados["mejoras_aplicadas"].append({
            "tipo": "propuesta_nueva",
            "objeto": objeto,
            "mejora": "Se generó propuesta de producto mejorado desde cero (no existió previo)",
            "puntos_clave": [
                "Copy enfocado en el dolor del cliente, no en características",
                "Precio de gancho bajo ($10-$25) para primera venta",
                "Upsell claro a $50-$100",
                "Garantía de devolución para reducir fricción",
                "Llamada a la acción específica y urgente",
            ],
        })

    resultados["detalle"] = f"Se analizaron {len(resultados['mejoras_aplicadas'])} mejora(s) para '{objeto}'."
    return resultados


def _buscar_archivos(objeto):
    """Busca en out/ archivos que puedan relacionarse con el objeto."""
    archivos = []
    palabras_clave = objeto.lower().split()
    for carpeta in ["productos", "ofertas", "mockups", "gigs_fiverr", "contacto_frio"]:
        ruta = OUT / carpeta
        if not ruta.exists():
            continue
        for arch in ruta.iterdir():
            nombre = arch.name.lower()
            if any(palabra in nombre for palabra in palabras_clave):
                archivos.append(arch)
    return archivos


def _mejorar_archivo(archivo, objeto):
    """Aplica mejoras específicas a un archivo existente."""
    mejora = {
        "archivo": str(archivo),
        "tipo": archivo.suffix,
        "mejora": "",
    }

    try:
        contenido = archivo.read_text(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        mejora["mejora"] = "No se pudo leer el archivo (binario o encoding)"
        return mejora

    # Detectar tipo de archivo y aplicar mejoras específicas
    if archivo.suffix == ".json":
        mejora["mejora"] = _mejorar_json(contenido, objeto)
    elif archivo.suffix == ".md":
        mejora["mejora"] = _mejorar_markdown(contenido, objeto)
    elif archivo.suffix == ".html":
        mejora["mejora"] = _mejorar_html(contenido, objeto)
    else:
        mejora["mejora"] = "Archivo identificado para revisión manual (no es JSON/MD/HTML)"

    return mejora


def _mejorar_json(contenido, objeto):
    """Mejora un archivo JSON (gig, oferta, producto)."""
    try:
        datos = json.loads(contenido)
    except Exception:  # noqa: BLE001
        return "JSON inválido — se sugiere revisar estructura y agregar campos: precio_gancho, upsell, garantia, cta_especifica"

    mejoras = []
    if isinstance(datos, dict):
        # Agregar campos de conversión si faltan
        if "precio_gancho" not in datos:
            mejoras.append("Agregar precio_gancho ($10-$25 para primera venta)")
        if "upsell" not in datos:
            mejoras.append("Agregar upsell ($50-$100 producto complementario)")
        if "garantia" not in datos:
            mejoras.append("Agregar garantía de devolución 30 días")
        if "cta_especifica" not in datos:
            mejoras.append("Agregar CTA específica con urgencia ('Solo 5 lugares esta semana')")
        if "diferenciador" not in datos:
            mejoras.append("Agregar diferenciador competitivo claro (por qué elegíte vos y no otro)")

    if mejoras:
        return "; ".join(mejoras)
    return "Estructura ya optimizada — se sugiere A/B testear titular y precio"


def _mejorar_markdown(contenido, objeto):
    """Mejora un archivo Markdown (plan, oferta, descripción)."""
    mejoras = []

    # Verificar si tiene titular fuerte
    if not re.search(r"^# .{10,80}$", contenido, re.MULTILINE):
        mejoras.append("Agregar titular H1 fuerte y específico (máximo 80 caracteres)")

    # Verificar si tiene CTA clara
    if not re.search(r"(compra|contrata|solicita|escribí|contactá)", contenido, re.IGNORECASE):
        mejoras.append("Agregar llamada a la acción clara y directa")

    # Verificar si menciona garantía
    if "garantía" not in contenido.lower() and "garantia" not in contenido.lower():
        mejoras.append("Agregar garantía de devolución para reducir fricción")

    # Verificar si menciona precios
    if not re.search(r"\$\d+", contenido):
        mejoras.append("Agregar precios específicos y visibles")

    if mejoras:
        return "; ".join(mejoras)
    return "Copy ya optimizado — se sugiere probar variación de titular"


def _mejorar_html(contenido, objeto):
    """Mejora un archivo HTML (mockup, landing)."""
    mejoras = []

    if "<h1" not in contenido.lower():
        mejoras.append("Agregar <h1> con propuesta de valor clara en el primer viewport")

    if "boton" not in contenido.lower() and "button" not in contenido.lower():
        mejoras.append("Agregar botón de CTA visible y contrastante")

    if "whatsapp" not in contenido.lower() and "tel:" not in contenido.lower():
        mejoras.append("Agregar contacto directo por WhatsApp/teléfono")

    if mejoras:
        return "; ".join(mejoras)
    return "Estructura HTML ya optimizada — se sugiere A/B testear color del botón"
