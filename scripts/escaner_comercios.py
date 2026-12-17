"""
ESCANER DE COMERCIOS SIN WEB - Google Maps/OSM para prospeccion en frio
========================================================================
Encuentra negocios locales que NO tienen sitio web ni redes sociales
para ofrecerles servicios digitales (web, graficas, Google Business).

Fuentes (TODAS gratis):
  1. OpenStreetMap/Overpass API - SIN key, SIN costo, datos abiertos
     (campo "website" ausente = no tiene web)
  2. Google Places API - SOLO si hay GOOGLE_PLACES_API_KEY en .env
     (tier gratis 2026: $200/mes creditos)

Uso:
    python scripts/escaner_comercios.py --ciudad "Madrid" --tipo restaurant
    python scripts/escaner_comercios.py --ciudad "Buenos Aires" --tipo cafe --limite 20
    python scripts/escaner_comercios.py --listar-tipos
"""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "prospeccion"
OUT.mkdir(parents=True, exist_ok=True)

# Tags de Overpass por tipo de negocio (OSM)
TIPOS_OSM = {
    "restaurant": "amenity=restaurant",
    "restaurante": "amenity=restaurant",
    "cafe": "amenity=cafe",
    "cafeteria": "amenity=cafe",
    "bar": "amenity=bar",
    "tienda": "shop=supermarket|shop=convenience",
    "supermercado": "shop=supermarket",
    "panaderia": "shop=bakery",
    "peluqueria": "shop=hairdresser",
    "barberia": "shop=barber",
    "gimnasio": "leisure=fitness_centre",
    "hotel": "tourism=hotel",
    "farmacia": "amenity=pharmacy",
    "dentista": "amenity=dentist",
    "mecanico": "shop=car_repair",
    "floristeria": "shop=flowers",
    "libreria": "shop=books",
    "zapateria": "shop=shoes",
    "pizzeria": "amenity=restaurant;cuisine=pizza",
}


def load_env():
    env = {}
    f = ROOT / ".env"
    if f.exists():
        for linea in f.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def safe_print(text: str):
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def escanear_osm(ciudad: str, tipo: str, limite: int,
                 con_contacto: bool = False) -> list:
    """Busca negocios en OpenStreetMap SIN key y filtra los que no tienen website.

    Sintaxis correcta Overpass: node["amenity"="cafe"] (tag=valor separados).
    Patron documentado (dev.to 2026): pedir phone + [!"website"][!"contact:website"].
    con_contacto=True: exige phone o email (sin esto no se puede contactar).
    """
    tag_expr = TIPOS_OSM.get(tipo, f"shop={tipo}")
    # Condiciones: "|" separa alternativas (OR), ";" separa tags exigidos
    # (AND). Ej: "amenity=restaurant;cuisine=pizza" ->
    #   ["amenity"="restaurant"]["cuisine"="pizza"]
    condiciones = []
    for parte in tag_expr.split("|"):
        tags_and = []
        for kv in parte.split(";"):
            if "=" in kv:
                k, v = kv.split("=", 1)
                tags_and.append(f'["{k}"="{v}"]')
            else:
                tags_and.append(f'["{kv}"]')
        condiciones.append("".join(tags_and))
    # Filtro de contacto: exige telefono O email para poder prospectar.
    # NOTA: Overpass NO acepta ["a"|"b"] para alternar keys (error 400
    # "'|' found" verificado 2026-12-01) -> lineas separadas en union.
    contactos = (["phone", "email"] if con_contacto else [""])
    # Union de queries: linea por (condicion x contacto x elemento)
    queries_internas = []
    for c in condiciones:
        for ct in contactos:
            ct_f = f'["{ct}"]' if ct else ""
            for elem in ("node", "way"):
                queries_internas.append(
                    f'  {elem}{c}{ct_f}[!"website"][!"contact:website"]'
                    f'(area.searchArea);'
                )

    query = f"""
[out:json][timeout:60];
area[name="{ciudad}"]->.searchArea;
(
{chr(10).join(queries_internas)}
);
out tags {limite * 3};
"""
    url = "https://overpass-api.de/api/interpreter"
    data = urllib.parse.urlencode({"data": query}).encode()
    # Reintentos con backoff: Overpass publico da 429/502 cuando esta saturado
    d = None
    for intento in range(4):
        req = urllib.request.Request(url, data=data,
                                     headers={"User-Agent":
                                              "ComerciosScanner/1.0 (proyecto local)"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.loads(r.read().decode("utf-8"))
            break
        except Exception as e:
            safe_print(f"  [reintento {intento+1}/4] Overpass: {e}")
            if intento < 3:
                time.sleep(15 * (intento + 1))  # backoff 15/30/45 s
    if d is None:
        safe_print("[ERROR] Overpass no respondio tras 4 intentos.")
        return []

    comercios = []
    for el in d.get("elements", []):
        tags = el.get("tags", {})
        nombre = tags.get("name")
        if not nombre:
            continue
        # Excluir cadenas/franquicias conocidas
        if tags.get("brand") or tags.get("operator"):
            continue
        # FILTRO CLAVE: no tiene website ni redes
        web = tags.get("website") or tags.get("contact:website")
        has_social = any(k in tags for k in (
            "contact:facebook", "contact:instagram", "contact:twitter",
            "contact:youtube", "contact:tiktok"))
        if web or has_social:
            continue
        comercios.append({
            "nombre": nombre,
            "tipo": tags.get("shop") or tags.get("amenity") or tipo,
            "direccion": (tags.get("addr:street", "") + " " +
                          tags.get("addr:housenumber", "")).strip(),
            "telefono": tags.get("phone") or tags.get("contact:phone", ""),
            "email": tags.get("email") or tags.get("contact:email", ""),
            "ciudad": ciudad,
            "coordenadas": [el.get("lat"), el.get("lon")],
            "tiene_web": False,
            "tiene_redes": False,
            "fuente": "OpenStreetMap",
        })
        if len(comercios) >= limite:
            break
    return comercios


def escanear_google_places(ciudad: str, tipo: str, limite: int, key: str) -> list:
    """Google Places Text Search - SOLO si hay key (tier gratis $200/mes)."""
    url = ("https://places.googleapis.com/v1/places:searchText"
           f"?textQuery={urllib.parse.quote(tipo + ' en ' + ciudad)}"
           f"&pageSize={min(limite, 20)}")
    req = urllib.request.Request(url, headers={
        "X-Goog-Api-Key": key,
        "X-Goog-FieldMask": "places.displayName,places.websiteUri,"
                            "places.nationalPhoneNumber,places.formattedAddress",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        safe_print(f"[ERROR] Google Places: {e}")
        return []

    comercios = []
    for p in d.get("places", []):
        nombre = p.get("displayName", {}).get("text", "")
        web = p.get("websiteUri")
        # Google no da redes en este campo mask; tratamos web=null como objetivo
        if not nombre or web:
            continue
        comercios.append({
            "nombre": nombre,
            "tipo": tipo,
            "direccion": p.get("formattedAddress", ""),
            "telefono": p.get("nationalPhoneNumber", ""),
            "ciudad": ciudad,
            "tiene_web": False,
            "tiene_redes": None,  # desconocido en este fieldmask
            "fuente": "GooglePlaces",
        })
    return comercios


def main():
    ap = argparse.ArgumentParser(description="Escanner de comercios sin web")
    ap.add_argument("--ciudad", type=str)
    ap.add_argument("--tipo", type=str, default="restaurant")
    ap.add_argument("--limite", type=int, default=15)
    ap.add_argument("--con-contacto", action="store_true",
                    help="Exige telefono o email (sin esto no se puede contactar)")
    ap.add_argument("--listar-tipos", action="store_true")
    a = ap.parse_args()

    if a.listar_tipos:
        print("Tipos disponibles (fuente OSM):")
        for t in TIPOS_OSM:
            print(f"  - {t}")
        return

    if not a.ciudad:
        print("Usa --ciudad o --listar-tipos")
        return

    env = load_env()
    gkey = env.get("GOOGLE_PLACES_API_KEY", "")

    safe_print(f"\nEscaneando: {a.tipo} en {a.ciudad}")
    safe_print(f"Fuente: {'Google Places + OSM' if gkey else 'OpenStreetMap (gratis, sin key)'}")

    comercios = []
    if gkey:
        comercios = escanear_google_places(a.ciudad, a.tipo, a.limite, gkey)
        safe_print(f"  Google Places: {len(comercios)} sin web")
    if len(comercios) < a.limite:
        osm = escanear_osm(a.ciudad, a.tipo, a.limite - len(comercios),
                           con_contacto=a.con_contacto)
        safe_print(f"  OpenStreetMap: {len(osm)} sin web ni redes")
        # dedupe por nombre
        vistos = {c["nombre"].lower() for c in comercios}
        comercios.extend(c for c in osm if c["nombre"].lower() not in vistos)

    # Guardar
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    f = OUT / f"comercios_{a.ciudad}_{a.tipo}_{ts}.json"
    f.write_text(json.dumps(comercios, indent=2, ensure_ascii=False), encoding="utf-8")

    safe_print(f"\nTOTAL: {len(comercios)} comercios SIN WEB en {a.ciudad}")
    for c in comercios[:10]:
        tel = c.get('telefono', '') or 'sin telefono'
        safe_print(f"  - {c['nombre']} ({c['tipo']}) | {tel}")
    safe_print(f"\nGuardado: {f}")
    safe_print("Siguiente paso: python scripts/generador_ofertas.py --dolor \"...\" para crear la propuesta")


if __name__ == "__main__":
    main()
