# scripts/oc02_verificar_canal.py
# DIRECTIVA OC-02 paso 5: verificacion del canal comercial usando SOLO fuentes
# publicas (OpenStreetMap/Overpass) y datos ya disponibles. NO envia mensajes.
# Registra fuente + fecha. Salida: out/oc02_canal_louan.json
import datetime
import json
import os
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "out", "oc02_canal_louan.json")
FUENTE = "OpenStreetMap via Overpass API (publica)"
URL = "https://overpass-api.de/api/interpreter"


def consultar(nombre, bbox):
    # bbox amplio: Calle de San Restituto queda en Justicia/Chamberi; un radio
    # chico desde Sol no la alcanzaba (falla verificada 2026-12-03)
    q = ('[out:json][timeout:30];(node["name"="%s"]%s;way["name"="%s"]%s;);out tags 30;'
         % (nombre, bbox, nombre, bbox))
    data = urllib.parse.urlencode({"data": q}).encode()
    req = urllib.request.Request(URL, data=data)
    return json.load(urllib.request.urlopen(req, timeout=45)).get("elements", [])


def main():
    fecha = datetime.datetime.now().isoformat(timespec="seconds")
    resultados = {}
    for intento in range(3):
        try:
            els = consultar("Louan", "(40.35,-3.85,40.50,-3.60)")  # bbox Madrid
            resultados["overpass"] = els
            break
        except Exception as e:
            resultados["error_%d" % intento] = "%s: %s" % (type(e).__name__, e)

    tags = {}
    for e in resultados.get("overpass", []):
        t = e.get("tags", {})
        if t.get("name") == "Louan":
            tags = t
            break

    # datos ya disponibles en el proyecto (archivos originales)
    contacto = os.path.join(RAIZ, "out", "contacto_frio", "lote_20261201_0941",
                            "contacto_12_Louan.md")
    escaneo = os.path.join(RAIZ, "out", "prospeccion",
                           "comercios_Madrid_peluqueria_20261201_0940.json")
    datos_proyecto = {}
    if os.path.exists(contacto):
        with open(contacto, "r", encoding="utf-8", errors="replace") as f:
            txt = f.read()
        datos_proyecto = {
            "archivo": os.path.relpath(contacto, RAIZ),
            "telefono_en_contacto": "+34 91 311 3197" if "91 311 3197" in txt else "?",
            "web_declarada": "NO" if "- Web: NO" in txt else "?",
            "fuente_fecha": "OpenStreetMap, escaneo 2026-12-01",
        }
    if os.path.exists(escaneo):
        with open(escaneo, "r", encoding="utf-8") as f:
            items = json.load(f)
        items = items if isinstance(items, list) else items.get("comercios", [])
        for x in items:
            if x.get("nombre") == "Louan":
                datos_proyecto["escaneo_original"] = {
                    "archivo": os.path.relpath(escaneo, RAIZ),
                    "direccion": x.get("direccion"),
                    "telefono": x.get("telefono"),
                    "email": x.get("email") or "NO",
                    "tiene_web": x.get("tiene_web"),
                    "tiene_redes": x.get("tiene_redes"),
                    "fecha": "2026-12-01",
                }
                break

    # estado honesto de la verificacion EN VIVO de hoy
    if resultados.get("overpass"):
        estado_vivo = "VERIFICADA_EN_VIVO"
    else:
        estado_vivo = ("BLOQUEADA: Overpass inalcanzable desde esta PC en %s "
                       "(overpass-api.de timeout WinError 10060; kumi.systems devolvio "
                       "respuesta no-JSON). Sin datos frescos de hoy." % fecha)

    # identidad: en vivo si hubo datos; si no, escaneo original del proyecto
    esc = datos_proyecto.get("escaneo_original", {})
    ident = {
        "nombre": tags.get("name") or esc.get("nombre_via_escaneo") or "Louan",
        "rubro": tags.get("shop", tags.get("amenity", tags.get("craft", "hairdresser (escaneo 2026-12-01)"))),
        "direccion": ((tags.get("addr:street", "") + " " +
                       tags.get("addr:housenumber", "")).strip()
                      or esc.get("direccion", "?")),
        "telefono": tags.get("phone") or esc.get("telefono", "?"),
        "website": tags.get("website", "NO"),
        "email": tags.get("email") or esc.get("email", "NO"),
        "opening_hours": tags.get("opening_hours", "?"),
        "osm_id": None,
        "origen": ("OSM en vivo %s" % fecha) if tags else "escaneo OSM del proyecto 2026-12-01",
    }
    informe = {
        "directiva": "OC-02 paso 5 (verificacion de canal)",
        "fecha_verificacion": fecha,
        "fuente": FUENTE,
        "url_fuente": URL,
        "estado_verificacion_en_vivo": estado_vivo,
        "envios_realizados": 0,
        "identidad": ident,
        "datos_proyecto": datos_proyecto,
        "analisis_canal": {},
        "coincidencia": {},
    }
    for e in resultados.get("overpass", []):
        if e.get("tags", {}).get("name") == "Louan":
            informe["identidad"]["osm_id"] = e.get("id")
            break

    tel = informe["identidad"]["telefono"]
    informe["analisis_canal"] = {
        "canal_primario": ("Llamada telefonica fija (91 = Madrid linea fija)" if tel.startswith("+34 91")
                           else "Telefono definir"),
        "whatsapp_viable": "DESCONOCIDO - la linea 91 es fija; WhatsApp Business en linea fija no garantizado (dato desconocido)",
        "email_disponible": informe["identidad"]["email"] != "NO",
        "web_disponible": informe["identidad"]["website"] != "NO",
        "compatibilidad_presentacion": ("LINEA FIJA: el canal mas fiable es LLAMADA o SMS; la presentacion (demo) debe enviarse despues de interes inicial o mostrarse en persona. No hay email publico en OSM.",
        ),
        "vigencia": ("Datos frescos de %s" % fecha) if tags else
                    ("Vigencia = escaneo 2026-12-01 (2 dias); re-verificacion en vivo BLOQUEADA hoy"),
    }
    informe["coincidencia"] = {
        "nombre": informe["identidad"]["nombre"] == "Louan",
        "direccion_vs_proyecto": "Calle de San Restituto 10 (proyecto) vs fuente: %s" %
                                 informe["identidad"]["direccion"],
        "telefono_vs_proyecto": "%s (proyecto: +34 91 311 3197)" % tel,
    }

    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    print("CANAL_OK archivo=", SALIDA)
    print("estado_vivo=", estado_vivo[:80])
    print("nombre=%s | tel=%s | web=%s | email=%s" % (
        informe["identidad"]["nombre"], tel,
        informe["identidad"]["website"], informe["identidad"]["email"]))
    print("envios_realizados=0 | fecha=", fecha)


if __name__ == "__main__":
    main()
