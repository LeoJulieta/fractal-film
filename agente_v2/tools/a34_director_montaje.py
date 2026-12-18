#!/usr/bin/env python3
"""
a34_director_montaje.py - DIRECTOR DE MONTAJE.

Responsabilidades en la arquitectura del agente de Shorts:
  - Ritmo del video (que tan rapido cortan los planos)
  - Cortes (tipo de corte entre planos)
  - Transiciones (fade, corte seco, disolucion)
  - Beat map (sincronizacion con la musica/audio)
  - Estructura narrativa del montaje

Entrada: plan de fotografia (a33) + brief creativo (a32)
Salida: plan de montaje en JSON listo para el motor de render (a29)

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
OUT = os.path.join(ROOT, "out", "director_montaje")
os.makedirs(OUT, exist_ok=True)

# Tipos de corte
TIPOS_CORTE = {
    "seco": "Corte directo sin transicion (ritmo rapido, impacto)",
    "fade": "Desvanecimiento gradual (transicion suave, cambio de escena)",
    "disolucion": "Superposicion breve de dos planos (paso del tiempo, conexion)",
    "wipe": "Barra que cubre un plano con otro (transicion energetica)",
    "match_cut": "Corte que coincide accion o forma entre planos (fluidez)",
}

# Patrones de ritmo
PATRONES_RITMO = {
    "rapido": "Cortes cada 1-3 segundos, energia alta, ideal para gancho",
    "medio": "Cortes cada 3-6 segundos, ritmo equilibrado, narrativa clara",
    "lento": "Cortes cada 6-10 segundos, contemplativo, producto de lujo",
    "dinamico": "Variacion: rapido-lento-rapido, mantiene atencion",
}

# Mapas de beat (sincronizacion con audio)
BEAT_MAPS = {
    "gancho": "Cortes en los primeros 3s sincronizados con el inicio de la musica",
    "climax": "Corte en el punto mas alto de la musica (revelacion)",
    "cierre": "Corte final en el ultimo compas de la musica",
    "continuo": "Cortes cada 2 compases de la musica (ritmo constante)",
}


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def planificar_montaje(fotografia_path, breve_path=None):
    """
    Lee el plan de fotografia y genera un plan de montaje.
    """
    with open(fotografia_path, "r", encoding="utf-8") as f:
        foto = json.load(f)

    breve = None
    if breve_path and os.path.isfile(breve_path):
        with open(breve_path, "r", encoding="utf-8") as f:
            breve = json.load(f)

    plan_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    tema = foto.get("tema", "video general")
    duracion_total = sum(p.get("duracion", 5) for p in foto.get("planos", []))

    # Elegir patron de ritmo segun el tipo de contenido
    if "lujo" in tema.lower() or "rolex" in tema.lower() or "lamborghini" in tema.lower():
        ritmo = "lento"
        tipo_corte_principal = "fade"
    elif breve and breve.get("angulo") == "tutorial":
        ritmo = "medio"
        tipo_corte_principal = "seco"
    elif breve and breve.get("angulo") in ("error_comun", "mito_realidad"):
        ritmo = "rapido"
        tipo_corte_principal = "seco"
    else:
        ritmo = "dinamico"
        tipo_corte_principal = "match_cut"

    # Asignar cortes y transiciones a cada plano
    montaje_planos = []
    planos = foto.get("planos", [])
    for i, plano in enumerate(planos):
        tipo_corte = TIPOS_CORTE.get(tipo_corte_principal, "seco")
        # El ultimo plano usa fade out
        if i == len(planos) - 1:
            tipo_corte = "fade"
        # El primero puede ser seco o zoom_punch
        if i == 0:
            tipo_corte = "seco"

        beat_sync = ""
        if i == 0:
            beat_sync = "gancho"
        elif i == len(planos) - 1:
            beat_sync = "cierre"
        elif plano.get("tipo") == "revelacion":
            beat_sync = "climax"

        montaje_planos.append({
            "orden": plano["orden"],
            "tipo_plano": plano.get("tipo", ""),
            "duracion": plano.get("duracion", 5),
            "corte_entrada": tipo_corte,
            "descripcion_corte": TIPOS_CORTE.get(tipo_corte, ""),
            "movimiento_camara": plano.get("movimiento_camara", "static"),
            "optica": plano.get("optica", "normal"),
            "beat_sync": beat_sync,
            "transicion_siguiente": tipo_corte if i < len(planos) - 1 else "fin",
        })

    plan = {
        "id": plan_id,
        "fecha": datetime.now().isoformat(),
        "fotografia_id": foto.get("id"),
        "breve_id": breve.get("id") if breve else None,
        "tema": tema,
        "ritmo": ritmo,
        "descripcion_ritmo": PATRONES_RITMO.get(ritmo, ""),
        "tipo_corte_principal": tipo_corte_principal,
        "duracion_total_seg": duracion_total,
        "planos": montaje_planos,
        "reglas_montaje": [
            "El primer corte debe ser en los primeros 3 segundos (gancho)",
            "Los cortes deben sincronizarse con el beat de la musica cuando sea posible",
            "Evitar cortes excesivos que dificultan la lectura del mensaje",
            "Cada transicion debe tener un propósito narrativo",
            "El cierre debe coincidir con el final de la musica o voiceover",
        ],
        "estado": "listo_para_sonido",
    }

    out_path = os.path.join(OUT, "montaje_%s.json" % plan_id)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(safe("PLAN MONTAGE: %s (%d bytes)" % (out_path, len(json.dumps(plan).encode("utf-8")))))
    return plan, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fotografia", required=True, help="Ruta al plan de fotografia JSON")
    ap.add_argument("--breve", default=None, help="Ruta al brief creativo JSON (opcional)")
    a = ap.parse_args()
    plan, path = planificar_montaje(a.fotografia, a.breve)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
