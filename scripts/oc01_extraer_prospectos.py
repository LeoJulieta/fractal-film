# scripts/oc01_extraer_prospectos.py
# DIRECTIVA OC-01 (ChatGPT, 2026-12-03): extraer los 30 prospectos de los 3 lotes
# oficiales (15 peluquerias Madrid + 5 dentistas Madrid + 10 cafeterias Buenos Aires)
# con SOLO datos de los archivos originales (sin inventar nada - REGLA 6).
# Salida: out/oc01_prospectos.json
import json
import os
import re
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTACTOS = os.path.join(RAIZ, "out", "contacto_frio")
MOCKUPS = os.path.join(RAIZ, "out", "mockups")

LOTES = [
    ("lote_20261201_0941", "Madrid", "peluqueria"),
    ("lote_20261201_1205", "Madrid", "dentista"),
    ("lote_20261202_0019", "Buenos_Aires", "cafeteria"),
]


def limpiar(s):
    return re.sub(r"\s+", " ", s or "").strip()


def parse_archivo(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        txt = f.read()
    datos = {"archivo": os.path.relpath(path, RAIZ), "texto_len": len(txt)}
    m = re.search(r"^\s*#\s*Contacto:\s*(.+)$", txt, re.M)
    if not m:
        m = re.search(r"^\s*[-*#]*\s*(?:Nombre|Negocio|Comercio)\s*:\s*(.+)$", txt, re.M | re.I)
    if m:
        datos["nombre"] = limpiar(m.group(1))
    m = re.search(r"^\s*[-*]\s*Web\s*:\s*(\S+)", txt, re.M | re.I)
    if m:
        datos["web"] = limpiar(m.group(1)).upper()
    m = re.search(r"tel[eé]fono\s*:\s*([+\d][\d\s\-()]{6,})", txt, re.I)
    if m:
        datos["telefono"] = limpiar(m.group(1))
    m = re.search(r"direcci[oó]n\s*:\s*(.+)$", txt, re.M | re.I)
    if m:
        datos["direccion"] = limpiar(m.group(1))
    m = re.search(r"[Mm]ockup\s*:\s*(\S+)", txt)
    if m:
        datos["mockup_ref"] = limpiar(m.group(1))
    return datos, txt


def main():
    prospectos = []
    for lote, ciudad, rubro in LOTES:
        dir_lote = os.path.join(CONTACTOS, lote)
        if not os.path.isdir(dir_lote):
            print("FALTA lote", lote)
            continue
        for fn in sorted(os.listdir(dir_lote)):
            if not fn.endswith(".md"):
                continue
            datos, txt = parse_archivo(os.path.join(dir_lote, fn))
            nombre = datos.get("nombre") or re.sub(r"^contacto_\d+_", "", fn[:-3])
            # slug sin acentos (sin esto "Peluquería" -> "peluquer-a" y nunca matchea)
            base = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
            slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
            # match tolerante: exacto o por prefijo (los nombres de archivo de los
            # mockups a veces difieren levemente del nombre del contacto)
            html = os.path.join(MOCKUPS, slug + ".html")
            png = os.path.join(MOCKUPS, slug + ".png")
            if not os.path.exists(html):
                nslug = re.sub(r"-+", "-", slug)
                for fnm in os.listdir(MOCKUPS):
                    sm = re.sub(r"-+", "-", fnm[:-5])
                    if sm.startswith(nslug) or nslug.startswith(sm):
                        html = os.path.join(MOCKUPS, fnm)
                        png = os.path.join(MOCKUPS, fnm[:-5] + ".png")
                        break
            prospectos.append({
                "id": len(prospectos) + 1,
                "nombre": nombre,
                "rubro": rubro,
                "ciudad": ciudad,
                "lote": lote,
                "telefono": datos.get("telefono", ""),
                "direccion": datos.get("direccion", ""),
                "web_declarada": datos.get("web", ""),
                "mockup_html": os.path.relpath(html, RAIZ) if os.path.exists(html) else "",
                "mockup_png": os.path.relpath(png, RAIZ) if os.path.exists(png) else "",
                "fuente": datos["archivo"],
            })

    # hechos comprobados
    con_tel = sum(1 for p in prospectos if p["telefono"])
    con_html = sum(1 for p in prospectos if p["mockup_html"])
    con_png = sum(1 for p in prospectos if p["mockup_png"])
    sin_web = sum(1 for p in prospectos if p.get("web_declarada") == "NO")
    for p in prospectos:
        p["hechos"] = {
            "tiene_telefono": bool(p["telefono"]),
            "sin_web_declarada": p["web_declarada"] == "NO",
            "tiene_mockup_html": bool(p["mockup_html"]),
            "tiene_mockup_png": bool(p["mockup_png"]),
            "tiene_direccion": bool(p["direccion"]),
            "fuente_original": p["fuente"],
        }
        p["desconocidos"] = [
            "No se verifico si tiene web propia (solo la busqueda OSM original)",
            "No se verifico capacidad de pago real",
            "No hay datos de facturacion ni numero de empleados",
            "No se conoce si ya tiene contratado servicio web",
        ]

    salida = {
        "directiva": "OC-01",
        "fecha": "2026-12-03",
        "total_prospectos": len(prospectos),
        "resumen_hechos": {"con_telefono": con_tel, "con_mockup_html": con_html,
                           "con_mockup_png": con_png, "sin_web_declarada": sin_web},
        "prospectos": prospectos,
    }
    out = os.path.join(RAIZ, "out", "oc01_prospectos.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)
    print("OC01_JSON_OK total=%d telefono=%d html=%d png=%d" %
          (len(prospectos), con_tel, con_html, con_png))
    print("Salida:", out)
    # listar nombres para la matriz
    for p in prospectos:
        print("%02d | %-40s | %-11s | %-14s | tel=%s | html=%s" % (
            p["id"], p["nombre"][:40], p["rubro"], p["ciudad"],
            "SI" if p["telefono"] else "no",
            "SI" if p["mockup_html"] else "no"))


if __name__ == "__main__":
    main()
