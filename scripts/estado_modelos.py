# -*- coding: utf-8 -*-
"""
estado_modelos.py - Clasificacion de modelos del gateway SIN borrar evidencia.

Correccion ChatGPT 2026-12-21: los modelos que fallaron NO se limpian; se
clasifican conservando timestamps y motivos:

  ACTIVE      - ultimo resultado OK (disponible ahora)
  DEGRADED    - funciona pero limitado (rate limit, TPM, timeouts esporadicos)
  UNAVAILABLE - no disponible (404, 401, sign-in requerido, dado de baja)
  INVALID     - configuracion/slug invalido (modelo pago, prefijo mal)
  UNTESTED    - sin registro todavia

Fuentes (append-only, jamas se borran):
  out/modelos_free/evidencia_modelos.jsonl  - registro manual de evidencia
  out/gateway_latencia.jsonl                - probes/llamadas del gateway

Salida: out/modelos_free/estado_modelos.json + estado_modelos.md
Uso:    python scripts/estado_modelos.py
Costo USD 0. Solo lectura de evidencia + escritura de reporte.
"""
import json
import os
import sys
from datetime import datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVID = os.path.join(RAIZ, "out", "modelos_free", "evidencia_modelos.jsonl")
LAT = os.path.join(RAIZ, "out", "gateway_latencia.jsonl")
OUT_JSON = os.path.join(RAIZ, "out", "modelos_free", "estado_modelos.json")
OUT_MD = os.path.join(RAIZ, "out", "modelos_free", "estado_modelos.md")

# Evidencia historica documentada (fecha, fuente: BITACORA_VIVA/GUIA/medicion).
# Se carga UNA sola vez en el jsonl; despues solo se agrega, nunca se borra.
SEED = [
    ("2026-12-18", "openrouter/openai/gpt-oss-120b", "404", "slug caido 18-dic", "BITACORA"),
    ("2026-12-18", "openrouter/qwen/qwen3.8-27b", "404", "slug caido 18-dic", "BITACORA"),
    ("2026-12-18", "openrouter/z-ai/glm-4.5", "404", "slug caido 18-dic", "BITACORA"),
    ("2026-12-18", "openrouter/deepseek/deepseek-chat-v3", "404", "slug caido 18-dic", "BITACORA"),
    ("2026-12-18", "openrouter/meta-llama/llama-3.3-70b-instruct", "404", "slug caido 18-dic", "BITACORA"),
    ("2026-12-18", "openrouter/qwen/qwen3-235b-a22b", "404", "slug caido 18-dic", "BITACORA"),
    ("2026-12-18", "openrouter/microsoft/phi-4-reasoning-plus", "404", "slug caido 18-dic", "BITACORA"),
    ("2026-12-18", "openrouter/google/gemma-4-31b-it:free", "429", "cuota upstream 429", "BITACORA"),
    ("2026-12-21", "openrouter/meta/muse-ember-1.1", "pago", "solo version paid en OpenRouter", "BITACORA"),
    ("2026-12-21", "openrouter/nvidia/nemotron-3-ultra", "400", "400 en OpenRouter", "BITACORA"),
    ("2026-12-21", "kilo/deepseek", "sign_in", "kilo pide sign-in (no keyless)", "BITACORA"),
    ("2026-12-18", "nim/glm-5.3-flash", "timeout", "timeout NIM (retest posible)", "BITACORA"),
    ("2026-12-18", "nim/minimax-m3.1-flash", "timeout", "timeout NIM (retest posible)", "BITACORA"),
    ("2026-12-21", "groq/openai/gpt-oss-120b", "rate_limit", "TPM 8000 vs prompts grandes; probes chicos OK", "BITACORA"),
    ("2026-12-18", "gemini", "timeout", "gemini directo timea >120s; failover lo cubre", "BITACORA"),
    ("2026-12-21", "openrouter/openai/gpt-oss-120b", "ok", "probe 780ms 21-dic (retest posterior al 404)", "gateway_latencia"),
    ("2026-12-21", "groq/qwen/qwen3.8-27b", "ok", "probe 735ms 21-dic", "gateway_latencia"),
    ("2026-12-21", "nim/qwen/qwen4-35b-a3b", "ok", "probe 17-30s 21-dic (lento)", "gateway_latencia"),
    ("2026-12-21", "kilo/nvidia/nemotron-3.5-super-vl:free", "ok", "1497ms 21-dic", "gateway_latencia"),
    ("2026-12-21", "cohere/command-a-03-2025", "ok", "938ms 21-dic", "gateway_latencia"),
    ("2026-12-21", "nim/poolside/laguna-xs-2.1", "ok", "24s 21-dic (lento)", "gateway_latencia"),
]

CLASE = {
    "ok": "ACTIVE",
    "rate_limit": "DEGRADED",
    "timeout": "DEGRADED",
    "404": "UNAVAILABLE",
    "401": "UNAVAILABLE",
    "sign_in": "UNAVAILABLE",
    "pago": "INVALID",
    "400": "INVALID",
}


def safe(t):
    try:
        return str(t).encode("cp1252", "replace").decode("cp1252")
    except Exception:
        return str(t)


def cargar_evidencia():
    os.makedirs(os.path.dirname(EVID), exist_ok=True)
    if not os.path.isfile(EVID):
        with open(EVID, "w", encoding="utf-8") as f:
            for fecha, modelo, resultado, motivo, fuente in SEED:
                f.write(json.dumps({
                    "ts": fecha, "modelo": modelo, "resultado": resultado,
                    "motivo": motivo, "fuente": fuente,
                }, ensure_ascii=False) + "\n")
        print("EVIDENCIA: seed %d registros en %s" % (len(SEED), EVID))
    regs = []
    with open(EVID, "r", encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if linea:
                try:
                    regs.append(json.loads(linea))
                except Exception:
                    pass  # linea corrupta se conserva en el archivo, se ignora
    return regs


def cargar_latencia():
    """Agrega probes del gateway como evidencia (append-only en memoria)."""
    extra = []
    if os.path.isfile(LAT):
        with open(LAT, "r", encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea:
                    continue
                try:
                    r = json.loads(linea)
                except Exception:
                    continue
                if not r.get("modelo"):
                    continue
                extra.append({
                    "ts": (r.get("ts") or "")[:10],
                    "modelo": r["modelo"],
                    "resultado": "ok" if r.get("ok") else "error",
                    "motivo": "latencia %sms%s" % (
                        r.get("latencia_total_ms"),
                        " TIMEOUT" if r.get("timeout") else ""),
                    "fuente": "gateway_latencia",
                })
    return extra


def clasificar(regs):
    por_modelo = {}
    for r in regs:
        por_modelo.setdefault(r["modelo"], []).append(r)
    estados = {}
    for modelo, hist in por_modelo.items():
        hist.sort(key=lambda x: str(x.get("ts") or ""))
        ultimo = hist[-1]
        res = str(ultimo.get("resultado", "")).lower()
        estado = CLASE.get(res, "UNTESTED")
        # modelo sin evidencia reciente pero con historial ok muy viejo
        estados[modelo] = {
            "estado": estado,
            "ultimo_resultado": res,
            "ultimo_ts": ultimo.get("ts"),
            "ultimo_motivo": ultimo.get("motivo"),
            "registros": len(hist),
            "historial": hist,  # TODO el historial se conserva
        }
    return estados


def main():
    regs = cargar_evidencia() + cargar_latencia()
    estados = clasificar(regs)
    salida = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "nota": ("Clasificacion SIN borrado: ver historial por modelo. "
                 "ACTIVE/DEGRADED/UNAVAILABLE/INVALID/UNTESTED."),
        "totales": len(estados),
        "modelos": estados,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    orden = ["ACTIVE", "DEGRADED", "UNAVAILABLE", "INVALID", "UNTESTED"]
    lineas = ["# Estado de modelos (sin borrar evidencia)", "",
              "Generado: %s" % salida["generado"], ""]
    for est in orden:
        items = [(m, d) for m, d in estados.items() if d["estado"] == est]
        if not items:
            continue
        lineas.append("## %s (%d)" % (est, len(items)))
        lineas.append("")
        lineas.append("| Modelo | Registros | Ultimo ts | Motivo |")
        lineas.append("|---|---|---|---|")
        for m, d in sorted(items):
            lineas.append("| %s | %d | %s | %s |" % (
                m, d["registros"], d.get("ultimo_ts"),
                (d.get("ultimo_motivo") or "")[:80]))
        lineas.append("")
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))

    print("ESTADO MODELOS: %d modelos -> %s" % (
        len(estados),
        ", ".join("%s=%d" % (e, sum(1 for d in estados.values()
                                    if d["estado"] == e))
                  for e in orden)))
    print("Salida: %s" % OUT_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
