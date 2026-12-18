# -*- coding: utf-8 -*-
"""
Genera MANIFIESTO_SHA256.txt del paquete comercial (P1).
Hash de todos los archivos del paquete (excepto el manifiesto mismo), UTF-8, fechas.
Costo USD 0. Sin modificar el contenido.
"""
import hashlib
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "out", "paquete_comercial_shorts")
MANIFIESTO = os.path.join(PKG, "MANIFIESTO_SHA256.txt")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not os.path.isdir(PKG):
        print("ERROR: no existe el paquete: %s" % PKG)
        return 1
    files = []
    for dirpath, _dirnames, filenames in os.walk(PKG):
        for fn in filenames:
            if fn == os.path.basename(MANIFIESTO):
                continue
            files.append(os.path.join(dirpath, fn))
    files.sort()
    if not files:
        print("ERROR: no hay archivos en el paquete")
        return 1
    lines = []
    lines.append("MANIFIESTO_SHA256 - paquete comercial Shorts")
    lines.append("Generado: %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    lines.append("Archivos: %d" % len(files))
    lines.append("")
    lines.append("SHA-256                                                          tamaño      archivo")
    for p in files:
        rel = os.path.relpath(p, PKG)
        lines.append("%s  %10d  %s" % (sha256(p), os.path.getsize(p), rel))
    lines.append("")
    lines.append("Nota: el manifiesto no se incluye a sí mismo. Verificar con:")
    lines.append("  python scripts/verificar_manifiesto_paquete.py")
    with open(MANIFIESTO, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("OK: %d archivos, manifiesto en %s" % (len(files), MANIFIESTO))
    return 0


if __name__ == "__main__":
    sys.exit(main())