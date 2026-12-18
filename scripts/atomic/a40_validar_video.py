# -*- coding: utf-8 -*-
"""
a40_validar_video.py — Validador de archivos de video (stdlib + ffprobe).
Verifica: existencia, extension .mp4, stream de video, stream de audio,
duracion y tamano. Uso:
    python a40_validar_video.py ruta/al/video.mp4 [--json]
Exit codes: 0=valido, 1=invalido, 2=error de entrada.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

EXIT_OK, EXIT_INVALIDO, EXIT_ERROR = 0, 1, 2


def ffprobe_stream(ruta):
    """Devuelve dict con streams/duracion via ffprobe, o None si no hay ffprobe."""
    if not shutil.which("ffprobe"):
        return None
    cmd = [
        "ffprobe", "-v", "error",
        "-print_format", "json",
        "-show_format", "-show_streams",
        ruta,
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if out.returncode != 0:
            return {"_error": out.stderr.strip()[:200]}
        return json.loads(out.stdout)
    except Exception as e:  # noqa: BLE001
        return {"_error": str(e)[:200]}


def validar(ruta):
    """Devuelve (ok: bool, detalles: dict)."""
    detalles = {"archivo": ruta, "checks": []}

    def add(nombre, ok, dato=""):
        detalles["checks"].append({"check": nombre, "ok": bool(ok), "dato": str(dato)})
        return ok

    ok = True
    ok &= add("existe", os.path.isfile(ruta))
    if not os.path.isfile(ruta):
        return False, detalles
    ok &= add("tamano>0", os.path.getsize(ruta) > 0, f"{os.path.getsize(ruta)} bytes")
    ok &= add("extension_mp4", ruta.lower().endswith(".mp4"), os.path.splitext(ruta)[1])

    info = ffprobe_stream(ruta)
    if info is None:
        # Sin ffprobe: fallback estatico (firma ftyp MP4 en los primeros bytes).
        with open(ruta, "rb") as f:
            firma = f.read(12)
        ok &= add("firma_ftyp_mp4", b"ftyp" in firma[4:12], firma[4:12].decode("latin1", "replace"))
        detalles["modo"] = "estatico_sin_ffprobe"
        detalles["nota"] = "video/audio no verificables sin ffprobe"
        return bool(ok), detalles

    if info.get("_error"):
        ok &= add("ffprobe_ok", False, info["_error"])
        return False, detalles

    codecs_video = {s.get("codec_name") for s in info.get("streams", [])
                    if s.get("codec_type") == "video"}
    codecs_audio = {s.get("codec_name") for s in info.get("streams", [])
                    if s.get("codec_type") == "audio"}
    ok &= add("tiene_video", bool(codecs_video), ",".join(sorted(codecs_video)))
    ok &= add("tiene_audio", bool(codecs_audio), ",".join(sorted(codecs_audio)))

    dur = info.get("format", {}).get("duration")
    if dur:
        ok &= add("duracion_s", float(dur) > 0, dur)
    detalles["duracion_s"] = dur
    detalles["alto"] = next((s.get("height") for s in info.get("streams", [])
                             if s.get("codec_type") == "video"), None)
    detalles["modo"] = "ffprobe"
    return bool(ok), detalles


def main():
    ap = argparse.ArgumentParser(description="Valida un archivo de video MP4.")
    ap.add_argument("archivo")
    ap.add_argument("--json", action="store_true", help="Salida en JSON")
    args = ap.parse_args()

    ok, detalles = validar(args.archivo)
    if args.json:
        print(json.dumps({"valido": ok, **detalles}, ensure_ascii=False, indent=2))
    else:
        for c in detalles["checks"]:
            marca = "PASS" if c["ok"] else "FAIL"
            print(f"[{marca}] {c['check']}: {c['dato']}")
        print("RESULTADO:", "VALIDO" if ok else "INVALIDO")
    return EXIT_OK if ok else EXIT_INVALIDO


if __name__ == "__main__":
    sys.exit(main())
