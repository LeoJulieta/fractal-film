# -*- coding: utf-8 -*-
"""
test_guion_llm.py - Tests especificos de la estabilizacion del gateway/LLM
en a32 (ChatGPT 2026-12-21): clasificacion de errores (timeout/401/429/5xx),
validacion de contenido (vacio, JSON invalido, reasoning-only, estructura),
y limite de reintentos con FAILED_NO_VALID_BACKEND.

Uso:  python scripts/test_guion_llm.py
Costo USD 0. Salida ASCII segura en consola Windows cp1252.
"""
import importlib.util
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A32 = os.path.join(RAIZ, "agente_v2", "tools", "a32_director_creativo.py")

sp = importlib.util.spec_from_file_location("a32_test", A32)
A32M = importlib.util.module_from_spec(sp)
sp.loader.exec_module(A32M)

PASS = 0
FAIL = 0


def check(nombre, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS %s" % nombre)
    else:
        FAIL += 1
        print("  FAIL %s" % nombre)


def main():
    print("== Clasificacion de errores LLM ==")
    check("429 -> RATE_429",
          A32M._clasificar_error_llm("HTTP 429 rate limit exceeded")
          == "RATE_429")
    check("timeout -> TIMEOUT",
          A32M._clasificar_error_llm("The read operation timed out")
          == "TIMEOUT")
    check("401 -> AUTH_401",
          A32M._clasificar_error_llm("401 Unauthorized invalid api key")
          == "AUTH_401")
    check("503 -> SERVER_5XX",
          A32M._clasificar_error_llm("503 Service Unavailable")
          == "SERVER_5XX")
    check("404 -> NOT_FOUND_404",
          A32M._clasificar_error_llm("model not found 404")
          == "NOT_FOUND_404")
    check("vacio -> SIN_DETALLE",
          A32M._clasificar_error_llm("") == "SIN_DETALLE")

    print("== Validacion de contenido ==")
    g, m = A32M._extraer_guion_llm("")
    check("contenido vacio -> VACIO", g is None and m == "VACIO")
    g, m = A32M._extraer_guion_llm(
        "Primero analizamos el contexto y luego redactamos con calma sin")
    check("solo razonamiento -> REASONING_ONLY",
          g is None and m == "REASONING_ONLY")
    g, m = A32M._extraer_guion_llm("[1, 2, 3]")
    check("JSON valido pero mala estructura -> ESTRUCTURA_INVALIDA",
          g is None and m == "ESTRUCTURA_INVALIDA")
    g, m = A32M._extraer_guion_llm("[{orden: 1, texto:")
    check("JSON roto -> JSON_INVALIDO", g is None and m == "JSON_INVALIDO")

    bueno = ('[{"orden":1,"t":"0-3s","texto":"Gancho fuerte aqui"},'
             '{"orden":2,"t":"3-11s","texto":"Planteo del problema"},'
             '{"orden":3,"t":"11-41s","texto":"Desarrollo paso a paso"},'
             '{"orden":4,"t":"41-51s","texto":"Revelacion del antes y despues"},'
             '{"orden":5,"t":"51-60s","texto":"Cierre con llamado a la accion"}]')
    g, m = A32M._extraer_guion_llm(bueno)
    check("guion valido -> 5 lineas", g is not None and len(g) == 5)

    con_markdown = "```json\n%s\n```" % bueno
    g, m = A32M._extraer_guion_llm(con_markdown)
    check("guion valido con markdown", g is not None and len(g) == 5)

    prosa_json = ("Listo, aqui va el guion solicitado.\n%s\nEspero que sirva."
                  % bueno)
    g, m = A32M._extraer_guion_llm(prosa_json)
    check("prosa antes del JSON (Qwen) -> extrae", g is not None)

    print("== Limites de reintento ==")
    check("MAX_INTENTOS_BACKEND == 2", A32M.MAX_INTENTOS_BACKEND == 2)
    check("hay backends candidatos", len(A32M.BACKENDS_GUION) >= 3)
    check("groq primero (medido mas rapido)", A32M.BACKENDS_GUION[0] == "groq")

    print("== Etiquetas de sincronia (P1) ==")
    sp2 = importlib.util.spec_from_file_location(
        "av_test", os.path.join(RAIZ, "scripts", "audio_validacion.py"))
    AV = importlib.util.module_from_spec(sp2)
    sp2.loader.exec_module(AV)
    check("verificar_sincronia_subs existe",
          hasattr(AV, "verificar_sincronia_subs"))
    r = AV.verificar_sincronia_subs(None, [], 10.0)
    check("sin SRT -> TEMPORAL_VALIDATED presente",
          r.get("tipo_validacion") == "TEMPORAL_VALIDATED")
    check("sin SRT -> acustico NO_VALIDADO", r.get("acustico") == "NO_VALIDADO")

    print("")
    print("RESULTADO: %d PASS / %d FAIL" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
