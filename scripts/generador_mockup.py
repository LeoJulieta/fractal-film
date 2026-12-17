"""
MOCKUP DEMO-FIRST - Landing HTML personalizada por comercio (gratuito)
=======================================================================
Metodo documentado 2026: construir la homepage del prospect ANTES de
contactarlo y mandar el link. El mockup ES la venta (skipthepitch 2026).

Genera una landing de 1 pagina HTML con:
  - Nombre y ciudad del comercio (datos OSM verificados)
  - Servicios tipicos del rubro
  - Telefono clickeable (tel:)
  - Estilo moderno, responsive, sin dependencias externas (1 archivo)

Uso:
  python scripts/generador_mockup.py --lista out/prospeccion/comercios_*.json
  python scripts/generador_mockup.py --lista <archivo> --solo 3
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "mockups"
OUT.mkdir(parents=True, exist_ok=True)

# Edge headless: captura PNG gratis y local (sin APIs de pago)
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# Servicios por rubro (especificos por tipo de negocio, editables por el usuario despues)
SERVICIOS = {
    "hairdresser": ["Corte y peinado", "Coloracion y mechas",
                    "Tratamiento capilar", "Peinado de novias"],
    "barber": ["Corte caballero", "Barba y perfilado", "Afeitado clasico",
               "Arreglo de cejas"],
    "dentist": ["Limpieza dental", "Blanqueamiento", "Implantes dentales",
                "Ortodoncia", "Endodoncia", "Estetica dental"],
    "cafe": ["Cafe de especialidad", "Desayunos", "Reposteria",
             "Terraza", "WiFi gratis"],
    "restaurant": ["Menu del dia", "Cocina de temporada", "Reservas",
                   "Eventos privados", "Carta de vinos"],
    "pizzeria": ["Pizzas al horno de leña", "Para llevar", "Delivery propio",
                 "Combos familiar", "Bebidas"],
    "supermarket": ["Productos frescos", "Carniceria", "Verduleria",
                    "Limpieza del hogar", "Bebidas"],
    "default": ["Servicio principal", "Atencion personalizada",
                "Cita previa", "Calidad garantizada"],
}

# Etiqueta en espanol del rubro (el tag OSM es ingles: hairdresser, etc.)
ETIQUETAS = {
    "hairdresser": "Peluqueria", "barber": "Barberia", "dentist": "Clinica Dental",
    "cafe": "Cafeteria", "restaurant": "Restaurante", "pizzeria": "Pizzeria",
    "supermarket": "Supermercado", "hairdressers": "Peluqueria",
    "beauty": "Centro de belleza", "default": "Negocio local",
}


def safe_print(text: str):
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def slugify(nombre: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return "".join(c if c.isalnum() else "-" for c in s).strip("-").lower()


def landing_html(c: dict) -> str:
    nombre = c.get("nombre", "Negocio")
    ciudad = c.get("ciudad", "")
    tipo = c.get("tipo", "default")
    etiqueta = ETIQUETAS.get(tipo, ETIQUETAS["default"])
    tel = c.get("telefono", "")
    dir_ = c.get("direccion", "").strip()
    servicios = SERVICIOS.get(tipo, SERVICIOS["default"])
    tel_href = "tel:" + "".join(ch for ch in tel if ch.isdigit() or ch == "+") if tel else ""

    servicios_html = "\n".join(
        f'      <div class="svc">{s}</div>' for s in servicios)
    tel_block = (
        f'      <a class="cta" href="{tel_href}">Llamar: {tel}</a>'
        if tel else "")
    dir_block = f'<p class="dir">{dir_}</p>' if dir_ else ""

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{nombre} - {ciudad}</title>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; color:#1a1a2e;
         background:#faf9f7; line-height:1.6; }}
  .hero {{ background: linear-gradient(135deg,#1a1a2e 0%,#16213e 100%);
           color:#fff; padding:80px 24px; text-align:center; }}
  .hero h1 {{ font-size:2.6rem; margin-bottom:12px; letter-spacing:-1px; }}
  .hero .tag {{ color:#e94560; font-weight:600; text-transform:uppercase;
                font-size:.85rem; letter-spacing:3px; }}
  .hero p {{ opacity:.85; font-size:1.15rem; max-width:520px;
             margin:16px auto 0; }}
  .svcs {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
           gap:16px; max-width:880px; margin:-40px auto 0; padding:0 24px;
           position:relative; }}
  .svc {{ background:#fff; border-radius:14px; padding:28px 22px;
          box-shadow:0 8px 30px rgba(0,0,0,.08); font-weight:600;
          text-align:center; border-top:4px solid #e94560; }}
  .contact {{ text-align:center; padding:56px 24px; }}
  .contact h2 {{ font-size:1.8rem; margin-bottom:8px; }}
  .dir {{ color:#666; margin-bottom:20px; }}
  .cta {{ display:inline-block; background:#e94560; color:#fff !important;
          padding:16px 40px; border-radius:50px; font-size:1.1rem;
          font-weight:700; text-decoration:none; }}
  .cta:hover {{ background:#c73652; }}
  footer {{ background:#1a1a2e; color:#aaa; text-align:center;
            padding:22px; font-size:.85rem; }}
  @media (max-width:600px) {{ .hero h1 {{ font-size:1.9rem; }} }}
</style>
</head>
<body>
  <section class="hero">
    <div class="tag">{etiqueta}</div>
    <h1>{nombre}</h1>
    <p>En {ciudad}. Calidad, trato cercano y lo que mejor sabe hacer:
       {servicios[0].lower()}.</p>
  </section>
  <section class="svcs">
{servicios_html}
  </section>
  <section class="contact">
    <h2>Pide tu cita</h2>
    {dir_block}
    {tel_block}
  </section>
  <footer>&copy; {nombre} - {ciudad} | Pagina de muestra</footer>
</body>
</html>
"""


def capturar_png(html_path: Path) -> Path:
    """Captura el mockup a PNG con Edge headless (gratis, local).

    El PNG sirve para enviar directo por WhatsApp/email (el HTML no se
    previsualiza en chats). Devuelve la ruta o None si Edge falta.
    """
    import os
    if not os.path.exists(EDGE):
        return None
    png_path = html_path.with_suffix(".png")
    try:
        subprocess.run(
            [EDGE, "--headless", "--disable-gpu", "--hide-scrollbars",
             "--no-first-run", "--no-sandbox",
             "--window-size=900,920",
             "--screenshot=%s" % png_path,
             html_path.as_uri()],
            capture_output=True, timeout=60)
        return png_path if png_path.exists() else None
    except Exception:  # noqa: BLE001
        return None


def main():
    ap = argparse.ArgumentParser(description="Mockups demo-first por comercio")
    ap.add_argument("--lista", required=True, help="JSON del escaner")
    ap.add_argument("--solo", type=int, default=0,
                    help="Generar solo los primeros N (0 = todos)")
    ap.add_argument("--png", action="store_true",
                    help="Capturar PNG con Edge headless (para WhatsApp/email)")
    a = ap.parse_args()

    f = Path(a.lista)
    if not f.exists():
        safe_print("[ERROR] No existe: %s" % a.lista)
        return 1
    comercios = json.loads(f.read_text(encoding="utf-8"))
    if a.solo:
        comercios = comercios[:a.solo]

    safe_print("Generando %d mockups demo-first..." % len(comercios))
    generados = []
    pngs = 0
    for i, c in enumerate(comercios, 1):
        slug = slugify(c.get("nombre", "negocio"))
        archivo = OUT / f"{slug}.html"
        archivo.write_text(landing_html(c), encoding="utf-8")
        png = ""
        if a.png:
            p = capturar_png(archivo)
            if p:
                png = str(p)
                pngs += 1
        generados.append({"nombre": c.get("nombre"), "archivo": str(archivo),
                          "png": png, "telefono": c.get("telefono", "")})
        safe_print("  [%d/%d] %s -> %s%s" % (
            i, len(comercios), c.get("nombre"), archivo.name,
            " +PNG" if png else ""))

    indice = OUT / "indice_mockups.json"
    indice.write_text(json.dumps(generados, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    safe_print("\n[OK] %d mockups HTML%s en %s" % (
        len(generados),
        " + %d PNG" % pngs if a.png else "",
        OUT))
    safe_print("Indice: %s" % indice)
    return 0


if __name__ == "__main__":
    sys.exit(main())
