#!/usr/bin/env python3
"""
a32_director_creativo.py - DIRECTOR CREATIVO — SHORTS.

Rol en la arquitectura de produccion audiovisual del agente de YouTube Shorts.
Responsabilidades:
  - Concepto del video (que se comunica, a quien va dirigido)
  - Audiencia objetivo
  - Guion original (NUNCA copiar videos ajenos, solo tomar la senal del tema)
  - Storyboard (secuencia de planos con intencion narrativa)
  - Identidad visual (colores, estilo, tono)

Entrada: tema o senal de nicho (del scout A13 / A30)
Salida: brief creativo en JSON listo para los demas directores

Costo USD 0. Todo en local.
"""
import argparse
import importlib.util
import json
import os
import re
import sys
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTE = os.path.dirname(HERE)
ROOT = os.path.dirname(AGENTE)
OUT = os.path.join(ROOT, "out", "director_creativo")
os.makedirs(OUT, exist_ok=True)

# Angulos originales predefinidos (no copiar videos, crear angulo propio)
ANGULOS_ORIGINALES = {
    "tutorial": "Tutorial paso a paso con un error comun y su solucion en vivo",
    "mito_realidad": "Mito vs realidad: lo que dice la gente vs lo que pasa de verdad",
    "lista5": "Lista de 5 puntos con ejemplo visual propio por punto",
    "antes_despues": "Antes/despues: mostrar el problema y el resultado final",
    "comparativa": "Comparativa honesta de 2 opciones con criterio medible",
    "detalle_producto": "Primer plano de detalles del producto con movimiento de camara",
    "detras_escenas": "Detras de camaras: como se hace realmente",
    "error_comun": "El error que todos cometen y como evitarlo",
}

TIPOS_AUDIENCIA = {
    "emprendedor": "Emprendedores y duenos de pymes (25-45 anos)",
    "creador": "Creadores de contenido y youtubers (18-35 anos)",
    "tecnico": "Profesionales tecnicos y desarrolladores (25-45 anos)",
    "consumidor": "Consumidores generales interesados en calidad (25-55 anos)",
    "lujo": "Clientes de segmento premium y productos de lujo (35-65 anos)",
}


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


# --- P3: guion via LLM gratis (Qwen 3.8 27B / Groq) con fallback plantilla ---
def _guion_plantilla(tema, angulo_desc, duracion_seg):
    """Guion deterministico de respaldo (siempre disponible, costo 0)."""
    return [
        {"orden": 1, "t": "0-3s", "texto": "Gancho: el error que nadie te avisa sobre %s" % tema},
        {"orden": 2, "t": "3-11s", "texto": "Planteo del problema: por que esto te esta frenando"},
        {"orden": 3, "t": "11-41s", "texto": "Desarrollo: %s con ejemplo concreto paso a paso" % angulo_desc},
        {"orden": 4, "t": "41-51s", "texto": "Revelacion: el resultado antes/despues con el cambio aplicado"},
        {"orden": 5, "t": "51-%ds" % duracion_seg, "texto": "Cierre: llamado a la accion + recordatorio"},
    ]


def _clasificar_error_llm(msg):
    """Clasifica un error de backend (ChatGPT 2026-12-21: validar timeout,
    401, 429, 5xx y demas; nunca tratar todo igual)."""
    m = (msg or "").lower()
    if not m:
        return "SIN_DETALLE"
    if "401" in m or "unauthorized" in m or "invalid api key" in m:
        return "AUTH_401"
    if "429" in m or "rate limit" in m or "rate_limit" in m or "quota" in m \
            or "tpm" in m or "itpm" in m:
        return "RATE_429"
    if "timeout" in m or "timed out" in m or "524" in m:
        return "TIMEOUT"
    if "500" in m or "502" in m or "503" in m or "504" in m or "5xx" in m:
        return "SERVER_5XX"
    if "404" in m or "not found" in m or "model.*unavailable" in m:
        return "NOT_FOUND_404"
    if "400" in m or "invalid" in m or "malformed" in m:
        return "INVALID_400"
    return "ERROR"


_MARCADOR_GUION = re.compile(
    r"^(\d+[\.\)]\s|[-*•]\s|\d{1,2}:\d{2}|\d+\s*-\s*\d+\s*s)")


def _extraer_guion_llm(txt):
    """Extrae y valida el array de guion. Devuelve (guion|None, motivo).
    Detecta: vacio, solo razonamiento (reasoning-only), texto plano
    valido, JSON invalido y estructura invalida.

    Correccion preventiva ChatGPT 2026-12-21: la heuristica anterior
    ("sin brackets = reasoning-only") daba FALSO POSITIVO con guiones
    de texto plano validos. Ahora distingue 6 casos:
      1. texto plano valido (>=3 lineas cortas con marcador) -> guion
      2. JSON valido con guion -> guion
      3. razonamiento sin respuesta (prosa) -> REASONING_ONLY
      4. JSON invalido -> JSON_INVALIDO
      5. estructura invalida -> ESTRUCTURA_INVALIDA
      6. respuesta vacia -> VACIO
    Limitacion documentada: prosa de razonamiento fragmentada en >=3
    lineas cortas sin marcadores podria aceptarse (heuristica, no
    perfecta); los tests cubren los casos tipicos."""
    if txt is None:
        return None, "VACIO"
    txt = txt.strip()
    if not txt:
        return None, "VACIO"
    # Sin brackets: distinguir texto plano valido (caso 1) de
    # razonamiento sin respuesta (caso 3).
    if "[" not in txt and "{" not in txt:
        lineas = [l.strip() for l in txt.splitlines() if l.strip()]
        con_marcador = sum(1 for l in lineas if _MARCADOR_GUION.match(l))
        es_texto_plano = (
            len(lineas) >= 3
            and (con_marcador >= 3 or all(len(l) <= 80 for l in lineas)))
        if es_texto_plano:
            guion = [{"orden": i, "t": str(i), "texto": l}
                     for i, l in enumerate(lineas, 1)]
            return guion, None
        return None, "REASONING_ONLY"
    if txt.startswith("```"):
        partes = txt.split("\n", 1)
        if len(partes) == 2:
            txt = partes[1].rsplit("```", 1)[0].strip()
    if not txt.startswith("["):
        i0, i1 = txt.find("["), txt.rfind("]")
        if i0 < 0 or i1 <= i0:
            return None, "JSON_INVALIDO"
        txt = txt[i0:i1 + 1]
    try:
        guion = json.loads(txt)
    except Exception:
        return None, "JSON_INVALIDO"
    if not (isinstance(guion, list) and len(guion) >= 3
            and all(isinstance(x, dict) and x.get("texto") for x in guion)):
        return None, "ESTRUCTURA_INVALIDA"
    return guion, None


# Backends candidatos y limite de reintentos por backend (failover acotado:
# ChatGPT 2026-12-21 - fallback de plantilla SOLO como alternativa, no como
# dependencia, y nunca reintentar sin limite).
BACKENDS_GUION = ["groq", "openrouter", "cohere", "gemini", "ollama",
                  "nvidia-nemotron-ultra"]
MAX_INTENTOS_BACKEND = 2


def generar_guion_llm(tema, angulo_desc, duracion_seg, max_tokens=700):
    """
    P3: genera guion de voz con LLM gratis (failover acotado entre backends).
    - maximo MAX_INTENTOS_BACKEND intentos por backend, backends en orden.
    - valida timeout/401/429/5xx/contenido vacio/JSON invalido/reasoning-only.
    - si NINGUN backend da un guion valido: (plantilla, "FAILED_NO_VALID_BACKEND")
      donde la plantilla es ALTERNATIVA documentada, no un exito.
    Costo USD 0.
    """
    plantilla = _guion_plantilla(tema, angulo_desc, duracion_seg)
    try:
        _sp = importlib.util.spec_from_file_location(
            "llm_router", os.path.join(AGENTE, "llm_router.py"))
        router = importlib.util.module_from_spec(_sp)
        _sp.loader.exec_module(router)
        prompt = (
            "Eres guionista de Shorts verticales. "
            "TEMA (NO lo cambies ni te desvieres, todo debe ser SOBRE esto): %s. "
            "Angulo: %s. Duracion total: %ss. "
            "Devuelve SOLO JSON valido (sin markdown) con 5 lineas de voz: "
            "[{\"orden\":1,\"t\":\"0-3s\",\"texto\":\"...\"},...]. "
            "REGLAS DE RETENCION (datos reales 2026, aplicalas): "
            "(1) Linea 1 = gancho con UN NUMERO o una PREGUNTA concreta sobre el tema "
            "(los titulos con numero rinden 9.1%% vs 5.9%%; demo/resultado primero 5.5x). "
            "(2) arco problema->solucion->cierre, no lista suelta. "
            "(3) usa nombres propios/datos concretos del tema (no genericos). "
            "(4) cierre linea 5 con llamado a la accion. "
            "Max 10 palabras por linea y maximo ~%d caracteres en TOTAL "
            "(%d caracteres por segundo de habla en espanol). "
            "No escribas mas: el texto debe caber en %ds de audio. "
            "Idioma espanol neutro. Si el tema no permite un numero, usa una pregunta."
            % (tema, angulo_desc, duracion_seg,
               int(duracion_seg * 15), duracion_seg, duracion_seg))
    except Exception as e:
        print(safe("GUION LLM: router no disponible (%s); alternativa "
                   "template" % safe(str(e))[:60]))
        return plantilla, "FAILED_NO_VALID_BACKEND"

    motivos = []
    intentos_totales = 0
    for backend in BACKENDS_GUION:
        for intento in range(MAX_INTENTOS_BACKEND):
            intentos_totales += 1
            try:
                r = router.chat(
                    [{"role": "user", "content": prompt}],
                    max_tokens=max_tokens, backends=[backend])
            except Exception as e:
                motivos.append("%s#%d EXCEPCION:%s" % (
                    backend, intento + 1, safe(str(e))[:60]))
                continue
            errores = r.get("model_errors") or []
            if r.get("ok") and r.get("content"):
                guion, motivo = _extraer_guion_llm(r.get("content"))
                if guion:
                    print(safe("GUION LLM OK: %d lineas via %s (intento %d)"
                               % (len(guion), r.get("backend", backend),
                                  intentos_totales)))
                    return guion, "llm_%s" % r.get("backend", backend)
                motivos.append("%s#%d CONTENIDO:%s" % (
                    backend, intento + 1, motivo))
                # contenido vacio/invalido: un reintento y al siguiente
                continue
            detalle = "; ".join("%s=%s" % (e.get("backend"), e.get("error"))
                                for e in errores) or "SIN_DETALLE"
            clase = _clasificar_error_llm(detalle)
            motivos.append("%s#%d %s:%s" % (
                backend, intento + 1, clase, safe(detalle)[:70]))
            # 401/404 no se reintenta en el mismo backend (no hay cambio)
            if clase in ("AUTH_401", "NOT_FOUND_404", "INVALID_400"):
                break
    print(safe("GUION LLM FAILED_NO_VALID_BACKEND (%d intentos): %s"
               % (intentos_totales, " | ".join(motivos[:6]))))
    return plantilla, "FAILED_NO_VALID_BACKEND"


def generar_brief(tema, senal_nicho=None, audiencia="emprendedor",
                  angulo="tutorial", duracion_seg=60):
    """
    Genera un brief creativo original basado en un tema.
    NO copia videos existentes: crea un angulo propio con el tema dado.
    """
    brief_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]

    angulo_desc = ANGULOS_ORIGINALES.get(angulo, ANGULOS_ORIGINALES["tutorial"])
    audiencia_desc = TIPOS_AUDIENCIA.get(audiencia, TIPOS_AUDIENCIA["emprendedor"])

    # Storyboard: secuencia de planos con intencion narrativa.
    # BUG 2026-12-18: era fijo (3+8+30+10+9=60s) e ignoraba duracion_seg,
    # entonces el guion se generaba para 20s y el video salia de 60s.
    # Ahora se escala para que el storyboard sume exactamente duracion_seg.
    _sb_base = [
        {"orden": 1, "tipo": "apertura", "descripcion": "Gancho visual: texto impactante + movimiento de camara push-in. 0-3s",
         "duracion": 3, "intencion": "Captar atencion inmediata"},
        {"orden": 2, "tipo": "presentacion", "descripcion": "Presentar el tema/problema con plano medio estable",
         "duracion": 8, "intencion": "Contextualizar el mensaje"},
        {"orden": 3, "tipo": "desarrollo", "descripcion": "Desarrollo del angulo con planos de detalle y movimiento",
         "duracion": 30, "intencion": "Entregar el valor principal"},
        {"orden": 4, "tipo": "revelacion", "descripcion": "Revelacion o climax: solucion/resultado con camara lenta",
         "duracion": 10, "intencion": "Impacto emocional y memorizacion"},
        {"orden": 5, "tipo": "cierre", "descripcion": "Llamado a la accion + branding, fade out",
         "duracion": 9, "intencion": "Conversion y recordatorio de marca"},
    ]
    _total_base = sum(p["duracion"] for p in _sb_base)
    _dur = max(15, int(duracion_seg))  # minimo 15s para que el guion tenga sentido
    _scale = _dur / float(_total_base)
    storyboard = []
    _acum = 0
    for i, p in enumerate(_sb_base):
        if i == len(_sb_base) - 1:
            d_plano = max(2, _dur - _acum)  # el ultimo plano absorbe el redondeo
        else:
            d_plano = max(2, int(round(p["duracion"] * _scale)))
        _acum += d_plano
        q = dict(p)
        q["duracion"] = d_plano
        storyboard.append(q)

    brief = {
        "id": brief_id,
        "fecha": datetime.now().isoformat(),
        "tema": tema,
        "senal_nicho": senal_nicho,
        "audiencia": audiencia,
        "audiencia_desc": audiencia_desc,
        "angulo": angulo,
        "angulo_desc": angulo_desc,
        "duracion_seg": duracion_seg,
        "formato": "vertical_1080x1920",
        "storyboard": storyboard,
        "reglas": [
            "NUNCA copiar el video de la senal: solo tomar el TEMA y crear un angulo propio",
            "Cada plano debe tener intencion narrativa clara",
            "Gancho en los primeros 3 segundos (texto + movimiento)",
            "Mantener identidad visual consistente",
            "Verificar todos los hechos con fuentes antes de publicar",
        ],
        "estado": "listo_para_fotografia",
    }

    # P3: guion de voz via Qwen 3.8 27B (Groq) con fallback plantilla
    guion, fuente_guion = generar_guion_llm(tema, angulo_desc, duracion_seg)
    brief["guion"] = guion
    brief["guion_fuente"] = fuente_guion

    # Guardar brief
    out_path = os.path.join(OUT, "brief_%s.json" % brief_id)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(brief, f, ensure_ascii=False, indent=2)

    print(safe("BRIEF CREADO: %s (%d bytes)" % (out_path, len(json.dumps(brief).encode("utf-8")))))
    return brief, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tema", required=True, help="Tema del video")
    ap.add_argument("--senal", default=None, help="Senal de nicho (opcional)")
    ap.add_argument("--audiencia", default="emprendedor",
                    help="Tipo de audiencia: %s" % ", ".join(TIPOS_AUDIENCIA.keys()))
    ap.add_argument("--angulo", default="tutorial",
                    help="Angulo original: %s" % ", ".join(ANGULOS_ORIGINALES.keys()))
    ap.add_argument("--duracion", type=int, default=60, help="Duracion en segundos")
    a = ap.parse_args()
    brief, path = generar_brief(a.tema, a.senal, a.audiencia, a.angulo, a.duracion)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
