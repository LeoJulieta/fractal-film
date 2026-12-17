#!/usr/bin/env python3
"""
clickworker_task_generator.py — Genera tareas listas para ejecutar en Clickworker.
Requiere: Sesión iniciada en Clickworker (tú debes hacerlo manualmente).
Costo: $0 - Generador gratuito.
"""

import json
import os
import sys
import time
import hashlib
from pathlib import Path
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "out" / "clickworker"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TASKS_FILE = OUT_DIR / "tareas_clickworker.json"
CALENDARIO_FILE = OUT_DIR / "calendario_ejecucion.md"
REGISTRO_FILE = OUT_DIR / "registro_ejecuciones.jsonl"

def safe_print(text):
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))

def cargar_registro():
    """Carga el registro de ejecuciones previas."""
    if REGISTRO_FILE.exists():
        entradas = []
        with open(REGISTRO_FILE, "r", encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if linea:
                    entradas.append(json.loads(linea))
        return entradas
    return []

def registrar_ejecucion(tipo_tarea, monto, exito, notas=""):
    """Registra una ejecución de tarea."""
    registro = {
        "timestamp": time.time(),
        "fecha": datetime.now().isoformat(),
        "tipo_tarea": tipo_tarea,
        "monto": monto,
        "exito": exito,
        "notas": notas
    }
    with open(REGISTRO_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return registro

def generar_tareas():
    """Genera lista de tareas Clickworker con estimaciones de tiempo y pago."""
    tareas = [
        {
            "id": "CW-001",
            "tipo": "transcripcion_audio",
            "descripcion": "Transcribir archivo de audio corto (1-2 min)",
            "tiempo_estimado_min": 5,
            "pago_estimado_usd": 0.02,
            "dificultad": "Baja",
            "requisitos": "Buen oído, escritura rápida"
        },
        {
            "id": "CW-002",
            "tipo": "etiquetado_imagen",
            "descripcion": "Etiquetar objetos en imágenes (cajas delimitadoras)",
            "tiempo_estimado_min": 3,
            "pago_estimado_usd": 0.03,
            "dificultad": "Baja",
            "requisitos": "Atención al detalle"
        },
        {
            "id": "CW-003",
            "tipo": "transcripcion_audio",
            "descripcion": "Transcribir grabación de entrevista (3-5 min)",
            "tiempo_estimado_min": 12,
            "pago_estimado_usd": 0.05,
            "dificultad": "Media",
            "requisitos": "Buen oído, escritura rápida"
        },
        {
            "id": "CW-004",
            "tipo": "etiquetado_imagen",
            "descripcion": "Clasificar imágenes por categoría",
            "tiempo_estimado_min": 2,
            "pago_estimado_usd": 0.02,
            "dificultad": "Muy Baja",
            "requisitos": "Velocidad"
        },
        {
            "id": "CW-005",
            "tipo": "encuesta",
            "descripcion": "Completar encuesta de opinión del consumidor",
            "tiempo_estimado_min": 10,
            "pago_estimado_usd": 0.10,
            "dificultad": "Baja",
            "requisitos": "Honestidad en respuestas"
        },
        {
            "id": "CW-006",
            "tipo": "verificacion_datos",
            "descripcion": "Verificar información de empresas en directorios",
            "tiempo_estimado_min": 8,
            "pago_estimado_usd": 0.04,
            "dificultad": "Baja",
            "requisitos": "Atención al detalle"
        },
        {
            "id": "CW-007",
            "tipo": "categorizacion_producto",
            "descripcion": "Categorizar productos de e-commerce",
            "tiempo_estimado_min": 4,
            "pago_estimado_usd": 0.025,
            "dificultad": "Baja",
            "requisitos": "Conocimiento básico de productos"
        },
        {
            "id": "CW-008",
            "tipo": "transcripcion_audio",
            "descripcion": "Transcribir video corto con subtítulos",
            "tiempo_estimado_min": 15,
            "pago_estimado_usd": 0.08,
            "dificultad": "Media",
            "requisitos": "Buen oído, escritura rápida"
        }
    ]
    return tareas

def generar_calendario(tareas, horas_por_dia=2, dias=7):
    """Genera calendario de ejecución para alcanzar €5 (retiro mínimo Clickworker)."""
    # €5 ≈ $5.40 USD
    objetivo_usd = 5.40
    pago_promedio = sum(t["pago_estimado_usd"] for t in tareas) / len(tareas)
    tareas_por_hora = 60 / (sum(t["tiempo_estimado_min"] for t in tareas) / len(tareas))
    ganancia_por_hora = tareas_por_hora * pago_promedio
    
    dias_necesarios = objetivo_usd / (ganancia_por_hora * horas_por_dia)
    
    calendario = []
    fecha_inicio = datetime.now()
    acumulado = 0
    dia = 0
    
    while acumulado < objetivo_usd and dia < 30:
        fecha = fecha_inicio + timedelta(days=dia)
        ganancia_dia = ganancia_por_hora * horas_por_dia
        acumulado += ganancia_dia
        calendario.append({
            "dia": dia + 1,
            "fecha": fecha.strftime("%Y-%m-%d"),
            "ganancia_estimada_usd": round(ganancia_dia, 2),
            "acumulado_usd": round(acumulado, 2),
            "tareas_sugeridas": int(tareas_por_hora * horas_por_dia)
        })
        dia += 1
    
    return calendario, round(objetivo_usd, 2), round(ganancia_por_hora, 2), round(dias_necesarios, 1)

def main():
    safe_print("=" * 60)
    safe_print("CLICKWORKER — GENERADOR DE TAREAS")
    safe_print("=" * 60)
    safe_print("Requisito: Iniciar sesión en Clickworker (tú lo haces manualmente)")
    safe_print("Costo: $0 - Generador gratuito")
    safe_print("")

    tareas = generar_tareas()
    
    safe_print(f"Tareas generadas: {len(tareas)}")
    safe_print("")
    
    for t in tareas:
        safe_print(f"  [{t['id']}] {t['tipo']} — {t['descripcion']}")
        safe_print(f"      Tiempo: {t['tiempo_estimado_min']} min | Pago: ${t['pago_estimado_usd']} | Dificultad: {t['dificultad']}")
    
    safe_print("")
    
    # Calendario
    calendario, objetivo, ganancia_hora, dias_nec = generar_calendario(tareas)
    
    safe_print(f"OBJETIVO: ${objetivo} (≈ €5 retiro mínimo Clickworker)")
    safe_print(f"GANANCIA ESTIMADA POR HORA: ${ganancia_hora}")
    safe_print(f"DÍAS ESTIMADOS PARA ALCANZAR OBJETIVO: {dias_nec} días")
    safe_print("")
    
    safe_print("CALENDARIO DE EJECUCIÓN (primeros 7 días):")
    for c in calendario[:7]:
        safe_print(f"  Día {c['dia']} ({c['fecha']}): +${c['ganancia_estimada_usd']} | Acumulado: ${c['acumulado_usd']} | {c['tareas_sugeridas']} tareas")
    
    safe_print("")
    safe_print("RECOMENDACIÓN: Usar task_scheduler.py --siguiente antes de cada tarea")
    safe_print("para respetar el límite de 1 tarea cada 20 minutos.")
    
    # Guardar tareas
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "generado_en": datetime.now().isoformat(),
            "tareas": tareas,
            "calendario": calendario,
            "objetivo_usd": objetivo,
            "ganancia_por_hora_usd": ganancia_hora,
            "dias_estimados": dias_nec
        }, f, indent=2, ensure_ascii=False)
    
    # Guardar calendario MD
    with open(CALENDARIO_FILE, "w", encoding="utf-8") as f:
        f.write(f"""# CALENDARIO CLICKWORKER
Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Objetivo: ${objetivo} (≈ €5 retiro mínimo)
Ganancia/hora: ${ganancia_hora}
Días estimados: {dias_nec}

## Tareas disponibles:
""")
        for t in tareas:
            f.write(f"- [{t['id']}] {t['descripcion']} — {t['tiempo_estimado_min']}min — ${t['pago_estimado_usd']}\n")
        
        f.write("\n## Calendario:\n")
        for c in calendario:
            f.write(f"- Día {c['dia']} ({c['fecha']}): +${c['ganancia_estimada_usd']} | Acum: ${c['acumulado_usd']}\n")
    
    safe_print(f"\nArchivos guardados en: {OUT_DIR}")
    safe_print("=" * 60)

if __name__ == "__main__":
    main()