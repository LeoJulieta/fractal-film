#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
mejorador_comercios.py — Subagente 3: Mejorador Comercios Locales.
Mejora mockups, mensajes y secuencia de contacto para comercios locales
(peluquerías, dentistas, cafeterías, pizzerías). Todo en modo demo, costo $0.
"""
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"

ETIQUETAS_SERVICIOS = {
    "dentist": {
        "etiqueta": "Clínica Dental",
        "servicios": ["Limpieza dental", "Blanqueamiento", "Implantes", "Ortodoncia", "Endodoncia"],
        "dolor": "Pacientes no los encuentran online; pierden citas frente a competidores con web",
    },
    "cafe": {
        "etiqueta": "Cafetería",
        "servicios": ["Café de especialidad", "Desayunos", "Repostería", "WiFi gratis", "Terrace"],
        "dolor": "Poca visibilidad en Google Maps; clientes van a la competencia por no ver menú online",
    },
    "restaurant": {
        "etiqueta": "Restaurante",
        "servicios": ["Carta completa", "Reservas online", "Delivery propio", "Menú ejecutivo", "Eventos privados"],
        "dolor": "Dependencia excesiva de plataformas de delivery (comisiones altas)",
    },
    "pizzeria": {
        "etiqueta": "Pizzería",
        "servicios": ["Pizzas al horno de leña", "Para llevar", "Delivery", "Combos familiar", "Bebidas"],
        "dolor": "Compiten con Glovo/Uber Eats; necesitan orden directa para ahorrar comisiones",
    },
    "hairdresser": {
        "etiqueta": "Peluquería",
        "servicios": ["Corte de cabello", "Tinte y mechas", "Tratamiento capilar", "Barbería", "Uñas"],
        "dolor": "Clientes los buscan en Google y no encuentran información ni forma de reservar",
    },
    "barber": {
        "etiqueta": "Barbería",
        "servicios": ["Corte de caballero", "Afeitado con navaja", "Barba y bigote", "Peinado", "Productos de cuidado"],
        "dolor": "Sin presencia online; pierden clientes frente a barberías con reservas web",
    },
    "floristeria": {
        "etiqueta": "Floristería",
        "servicios": ["Ramos para eventos", "Flores para funerales", "Decoración floral", "Suscripciones mensuales", "Delivery de flores"],
        "dolor": "Temporada alta no aprovechada por falta de catálogo online con precios",
    },
}


def ejecutar(objeto, root):
    """Mejora mockups y mensajes para un comercio específico."""
    objeto_lower = objeto.lower()
    resultados = {
        "resultado": "mejorado",
        "objeto": objeto,
        "mejoras_aplicadas": [],
        "detalle": "",
    }

    # Detectar tipo de comercio
    comercio_tipo = None
    for clave, info in ETIQUETAS_SERVICIOS.items():
        if clave in objeto_lower:
            comercio_tipo = clave
            break

    if comercio_tipo:
        info = ETIQUETAS_SERVICIOS[comercio_tipo]
        resultados["mejoras_aplicadas"].append({
            "tipo": "etiqueta_y_servicios",
            "comercio": comercio_tipo,
            "etiqueta_mejorada": info["etiqueta"],
            "servicios_especificos": info["servicios"],
            "dolor_identificado": info["dolor"],
            "accion": "Parchear generador_mockup.py con estas etiquetas y servicios",
        })

    # Mejoras generales de mensaje y secuencia
    resultados["mejoras_aplicadas"].append({
        "tipo": "mensaje_dia0",
        "mejora": "Estandarizar tono profesional pero cercano; eliminar frases coloquiales ('para no joderle')",
        "plantilla": "Hola, [Nombre]: Vi que no tienen página web ni redes sociales. Cuando alguien los busca online, cae en un competidor o en nada. Le hago un mockup GRATIS de cómo quedaría su página (1 página, con su nombre y servicios) y usted decide si le sirve. ¿Se lo envío?",
    })

    resultados["mejoras_aplicadas"].append({
        "tipo": "secuencia_contacto",
        "mejora": "Día 0: mockup + presentación | Día 3: seguimiento con referencia al archivo | Día 8: cierre con oferta limitada",
        "ritmo": "Máximo 15/día, pausas 90-300s aleatorias, máximo 3 toques por comercio",
    })

    resultados["mejoras_aplicadas"].append({
        "tipo": "ranking_rubros",
        "ranking": [
            "1. Peluquería ★★★★★ (teléfono casi siempre, valor de cita claro, 15 contactos ya listos)",
            "2. Dentista ★★★★☆ (ticket alto, requiere mockups específicos por servicios dentales)",
            "3. Cafetería ★★★☆☆ (ticket bajo, muchos sin teléfono en OSM)",
            "4. Pizzería ★★☆☆☆ (dominan plataformas de delivery, varios sin teléfono)",
        ],
    })

    _guardar_plan_comercios(resultados)
    resultados["detalle"] = f"Se generaron {len(resultados['mejoras_aplicadas'])} mejora(s) para comercios '{objeto}'."
    return resultados


def _guardar_plan_comercios(resultados):
    """Guarda el plan de mejoras de comercios."""
    archivo = OUT / "comercios_plan_mejorado.md"
    lineas = ["# Plan de Mejoras — Comercios Locales", ""]
    for mejora in resultados["mejoras_aplicadas"]:
        lineas.append(f"## {mejora['tipo']}")
        for k, v in mejora.items():
            if k != "tipo":
                lineas.append(f"- **{k}:** {v}")
        lineas.append("")
    archivo.write_text("\n".join(lineas), encoding="utf-8")
