# -*- coding: utf-8 -*-
"""
Verifica MANIFIESTO_SHA256.txt del paquete comercial (P1).
Re-hash de cada archivo y comparación. Fail-closed: cualquier diferencia = exit 1.
Costo USD 0.
"""
import hashlib
import os
import sys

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
    if not os.path.isfile(MANIFIESTO):
        print("FAIL: no existe %s" % MANIFIESTO)
        return 1
    ok = 0
    fallos = []
    with open(MANIFIESTO, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("MANIFIESTO") or line.startswith("Generado") \
                    or line.startswith("Archivos") or line.startswith("SHA-256") \
                    or line.startswith("Nota") or line.startswith("  "):
                continue
            partes = line.split()
            if len(partes) < 3:
                continue
            esperado, tam, rel = partes[0], partes[1], partes[2]
            # el formato es "hash tam rel" pero el rel puede tener espacios; reconstruir
            rel = " ".join(partes[2:])
            p = os.path.join(PKG, rel)
            if not os.path.isfile(p):
                fallos.append("FALTA: %s" % rel)
                continue
            if str(os.path.getsize(p)) != tam:
                fallos.append("TAMANO: %s" % rel)
                continue
            if sha256(p) != esperado:
                fallos.append("HASH: %s" % rel)
                continue
            ok += 1
    for f in fallos:
        print("FALLO:", f)
    print("VERIFICADO: %d OK, %d fallos" % (ok, len(fallos)))
    return 0 if not fallos else 1


if __name__ == "__main__":
    sys.exit(main())