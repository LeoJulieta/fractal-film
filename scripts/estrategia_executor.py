#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
estrategia_executor.py — Motor de estrategias automáticas para el primer centavo.
Todo en modo demo/simulación/testnet. Costo $0. Sin riesgo financiero.

Estrategias soportadas:
  A. clickworker      -> simula micro-tareas, respeta límite 20 min entre tareas
  B. fiverr_gig       -> genera variantes de gigs IA (títulos, precios, descripciones)
  C. comercios_locales -> genera variantes de mockups + mensajes demo-first
  D. productos_digital -> genera variantes de productos (ebook, plantilla, prompt)
  E. arbitraje_demo    -> monitorea spreads spot en modo simulación (sin ordenes reales)

Uso:
    python scripts/estrategia_executor.py --listar
    python scripts/estrategia_executor.py --ejecutar fiverr_gig --variantes 5
    python scripts/estrategia_executor.py --ejecutar todos --ciclos 3
"""
import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
LOGS = ROOT / "logs"
STRAT_DIR = OUT / "estrategias"
LOGS.mkdir(exist_ok=True, parents=True)
STRAT_DIR.mkdir(exist_ok=True, parents=True)


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def registrar(nombre_estrategia, variante, resultado, detalle=""):
    """Guarda cada intento en logs/estrategias.jsonl"""
    registro = {
        "id": str(uuid.uuid4())[:8],
        "ts": ahora(),
        "estrategia": nombre_estrategia,
        "variante": variante,
        "resultado": resultado,      # "ok", "fallo", "pendiente", "demo"
        "detalle": detalle,
    }
    logfile = LOGS / "estrategias.jsonl"
    with open(logfile, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return registro


def generar_variantes_fiverr(n=5):
    """Genera N variantes de gigs Fiverr con distintos ángulos y precios."""
    base_titulos = [
        "Agente de IA y Automatización (n8n / Custom GPT)",
        "Creo tu agente de IA personalizado con n8n",
        "Automatización de flujos de trabajo con n8n + IA",
        "Custom GPT para tu negocio: atención al cliente y ventas",
        "Agente de IA para generación de leads y seguimiento",
    ]
    paquetes = [
        {"basico": 10, "estandar": 35, "premium": 75},
        {"basico": 15, "estandar": 45, "premium": 95},
        {"basico": 20, "estandar": 50, "premium": 100},
        {"basico": 5,  "estandar": 25, "premium": 60},
        {"basico": 12, "estandar": 40, "premium": 80},
    ]
    variantes = []
    for i in range(n):
        variantes.append({
            "id": f"fiverr_v{i+1}",
            "titulo": base_titulos[i % len(base_titulos)],
            "paquetes": paquetes[i % len(paquetes)],
            "entrega_dias": 3,
            "enfoque": "demo_first" if i % 2 == 0 else "portafolio_real",
        })
    return variantes


def generar_variantes_comercios(n=5):
    """Genera N variantes de mensajes demo-first para comercios locales."""
    rubros = ["peluquería", "cafetería", "dentista", "pizzería", "floristería"]
    angulos = [
        "mockup_gratis_dia0",
        "mockup_gratis_dia3",
        "audito_gratis_sin_web",
        "web_ejemplo_adjunto",
        "oferta_lanzamiento_50",
    ]
    variantes = []
    for i in range(n):
        variantes.append({
            "id": f"comercio_v{i+1}",
            "rubro": rubros[i % len(rubros)],
            "angulo": angulos[i % len(angulos)],
            "ciudad": "Madrid",
            "toques": 3,  # Día 0, 3, 8
        })
    return variantes


def generar_variantes_productos(n=5):
    """Genera N variantes de productos digitales."""
    tipos = ["ebook_guia", "plantilla_notion", "pack_graficos", "preset_video", "prompt_pack"]
    precios = [7, 15, 25, 40, 60]
    variantes = []
    for i in range(n):
        variantes.append({
            "id": f"producto_v{i+1}",
            "tipo": tipos[i % len(tipos)],
            "precio_sugerido": precios[i % len(precios)],
            "plataforma": "Gumroad" if i % 2 == 0 else "Etsy",
        })
    return variantes


def simular_arbitraje_demo():
    """Simula arbitraje spot sin órdenes reales (solo lecturas públicas)."""
    # Usa datos reales del bybit_adapter pero sin enviar órdenes
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        from bybit_adapter import cmd_precio
        # Solo lectura, sin claves necesarias. testnet por defecto (cero riesgo).
        cmd_precio("BTCUSDT", True)
        return {"resultado": "demo", "detalle": "Lectura pública OK, sin órdenes"}
    except Exception as e:
        return {"resultado": "fallo", "detalle": str(e)}


def simular_clickworker(n_tareas=3):
    """Simula micro-tareas de Clickworker respetando límite 20 min."""
    resultados = []
    for i in range(n_tareas):
        resultados.append({
            "tarea": i + 1,
            "tipo": "transcripción_audio" if i % 2 == 0 else "etiquetado_imagen",
            "ganancia_simulada": 0.02 + (i * 0.01),
            "estado": "demo",
            "nota": "Esperar 20 min entre tareas reales (task_scheduler.py)",
        })
        time.sleep(0.1)  # simulación rápida
    return resultados


def ejecutar_estrategia(nombre, variantes=1, ciclos=1):
    """Ejecuta una estrategia con N variantes y M ciclos."""
    print(f"\n{'='*60}")
    print(f"ESTRATEGIA: {nombre} | Variantes: {variantes} | Ciclos: {ciclos}")
    print(f"{'='*60}")

    generadores = {
        "fiverr_gig": generar_variantes_fiverr,
        "comercios_locales": generar_variantes_comercios,
        "productos_digital": generar_variantes_productos,
    }

    for ciclo in range(1, ciclos + 1):
        print(f"\n--- Ciclo {ciclo}/{ciclos} ---")

        if nombre == "arbitraje_demo":
            res = simular_arbitraje_demo()
            registrar(nombre, f"ciclo_{ciclo}", res["resultado"], res["detalle"])
            print(f"  [{res['resultado']}] {res['detalle']}")

        elif nombre == "clickworker":
            res = simular_clickworker(variantes)
            for r in res:
                registrar(nombre, f"tarea_{r['tarea']}", r["estado"], json.dumps(r, ensure_ascii=False))
                print(f"  [{r['estado']}] Tarea {r['tarea']}: {r['tipo']} -> ${r['ganancia_simulada']}")

        elif nombre in generadores:
            lista = generadores[nombre](variantes)
            for v in lista:
                detalle = json.dumps(v, ensure_ascii=False)
                registrar(nombre, v["id"], "demo", detalle)
                print(f"  [demo] {v['id']}: {v.get('titulo', v.get('rubro', v.get('tipo', '')))}")

        else:
            print(f"  [fallo] Estrategia '{nombre}' no reconocida.")
            registrar(nombre, "desconocida", "fallo", "no implementada")

        if ciclo < ciclos:
            time.sleep(1)

    print(f"\n{'='*60}")
    print(f"FIN ESTRATEGIA: {nombre}")
    print(f"{'='*60}")


def listar_estrategias():
    print("\nEstrategias disponibles (modo demo, costo $0):")
    print("  A. clickworker      -> Micro-tareas simuladas (respeta límite 20 min)")
    print("  B. fiverr_gig       -> Variantes de gigs IA/automatización")
    print("  C. comercios_locales -> Variantes demo-first (mockup + mensaje)")
    print("  D. productos_digital -> Variantes de productos digitales (ebook, plantilla, prompt)")
    print("  E. arbitraje_demo    -> Monitoreo spreads spot (solo lectura pública)")
    print("\nUso: python scripts/estrategia_executor.py --ejecutar <nombre> --variantes N --ciclos M")


def main():
    ap = argparse.ArgumentParser(description="Ejecuta variantes de estrategias en modo demo")
    ap.add_argument("--listar", action="store_true", help="Lista estrategias disponibles")
    ap.add_argument("--ejecutar", type=str, help="Nombre de la estrategia a ejecutar")
    ap.add_argument("--variantes", type=int, default=3, help="Número de variantes por ciclo")
    ap.add_argument("--ciclos", type=int, default=1, help="Número de ciclos")
    ap.add_argument("--todos", action="store_true", help="Ejecuta todas las estrategias en secuencia")
    args = ap.parse_args()

    if args.listar or not any([args.ejecutar, args.todos]):
        listar_estrategias()
        return

    if args.todos:
        for nombre in ["clickworker", "fiverr_gig", "comercios_locales", "productos_digital", "arbitraje_demo"]:
            ejecutar_estrategia(nombre, variantes=args.variantes, ciclos=args.ciclos)
    else:
        ejecutar_estrategia(args.ejecutar, variantes=args.variantes, ciclos=args.ciclos)

    # Resumen
    logfile = LOGS / "estrategias.jsonl"
    if logfile.exists():
        with open(logfile, encoding="utf-8") as f:
            lineas = f.readlines()
        print(f"\nTotal de intentos registrados: {len(lineas)}")
        print(f"Log: {logfile}")


if __name__ == "__main__":
    main()
