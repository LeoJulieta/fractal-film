# scripts/oc01_puntuar.py
# DIRECTIVA OC-01: matriz de puntuacion 0-100 REPRODUCIBLE sobre out/oc01_prospectos.json.
# Criterios y ponderaciones explicitos (separados en HECHOS vs INFERENCIAS).
# Salida: out/oc01_matriz.json + tabla por consola.
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRADA = os.path.join(RAIZ, "out", "oc01_prospectos.json")

# ---- PONDERACIONES (suma maxima = 100) ----
# C1 Contactabilidad (HECHO): telefono presente en archivo original
C1_MAX = 18
# C2 Evidencia demo (HECHO): mockup HTML+PNG listo (+ paquete comercial verificado = max)
C2_MAX = 25
C2_PAQUETE = 25       # Louan: mockup + paquete out/paquete_comercial_louan 17/17 PASS
C2_MOCKUP = 18        # mockup HTML+PNG
C2_SOLO_HTML = 8
C2_NINGUNO = 0
# C3 Poder de pago del rubro (INFERENCIA - sin datos de facturacion reales)
C3 = {"dentista": 22, "peluqueria": 17, "cafeteria": 11}
C3_MAX = 22
# C4 Necesidad de web por rubro (INFERENCIA - logica de negocio)
C4 = {"dentista": 15, "peluqueria": 12, "cafeteria": 8}
C4_MAX = 15
# C5 Senal de actividad verificable (HECHO): Web NO en OSM + telefono = max
C5_CON_TEL = 10
C5_SIN_TEL = 3
C5_MAX = 10
# C6 Exclusividad del mockup (HECHO): mockup propio y no compartido
C6_EXCLUSIVO = 10
C6_COMPARTIDO = 0
C6_MAX = 10

PAQUETE_VERIFICADO = {"louan"}  # unicos con paquete comercial 17/17 PASS


def main():
    with open(ENTRADA, "r", encoding="utf-8") as f:
        data = json.load(f)

    # detectar mockups compartidos (mismo archivo html para 2+ prospectos)
    uso = {}
    for p in data["prospectos"]:
        h = p["mockup_html"]
        if h:
            uso[h] = uso.get(h, 0) + 1

    filas = []
    for p in data["prospectos"]:
        slug = os.path.splitext(os.path.basename(p["mockup_html"]))[0] if p["mockup_html"] else ""
        c1 = C1_MAX if p["telefono"] else 0
        if slug in PAQUETE_VERIFICADO:
            c2 = C2_PAQUETE
        elif p["mockup_png"] and p["mockup_html"]:
            c2 = C2_MOCKUP
        elif p["mockup_html"]:
            c2 = C2_SOLO_HTML
        else:
            c2 = C2_NINGUNO
        c3 = C3[p["rubro"]]
        c4 = C4[p["rubro"]]
        c5 = C5_CON_TEL if p["telefono"] else C5_SIN_TEL
        exclusivo = bool(p["mockup_html"]) and uso.get(p["mockup_html"], 0) == 1
        c6 = C6_EXCLUSIVO if exclusivo else C6_COMPARTIDO
        total = c1 + c2 + c3 + c4 + c5 + c6
        filas.append({
            "id": p["id"], "nombre": p["nombre"], "rubro": p["rubro"],
            "ciudad": p["ciudad"], "c1_contacto": c1, "c2_demo": c2,
            "c3_pago": c3, "c4_necesidad": c4, "c5_actividad": c5,
            "c6_exclusivo": c6, "total": total,
            "mockup": p["mockup_html"], "telefono": p["telefono"],
            "fuente": p["fuente"],
            "mockup_compartido": bool(p["mockup_html"]) and not exclusivo,
        })

    # orden: total desc, luego id asc (desempate deterministico = reproducible)
    filas.sort(key=lambda r: (-r["total"], r["id"]))
    for i, r in enumerate(filas, 1):
        r["ranking"] = i

    salida = {
        "directiva": "OC-01",
        "fecha": "2026-12-03",
        "metodologia": {
            "escala": "0-100",
            "criterios": {
                "c1_contacto": "HECHO - telefono en archivo original (max %d)" % C1_MAX,
                "c2_demo": "HECHO - evidencia demo (paquete 17/17=%d, mockup HTML+PNG=%d, solo HTML=%d, nada=%d)"
                           % (C2_PAQUETE, C2_MOCKUP, C2_SOLO_HTML, C2_NINGUNO),
                "c3_pago": "INFERENCIA - poder de pago por rubro %s (max %d)" % (C3, C3_MAX),
                "c4_necesidad": "INFERENCIA - necesidad web por rubro %s (max %d)" % (C4, C4_MAX),
                "c5_actividad": "HECHO - Web:NO en OSM + telefono=%d / sin telefono=%d" % (C5_CON_TEL, C5_SIN_TEL),
                "c6_exclusivo": "HECHO - mockup exclusivo=%d, compartido/ausente=%d" % (C6_EXCLUSIVO, C6_COMPARTIDO),
            },
            "desempate": "total desc, luego id ascendente",
            "fuente_de_datos": "out/oc01_prospectos.json (extraido de out/contacto_frio/lote_*/ y out/mockups/)",
        },
        "top5": filas[:5],
        "matriz": filas,
    }
    out = os.path.join(RAIZ, "out", "oc01_matriz.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    print("MATRIZ_OK total=%d max=%d min=%d" % (
        len(filas), filas[0]["total"], filas[-1]["total"]))
    print("%-3s %-38s %-11s %3s %3s %3s %3s %3s %3s | %3s" % (
        "#", "Nombre", "Rubro", "C1", "C2", "C3", "C4", "C5", "C6", "TOT"))
    for r in filas:
        print("%-3d %-38s %-11s %3d %3d %3d %3d %3d %3d | %3d%s" % (
            r["id"], r["nombre"][:38], r["rubro"], r["c1_contacto"], r["c2_demo"],
            r["c3_pago"], r["c4_necesidad"], r["c5_actividad"], r["c6_exclusivo"],
            r["total"], "  <-- TOP5" if r["ranking"] <= 5 else ""))
    print("Salida:", out)


if __name__ == "__main__":
    main()
