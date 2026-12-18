#!/usr/bin/env python3
"""
a36_colorista.py - COLORISTA.

Responsabilidades en la arquitectura del agente de Shorts:
  - Look de color (grado, paleta, continuidad entre planos)
  - Contraste, saturacion, brillo por plano
  - Color selectivo (estilo Lamborghini: mantener un color, resto B/N)
  - Textura (grano, viñeta, halacion)
  - Marcos cinematicos (letterbox, barras)

Entrada: plan de sonido (a35) + plan de fotografia (a33)
Salida: plan de color en JSON listo para aplicar en a29.aplicar_facultades

Costo USD 0. Todo en local.
"""
import argparse
import json
import os
import sys
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTE = os.path.dirname(HERE)
ROOT = os.path.dirname(AGENTE)
OUT = os.path.join(ROOT, "out", "colorista")
os.makedirs(OUT, exist_ok=True)

# Grados de color disponibles (de a29_motor_render.GRADOS)
GRADOS_DISPONIBLES = {
    "natural": "Sin alteracion, colores reales",
    "cine": "Look cinematografico teal-orange suavizado",
    "calido": "Tonos calidos, sensation acogedora",
    "frio": "Tonos frios, look tecnologico o invernal",
    "noir": "Blanco y negro con alto contraste",
    "vibrante": "Saturacion alta, energia visual",
    "vintage": "Look retro, curvas de tono desaturadas",
    "oro": "Hora dorada, luces altas calidas, sombras suaves (premium)",
    "platino": "Frio desaturado, negros profundos (relojes/joyas)",
    "teal_orange": "Blockbuster: sombras teal, pieles naranja",
    "lujo": "Negros aplastados + luces doradas + medios desaturados (Rolex/Lamborghini)",
}

# Color selectivo por hue
COLOR_SELECTIVO = {
    "rojo": "Mantener solo rojo, resto B/N (pasion, urgencia, lujo rojo)",
    "azul": "Mantener solo azul, resto B/N (tecnologia, confianza, frio)",
    "verde": "Mantener solo verde, resto B/N (naturaleza, crecimiento, frescura)",
    "amarillo": "Mantener solo amarillo, resto B/N (energia, optimismo, atencion)",
    "naranja": "Mantener solo naranja, resto B/N (creatividad, entusiasmo)",
    "morado": "Mantener solo morado, resto B/N (luxo, misterio, creatividad)",
}

# Texturas
TEXTURAS = {
    "nada": "Sin textura adicional",
    "suave": "Grano suave + vineta ligera (look pelicula)",
    "fuerte": "Grano fuerte + vineta marcada (look vintage/grunge)",
    "halacion": "Halacion real: brillo que se derrama + grano + vineta (look cinematografico)",
}

# Marcos cinematicos
MARCOS = {
    "nada": "Sin marcos",
    "letterbox": "Ventana 16:9 centrada con barras negras arriba/abajo",
    "bars_suaves": "Barras finas (8% altura) estilo reel de lujo",
}


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def planificar_color(sonido_path, fotografia_path=None):
    """
    Lee el plan de sonido y fotografia y genera un plan de color.
    """
    with open(sonido_path, "r", encoding="utf-8") as f:
        sonido = json.load(f)

    foto = None
    if fotografia_path and os.path.isfile(fotografia_path):
        with open(fotografia_path, "r", encoding="utf-8") as f:
            foto = json.load(f)

    plan_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    tema = sonido.get("tema", "video general")

    # Elegir grado de color segun el tema
    if "lujo" in tema.lower() or "rolex" in tema.lower() or "lamborghini" in tema.lower():
        grado = "lujo"
        color_sel = "nada"  # el lujo ya tiene su propio look
        textura = "halacion"
        marco = "letterbox"
    elif "tecnolog" in tema.lower():
        grado = "frio"
        color_sel = "azul"
        textura = "suave"
        marco = "bars_suaves"
    elif sonido.get("tipo_musica") == "producto":
        grado = "calido"
        color_sel = "naranja"
        textura = "suave"
        marco = "nada"
    else:
        grado = "cine"
        color_sel = "nada"
        textura = "suave"
        marco = "nada"

    plan = {
        "id": plan_id,
        "fecha": datetime.now().isoformat(),
        "sonido_id": sonido.get("id"),
        "fotografia_id": foto.get("id") if foto else None,
        "tema": tema,
        "grado": grado,
        "descripcion_grado": GRADOS_DISPONIBLES.get(grado, ""),
        "color_selectivo": color_sel,
        "descripcion_color_sel": COLOR_SELECTIVO.get(color_sel, "Sin color selectivo"),
        "textura": textura,
        "descripcion_textura": TEXTURAS.get(textura, ""),
        "marco": marco,
        "descripcion_marco": MARCOS.get(marco, ""),
        "reglas_color": [
            "El grado de color debe ser consistente en todos los planos",
            "El color selectivo solo se usa para enfasis deliberado (no abusar)",
            "La halacion da look cinematografico profesional",
            "Los marcos letterbox/bars dan formato de pelicula/publicidad",
            "Continuidad de color entre planos (no saltos bruscos)",
        ],
        "parametros_a29": {
            "grado": grado,
            "textura": textura,
            "marco": marco,
            "color_sel": color_sel,
        },
        "estado": "listo_para_render",
    }

    out_path = os.path.join(OUT, "color_%s.json" % plan_id)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(safe("PLAN COLOR: %s (%d bytes)" % (out_path, len(json.dumps(plan).encode("utf-8")))))
    return plan, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sonido", required=True, help="Ruta al plan de sonido JSON")
    ap.add_argument("--fotografia", default=None, help="Ruta al plan de fotografia JSON (opcional)")
    a = ap.parse_args()
    plan, path = planificar_color(a.sonido, a.fotografia)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
