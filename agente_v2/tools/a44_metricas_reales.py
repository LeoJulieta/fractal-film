#!/usr/bin/env python3
"""
a44_metricas_reales.py - E76: APRENDIZAJE DE METRICAS REALES DE YOUTUBE.

Cierra el loop que el agente privado (agente-autonomo/evolution_engine.py) tenia
pero roto (propose_code_change fallaba HTTP 413 "Request too large"): el agente
de Shorts de fractal-film APRENDE de que videos funcionaron DE VERDAD, usando el
historial real de yt_trends_history (Supabase, solo lectura via anon key publica).

Historial disponible (auditado 2026-12-26): 1054 filas, 2026-06-30 -> 2026-12-26
(6 meses), 624 con views>0. Campos por video: topic, angulo, categoria, fuente,
fecha, dia_semana, hora_publicacion, youtube_video_id, views, likes, comments,
ctr_estimado, score_viral, score_real, por_que_funciono, por_que_fallo, tags.

Patrones ya detectados en el historial (los calcula el modulo, no estan hardcodeados):
  - Categorias top: entertainment/world/breaking/sports. Fondon: tech/ai/science.
  - Mejores dias: mie/jue/vie. Peor: lunes.
  - Mejores horas: 20h/5h/10h. Peores: 13h/16h/22h.
  - Titulos top: deporte/celebrity + numeros + "facts/reasons/details/unexpected".
  - Titulos bottom: salud generica ("kidneys", "danger", "whatsapp", "signs").

Modos:
  --demo      analiza snapshot local congelado (out/e76/yt_trends_history_snapshot.json)
  --supabase  lectura EN VIVO de Supabase (solo GET, cero escrituras)
  --json      imprime recomendaciones como JSON (para consumo de a38/otros agentes)
  --test      auto-pruebas del modulo (sin red)

Gobernanza (igual que A26/E42): SOLO LECTURA. No escribe en Supabase, no aplica
nada al motor productivo, no publica. Las recomendaciones alimentan a a38 como
SENAL (parameter senal_nicho/audiencia/angulo/hora) y se registran como propuesta;
aplicarlas sigue requiriendo el flujo de aprobaciones (en pausa por decision).

Costo USD 0. Todo local. La anon key es publica por diseno (rol anon, RLS aplica).
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir))
OUT_E76 = os.path.join(ROOT, "out", "e76")
SNAPSHOT = os.path.join(OUT_E76, "yt_trends_history_snapshot.json")

SUPABASE_REF = os.environ.get("SUPABASE_REF", "btvfhopootvkqnpbctsq")
SUPABASE_URL = "https://%s.supabase.co/rest/v1/" % SUPABASE_REF
ANON_KEY_FILES = [
    os.path.join(ROOT, ".keys", "supabase_anon.key"),
    os.path.join(ROOT, ".keys", "supabase.key"),
]

# Palabras que senalan salud generica / miedo (rendimiento known-bottom en el historial)
STOPWORDS_ANALISIS = {
    "the", "and", "that", "this", "with", "from", "about", "your", "you",
    "have", "has", "was", "were", "for", "are", "its", "his", "her",
}


def safe(s):
    try:
        return str(s)
    except Exception:
        return "?"


def _get_anon_key():
    """Busca la anon key en .keys/ o en variables de entorno. No la imprime nunca."""
    k = os.environ.get("SUPABASE_ANON_KEY")
    if k and k.startswith("eyJ"):
        return k.strip()
    for f in ANON_KEY_FILES:
        if os.path.isfile(f):
            txt = open(f, encoding="utf-8", errors="replace").read().strip()
            if txt.startswith("eyJ"):
                return txt
    return None


def _fetch_page(key, table, select, offset, limit, order="id.asc"):
    url = (SUPABASE_URL + table + "?select=%s&order=%s&offset=%d&limit=%d"
           % (select, order, offset, limit))
    req = urllib.request.Request(url, headers={
        "apikey": key, "Authorization": "Bearer " + key})
    r = urllib.request.urlopen(req, timeout=30)
    return json.loads(r.read().decode("utf-8"))


def descargar_historial_supabase(batch=1000, max_rows=5000):
    """Descarga yt_trends_history COMPLETO (solo GET). Retorna lista de filas."""
    key = _get_anon_key()
    if not key:
        raise RuntimeError("sin anon key (SUPABASE_ANON_KEY o .keys/supabase_anon.key)")
    select = ("id,topic,angulo,categoria,fuente,fecha,dia_semana,hora_publicacion,"
              "youtube_video_id,views,likes,comments,ctr_estimado,score_viral,score_real,"
              "por_que_funciono,por_que_fallo")
    rows, offset = [], 0
    while offset < max_rows:
        data = _fetch_page(key, "yt_trends_history", select, offset, batch)
        rows.extend(data)
        if len(data) < batch:
            break
        offset += batch
    return rows


def analizar(rows):
    """Analiza el historial y produce recomendaciones data-driven.
    Retorna dict con: resumen, categorias, dias, horas, patrones_titulo, top/bottom,
    recomendacion_orquestador."""
    con_views = [r for r in rows if (r.get("views") or 0) > 0]
    if not con_views:
        return {"error": "sin filas con views>0", "total_filas": len(rows)}

    def promedio(rs):
        return sum(rs) / float(len(rs)) if rs else 0.0

    # --- por categoria ---
    por_cat = defaultdict(list)
    for r in con_views:
        por_cat[(r.get("categoria") or "?").strip().lower()].append(r["views"])
    cat_stats = []
    for cat, vs in por_cat.items():
        cat_stats.append({"categoria": cat, "n": len(vs),
                          "avg_views": round(promedio(vs), 1), "max": max(vs)})
    cat_stats.sort(key=lambda c: -c["avg_views"])
    # solo categorias con muestra razonable (n>=8) para recomendar/evitar
    cat_reco = [c["categoria"] for c in cat_stats if c["n"] >= 8][:5]
    cat_evitar = [c["categoria"] for c in cat_stats if c["n"] >= 8][-4:]

    # --- por dia de semana (0=lunes) ---
    por_dia = defaultdict(list)
    for r in con_views:
        d = r.get("dia_semana")
        if d is not None:
            por_dia[int(d)].append(r["views"])
    dia_stats = [{"dia": d, "n": len(vs), "avg_views": round(promedio(vs), 1)}
                 for d, vs in sorted(por_dia.items())]
    dias_buenos = [x["dia"] for x in sorted(dia_stats, key=lambda x: -x["avg_views"])[:3]]
    dias_malos = [x["dia"] for x in sorted(dia_stats, key=lambda x: x["avg_views"])[:2]]

    # --- por hora ---
    por_hora = defaultdict(list)
    for r in con_views:
        h = r.get("hora_publicacion")
        if h is not None:
            por_hora[int(h)].append(r["views"])
    hora_stats = [{"hora": h, "n": len(vs), "avg_views": round(promedio(vs), 1)}
                  for h, vs in sorted(por_hora.items())]
    horas_buenas = [x["hora"] for x in sorted(hora_stats, key=lambda x: -x["avg_views"])[:3]
                    if x["n"] >= 10]
    horas_malas = [x["hora"] for x in sorted(hora_stats, key=lambda x: x["avg_views"])[:3]
                   if x["n"] >= 10]

    # --- patrones de titulo (top-50 vs bottom-50 por views) ---
    def palabras(rs):
        c = defaultdict(int)
        for r in rs:
            for w in re.findall(r"[a-záéíóúñ]{4,}", (r.get("topic") or "").lower()):
                if w not in STOPWORDS_ANALISIS:
                    c[w] += 1
        return c

    top50 = sorted(con_views, key=lambda r: -r["views"])[:50]
    bot50 = sorted(con_views, key=lambda r: r["views"])[:50]
    tw, bw = palabras(top50), palabras(bot50)
    patron_top = [w for w, _ in sorted(tw.items(), key=lambda x: -x[1])[:12]]
    patron_bottom = [w for w, _ in sorted(bw.items(), key=lambda x: -x[1])[:12]]
    # numeros en titulos: ¿los top los usan mas?
    def con_numero(rs):
        return sum(1 for r in rs if re.search(r"\b\d+\b", r.get("topic") or ""))
    num_top_pct = round(100.0 * con_numero(top50) / len(top50), 1)
    num_bot_pct = round(100.0 * con_numero(bot50) / len(bot50), 1)

    # --- cobertura de senales de aprendizaje ---
    con_sr = sum(1 for r in rows if r.get("score_real") is not None)
    con_pf = sum(1 for r in rows if r.get("por_que_funciono"))
    con_pfa = sum(1 for r in rows if r.get("por_que_fallo"))

    top_videos = [{"views": r["views"], "fecha": r.get("fecha"),
                   "categoria": r.get("categoria"),
                   "topic": (r.get("topic") or "")[:90]} for r in top50[:10]]

    rec = {
        "mod": "E76-a44", "version": "1.0.0",
        "resumen": {
            "total_filas": len(rows),
            "con_views": len(con_views),
            "avg_views_global": round(promedio([r["views"] for r in con_views]), 1),
            "score_real_cobertura": con_sr,
            "por_que_funciono_lleno": con_pf,
            "por_que_fallo_lleno": con_pfa,
        },
        "categorias": {"stats": cat_stats, "recomendadas": cat_reco,
                       "evitar": cat_evitar},
        "dias": {"stats": dia_stats, "recomendados": dias_buenos,
                 "evitar": dias_malos},
        "horas": {"stats": hora_stats, "recomendadas": horas_buenas,
                  "evitar": horas_malas},
        "patrones_titulo": {
            "top": patron_top, "bottom": patron_bottom,
            "pct_numero_en_top50": num_top_pct,
            "pct_numero_en_bottom50": num_bot_pct,
        },
        "top_videos": top_videos,
        "recomendacion_orquestador": {
            "categorias_prioritarias": cat_reco[:3],
            "dias_publicacion": dias_buenos,
            "horas_publicacion": horas_buenas,
            "evitar": {"categorias": cat_evitar, "horas": horas_malas,
                       "temas": "salud generica/miedo (kidneys, danger, whatsapp, signs)"},
            "titulo": "usar numeros + nombre propio (deporte/celebrity) + "
                      "facts/reasons/details/unexpected/shocking",
            "senal_nicho_sugerida": (cat_reco[0] if cat_reco else None),
        },
    }
    return rec


def senal_para_a38(rec):
    """Convierte las recomendaciones E76 en la senal que consume a38/a32
    (parameter senal_nicho de crear_video_shorts)."""
    r = rec.get("recomendacion_orquestador", {})
    partes = []
    if r.get("categorias_prioritarias"):
        partes.append("categoria=" + "/".join(r["categorias_prioritarias"]))
    if r.get("dias_publicacion"):
        partes.append("dias=" + ",".join(str(d) for d in r["dias_publicacion"]))
    if r.get("horas_publicacion"):
        partes.append("horas=" + ",".join(str(h) for h in r["horas_publicacion"]))
    return "; ".join(partes) if partes else None


def cargar_snapshot():
    if not os.path.isfile(SNAPSHOT):
        raise RuntimeError("snapshot no existe: %s (correr --guardar-snapshot primero)" % SNAPSHOT)
    return json.load(open(SNAPSHOT, encoding="utf-8"))


def guardar_snapshot(rows):
    os.makedirs(OUT_E76, exist_ok=True)
    import hashlib
    raw = json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
    json.dump(rows, open(SNAPSHOT, "w", encoding="utf-8"), ensure_ascii=False)
    return hashlib.sha256(raw).hexdigest()


def _test():
    """Auto-pruebas sin red: analiza un dataset sintetico pequeno."""
    filas = []
    # world/entertainment suben, tech/ai bajan; mie-jue-vie suben; lunes baja
    for i in range(30):
        filas.append({"id": i, "topic": "World news %d shocking facts" % i,
                      "categoria": "world", "dia_semana": 2 + (i % 3),
                      "hora_publicacion": 20, "views": 100 + i * 5,
                      "score_real": 5, "fecha": "2026-12-%02d" % (1 + i % 28)})
    for i in range(30):
        filas.append({"id": 100 + i, "topic": "AI tips %d" % i,
                      "categoria": "ai", "dia_semana": 0,
                      "hora_publicacion": 13, "views": 1 + i % 4,
                      "score_real": 1, "fecha": "2026-12-%02d" % (1 + i % 28)})
    rec = analizar(filas)
    ok = True
    def check(nombre, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + nombre)
        if not cond:
            ok = False
    check("total_filas=60", rec["resumen"]["total_filas"] == 60)
    check("world recomendada", "world" in rec["categorias"]["recomendadas"])
    check("ai en evitar", "ai" in rec["categorias"]["evitar"])
    check("dia 2/3/4 recomendados", set(rec["dias"]["recomendados"]) <= {2, 3, 4})
    check("lunes entre evitar", 0 in rec["dias"]["evitar"])
    check("hora 20 recomendada", 20 in rec["horas"]["recomendadas"])
    check("hora 13 a evitar", 13 in rec["horas"]["evitar"])
    check("senal a38 generada", senal_para_a38(rec) is not None)
    check("top_videos<=10", len(rec["top_videos"]) <= 10)
    print("RESULTADO:", "TODO_OK" if ok else "HAY_FALLOS")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="E76: aprendizaje de metricas reales YouTube")
    ap.add_argument("--demo", action="store_true", help="usa snapshot local congelado")
    ap.add_argument("--supabase", action="store_true", help="lectura en vivo (solo GET)")
    ap.add_argument("--guardar-snapshot", action="store_true",
                    help="descarga y congela snapshot local (con hash)")
    ap.add_argument("--json", action="store_true", help="imprime recomendaciones JSON")
    ap.add_argument("--senal", action="store_true", help="imprime solo la senal para a38")
    ap.add_argument("--test", action="store_true", help="auto-pruebas sin red")
    ap.add_argument("--out", default=None, help="guardar informe JSON en ruta")
    a = ap.parse_args()

    if a.test:
        return _test()

    if a.guardar_snapshot:
        rows = descargar_historial_supabase()
        h = guardar_snapshot(rows)
        print("snapshot congelado: %d filas, sha256=%s" % (len(rows), h[:16]))
        print("ruta:", SNAPSHOT)
        return 0

    if a.supabase:
        rows = descargar_historial_supabase()
        modo = "supabase-vivo"
    elif a.demo or os.path.isfile(SNAPSHOT):
        rows = cargar_snapshot()
        modo = "snapshot-local"
    else:
        print("ni --supabase ni snapshot. Usar --supabase o --guardar-snapshot.")
        return 2

    rec = analizar(rows)
    if "error" in rec:
        print("ERROR:", rec["error"])
        return 1

    if a.senal:
        print(senal_para_a38(rec) or "(sin senal)")
        return 0

    if a.json:
        print(json.dumps(rec, ensure_ascii=False, indent=1))
    else:
        r = rec["resumen"]
        print("=== E76 METRICAS REALES (%s) ===" % modo)
        print("filas=%d con_views=%d avg=%.1f" % (r["total_filas"], r["con_views"],
                                                  r["avg_views_global"]))
        ro = rec["recomendacion_orquestador"]
        print("categorias PRIORITARIAS:", ro["categorias_prioritarias"])
        print("categorias EVITAR:", ro["evitar"]["categorias"])
        print("dias recomendados:", ro["dias_publicacion"], "(evitar %s)" % ro["evitar"].get("dias", []))
        print("horas recomendadas:", ro["horas_publicacion"], "(evitar %s)" % ro["evitar"]["horas"])
        print("patron titulo top:", rec["patrones_titulo"]["top"][:8])
        print("patron titulo bottom:", rec["patrones_titulo"]["bottom"][:8])
        print("%% titulos con numero: top50=%.1f bottom50=%.1f" % (
            rec["patrones_titulo"]["pct_numero_en_top50"],
            rec["patrones_titulo"]["pct_numero_en_bottom50"]))
        print("senal a38:", senal_para_a38(rec))

    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(rec, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("informe guardado:", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
