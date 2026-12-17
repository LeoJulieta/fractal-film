"""
gate_sombra.py -- Modo sombra (fail-open) para youtube_shorts_agent

Nunca detiene una ejecucion, nunca borra variables, solo analiza y emite
un log explicito [gate-sombra]. Omite evergreen y fechas especiales donde
el LLM no tiene un payload de noticias recientes.

A los 3-4 dias de uso, el log en workflow_logs mide que porcentaje de
guiones se veria afectado si se pasara a modo bloqueo.

Integracion en youtube_shorts_agent.py, despues de generar el guion e
imprimir los tags (paso [4]):

    try:
        import gate_sombra
        gate_sombra.registrar(script_data, topic_data, topics)
    except Exception as e:
        print(f"  [gate-sombra] no disponible: {e}")
"""

from __future__ import annotations

from typing import Any, Dict, List, Set

# Palabras comunes en ingles/espanol/portugues que NO son entidades propias
STOP_ENTITIES: Set[str] = {
    "What", "If", "Why", "The", "This", "How", "Secret", "Shocking",
    "Nobody", "Tells", "You", "Segredos", "Iniciais", "Como", "Que",
    "Por", "Que", "Porque", "Donde", "Cuando", "Cual", "Cuales",
    "Esto", "Esa", "Ese", "Aquello", "El", "La", "Los", "Las", "Un",
    "Una", "Unos", "Unas", "Top", "Best", "Worst", "More", "Less",
    "New", "Old", "Big", "Small", "Hot", "Cold", "Fast", "Slow",
}

# Numeros de ranking pequeños que se permiten (top 3, 5 secretos, etc.)
SMALL_NUMBERS: Set[str] = {"1", "2", "3", "4", "5"}

# Temas evergreen / fechas especiales donde el LLM no tiene payload real
EVERGREEN_KEYWORDS: Set[str] = {
    "evergreen", "historia", "historia de", "biografia", "quien es",
    "que es", "como funciona", "origen de", "curiosidades sobre",
    "datos sobre", "hechos sobre", "todo sobre", "guia de",
}


def extraer_entidades_y_cifras(texto: str) -> tuple[Set[str], Set[str]]:
    """Extrae nombres propios (palabras capitalizadas) y numeros del guion."""
    import re

    palabras = re.findall(r"\b[A-ZÁÉÍÓÚÂÊÎÔÛÃÕÇ][a-záéíóúâêîôûãõç]+", texto)
    entidades = {p for p in palabras if p not in STOP_ENTITIES}

    cifras = set(re.findall(r"\b\d+(?:[.,]\d+)?%?\b", texto))
    return entidades, cifras


def _es_evergreen_o_fecha_especial(topic: str) -> bool:
    """Detecta si un tema es evergreen o fecha especial (sin payload real)."""
    t = topic.lower().strip()
    for kw in EVERGREEN_KEYWORDS:
        if kw in t:
            return True
    return False


def registrar(
    script_data: Dict[str, Any],
    topic_data: Dict[str, Any],
    topics: List[str],
) -> None:
    """
    Modo sombra: analiza el guion generado y registra entidades/cifras
    no respaldadas por el topic o el ángulo. Nunca bloquea.
    """
    guion = script_data.get("guion", "") or script_data.get("texto", "") or ""
    titulo = script_data.get("titulo", "") or ""
    topic = (topic_data or {}).get("topic", "") or ""
    angulo = (topic_data or {}).get("angulo", "") or ""

    # Si es evergreen/fecha especial, omitir evaluacion
    if _es_evergreen_o_fecha_especial(topic):
        print("  [gate-sombra] OMITIDO: tema evergreen/fecha especial, sin payload real")
        return

    entidades_guion, cifras_guion = extraer_entidades_y_cifras(guion + " " + titulo)
    contexto = (topic + " " + angulo + " " + " ".join(topics)).lower()

    entidades_sin_respaldo: List[str] = []
    for ent in entidades_guion:
        if ent.lower() not in contexto:
            entidades_sin_respaldo.append(ent)

    cifras_sin_respaldo: List[str] = []
    for cifra in cifras_guion:
        cifra_limpia = cifra.replace("%", "").replace(",", "").replace(".", "")
        if cifra_limpia.isdigit() and cifra_limpia in SMALL_NUMBERS:
            continue
        if cifra.lower() not in contexto:
            cifras_sin_respaldo.append(cifra)

    total_entidades = len(entidades_guion)
    total_sin_respaldo = len(entidades_sin_respaldo) + len(cifras_sin_respaldo)

    if total_sin_respaldo == 0:
        print("  [gate-sombra] OK: todas las entidades y cifras respaldadas")
    else:
        print(
            f"  [gate-sombra] SIN_RESPALDO: {total_sin_respaldo}/{total_entidades} "
            f"entidades/cifras no respaldadas | "
            f"entidades={entidades_sin_respaldo[:5]} | "
            f"cifras={cifras_sin_respaldo[:5]}"
        )

    # Log estructurado para consulta posterior en workflow_logs
    registro = {
        "modo": "sombra",
        "topic": topic,
        "angulo": angulo,
        "total_entidades": total_entidades,
        "entidades_sin_respaldo": entidades_sin_respaldo[:10],
        "cifras_sin_respaldo": cifras_sin_respaldo[:10],
        "timestamp": __import__("datetime").datetime.now().isoformat(),
    }
    print(f"  [gate-sombra] LOG: {registro}")
