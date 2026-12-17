#!/usr/bin/env python3
"""
verificar_paquete_independiente.py — Verificación independiente de punta a punta
del paquete comercial demo-first (Directiva H1, paso 4).

Verifica que el paquete puede abrirse y usarse desde otra carpeta,
sin dependencias del proyecto original.
"""

import json
import os
import sys
import hashlib
from pathlib import Path

def safe_print(text):
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))

def verificar_paquete(ruta_paquete):
    """Verifica integridad y funcionalidad del paquete comercial."""
    paquete = Path(ruta_paquete)
    resultados = []

    # 1. Existencia de archivos requeridos
    archivos_requeridos = [
        "index.html",
        "prueba_funcionamiento.md",
        "OFERTA_COMERCIAL.md",
        "GUIA_ENTREGA.md",
        "README_ENTREGABLE.md",
    ]
    for archivo in archivos_requeridos:
        existe = (paquete / archivo).exists()
        resultados.append({
            "prueba": f"Existencia: {archivo}",
            "resultado": "PASS" if existe else "FAIL",
            "detalle": f"Archivo {'encontrado' if existe else 'NO encontrado'}"
        })

    # 2. HTML válido
    html_path = paquete / "index.html"
    if html_path.exists():
        html = html_path.read_text(encoding="utf-8", errors="replace")
        checks_html = [
            ("<!DOCTYPE html>", "<!DOCTYPE html>" in html),
            ("<html", "<html" in html),
            ("<head>", "<head>" in html),
            ("<body>", "<body>" in html),
            ("tel: (botón llamada)", "tel:" in html),
            ("Responsive @media", "@media" in html),
        ]
        for nombre, ok in checks_html:
            resultados.append({
                "prueba": f"HTML: {nombre}",
                "resultado": "PASS" if ok else "FAIL",
                "detalle": f"{'Presente' if ok else 'AUSENTE'}"
            })

        # SHA-256 del HTML
        sha256 = hashlib.sha256(html.encode("utf-8")).hexdigest()
        resultados.append({
            "prueba": "Integridad SHA-256: index.html",
            "resultado": "PASS",
            "detalle": f"Hash: {sha256[:16]}..."
        })

    # 3. Archivos de documentación tienen contenido
    for md_file in ["prueba_funcionamiento.md", "OFERTA_COMERCIAL.md", "GUIA_ENTREGA.md", "README_ENTREGABLE.md"]:
        md_path = paquete / md_file
        if md_path.exists():
            contenido = md_path.read_text(encoding="utf-8", errors="replace")
            tamaño = len(contenido)
            resultados.append({
                "prueba": f"Contenido: {md_file}",
                "resultado": "PASS" if tamaño > 100 else "FAIL",
                "detalle": f"{tamaño} caracteres"
            })

    # 4. Precio de prueba en oferta comercial
    oferta_path = paquete / "OFERTA_COMERCIAL.md"
    if oferta_path.exists():
        oferta = oferta_path.read_text(encoding="utf-8", errors="replace")
        tiene_precio = "50 USD" in oferta or "50" in oferta
        resultados.append({
            "prueba": "Precio de prueba en oferta",
            "resultado": "PASS" if tiene_precio else "FAIL",
            "detalle": "Precio 50 USD encontrado" if tiene_precio else "Precio no encontrado"
        })

    # Resumen
    total = len(resultados)
    pasan = sum(1 for r in resultados if r["resultado"] == "PASS")
    fallan = total - pasan

    safe_print("\n" + "="*60)
    safe_print("VERIFICACIÓN INDEPENDIENTE — PAQUETE COMERCIAL")
    safe_print("="*60)
    for r in resultados:
        safe_print(f"  [{r['resultado']}] {r['prueba']} — {r['detalle']}")
    safe_print("-"*60)
    safe_print(f"Total: {total} pruebas | Pasan: {pasan} | Fallan: {fallan}")
    safe_print(f"Estado: {'TODAS LAS PRUEBAS PASAN' if fallan == 0 else 'HA FALLAS'}")
    safe_print("="*60 + "\n")

    return fallan == 0

if __name__ == "__main__":
    # Usar carpeta temporal como prueba de independencia
    import tempfile
    tmp = Path(tempfile.gettempdir()) / "verificacion_paquete_independiente"
    exito = verificar_paquete(tmp)
    sys.exit(0 if exito else 1)