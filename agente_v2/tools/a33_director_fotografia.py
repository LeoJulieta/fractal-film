#!/usr/bin/env python3
"""
a33_director_fotografia.py - DIRECTOR DE FOTOGRAFIA.

Responsabilidades en la arquitectura del agente de Shorts:
  - Luz (iluminacion para cada plano)
  - Camara (optica, encuadre, movimiento)
  - Profundidad de campo, reflejos, contraste, composicion
  - Textura y exposicion
  - Que la imagen parezca produccion profesional (Lamborghini/Rolex)

Entrada: brief creativo del Director Creativo (a32)
Salida: plan de fotografia en JSON listo para el motor de render (a29)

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
OUT = os.path.join(ROOT, "out", "director_fotografia")
os.makedirs(OUT, exist_ok=True)

# Estilos de iluminacion por tipo de producto/marca
ESTILOS_ILUMINACION = {
    "lujo": "Luz suave direccional, sombras profundas, reflejos controlados, alta gama dinamica",
    "producto": "Luz de estudio, tres puntos (key/fill/back), fondo neutro",
    "emocional": "Luz natural, calida, sombras suaves, sensación de autenticidad",
    "tecnologico": "Luz fría, azulada, contrastes marcados, look moderno",
    "comida": "Luz calida, resalta texturas y colores, profundidad reducida",
}

# Movimientos de camara con propósito narrativo
MOVIMIENTOS_CAMARA = {
    "push_in": "Acercar al sujeto (enfasis, revelacion de detalle)",
    "pull_out": "Alejar (contexto, escala, revelacion del entorno)",
    "pan_derecha": "Desplazamiento lateral derecha (revelacion progresiva)",
    "pan_izquierda": "Desplazamiento lateral izquierda (revelacion progresiva)",
    "subir": "Inclinacion hacia arriba (grandeza, perspectiva)",
    "bajar": "Inclinacion hacia abajo (detalle, solidez)",
    "zoom_punch": "Golpe de zoom rapido (impacto, gancho)",
    "orbit": "Movimiento circular alrededor del sujeto (vision 360, producto)",
    "dolly": "Desplazamiento lineal suave (travelling cinematografico)",
    "static": "Camara fija (estabilidad, importancia del sujeto)",
}

# Opticas sugeridas por tipo de plano
OPTICAS = {
    "gran_angular": "24mm o menos: contexto, espacio, arquitectura",
    "normal": "35-50mm: perspectiva natural, retrato, producto",
    "tele": "85mm+: compresion, aislamiento, detalles, bokeh",
    "macro": "100mm+: texturas extremas, detalles de lujo",
}


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def planificar_fotografia(brief_path):
    """
    Lee el brief del director creativo y genera un plan de fotografia.
    """
    with open(brief_path, "r", encoding="utf-8") as f:
        brief = json.load(f)

    plan_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    tema = brief.get("tema", "video general")
    angulo = brief.get("angulo", "tutorial")
    duracion = brief.get("duracion_seg", 60)

    # Elegir estilo de iluminacion segun el tema/angulo
    if "lujo" in tema.lower() or "rolex" in tema.lower() or "lamborghini" in tema.lower():
        estilo_iluminacion = "lujo"
        optica_principal = "macro"
    elif "tecnolog" in tema.lower() or "software" in tema.lower():
        estilo_iluminacion = "tecnologico"
        optica_principal = "normal"
    elif "comida" in tema.lower() or "restaurante" in tema.lower():
        estilo_iluminacion = "comida"
        optica_principal = "macro"
    else:
        estilo_iluminacion = "producto"
        optica_principal = "normal"

    # Asignar movimientos de camara a cada plano del storyboard
    plano_movimientos = []
    for i, plano in enumerate(brief.get("storyboard", [])):
        tipo = plano.get("tipo", "desarrollo")
        if tipo == "apertura":
            movimiento = "zoom_punch"
            optica = "gran_angular"
        elif tipo == "presentacion":
            movimiento = "static"
            optica = "normal"
        elif tipo == "desarrollo":
            movimiento = "pan_derecha" if i % 2 == 0 else "push_in"
            optica = optica_principal
        elif tipo == "revelacion":
            movimiento = "orbit"
            optica = "macro" if estilo_iluminacion == "lujo" else "tele"
        else:  # cierre
            movimiento = "pull_out"
            optica = "gran_angular"

        plano_movimientos.append({
            "orden": plano["orden"],
            "tipo": tipo,
            "movimiento_camara": movimiento,
            "optica": optica,
            "descripcion_movimiento": MOVIMIENTOS_CAMARA.get(movimiento, ""),
            "descripcion_optica": OPTICAS.get(optica, ""),
            "iluminacion": ESTILOS_ILUMINACION.get(estilo_iluminacion, ""),
            "duracion": plano.get("duracion", 5),
        })

    plan = {
        "id": plan_id,
        "fecha": datetime.now().isoformat(),
        "brief_id": brief.get("id"),
        "tema": tema,
        "estilo_iluminacion": estilo_iluminacion,
        "descripcion_iluminacion": ESTILOS_ILUMINACION.get(estilo_iluminacion, ""),
        "optica_principal": optica_principal,
        "formato": "vertical_1080x1920",
        "planos": plano_movimientos,
        "reglas_produccion": [
            "Cada plano debe tener movimiento de camara con proposito narrativo",
            "La iluminacion debe ser consistente con el estilo de marca",
            "El encuadre debe destacar el producto/mensaje principal",
            "Profundidad de campo apropiada para separar sujeto del fondo",
            "Textura y grano cinematografico (no video plano de telefono)",
        ],
        "estado": "listo_para_montaje",
    }

    out_path = os.path.join(OUT, "fotografia_%s.json" % plan_id)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(safe("PLAN FOTOGRAFIA: %s (%d bytes)" % (out_path, len(json.dumps(plan).encode("utf-8")))))
    return plan, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True, help="Ruta al brief JSON del director creativo")
    a = ap.parse_args()
    plan, path = planificar_fotografia(a.brief)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
