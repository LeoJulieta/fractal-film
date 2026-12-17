#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
retroalimentador_general.py — Subagente 7: Retroalimentador General.
Lee todas las mejoras generadas por los demás subagentes, identifica patrones
y aplica mejoras cruzadas a todos los productos del ecosistema. Todo en modo
demo, costo $0.
"""
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
LOGS = ROOT / "logs"
MEJORAS_DIR = OUT / "mejoras"


def ejecutar(objeto, root):
    """Lee todas las mejoras y aplica retroalimentación cruzada."""
    mejoras = _cargar_todas_las_mejoras()

    resultados = {
        "resultado": "mejorado",
        "objeto": objeto,
        "mejoras_leidas": len(mejoras),
        "patrones_identificados": [],
        "mejoras_cruzadas_aplicadas": [],
        "detalle": "",
    }

    if not mejoras:
        resultados["detalle"] = "No hay mejoras previas para retroalimentar. Ejecutá otros subagentes primero."
        return resultados

    # Identificar patrones recurrentes
    patrones = _identificar_patrones(mejoras)
    resultados["patrones_identificados"] = patrones

    # Aplicar mejoras cruzadas
    mejoras_cruzadas = _aplicar_mejoras_cruzadas(mejoras, patrones)
    resultados["mejoras_cruzadas_aplicadas"] = mejoras_cruzadas

    # Generar reporte de retroalimentación
    _guardar_reporte_retroalimentacion(resultados)

    resultados["detalle"] = (
        f"Se leyeron {len(mejoras)} mejoras, se identificaron {len(patrones)} patrón(es) "
        f"y se aplicaron {len(mejoras_cruzadas)} mejora(s) cruzada(s)."
    )
    return resultados


def _cargar_todas_las_mejoras():
    """Carga todos los archivos JSON de mejoras generadas."""
    mejoras = []
    if not MEJORAS_DIR.exists():
        return mejoras
    for archivo in MEJORAS_DIR.glob("*.json"):
        try:
            datos = json.loads(archivo.read_text(encoding="utf-8"))
            mejoras.append(datos)
        except Exception:  # noqa: BLE001
            continue
    return mejoras


def _identificar_patrones(mejoras):
    """Identifica patrones recurrentes en las mejoras."""
    patrones = []
    palabras_clave = {}

    for mejora in mejoras:
        detalle = mejora.get("detalle", "").lower()
        objeto = mejora.get("objeto", "").lower()
        texto = f"{detalle} {objeto}"

        for palabra in ["mockup", "whatsapp", "telefono", "precio", "cta", "garantia",
                        "dolor", "servicio", "plantilla", "audio", "video", "github"]:
            if palabra in texto:
                palabras_clave[palabra] = palabras_clave.get(palabra, 0) + 1

    total = len(mejoras)
    for palabra, conteo in sorted(palabras_clave.items(), key=lambda x: x[1], reverse=True):
        if conteo >= max(2, total * 0.3):  # Aparece en al menos 30% de las mejoras
            patrones.append({
                "patron": palabra,
                "frecuencia": conteo,
                "porcentaje": round(conteo / total * 100, 1),
                "accion_sugerida": _accion_para_patron(palabra),
            })

    return patrones


def _accion_para_patron(palabra):
    """Devuelve la acción sugerida para un patrón identificado."""
    acciones = {
        "mockup": "Estandarizar mockups para todos los rubros con servicios específicos",
        "whatsapp": "Agregar botón de WhatsApp clickeable a todos los contactos y landings",
        "telefono": "Filtrar solo comercios con teléfono en el escáner OSM",
        "precio": "Estandarizar precios de gancho ($10-$25) en todos los productos",
        "cta": "Agregar CTA específica con urgencia a todas las ofertas",
        "garantia": "Agregar garantía de devolución a todos los productos digitales",
        "dolor": "Enfocar copy en el dolor del cliente, no en características del producto",
        "servicio": "Listar servicios específicos por rubro en mockups de comercios",
        "plantilla": "Crear plantillas reutilizables para ofertas y landings",
        "audio": "Generar audio con locución para videos de contacto",
        "video": "Crear videos cortos (shorts) para promover servicios",
        "github": "Anexar código útil de repositorios públicos relacionados",
    }
    return acciones.get(palabra, f"Reforzar el aspecto '{palabra}' en todos los productos")


def _aplicar_mejoras_cruzadas(mejoras, patrones):
    """Aplica mejoras cruzadas basándose en los patrones identificados."""
    mejoras_aplicadas = []

    for patron in patrones:
        accion = patron["accion_sugerida"]
        mejoras_aplicadas.append({
            "patron_origen": patron["patron"],
            "frecuencia": patron["frecuencia"],
            "mejora_aplicada": accion,
            "ambito": "todos_los_productos",
            "estado": "propuesta",
        })

    return mejoras_aplicadas


def _guardar_reporte_retroalimentacion(resultados):
    """Guarda el reporte de retroalimentación."""
    archivo = OUT / "retroalimentacion_ecosistema.md"
    lineas = ["# Reporte de Retroalimentación General", ""]
    lineas.append(f"Mejoras leídas: {resultados['mejoras_leidas']}")
    lineas.append("")

    if resultados["patrones_identificados"]:
        lineas.append("## Patrones Identificados")
        for p in resultados["patrones_identificados"]:
            lineas.append(f"- **{p['patron']}:** {p['frecuencia']} veces ({p['porcentaje']}%) → {p['accion_sugerida']}")
        lineas.append("")

    if resultados["mejoras_cruzadas_aplicadas"]:
        lineas.append("## Mejoras Cruzadas Aplicadas")
        for m in resultados["mejoras_cruzadas_aplicadas"]:
            lineas.append(f"- Patrón '{m['patron_origen']}' → {m['mejora_aplicada']}")
        lineas.append("")

    archivo.write_text("\n".join(lineas), encoding="utf-8")
