"""
CONTACTO EN FRIO - Mensajes personalizados con ritmo humano (anti-antibot)
==========================================================================
Toma la lista de comercios sin web (escaner_comercios.py) y genera:

  1. Mensaje personalizado <100 palabras (estructura documentada 2026:
     quien soy + observacion especifica + impacto en dinero + micro-pedido)
  2. Secuencia de follow-ups (Dia 0 / Dia 3-4 / Dia 7-10)
  3. RITMO HUMANO: pausa aleatoria entre acciones para no activar
     antibots (min 90s, max 300s entre envios; limite diario configurable)

Uso:
    python scripts/generador_contacto_frio.py --lista out/prospeccion/comercios_*.json
    python scripts/generador_contacto_frio.py --lista <archivo> --simular
"""
import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "contacto_frio"
OUT.mkdir(parents=True, exist_ok=True)
LOGS = ROOT / "logs"
LOGS.mkdir(exist_ok=True)

# Limites anti-antibot (documentados: 1-20 emails/dia por buzon -> 2.0% respuesta)
LIMITE_DIARIO = 15
PAUSA_MIN_S = 90      # minimo 90 s entre envios (nunca mas rapido que un humano)
PAUSA_MAX_S = 300     # maximo 5 min (humano que lee y escribe)


def safe_print(text: str):
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def pausa_humana():
    """Pausa aleatoria realista entre acciones. Devuelve segundos."""
    s = random.uniform(PAUSA_MIN_S, PAUSA_MAX_S)
    safe_print(f"  [ritmo-humano] pausa {s:.0f}s antes del siguiente paso...")
    return s


def _cargar_mockups() -> dict:
    """Carga indice_mockups.json -> {nombre: archivo}. Vacio si no existe."""
    idx = ROOT / "out" / "mockups" / "indice_mockups.json"
    if not idx.exists():
        return {}
    try:
        data = json.loads(idx.read_text(encoding="utf-8"))
        return {d["nombre"]: d["archivo"] for d in data if d.get("nombre")}
    except Exception:  # noqa: BLE001
        return {}


def mensaje_contacto(c: dict, servicio: str = "diseno de paginas web",
                     mockup: str = "", tipo_negocio: str = "") -> str:
    """Mensaje <100 palabras con la estructura documentada 2026.

    Con mockup (demo-first): "ya le hice" convierte mas que "le voy a hacer".
    Tono profesional y cercano, adecuado para todo tipo de negocio local.
    """
    nombre = c.get("nombre", "su negocio")
    ciudad = c.get("ciudad", "su zona") or "su zona"

    # Observacion especifica y verificable (no generica)
    if c.get("tiene_redes") is False:
        obs = "vi que no tienen ni web ni redes sociales en su ficha de Google"
    else:
        obs = "vi que su ficha de Google no tiene pagina web vinculada"

    if mockup:
        cierre_mockup = (
            "De hecho ya le hice un mockup de como quedaria su pagina "
            "(1 pagina, con su nombre y sus servicios): "
            f"{Path(mockup).name}. Si le sirve, seguimos; si no, "
            "lo borro y no pasa nada.")
    else:
        cierre_mockup = (
            "No le voy a vender una reunion: le hago un mockup GRATIS de como "
            "quedaria su pagina (1 pagina, con su nombre y sus servicios) y "
            "usted decide si le sirve.")

    # CTA adaptada al tipo de negocio
    cta_tel = ""
    tel = c.get("telefono", "")
    if tel:
        digitos = "".join(ch for ch in tel if ch.isdigit() or ch == "+")
        cta_tel = f" O puede escribirme directo por WhatsApp: tel:{digitos}"

    msg = (
        f"Hola, {nombre}:\n\n"
        f"Hago {servicio} para negocios locales en {ciudad}. "
        f"{obs[0].upper() + obs[1:]}. "
        f"Cuando alguien los busca online a las 20h, hoy cae en un competidor "
        f"o en nada.\n\n"
        f"{cierre_mockup}{cta_tel}\n\n"
        f"¿Se lo mando?\n\n"
        f"PD: respondo yo, no es un robot."
    )
    return msg


def city_or(c: dict) -> str:
    return c.get("ciudad", "su zona") or "su zona"


def follow_ups(c: dict, mockup: str = "", tipo_negocio: str = "") -> list:
    """Secuencia documentada: Dia 0, Dia 3-4, Dia 7-10. Max 3 toques.

    Tono profesional y respetuoso, adecuado para clinicas, peluquerias,
    cafeterias y cualquier comercio local.
    """
    nombre = c.get("nombre", "su negocio")
    if mockup:
        dia3 = (
            f"Hola de nuevo, {nombre}:\n\n"
            f"Le dejo el mockup que le comente: {Path(mockup).name}. "
            f"Son 2 minutos verlo y le digo cuanto saldria exacto. "
            f"¿Le sirve?\n")
    else:
        dia3 = (
            f"Hola de nuevo, {nombre}:\n\n"
            f"Le dejo el mockup pendiente por si se le paso. "
            f"Son 2 minutos verlo y le digo cuanto saldria exacto. "
            f"¿Lo hago?\n")
    # Dia 8: tono profesional, nunca coloquial, puerta abierta
    dia8 = (
        f"Hola {nombre},\n\n"
        f"Cierro el caso por mi lado para no molestarle. "
        "Si en algun momento quiere la pagina, responda este mismo "
        "mensaje y retomo donde quedamos.\n\n"
        "Un saludo.\n")
    return [
        {"dia": 0, "asunto": f"mockup gratis para {nombre}",
         "mensaje": mensaje_contacto(c, mockup=mockup, tipo_negocio=tipo_negocio)},
        {"dia": 3, "asunto": "re: mockup gratis", "mensaje": dia3},
        {"dia": 8, "asunto": "ultimo mensaje (cierro el caso)",
         "mensaje": dia8},
    ]


def generar_para_lista(lista_path: str, servicio: str, simular: bool):
    f = Path(lista_path)
    if not f.exists():
        safe_print(f"[ERROR] No existe: {lista_path}")
        return
    comercios = json.loads(f.read_text(encoding="utf-8"))
    if not comercios:
        safe_print("[AVISO] Lista vacia.")
        return

    safe_print(f"\nGenerando contacto en frio para {len(comercios)} comercios")
    safe_print(f"Limite diario: {LIMITE_DIARIO} | Pausa: {PAUSA_MIN_S}-{PAUSA_MAX_S}s")
    if simular:
        safe_print("MODO SIMULACION (no se envia nada, solo se genera)")

    # Rotacion humana: no todos iguales, ni al mismo ritmo
    random.seed()  # entropia real
    orden = list(range(len(comercios)))
    random.shuffle(orden)  # orden aleatorio, no sistematico

    ts = datetime.now().strftime("%Y%m%d_%H%M")
    lote_dir = OUT / f"lote_{ts}"
    lote_dir.mkdir(parents=True, exist_ok=True)

    dias_totales = (len(comercios) + LIMITE_DIARIO - 1) // LIMITE_DIARIO
    safe_print(f"Dias estimados a ritmo humano: {dias_totales} "
               f"({LIMITE_DIARIO}/dia, nunca mas)")

    generados = 0
    mockups = _cargar_mockups()
    if mockups:
        safe_print(f"Mockups demo-first disponibles: {len(mockups)}")
    for i, idx in enumerate(orden[:LIMITE_DIARIO]):  # solo el primer dia
        c = comercios[idx]
        mk = mockups.get(c["nombre"], "")
        tipo = c.get("tipo", "")
        secuencia = follow_ups(c, mockup=mk, tipo_negocio=tipo)

        archivo = lote_dir / f"contacto_{i+1:02d}_{c['nombre'][:20].replace(' ', '_')}.md"
        contenido = [
            f"# Contacto: {c['nombre']}",
            f"- Ciudad: {c.get('ciudad', '?')}",
            f"- Telefono: {c.get('telefono', 'sin telefono')}",
            f"- Fuente: {c.get('fuente', '?')}",
            f"- Web: {'NO' if not c.get('tiene_web') else 'SI'}",
            f"- Mockup: {Path(mk).name if mk else 'NO (generar con generador_mockup.py)'}",
            "",
        ]
        for s in secuencia:
            contenido.append(f"## Dia {s['dia']} - Asunto: {s['asunto']}")
            contenido.append("")
            contenido.append(s["mensaje"])
            contenido.append("")
            contenido.append("---")
            contenido.append("")

        archivo.write_text("\n".join(contenido), encoding="utf-8")
        generados += 1

        # Ritmo humano: pausa entre cada generacion (simula tiempo de lectura/edicion)
        if i < len(orden[:LIMITE_DIARIO]) - 1:
            time.sleep(random.uniform(2, 6))  # pausa corta entre ediciones

        safe_print(f"  [{i+1}/{min(LIMITE_DIARIO, len(comercios))}] "
                   f"{c['nombre']} -> {archivo.name}")

    # Registro anti-antibot
    registro = {
        "fecha": datetime.now(timezone.utc).isoformat(),
        "lote": str(lote_dir),
        "generados": generados,
        "limite_diario": LIMITE_DIARIO,
        "pausa_rango_s": [PAUSA_MIN_S, PAUSA_MAX_S],
        "dias_estimados": dias_totales,
        "simulado": simular,
    }
    with open(LOGS / "contacto_frio.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(registro, ensure_ascii=False) + "\n")

    safe_print(f"\n[OK] {generados} contactos generados en {lote_dir}")
    safe_print("Para publicar/enviar: respeta el limite de "
               f"{LIMITE_DIARIO}/dia y las pausas de 90-300s.")


def main():
    ap = argparse.ArgumentParser(description="Contacto en frio con ritmo humano")
    ap.add_argument("--lista", required=True, help="JSON del escaner de comercios")
    ap.add_argument("--servicio", default="paginas web")
    ap.add_argument("--simular", action="store_true",
                    help="No dormir entre acciones (solo generacion)")
    a = ap.parse_args()
    generar_para_lista(a.lista, a.servicio, a.simular)


if __name__ == "__main__":
    main()
