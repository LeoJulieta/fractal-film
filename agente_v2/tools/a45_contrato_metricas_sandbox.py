#!/usr/bin/env python3
"""
a45_contrato_metricas_sandbox.py - E76 P3: CONTRATO DE METRICAS EN SANDBOX.

Define el contrato (schema + umbrales + validaciones) que las metricas de
YouTube deben cumplir para ser consideradas validas en el sandbox de E76.
Es el puente entre "lo que el agente mide" y "lo que el agente puede afirmar".

Gobernanza:
- Solo lectura/definicion. No escribe en Supabase, no publica, no modifica motor.
- El contrato se valida con datos sinteticos (sandbox) antes de aplicar a datos reales.
- Todo resultado etiquetado PREPARADO/PROBADO/INTEGRADO/OPERADO (regla ChatGPT).

Modos:
  --test      auto-pruebas del contrato (sin red, sin datos reales)
  --demo      valida el contrato contra el snapshot local de E76
  --json      imprime el contrato como JSON
  --validar   valida un archivo JSON de metricas contra el contrato

Costo USD 0.
"""
import argparse
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir))
OUT_DIR = os.path.join(ROOT, "out", "e76_sandbox")
SNAPSHOT = os.path.join(ROOT, "out", "e76", "yt_trends_history_snapshot.json")

# ---------------------------------------------------------------------------
# CONTRATO: campos obligatorios, tipos, rangos y reglas de validacion
# ---------------------------------------------------------------------------
CONTRATO = {
    "version": "1.0.0",
    "descripcion": "Contrato de metricas YouTube para sandbox E76",
    "campos_obligatorios": {
        "video_id": {"tipo": "str", "min_len": 1, "max_len": 100},
        "topic": {"tipo": "str", "min_len": 1, "max_len": 500},
        "categoria": {"tipo": "str", "min_len": 1, "max_len": 100},
        "fecha_publicacion": {"tipo": "date", "formato": "YYYY-MM-DD"},
        "views": {"tipo": "int", "min": 0, "max": 10_000_000},
        "likes": {"tipo": "int", "min": 0, "max": 10_000_000},
        "comments": {"tipo": "int", "min": 0, "max": 10_000_000},
    },
    "campos_opcionales": {
        "duración_s": {"tipo": "float", "min": 1.0, "max": 3600.0},
        "ctr_estimado": {"tipo": "float", "min": 0.0, "max": 1.0},
        "score_viral": {"tipo": "float", "min": 0.0, "max": 100.0},
        "score_real": {"tipo": "float", "min": 0.0, "max": 100.0},
        "por_que_funciono": {"tipo": "str", "max_len": 2000},
        "por_que_fallo": {"tipo": "str", "max_len": 2000},
        "tags": {"tipo": "list_str", "max_items": 20},
        "dia_semana": {"tipo": "int", "min": 0, "max": 6},
        "hora_publicacion": {"tipo": "int", "min": 0, "max": 23},
    },
    "reglas_negocio": [
        {"id": "R1", "regla": "views >= likes (no puede tener mas likes que views)",
         "campo_a": "views", "campo_b": "likes", "operador": ">="},
        {"id": "R2", "regla": "views >= comments",
         "campo_a": "views", "campo_b": "comments", "operador": ">="},
        {"id": "R3", "regla": "si views==0 entonces likes==0 y comments==0",
         "condicion": "views == 0", "entonces": "likes == 0 and comments == 0"},
        {"id": "R4", "regla": "ctr_estimado <= 1.0 (porcentaje, no absoluto)",
         "campo": "ctr_estimado", "max": 1.0},
        {"id": "R5", "regla": "score_viral y score_real en [0,100]",
         "campos": ["score_viral", "score_real"], "rango": [0, 100]},
    ],
    "umbrales_calidad": {
        "min_filas_para_analisis": 50,
        "min_views_para_top": 100,
        "max_nulls_pct": 0.30,
        "min_cobertura_temporal_dias": 30,
    },
    "etiquetas_etapa": ["PREPARADO", "PROBADO", "INTEGRADO", "OPERADO"],
    "etapa_actual": "PREPARADO",
}


def _validar_tipo(valor, tipo_spec):
    """Valida un valor contra una especificacion de tipo. Devuelve (ok, msg)."""
    tipo = tipo_spec["tipo"]
    if tipo == "str":
        if not isinstance(valor, str):
            return False, "esperado str, recibido %s" % type(valor).__name__
        if "min_len" in tipo_spec and len(valor) < tipo_spec["min_len"]:
            return False, "longitud %d < min %d" % (len(valor), tipo_spec["min_len"])
        if "max_len" in tipo_spec and len(valor) > tipo_spec["max_len"]:
            return False, "longitud %d > max %d" % (len(valor), tipo_spec["max_len"])
        return True, "OK"
    if tipo == "int":
        if not isinstance(valor, int) or isinstance(valor, bool):
            return False, "esperado int, recibido %s" % type(valor).__name__
        if "min" in tipo_spec and valor < tipo_spec["min"]:
            return False, "%d < min %d" % (valor, tipo_spec["min"])
        if "max" in tipo_spec and valor > tipo_spec["max"]:
            return False, "%d > max %d" % (valor, tipo_spec["max"])
        return True, "OK"
    if tipo == "float":
        if not isinstance(valor, (int, float)) or isinstance(valor, bool):
            return False, "esperado float, recibido %s" % type(valor).__name__
        v = float(valor)
        if "min" in tipo_spec and v < tipo_spec["min"]:
            return False, "%.4f < min %.4f" % (v, tipo_spec["min"])
        if "max" in tipo_spec and v > tipo_spec["max"]:
            return False, "%.4f > max %.4f" % (v, tipo_spec["max"])
        return True, "OK"
    if tipo == "date":
        if not isinstance(valor, str):
            return False, "esperado str (fecha), recibido %s" % type(valor).__name__
        try:
            datetime.strptime(valor, "%Y-%m-%d")
        except ValueError:
            return False, "fecha invalida: %s (formato %s)" % (valor, tipo_spec.get("formato", "YYYY-MM-DD"))
        return True, "OK"
    if tipo == "list_str":
        if not isinstance(valor, list):
            return False, "esperado list, recibido %s" % type(valor).__name__
        if "max_items" in tipo_spec and len(valor) > tipo_spec["max_items"]:
            return False, "items %d > max %d" % (len(valor), tipo_spec["max_items"])
        for item in valor:
            if not isinstance(item, str):
                return False, "item no-str: %s" % type(item).__name__
        return True, "OK"
    return False, "tipo desconocido: %s" % tipo


def validar_registro(registro):
    """Valida un registro individual contra el contrato. Devuelve (ok, errores)."""
    errores = []
    # campos obligatorios
    for campo, spec in CONTRATO["campos_obligatorios"].items():
        if campo not in registro:
            errores.append("campo obligatorio ausente: %s" % campo)
            continue
        ok, msg = _validar_tipo(registro[campo], spec)
        if not ok:
            errores.append("%s: %s" % (campo, msg))
    # campos opcionales (si presentes)
    for campo, spec in CONTRATO["campos_opcionales"].items():
        if campo in registro and registro[campo] is not None:
            ok, msg = _validar_tipo(registro[campo], spec)
            if not ok:
                errores.append("%s: %s" % (campo, msg))
    # reglas de negocio
    for regla in CONTRATO["reglas_negocio"]:
        rid = regla["id"]
        if "campo_a" in regla and "campo_b" in regla:
            a = registro.get(regla["campo_a"])
            b = registro.get(regla["campo_b"])
            if a is not None and b is not None:
                if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                    if regla["operador"] == ">=" and not (a >= b):
                        errores.append("%s: %s(%s) >= %s(%s) violado" % (
                            rid, regla["campo_a"], a, regla["campo_b"], b))
        if "condicion" in regla and regla["condicion"] == "views == 0":
            if registro.get("views") == 0:
                if not (registro.get("likes") == 0 and registro.get("comments") == 0):
                    errores.append("%s: views==0 pero likes/comments != 0" % rid)
        if "campo" in regla and "max" in regla:
            val = registro.get(regla["campo"])
            if val is not None and isinstance(val, (int, float)):
                if val > regla["max"]:
                    errores.append("%s: %s(%.4f) > max %.4f" % (
                        rid, regla["campo"], val, regla["max"]))
        if "campos" in regla and "rango" in regla:
            lo, hi = regla["rango"]
            for campo in regla["campos"]:
                val = registro.get(campo)
                if val is not None and isinstance(val, (int, float)):
                    if not (lo <= val <= hi):
                        errores.append("%s: %s(%.4f) fuera de rango [%.1f, %.1f]" % (
                            rid, campo, val, lo, hi))
    return len(errores) == 0, errores


def validar_dataset(registros):
    """Valida un dataset completo contra umbrales de calidad del contrato."""
    resultados = {"total": len(registros), "validos": 0, "invalidos": 0,
                  "errores_por_registro": [], "umbrales": {}}
    for i, reg in enumerate(registros):
        ok, errs = validar_registro(reg)
        if ok:
            resultados["validos"] += 1
        else:
            resultados["invalidos"] += 1
            resultados["errores_por_registro"].append({"indice": i, "errores": errs})
    # umbrales
    umb = CONTRATO["umbrales_calidad"]
    resultados["umbrales"]["min_filas"] = {
        "requerido": umb["min_filas_para_analisis"],
        "actual": len(registros),
        "ok": len(registros) >= umb["min_filas_para_analisis"],
    }
    nulls = 0
    for reg in registros:
        for c in CONTRATO["campos_obligatorios"]:
            if reg.get(c) is None:
                nulls += 1
    total_campos = len(registros) * len(CONTRATO["campos_obligatorios"]) or 1
    pct_nulls = nulls / total_campos
    resultados["umbrales"]["nulls"] = {
        "max": umb["max_nulls_pct"],
        "actual": round(pct_nulls, 4),
        "ok": pct_nulls <= umb["max_nulls_pct"],
    }
    views_ok = sum(1 for r in registros if (r.get("views") or 0) >= umb["min_views_para_top"])
    resultados["umbrales"]["views_top"] = {
        "min_views": umb["min_views_para_top"],
        "actual_count": views_ok,
        "ok": views_ok > 0,
    }
    resultados["contrato_ok"] = (
        resultados["invalidos"] == 0
        and all(u["ok"] for u in resultados["umbrales"].values())
    )
    return resultados


def _demo_registros():
    """Registros sinteticos para demo/test."""
    return [
        {"video_id": "v1", "topic": "Djokovic facts", "categoria": "sports",
         "fecha_publicacion": "2026-12-01", "views": 759, "likes": 42,
         "comments": 8, "duración_s": 30.0, "ctr_estimado": 0.05,
         "score_viral": 65.0, "tags": ["tennis", "facts"]},
        {"video_id": "v2", "topic": "Usyk knockout", "categoria": "sports",
         "fecha_publicacion": "2026-12-02", "views": 945, "likes": 55,
         "comments": 12, "duración_s": 60.0, "score_viral": 80.0},
        {"video_id": "v3", "topic": "Bad data", "categoria": "tech",
         "fecha_publicacion": "2026-12-03", "views": 0, "likes": 5,
         "comments": 2, "duración_s": 10.0},  # R3 violado
        {"video_id": "v4", "topic": "Good", "categoria": "entertainment",
         "fecha_publicacion": "2026-12-04", "views": 100, "likes": 10,
         "comments": 3, "duración_s": 45.0, "ctr_estimado": 1.5},  # R4 violado
    ]


def run_test():
    """Auto-pruebas del contrato."""
    ok = True
    # Test 1: registro valido
    reg_valido = {"video_id": "t1", "topic": "test", "categoria": "sports",
                  "fecha_publicacion": "2026-01-01", "views": 100, "likes": 5,
                  "comments": 2, "duración_s": 30.0}
    v, errs = validar_registro(reg_valido)
    assert v, "registro valido rechazado: %s" % errs
    print("  [PASS] registro valido aceptado")
    # Test 2: R1 violado (likes > views)
    reg_r1 = dict(reg_valido, views=5, likes=10)
    v, errs = validar_registro(reg_r1)
    assert not v, "R1 violado no detectado"
    assert any("R1" in e for e in errs), "R1 no en errores"
    print("  [PASS] R1 (views>=likes) detectado")
    # Test 3: R3 violado (views=0 pero likes>0)
    reg_r3 = {"video_id": "t3", "topic": "t", "categoria": "c",
              "fecha_publicacion": "2026-01-01", "views": 0, "likes": 5,
              "comments": 0, "duración_s": 10.0}
    v, errs = validar_registro(reg_r3)
    assert not v, "R3 violado no detectado"
    assert any("R3" in e for e in errs), "R3 no en errores"
    print("  [PASS] R3 (views=0 -> likes=0) detectado")
    # Test 4: R4 violado (ctr > 1.0)
    reg_r4 = dict(reg_valido, ctr_estimado=1.5)
    v, errs = validar_registro(reg_r4)
    assert not v, "R4 violado no detectado"
    assert any("R4" in e for e in errs), "R4 no en errores"
    print("  [PASS] R4 (ctr<=1.0) detectado")
    # Test 5: campo obligatorio ausente
    reg_missing = {"video_id": "t5", "topic": "t"}
    v, errs = validar_registro(reg_missing)
    assert not v, "campo ausente no detectado"
    assert any("ausente" in e for e in errs), "ausente no en errores"
    print("  [PASS] campo obligatorio ausente detectado")
    # Test 6: tipo incorrecto
    reg_type = dict(reg_valido, views="no-es-int")
    v, errs = validar_registro(reg_type)
    assert not v, "tipo incorrecto no detectado"
    print("  [PASS] tipo incorrecto detectado")
    # Test 7: fecha invalida
    reg_date = dict(reg_valido, fecha_publicacion="no-es-fecha")
    v, errs = validar_registro(reg_date)
    assert not v, "fecha invalida no detectada"
    print("  [PASS] fecha invalida detectada")
    # Test 8: dataset valido
    ds = validar_dataset([dict(reg_valido, video_id="t%d" % i) for i in range(50)])
    assert ds["contrato_ok"], "dataset valido rechazado: %s" % ds
    print("  [PASS] dataset valido aceptado")
    # Test 9: dataset con nulls excesivos
    ds_nulls = validar_dataset([{"video_id": "n1", "topic": "t", "categoria": "c",
                                 "fecha_publicacion": "2026-01-01", "views": None,
                                 "likes": None, "comments": None,
                                 "duración_s": 10.0} for _ in range(10)])
    assert not ds_nulls["umbrales"]["nulls"]["ok"], "nulls excesivos no detectados"
    print("  [PASS] nulls excesivos detectados")
    # Test 10: list_str con item no-str
    reg_list = dict(reg_valido, tags=[1, 2, 3])
    v, errs = validar_registro(reg_list)
    assert not v, "list_str con non-str no detectado"
    print("  [PASS] list_str con non-str detectado")
    print("\n  10/10 tests PASS")
    return True


def run_demo():
    """Valida el contrato contra el snapshot local de E76."""
    if not os.path.isfile(SNAPSHOT):
        print("  [WARN] snapshot no encontrado: %s" % SNAPSHOT)
        print("  [INFO] Ejecutar primero: python agente_v2/tools/a44_metricas_reales.py --supabase")
        return False
    with open(SNAPSHOT, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        rows = data
    elif isinstance(data, dict):
        rows = data.get("rows", [])
    else:
        rows = []
    if not rows:
        print("  [WARN] snapshot vacio o formato desconocido")
        return False
    # mapear campos del snapshot a campos del contrato
    mapeo = {
        "video_id": "youtube_video_id", "topic": "topic",
        "categoria": "categoria", "fecha_publicacion": "fecha",
        "views": "views", "likes": "likes", "comments": "comments",
        "duración_s": "duracion_s",
    }
    registros = []
    for r in rows:
        reg = {}
        for cc, cs in mapeo.items():
            if cs in r and r[cs] is not None:
                reg[cc] = r[cs]
        # fallback video_id desde id si youtube_video_id es None
        if "video_id" not in reg and "id" in r:
            reg["video_id"] = str(r["id"])
        if "ctr_estimado" in r:
            reg["ctr_estimado"] = r["ctr_estimado"]
        if "score_viral" in r:
            reg["score_viral"] = r["score_viral"]
        if "score_real" in r:
            reg["score_real"] = r["score_real"]
        if "tags" in r:
            reg["tags"] = r["tags"]
        if "dia_semana" in r:
            reg["dia_semana"] = r["dia_semana"]
        if "hora_publicacion" in r:
            reg["hora_publicacion"] = r["hora_publicacion"]
        registros.append(reg)
    res = validar_dataset(registros)
    print("  Dataset: %d registros, %d validos, %d invalidos" % (
        res["total"], res["validos"], res["invalidos"]))
    for u, info in res["umbrales"].items():
        print("  Umbral %s: %s" % (u, "OK" if info["ok"] else "FALLA"))
    if res["errores_por_registro"]:
        print("  Primeros 3 errores:")
        for e in res["errores_por_registro"][:3]:
            print("    idx %d: %s" % (e["indice"], e["errores"][:2]))
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, "validacion_demo.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print("  Resultado guardado en: %s" % out_path)
    return res["contrato_ok"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="Auto-pruebas del contrato")
    ap.add_argument("--demo", action="store_true", help="Validar contra snapshot E76")
    ap.add_argument("--json", action="store_true", help="Imprimir contrato como JSON")
    ap.add_argument("--validar", metavar="ARCHIVO", help="Validar archivo JSON contra contrato")
    args = ap.parse_args()

    if args.test:
        print("=== E76 P3: Tests del contrato de metricas ===")
        ok = run_test()
        print("\n  Resultado: %s" % ("PASS" if ok else "FAIL"))
        sys.exit(0 if ok else 1)
    elif args.demo:
        print("=== E76 P3: Validacion contra snapshot E76 ===")
        ok = run_demo()
        print("\n  Resultado: %s" % ("PASS" if ok else "FAIL (ver detalles)"))
        sys.exit(0 if ok else 1)
    elif args.json:
        print(json.dumps(CONTRATO, ensure_ascii=False, indent=2))
    elif args.validar:
        with open(args.validar, encoding="utf-8") as f:
            data = json.load(f)
        regs = data if isinstance(data, list) else data.get("rows", data.get("registros", []))
        res = validar_dataset(regs)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["contrato_ok"] else 1)
    else:
        print("Uso: python a45_contrato_metricas_sandbox.py [--test|--demo|--json|--validar ARCHIVO]")
        print("Contrato version: %s, etapa: %s" % (CONTRATO["version"], CONTRATO["etapa_actual"]))


if __name__ == "__main__":
    main()