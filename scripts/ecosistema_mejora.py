#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ecosistema_mejora.py — Orquestador de 7 subagentes de mejora continua.
Proyecto "Primer Centavo" — Categoría E, costo $0, sin riesgo financiero.

Cada subagente opera de forma independiente y escribe sus mejoras en
out/mejoras/. El retroalimentador general lee todas las mejoras y las
aplica de forma cruzada.

Subagentes:
  1. mejorador_productos      — Revisa productos existentes y los mejora
  2. alternativas_gratuitas   — Crea alternativas gratuitas a software de pago
  3. mejorador_comercios      — Mejora pipeline de comercios locales (mockups, mensajes)
  4. generador_multimedia     — Videos, audios, locuciones con herramientas gratis
  5. escaneo_oportunidades    — Busca oportunidades de mercado en tiempo real
  6. conector_github          — Explora GitHub y anexa código relevante
  7. retroalimentador_general — Mejora todos los productos basándose en pruebas E2E

Uso:
    python scripts/ecosistema_mejora.py --listar
    python scripts/ecosistema_mejora.py --ejecutar mejorador_productos --objeto "sitio web peluqueria"
    python scripts/ecosistema_mejora.py --ejecutar todos --ciclos 1
"""
import argparse
import importlib.util
import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
LOGS = ROOT / "logs"
MEJORAS_DIR = OUT / "mejoras"
LOGS.mkdir(exist_ok=True, parents=True)
MEJORAS_DIR.mkdir(exist_ok=True, parents=True)


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def registrar(subagente, objeto, accion, resultado, detalle=""):
    """Guarda cada acción en logs/mejoras.jsonl y out/mejoras/"""
    registro = {
        "id": str(uuid.uuid4())[:8],
        "ts": ahora(),
        "subagente": subagente,
        "objeto": objeto,
        "accion": accion,
        "resultado": resultado,  # "mejorado", "creado", "analizado", "pendiente", "fallo"
        "detalle": detalle,
    }
    logfile = LOGS / "mejoras.jsonl"
    with open(logfile, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")

    # También guardar archivo individual por mejora
    archivo = MEJORAS_DIR / f"{subagente}_{registro['id']}.json"
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(registro, f, ensure_ascii=False, indent=2)

    return registro


SUBAGENTES = {
    "mejorador_productos": {
        "nombre": "Mejorador de Productos",
        "descripcion": "Revisa productos existentes (sitios, gigs, ofertas) y los mejora: copy, diseño, precios, llamadas a la acción.",
    },
    "alternativas_gratuitas": {
        "nombre": "Alternativas Gratuitas",
        "descripcion": "Busca software de pago popular y genera una alternativa gratuita equivalente lista para revender.",
    },
    "mejorador_comercios": {
        "nombre": "Mejorador Comercios Locales",
        "descripcion": "Mejora mockups, mensajes y secuencia de contacto para comercios locales (peluquerías, dentistas, cafeterías).",
    },
    "generador_multimedia": {
        "nombre": "Generador Multimedia",
        "descripcion": "Crea videos cortos, audios con locución (Kokoro TTS), subtítulos y publicidades usando herramientas 100% gratis.",
    },
    "escaneo_oportunidades": {
        "nombre": "Escáner de Oportunidades",
        "descripcion": "Escanea plataformas (Fiverr, Gumroad, Reddit, OSM) buscando dolores sin resolver y oportunidades de bajo capital.",
    },
    "conector_github": {
        "nombre": "Conector GitHub",
        "descripcion": "Explora repositorios públicos de GitHub relacionados con IA/automatización y anexa código útil al proyecto.",
    },
    "retroalimentador_general": {
        "nombre": "Retroalimentador General",
        "descripcion": "Lee todas las mejoras generadas, identifica patrones y aplica mejoras cruzadas a todos los productos del ecosistema.",
    },
}


def listar_subagentes():
    print("\n🔧 SUBAGENTES DE MEJORA CONTINUA (costo $0, modo demo):")
    print("=" * 60)
    for clave, info in SUBAGENTES.items():
        print(f"  {clave}")
        print(f"    - {info['nombre']}")
        print(f"    {info['descripcion']}")
        print()
    print("Uso: python scripts/ecosistema_mejora.py --ejecutar <nombre> --objeto \"...\"")
    print("     python scripts/ecosistema_mejora.py --ejecutar todos --ciclos 1")


def ejecutar_subagente(nombre, objeto, ciclos=1):
    """Ejecuta un subagente específico con un objeto dado."""
    if nombre not in SUBAGENTES:
        print(f"[ERROR] Subagente '{nombre}' no existe. Usa --listar para ver opciones.")
        return

    info = SUBAGENTES[nombre]
    print(f"\n{'='*60}")
    print(f"[SUBAGENTE] {info['nombre']} ({nombre})")
    print(f"   Objeto: {objeto}")
    print(f"   Ciclos: {ciclos}")
    print(f"{'='*60}")

    for ciclo in range(1, ciclos + 1):
        print(f"\n--- Ciclo {ciclo}/{ciclos} ---")

        # Importar el módulo del subagente dinámicamente usando importlib
        modulo_path = ROOT / "scripts" / f"{nombre}.py"
        try:
            spec = importlib.util.spec_from_file_location(nombre, str(modulo_path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            resultado = mod.ejecutar(objeto, ROOT)
        except Exception as e:  # noqa: BLE001
            resultado = {"resultado": "fallo", "detalle": str(e)}

        registrar(nombre, objeto, "mejora_continua", resultado.get("resultado", "analizado"),
                  json.dumps(resultado, ensure_ascii=False))
        print(f"  [{resultado.get('resultado', 'analizado')}] {resultado.get('detalle', '')}")

    print(f"\n[OK] SUBAGENTE {nombre} COMPLETADO — {ciclos} ciclo(s) ejecutado(s)")


def _ejecutar_generico(nombre, objeto, root):
    """Fallback genérico si no existe módulo dedicado."""
    return {
        "resultado": "analizado",
        "detalle": f"Subagente {nombre} analizó '{objeto}'. No hay módulo dedicado aún; se registró para mejora futura.",
        "archivo": f"out/mejoras/{nombre}_pendiente.md",
    }


def ejecutar_todos(ciclos=1, objeto="ecosistema"):
    """Ejecuta todos los subagentes en secuencia."""
    print(f"\n[INICIO] EJECUTANDO TODOS LOS SUBAGENTES ({ciclos} ciclo(s) cada uno)")
    for nombre in SUBAGENTES:
        ejecutar_subagente(nombre, objeto, ciclos=ciclos)


def main():
    # Evitar errores de encoding cp1252 en consola Windows
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

    ap = argparse.ArgumentParser(description="Ecosistema de mejora continua — subagentes especializados")
    ap.add_argument("--listar", action="store_true", help="Lista subagentes disponibles")
    ap.add_argument("--ejecutar", type=str, help="Nombre del subagente a ejecutar")
    ap.add_argument("--objeto", type=str, default="ecosistema", help="Objeto a mejorar/analizar")
    ap.add_argument("--ciclos", type=int, default=1, help="Número de ciclos por subagente")
    ap.add_argument("--todos", action="store_true", help="Ejecuta todos los subagentes en secuencia")
    args = ap.parse_args()

    if args.listar or not any([args.ejecutar, args.todos]):
        listar_subagentes()
        return

    if args.todos or args.ejecutar == "todos":
        ejecutar_todos(ciclos=args.ciclos, objeto=args.objeto)
    elif args.ejecutar:
        ejecutar_subagente(args.ejecutar, args.objeto, ciclos=args.ciclos)

    # Resumen
    logfile = LOGS / "mejoras.jsonl"
    if logfile.exists():
        with open(logfile, encoding="utf-8") as f:
            lineas = f.readlines()
        print(f"\n[TOTAL] Total de mejoras registradas: {len(lineas)}")
        print(f"[DIR] Archivos individuales: out/mejoras/")
        print(f"[LOG] Log: {logfile}")


if __name__ == "__main__":
    main()
