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

    # Correccion preventiva ChatGPT 2026-12-21: los 6 casos
    print("== 6 casos texto plano vs reasoning (prevencion) ==")
    # Caso 1: texto plano CON GUIONES validos (no debe dar falso
    # positivo REASONING_ONLY)
    plano_guiones = (
        "- Gancho: tu negocio necesita una web hoy\n"
        "- Problema: los clientes no te encuentran online\n"
        "- Solucion: una pagina que convierte\n"
        "- Prueba: mockups reales de tu rubro\n"
        "- CTA: escribime y te la hago")
    g, m = A32M._extraer_guion_llm(plano_guiones)
    check("caso1 texto plano con guiones -> aceptado",
          g is not None and len(g) == 5 and m is None)
    # Caso 1b: texto plano numerado (otro marcador comun)
    plano_num = (
        "1) Gancho fuerte para detener el scroll\n"
        "2) Planteo del problema real\n"
        "3) Desarrollo con datos concretos\n"
        "4) Revelacion de la solucion\n"
        "5) Cierre con llamado a la accion")
    g, m = A32M._extraer_guion_llm(plano_num)
    check("caso1b texto plano numerado -> aceptado",
          g is not None and len(g) == 5 and m is None)
    # Caso 3: razonamiento en prosa multi-linea SIN marcadores no
    # debe aceptarse (prosa tipica de LLM = parrafos largos)
    prosa_multi = (
        "Vamos a analizar el tema con calma para asegurarnos de que "
        "todo quede bien redactado antes de entregar cualquier cosa.\n"
        "Primero conviene revisar el contexto general del asunto y "
        "despues redactar algo coherente para el usuario final sin "
        "olvidar el tono que nos pidieron al principio de la tarea.\n"
        "En conclusion, aun no tengo una respuesta final que pueda "
        "devolver como guion valido para este video.")
    g, m = A32M._extraer_guion_llm(prosa_multi)
    check("caso3 prosa multi-linea sin marcadores -> REASONING_ONLY",
          g is None and m == "REASONING_ONLY")
    # Caso 2: JSON valido que CONTIENE guiones dentro de los textos
    con_guion_interno = (
        '[{"orden":1,"t":"0-3s","texto":"Paso 1 - gancho"},'
        '{"orden":2,"t":"3-11s","texto":"Paso 2 - planteo"},'
        '{"orden":3,"t":"11-41s","texto":"Paso 3 - desarrollo"}]')
    g, m = A32M._extraer_guion_llm(con_guion_interno)
    check("caso2 JSON con guiones internos -> aceptado",
          g is not None and len(g) == 3 and m is None)
    # Caso 6: respuesta None (sin contenido)
    g, m = A32M._extraer_guion_llm(None)
    check("caso6 respuesta None -> VACIO", g is None and m == "VACIO")
    # Caso 5: lista de strings (estructura sin campos texto)
    g, m = A32M._extraer_guion_llm('["a", "b", "c"]')
    check("caso5 lista sin campos texto -> ESTRUCTURA_INVALIDA",
          g is None and m == "ESTRUCTURA_INVALIDA")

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
