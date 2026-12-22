#!/usr/bin/env python3
"""E70.2b: regenera el Short 30s con correccion editorial aplicada.

- Usa un brief propio (no genera uno con el LLM) con guion corregido:
  gancho con premisa verificable, herramientas reales (n8n, Whisper, Google Sheets, Make),
  sin resultados inventados y b-roll real en lugar de fractal abstracto.
- Renderiza con a38 (misma cadena: fotografia, montaje, sonido, color, motor a29, QC a37).
- Costo USD 0. No publica nada.

Uso: python scripts/e70_2b_render.py
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agente_v2", "tools"))

import a38_orquestador_shorts as a38  # noqa: E402

BRIEF = {
    "id": "e70_2b_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"),
    "fecha": datetime.datetime.now().isoformat(),
    "tema": "3 automatizaciones con IA que ahorran horas a tu negocio",
    "titulo": "3 automatizaciones con IA para tu negocio (sin programar)",
    "senal_nicho": None,
    "audiencia": "emprendedor",
    "audiencia_desc": "Emprendedores y duenos de pymes (25-45 anos)",
    "angulo": "tutorial",
    "angulo_desc": "Tutorial paso a paso con herramientas reales y sin resultados inventados",
    "duracion_seg": 30,
    "formato": "vertical_1080x1920",
    "storyboard": [
        {"orden": 1, "tipo": "apertura", "descripcion": "Gancho: texto + push-in sobre teclado y notificaciones (b-roll real). 0-3s", "duracion": 2, "intencion": "Captar atencion con una promesa verificable: sin programar"},
        {"orden": 2, "tipo": "presentacion", "descripcion": "Plano de pantalla con n8n y un flujo simple de respuestas fijas. 3-9s", "duracion": 6, "intencion": "Mostrar la primera automatizacion concreta"},
        {"orden": 3, "tipo": "desarrollo", "descripcion": "Transcripcion de audio con Whisper y guardado en Google Sheets; segundo plano de Make avisando por correo. 9-22s", "duracion": 13, "intencion": "Entregar las dos siguientes automatizaciones"},
        {"orden": 4, "tipo": "revelacion", "descripcion": "Resumen de las tres piezas en una pantalla limpia, sin claims de resultados. 22-26s", "duracion": 4, "intencion": "Consolidar el valor sin exagerar"},
        {"orden": 5, "tipo": "cierre", "descripcion": "CTA suave + branding, fade out. 26-30s", "duracion": 4, "intencion": "Conversion suave y recordatorio"},
    ],
    "reglas": [
        "NUNCA copiar un video ajeno: solo tomar el tema y crear un angulo propio",
        "Cada plano debe tener intencion narrativa clara",
        "Gancho en los primeros 3 segundos con una promesa verificable (sin programar)",
        "Nombrar herramientas reales: n8n, Whisper, Google Sheets, Make",
        "No inventar cifras ni resultados: solo describir lo que la herramienta hace",
        "Usar b-roll real de oficina/teclado/notificaciones, no fractal abstracto",
        "Mantener identidad visual consistente",
        "Verificar todos los hechos con fuentes antes de publicar",
    ],
    "estado": "listo_para_fotografia",
    "guion": [
        {"orden": 1, "t": "0-3s", "texto": "Tres automatizaciones que una pyme puede montar sin programar."},
        {"orden": 2, "t": "3-10s", "texto": "Primero, un chatbot con respuestas fijas en n8n: responde lo frecuente y deriva lo complejo."},
        {"orden": 3, "t": "10-17s", "texto": "Segundo, transcribe los audios del soporte con Whisper y guarda el texto en Google Sheets."},
        {"orden": 4, "t": "17-24s", "texto": "Tercero, cuando la hoja cambia, Make avisa por correo y actualiza el lead."},
        {"orden": 5, "t": "24-30s", "texto": "Tres piezas, una idea: menos repeticion, mas tiempo para vender. Guarda esto."},
    ],
    "guion_fuente": "correccion_humana_E70_2b",
}


def main():
    out_dir = os.path.join(ROOT, "out", "director_creativo")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "brief_%s.json" % BRIEF["id"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(BRIEF, f, ensure_ascii=False, indent=2)
    print("BRIEF_PROPIO", path)

    # Inyectar el brief propio en lugar de generarlo con el LLM.
    a38.DIR_CREATIVO.generar_brief = lambda *a, **k: (BRIEF, path)

    res = a38.crear_video_shorts(
        BRIEF["tema"],
        senal_nicho=None,
        audiencia=BRIEF["audiencia"],
        angulo=BRIEF["angulo"],
        duracion_seg=BRIEF["duracion_seg"],
        usar_broll=True,
        termino_broll="oficina pequena",
        cine=True,
    )
    if not isinstance(res, dict):
        print("RESULTADO_NO_DICT", type(res))
        return 2
    qc = res.get("informe_calidad") or {}
    print("RESULTADO_OK")
    print("VIDEO", res.get("video_path"))
    print("BRIEF", res.get("brief_path"))
    print("QC_PUNTUACION", qc.get("puntuacion"))
    print("QC_NIVEL", qc.get("nivel"))
    print("LISTO_PUBLICAR", qc.get("listo_para_publicar"))
    print("RUN_ID", res.get("run_id"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())