"""Debug: imprime la query exacta que genera escaner_comercios."""
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("esc", "scripts/escaner_comercios.py")
m = importlib.util.module_from_spec(spec)
sys.modules["esc"] = m
spec.loader.exec_module(m)

# Replica fielmente escanear_osm() hasta la query (sin request)
tag_expr = m.TIPOS_OSM.get("peluqueria", "shop=peluqueria")
condiciones = []
for parte in tag_expr.split("|"):
    if "=" in parte:
        k, v = parte.split("=", 1)
        condiciones.append('["%s"="%s"]' % (k, v))
    else:
        condiciones.append('["%s"]' % parte)
contacto = '["phone"|"contact:phone"|"email"|"contact:email"]'
queries_internas = [
    "  node%s%s[!\"website\"][!\"contact:website\"](area.searchArea);\n"
    "  way%s%s[!\"website\"][!\"contact:website\"](area.searchArea);"
    % (c, contacto, c, contacto)
    for c in condiciones
]
query = (
    "\n[out:json][timeout:60];\n"
    'area[name="Madrid"]->.searchArea;\n'
    "(\n" + "\n".join(queries_internas) + "\n);\n"
    "out tags 45;\n"
)
print("QUERY GENERADA:")
print(query)

# Enviar y mostrar error real si lo hay
import urllib.parse
import urllib.request
import urllib.error

data = urllib.parse.urlencode({"data": query}).encode()
req = urllib.request.Request(
    "https://overpass-api.de/api/interpreter", data=data,
    headers={"User-Agent": "ComerciosScanner/1.0 (proyecto local)"})
try:
    r = urllib.request.urlopen(req, timeout=90)
    print("OK bytes:", len(r.read()))
except urllib.error.HTTPError as e:
    print("HTTP", e.code)
    print(e.read().decode("utf-8", errors="replace")[:800])
except Exception as e:
    print("OTRO ERROR:", e)
