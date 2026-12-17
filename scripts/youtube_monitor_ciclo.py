#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
youtube_monitor_ciclo.py — Ciclo del monitor de YouTube para automatizacion.

Lee canales de out/youtube_monitor/canales.txt (una URL por linea, # = comentario),
busca sus videos recientes, descarta los ya procesados (JSON existe) y transcribe
los nuevos con youtube_monitor_agent.

Costo $0, local, sin cuentas. Uso:
  python scripts/youtube_monitor_ciclo.py            # ciclo normal (max 2 videos nuevos/canal)
  python scripts/youtube_monitor_ciclo.py --max 5    # hasta 5 videos nuevos/canal
  python scripts/youtube_monitor_ciclo.py --dry-run  # verifica deps, canales y estado sin descargar
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "youtube_monitor"
CANALES = OUT / "canales.txt"

sys.path.insert(0, str(ROOT / "scripts"))
from youtube_monitor_agent import (  # noqa: E402
    verificar_dependencias, procesar_video, safe_print, ahora,
)


def leer_canales():
    """Lee la lista de canales del archivo de configuracion."""
    if not CANALES.exists():
        safe_print(f"[INFO] No existe {CANALES}. Crea el archivo con una URL de canal por linea.")
        return []
    canales = []
    for linea in CANALES.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#"):
            canales.append(linea)
    return canales


def videos_ya_procesados():
    """IDs de videos con JSON de resultados ya generado."""
    if not OUT.exists():
        return set()
    return {p.stem for p in OUT.glob("*.json") if not p.name.startswith("_")}


def listar_videos_recientes(canal_url, limite=10):
    """Lista IDs recientes de un canal (extract_flat, sin descargar)."""
    import yt_dlp
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "playlistend": limite,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(canal_url, download=False)
    entradas = info.get("entries") or []
    return info.get("title", canal_url), [
        e.get("id") for e in entradas if e and e.get("id")
    ]


def ciclo(max_nuevos_por_canal=2, dry_run=False):
    safe_print("=" * 60)
    safe_print("YOUTUBE MONITOR - CICLO AUTOMATICO (costo $0, local)")
    safe_print(f"  {ahora()}")
    if dry_run:
        safe_print("  [MODO DRY-RUN] Sin red, sin descargas, sin transcripcion ni logs")
    safe_print("=" * 60)

    if not verificar_dependencias():
        return 1

    canales = leer_canales()
    procesados = videos_ya_procesados()
    safe_print(f"[INFO] {len(procesados)} videos ya procesados en sesiones anteriores.")

    if not canales:
        prefix = "[DRY-RUN] " if dry_run else "[FIN] "
        safe_print(f"{prefix}Sin canales activos configurados en {CANALES}. Agrega URLs (sin #) para monitorear.")
        return 0

    if dry_run:
        safe_print(f"[DRY-RUN] Canales activos detectados: {len(canales)} (limite --max {max_nuevos_por_canal}/canal)")
        for canal in canales:
            safe_print(f"  - Se inspeccionaria canal: {canal}")
        safe_print("[DRY-RUN] Simulacion completada sin tocar canales reales ni subir/escribir archivos.")
        return 0

    total_nuevos = 0
    for canal in canales:
        try:
            titulo, ids = listar_videos_recientes(canal, limite=10)
        except Exception as e:
            safe_print(f"[ERROR] No se pudo leer canal {canal}: {e}")
            continue

        nuevos = [v for v in ids if v not in procesados][:max_nuevos_por_canal]
        safe_print(f"\n[CANAL] {titulo} ({len(ids)} recientes, {len(nuevos)} nuevos)")

        for vid in nuevos:
            url = f"https://www.youtube.com/watch?v={vid}"
            resultado = procesar_video(url)
            if resultado:
                total_nuevos += 1
                procesados.add(vid)
            time.sleep(3)  # pausa anti-bloqueo

    safe_print(f"\n[FIN] Videos nuevos transcritos en este ciclo: {total_nuevos}")
    safe_print(f"Resultados en: {OUT}")
    return 0


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Ciclo automatico local del monitor de YouTube (costo $0, sin cuentas)."
    )
    parser.add_argument(
        "--max",
        type=int,
        default=2,
        dest="maximo",
        help="Maximo de videos nuevos a procesar por canal (default: 2)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verifica dependencias, canales y estado local sin descargar ni consultar YouTube.",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    if args.maximo < 1:
        safe_print("[ERROR] --max debe ser >= 1")
        sys.exit(2)
    sys.exit(ciclo(max_nuevos_por_canal=args.maximo, dry_run=args.dry_run))
