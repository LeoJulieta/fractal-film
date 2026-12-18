#!/usr/bin/env python3
"""
a35_director_sonido.py - DIRECTOR DE SONIDO.

Responsabilidades en la arquitectura del agente de Shorts:
  - Musica de fondo (tipo, volumen, dinamica)
  - SFX (sonidos de efecto: riser, hit, transicion, ambiente)
  - Mezcla (ducking: musica baja bajo la voz, sidechain)
  - Beat map (sincronizacion de cortes con musica)
  - Diseno de sonido para impacto publicitario

Entrada: plan de montaje (a34) + brief creativo (a32)
Salida: plan de sonido en JSON + audio sintetico opcional

Costo USD 0. Todo en local (ffmpeg para sonidos sinteticos).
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
OUT = os.path.join(ROOT, "out", "director_sonido")
os.makedirs(OUT, exist_ok=True)

# Tipos de musica por estilo de marca
TIPOS_MUSICA = {
    "lujo": "Musica orquestal minimalista, piano, cuerdas, tempo lento, elegancia",
    "tecnologico": "Musica electronica sintetica, ritmo constante, moderna",
    "producto": "Musica corporativa optimista, guitarra/piano, medio tempo",
    "emocional": "Musica acustica, calida, sentimental, humana",
    "energetica": "Musica pop/rock, ritmo rapido, percusion marcada",
}

# Sonidos sinteticos disponibles (generados con ffmpeg, sin archivos externos)
SONIDOS_DISPONIBLES = {
    "riser": "Tono ascendente (gancho, transicion hacia climax)",
    "hit": "Golpe de impacto breve (enfasis, revelacion)",
    "transicion": "Riser corto + hit al final (cambio de escena)",
    "ambiente": "Ruido blanco suave o tono ambiental de fondo",
    "click": "Click breve (sincronizacion con cortes)",
}


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def planificar_sonido(montaje_path, breve_path=None):
    """
    Lee el plan de montaje y genera un plan de sonido.
    """
    with open(montaje_path, "r", encoding="utf-8") as f:
        montaje = json.load(f)

    breve = None
    if breve_path and os.path.isfile(breve_path):
        with open(breve_path, "r", encoding="utf-8") as f:
            breve = json.load(f)

    plan_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    tema = montaje.get("tema", "video general")
    duracion = montaje.get("duracion_total_seg", 60)

    # Elegir tipo de musica segun el tema
    if "lujo" in tema.lower() or "rolex" in tema.lower() or "lamborghini" in tema.lower():
        tipo_musica = "lujo"
        bg_vol = 0.15  # musica muy baja para destacar el producto
    elif "tecnolog" in tema.lower():
        tipo_musica = "tecnologico"
        bg_vol = 0.20
    elif breve and breve.get("angulo") == "tutorial":
        tipo_musica = "producto"
        bg_vol = 0.22
    else:
        tipo_musica = "emocional"
        bg_vol = 0.18

    # Asignar sonidos SFX a los planos clave
    sfx_por_plano = []
    planos = montaje.get("planos", [])
    for i, plano in enumerate(planos):
        sfx = []
        if plano.get("beat_sync") == "gancho":
            sfx.append("riser")  # riser al inicio para gancho
        if plano.get("beat_sync") == "climax":
            sfx.append("hit")  # golpe en la revelacion
        if plano.get("beat_sync") == "cierre":
            sfx.append("transicion")  # transicion al cierre
        if i == 0:
            sfx.append("click")  # click en el primer corte

        sfx_por_plano.append({
            "orden": plano["orden"],
            "sfx": sfx,
            "duracion_seg": plano.get("duracion", 5),
        })

    plan = {
        "id": plan_id,
        "fecha": datetime.now().isoformat(),
        "montaje_id": montaje.get("id"),
        "breve_id": breve.get("id") if breve else None,
        "tema": tema,
        "tipo_musica": tipo_musica,
        "descripcion_musica": TIPOS_MUSICA.get(tipo_musica, ""),
        "volumen_fondo": bg_vol,
        "ducking": True,  # musica baja automaticamente bajo la voz (E52)
        "sound_design": True,  # sonidos sinteticos al inicio (E53)
        "duracion_total_seg": duracion,
        "sfx_por_plano": sfx_por_plano,
        "reglas_sonido": [
            "La musica nunca debe tapar la voz (ducking obligatorio)",
            "El riser solo en el gancho (primeros 3 segundos)",
            "El hit solo en momentos de revelacion/climax",
            "Mezcla profesional: voz principal, musica de fondo secundaria",
            "Sonidos sinteticos generados con ffmpeg (costo USD 0)",
        ],
        "estado": "listo_para_color",
    }

    out_path = os.path.join(OUT, "sonido_%s.json" % plan_id)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(safe("PLAN SONIDO: %s (%d bytes)" % (out_path, len(json.dumps(plan).encode("utf-8")))))
    return plan, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--montaje", required=True, help="Ruta al plan de montaje JSON")
    ap.add_argument("--breve", default=None, help="Ruta al brief creativo JSON (opcional)")
    a = ap.parse_args()
    plan, path = planificar_sonido(a.montaje, a.breve)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
