#!/usr/bin/env python3
"""Verificador reproducible OC-10. Costo $0, sin red, sin efectos externos.
Uso: python scripts/oc10_verificar.py  -> imprime PASS/FAIL por prueba.
"""
import hashlib
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ORIG = BASE / "out" / "OC08_PORTFOLIO"
CAND = BASE / "out" / "OC10_PORTFOLIO_CANDIDATO"

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


# 1. Integridad del original OC-08 (portfolio.html intacto)
check("R0 original OC-08 portfolio.html intacto (hash D0BEA1...)",
      sha(ORIG / "portfolio.html") == "D0BEA1A9274D9A997A1C43A7A0D43BC2782F9BAF465A1BEB91032E2104554F47")

html = (CAND / "portfolio.html").read_text(encoding="utf-8")

# 2. Enlaces internos existentes (R1)
links = re.findall(r'(?:href|src)="([^"#]+)"', html)
missing = [l for l in links if not (CAND / l).exists()]
check("R1 enlaces internos existen (offline)", not missing, f"{len(links)} refs, faltantes={missing}")

# 3. Aviso R2 visible
check("R2 aviso demos independientes presente",
      "Demostraciones conceptuales independientes" in html and "aval de los negocios" in html)

# 4. Sin promesas temporales (R3)
check("R3 sin '24h' ni promesas temporales",
      "24h" not in html and "24 horas" not in html and "Plazo de entrega a acordar" in html)

# 5. Identificación prestador (R4) — marcador, no identidad ficticia
check("R4 marcador identificación pendiente",
      "[IDENTIFICACIÓN DEL PRESTADOR PENDIENTE DE CONFIRMACIÓN]" in html)
check("R4 nota de datos del formulario", "no envíes información sensible" in html)

# 6. Formulario Netlify Forms (R5) sin transmisión
check("R5 form method POST", 'method="POST"' in html)
check("R5 form-name identificado", 'name="form-name"' in html)
check("R5 honeypot antispam", "netlify-honeypot" in html and 'name="bot-field"' in html)
check("R5 validación HTML requerida", html.count('required') >= 3)
check("R5 sin simular recepción", "aún NO está conectado" in html)

# 7. Sin referencias externas
ext = re.findall(r'https?://[^"\s>]+', html)
check("Sin referencias externas (offline)", not ext, str(ext))

# 8. Sin datos personales/secretos (emails/telefonos de contacto propio)
#    Se permiten placeholders genéricos de ejemplo (ejemplo.com) usados en la UI.
emails = re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+', html)
reales = [e for e in emails if "ejemplo.com" not in e]
check("Sin emails ni secretos en el HTML", not reales, f"reales={reales}")

# 9. Precio como oferta
check("Precio identificado como oferta, no venta",
      "Precio de oferta" in html and "no es una venta ni un ingreso cobrado" in html)
check("Sin promesa de resultados", "conversiones" not in html.lower() or "No prometer" in html)

# 10. Imágenes existen
imgs = re.findall(r'src="([^"]+\.png)"', html)
missing_img = [i for i in imgs if not (CAND / i).exists()]
check("Imágenes existen", not missing_img, f"{len(imgs)} imgs, faltantes={missing_img}")

# Resumen
fails = [r for r in results if not r[1]]
print(f"\nTOTAL: {len(results) - len(fails)}/{len(results)} PASS")
sys.exit(1 if fails else 0)
