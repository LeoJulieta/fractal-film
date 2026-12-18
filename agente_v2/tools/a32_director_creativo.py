#!/usr/bin/env python3
"""
a32_director_creativo.py - DIRECTOR CREATIVO — SHORTS.

Rol en la arquitectura de produccion audiovisual del agente de YouTube Shorts.
Responsabilidades:
  - Concepto del video (que se comunica, a quien va dirigido)
  - Audiencia objetivo
  - Guion original (NUNCA copiar videos ajenos, solo tomar la senal del tema)
  - Storyboard (secuencia de planos con intencion narrativa)
  - Identidad visual (colores, estilo, tono)

Entrada: tema o senal de nicho (del scout A13 / A30)
Salida: brief creativo en JSON listo para los demas directores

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
OUT = os.path.join(ROOT, "out", "director_creativo")
os.makedirs(OUT, exist_ok=True)

# Angulos originales predefinidos (no copiar videos, crear angulo propio)
ANGULOS_ORIGINALES = {
    "tutorial": "Tutorial paso a paso con un error comun y su solucion en vivo",
    "mito_realidad": "Mito vs realidad: lo que dice la gente vs lo que pasa de verdad",
    "lista5": "Lista de 5 puntos con ejemplo visual propio por punto",
    "antes_despues": "Antes/despues: mostrar el problema y el resultado final",
    "comparativa": "Comparativa honesta de 2 opciones con criterio medible",
    "detalle_producto": "Primer plano de detalles del producto con movimiento de camara",
    "detras_escenas": "Detras de camaras: como se hace realmente",
    "error_comun": "El error que todos cometen y como evitarlo",
}

TIPOS_AUDIENCIA = {
    "emprendedor": "Emprendedores y duenos de pymes (25-45 anos)",
    "creador": "Creadores de contenido y youtubers (18-35 anos)",
    "tecnico": "Profesionales tecnicos y desarrolladores (25-45 anos)",
    "consumidor": "Consumidores generales interesados en calidad (25-55 anos)",
    "lujo": "Clientes de segmento premium y productos de lujo (35-65 anos)",
}


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def generar_brief(tema, senal_nicho=None, audiencia="emprendedor",
                  angulo="tutorial", duracion_seg=60):
    """
    Genera un brief creativo original basado en un tema.
    NO copia videos existentes: crea un angulo propio con el tema dado.
    """
    brief_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]

    angulo_desc = ANGULOS_ORIGINALES.get(angulo, ANGULOS_ORIGINALES["tutorial"])
    audiencia_desc = TIPOS_AUDIENCIA.get(audiencia, TIPOS_AUDIENCIA["emprendedor"])

    # Storyboard: secuencia de planos con intencion narrativa
    storyboard = [
        {"orden": 1, "tipo": "apertura", "descripcion": "Gancho visual: texto impactante + movimiento de camara push-in. 0-3s",
         "duracion": 3, "intencion": "Captar atencion inmediata"},
        {"orden": 2, "tipo": "presentacion", "descripcion": "Presentar el tema/problema con plano medio estable",
         "duracion": 8, "intencion": "Contextualizar el mensaje"},
        {"orden": 3, "tipo": "desarrollo", "descripcion": "Desarrollo del angulo con planos de detalle y movimiento",
         "duracion": 30, "intencion": "Entregar el valor principal"},
        {"orden": 4, "tipo": "revelacion", "descripcion": "Revelacion o climax: solucion/resultado con camara lenta",
         "duracion": 10, "intencion": "Impacto emocional y memorizacion"},
        {"orden": 5, "tipo": "cierre", "descripcion": "Llamado a la accion + branding, fade out",
         "duracion": 9, "intencion": "Conversion y recordatorio de marca"},
    ]

    brief = {
        "id": brief_id,
        "fecha": datetime.now().isoformat(),
        "tema": tema,
        "senal_nicho": senal_nicho,
        "audiencia": audiencia,
        "audiencia_desc": audiencia_desc,
        "angulo": angulo,
        "angulo_desc": angulo_desc,
        "duracion_seg": duracion_seg,
        "formato": "vertical_1080x1920",
        "storyboard": storyboard,
        "reglas": [
            "NUNCA copiar el video de la senal: solo tomar el TEMA y crear un angulo propio",
            "Cada plano debe tener intencion narrativa clara",
            "Gancho en los primeros 3 segundos (texto + movimiento)",
            "Mantener identidad visual consistente",
            "Verificar todos los hechos con fuentes antes de publicar",
        ],
        "estado": "listo_para_fotografia",
    }

    # Guardar brief
    out_path = os.path.join(OUT, "brief_%s.json" % brief_id)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(brief, f, ensure_ascii=False, indent=2)

    print(safe("BRIEF CREADO: %s (%d bytes)" % (out_path, len(json.dumps(brief).encode("utf-8")))))
    return brief, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tema", required=True, help="Tema del video")
    ap.add_argument("--senal", default=None, help="Senal de nicho (opcional)")
    ap.add_argument("--audiencia", default="emprendedor",
                    help="Tipo de audiencia: %s" % ", ".join(TIPOS_AUDIENCIA.keys()))
    ap.add_argument("--angulo", default="tutorial",
                    help="Angulo original: %s" % ", ".join(ANGULOS_ORIGINALES.keys()))
    ap.add_argument("--duracion", type=int, default=60, help="Duracion en segundos")
    a = ap.parse_args()
    brief, path = generar_brief(a.tema, a.senal, a.audiencia, a.angulo, a.duracion)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
