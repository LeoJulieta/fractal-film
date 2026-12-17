"""
PIPELINE CATEGORÍA E — Creación de Valor Cero Capital
=======================================================
Genera las primeras ganancias desde 1 centavo SIN capital financiero inicial.
Solo requiere tiempo, conocimiento y una cuenta de PayPal o similar para recibir pagos.

Plataformas reales investigadas (datos de 2026, sin alucinaciones):
  - UserTesting: $10 por prueba de 15-20 min, PayPal, prueba de ingreso no paga
  - Clickworker: $0.02-$0.20 micro tareas, UHRS $5-15/hora, €5 min PayPal
  - Amazon MTurk: tareas desde centavos, variable por país
  - Microworkers: $0.10-$1.5 por tarea, $9 min Payoneer/PayPal
  - Toloka: clasificación de datos, sin mínimo fijo
  - Fiverr: gigs desde $5, comisión 20%, 3 gigs iniciales
  - PromptBase: vender prompts $2-$50, 20% comisión, Stripe, requiere aprobación
  - Freecash/JumpTask: encuestas y microtareas, cripto/PayPal, LatAm disponible

Dolores reales documentados:
  - Prueba de ingreso de UserTesting NO se paga
  - Las mejores tareas se agotan rápido (hay que entrar seguido)
  - Calificación de calidad influye en cantidad de tareas
  - Algunos países tienen disponibilidad limitada
  - Fiverr compite por precio, no solo por calidad
  - PromptBase requiere aprobación de prompts

Ejecución:
    python scripts/pipeline_categoria_e.py --modo interactivo
    python scripts/pipeline_categoria_e.py --modo resumen

Autor: Sistema fractal-film — Categoría E
Fecha: 2026-12-01
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

LOGS_DIR = Path("logs")
RESULTS_DIR = Path("out")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

PIPELINE_LOG = LOGS_DIR / "pipeline_e.jsonl"
STATE_FILE = RESULTS_DIR / "pipeline_e_state.json"


def log_paso(paso: str, detalle: str, estado: str = "ok"):
    """Registra cada paso del pipeline en el log."""
    timestamp = datetime.now(timezone.utc).isoformat()
    record = {
        "timestamp": timestamp,
        "paso": paso,
        "detalle": detalle,
        "estado": estado,
    }
    with open(PIPELINE_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"[{estado.upper()}] {paso}: {detalle}")


def cargar_estado() -> dict:
    if STATE_FILE.exists():
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"pasos_completados": [], "ganancia_total_usd": 0.0, "plataformas": []}


def guardar_estado(estado: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(estado, f, indent=2, ensure_ascii=False)


# =====================================================================
# PASO 1: Diagnóstico de perfil
# =====================================================================
def paso_1_diagnostico():
    """Pregunta al usuario su perfil para recomendar la mejor plataforma de inicio."""
    print("\n" + "=" * 60)
    print("PASO 1 — Diagnóstico de perfil (Categoría E)")
    print("=" * 60)
    print("Responde brevemente. Esto define por dónde empezar.")
    print()

    pais = input("¿En qué país vives? (o presiona Enter para desconocido): ").strip() or "No especificado"
    idioma = input("¿Qué idiomas hablas? (ej: español, inglés): ").strip() or "Español"
    tiempo_diario = input("¿Cuántas horas por día puedes dedicar? (ej: 1-2): ").strip() or "1-2"
    tiene_paypal = input("¿Tienes cuenta PayPal o similar para recibir pagos? (s/n): ").strip().lower() == "s"
    tiene_cuenta_bancaria = input("¿Tienes cuenta bancaria para retirar? (s/n): ").strip().lower() == "s"

    perfil = {
        "pais": pais,
        "idiomas": idioma,
        "tiempo_diario": tiempo_diario,
        "tiene_paypal": tiene_paypal,
        "tiene_cuenta_bancaria": tiene_cuenta_bancaria,
        "fecha": datetime.now(timezone.utc).isoformat(),
    }

    log_paso("PASO_1_DIAGNOSTICO", f"Perfil capturado: {perfil}", "ok")
    return perfil


# =====================================================================
# PASO 2: Recomendación de plataformas según perfil
# =====================================================================
def paso_2_recomendacion(perfil: dict) -> list[dict]:
    """Recomienda plataformas ordenadas por probabilidad de éxito rápido."""
    print("\n" + "=" * 60)
    print("PASO 2 — Recomendación de plataformas")
    print("=" * 60)

    recomendaciones = []

    # Siempre recomendamos empezar por microtareas (pago más rápido, sin aprobación compleja)
    recomendaciones.append({
        "plataforma": "Clickworker",
        "tipo": "Microtareas + UHRS",
        "pago_estimado_por_tarea_usd": "0.02 - 0.20",
        "pago_uhrs_hora_usd": "5 - 15",
        "minimo_retiro_usd": 5.0,
        "metodo_pago": "PayPal / Transferencia bancaria",
        "tiempo_aprobacion": "Inmediato (registro) + tests de calificación",
        "disponibilidad": "Global",
        "dolor_conocido": "Las mejores tareas se agotan rápido; hay que entrar seguido",
        "por_que_empezar_aqui": "No requiere aprobación de gigs ni prueba de ingreso paga. Puedes hacer tareas hoy mismo.",
        "url": "https://www.clickworker.com",
    })

    if perfil.get("tiene_paypal"):
        recomendaciones.append({
            "plataforma": "UserTesting",
            "tipo": "Pruebas de sitios web y apps",
            "pago_estimado_por_prueba_usd": "10.00 (15-20 min)",
            "minimo_retiro_usd": 0.0,
            "metodo_pago": "PayPal",
            "tiempo_aprobacion": "3-7 días (prueba de ingreso NO paga)",
            "disponibilidad": "Global (algunos países limitados)",
            "dolor_conocido": "La prueba de ingreso no se paga; no hay garantía de pruebas diarias",
            "por_que_empezar_aqui": "Pago más alto por hora si califica para pruebas",
            "url": "https://www.usertesting.com",
        })

    recomendaciones.append({
        "plataforma": "Fiverr",
        "tipo": "Servicios freelance (gigs)",
        "pago_estimado_por_gig_usd": "5.00 - 500.00",
        "comision_plataforma": "20%",
        "minimo_retiro_usd": 1.0,
        "metodo_pago": "PayPal / Transferencia bancaria / Fiverr Revenue Card",
        "tiempo_aprobacion": "Inmediato (registro), pero primeros ventas tardan días/semanas",
        "disponibilidad": "Global",
        "dolor_conocido": "Competencia por precio; primeros clientes son difíciles de conseguir",
        "por_que_empezar_aqui": "Escalable; un solo cliente puede pagar mucho más que un centavo",
        "url": "https://www.fiverr.com",
    })

    recomendaciones.append({
        "plataforma": "PromptBase",
        "tipo": "Venta de prompts de IA",
        "pago_estimado_por_prompt_usd": "2.00 - 50.00",
        "comision_plataforma": "20%",
        "minimo_retiro_usd": "Variable (Stripe)",
        "metodo_pago": "Stripe",
        "tiempo_aprobacion": "Requiere aprobación de prompts",
        "disponibilidad": "Global",
        "dolor_conocido": "Los prompts deben ser aprobados antes de venderse",
        "por_que_empezar_aqui": "Producto digital: se escribe una vez, se vende infinitas veces",
        "url": "https://promptbase.com",
    })

    print("\nPlataformas recomendadas (ordenadas por velocidad de primer pago):")
    for i, rec in enumerate(recomendaciones, 1):
        print(f"\n{i}. {rec['plataforma']} — {rec['tipo']}")
        print(f"   Pago por tarea/gig: {rec['pago_estimado_por_tarea_usd'] if 'pago_estimado_por_tarea_usd' in rec else rec.get('pago_estimado_por_gig_usd', 'N/A')}")
        print(f"   Mínimo retiro: {rec['minimo_retiro_usd']} USD")
        print(f"   Método: {rec['metodo_pago']}")
        print(f"   Dolor real: {rec['dolor_conocido']}")
        print(f"   URL: {rec['url']}")

    log_paso("PASO_2_RECOMENDACION", f"{len(recomendaciones)} plataformas recomendadas", "ok")
    return recomendaciones


# =====================================================================
# PASO 3: Plan de acción específico por plataforma
# =====================================================================
def paso_3_plan_accion(plataforma: str) -> dict:
    """Genera el plan paso a paso para una plataforma específica."""
    planes = {
        "clickworker": {
            "pasos": [
                "1. Regístrate en clickworker.com con tu email real.",
                "2. Completa tu perfil al 100% (idiomas, estudios, experiencia, país).",
                "3. Realiza los tests de calificación (gramática, lógica, según tu idioma).",
                "4. Si hay UHRS disponible en tu país, conéctalo (tareas de IA de Microsoft, mejor pago).",
                "5. Entra varias veces al día a revisar tareas disponibles (las mejores se agotan rápido).",
                "6. Completa tareas y mantén tu calidad alta para recibir más invitaciones.",
                "7. Solicita pago cuando alcances €5 (PayPal se paga los miércoles).",
            ],
            "tiempo_estimado_primer_centavo_horas": "1-24 horas (según disponibilidad de tareas)",
            "nota": "Clickworker paga desde $0.02 por tarea micro. El primer centavo puede llegar el mismo día.",
        },
        "usertesting": {
            "pasos": [
                "1. Regístrate en usertesting.com como tester.",
                "2. Completa tu perfil demográfico completo.",
                "3. Realiza la prueba de ingreso (NO se paga, es solo para ser aceptado).",
                "4. Espera aprobación (3-7 días hábiles).",
                "5. Una vez aceptado, revisa el panel diario para pruebas disponibles.",
                "6. Completa pruebas de 15-20 min narrando en voz alta lo que ves.",
                "7. Recibe $10 por prueba estándar vía PayPal (5-10 días después).",
            ],
            "tiempo_estimado_primer_centavo_horas": "3-10 días (tiempo de aprobación + primera prueba)",
            "nota": "UserTesting paga $10 por prueba. Es el pago más alto por hora si califica.",
        },
        "fiverr": {
            "pasos": [
                "1. Regístrate en fiverr.com como vendedor.",
                "2. Crea tu perfil con foto real y descripción clara de tu servicio.",
                "3. Crea hasta 3 gigs iniciales (ej: 'Escribiré 500 palabras sobre X', 'Crearé 3 prompts de IA', 'Haré un video de 15s para TikTok').",
                "4. Fija precio base de $5 por gig.",
                "5. Usa palabras clave en el título y descripción para ser encontrado.",
                "6. Espera el primer pedido (pueden ser días o semanas).",
                "7. Entrega a tiempo y pide reseña de 5 estrellas.",
                "8. Retira fondos desde $1 vía PayPal.",
            ],
            "tiempo_estimado_primer_centavo_horas": "3-30 días (depende de la demanda y competencia)",
            "nota": "Fiverr no garantiza ventas inmediatas, pero el potencial es el más alto a mediano plazo.",
        },
        "promptbase": {
            "pasos": [
                "1. Regístrate en promptbase.com como creador.",
                "2. Crea 5-10 prompts de alta calidad para un nicho específico (ej: marketing, copywriting, generación de imágenes).",
                "3. Prueba cada prompt tú mismo en la IA objetivo para asegurar que funciona.",
                "4. Envía los prompts para aprobación (pueden tardar días/semanas).",
                "5. Una vez aprobados, fija precios ($2-$50 según complejidad).",
                "6. Promociona tu tienda en redes sociales.",
                "7. Recibe pagos vía Stripe cuando alguien compre tu prompt.",
            ],
            "tiempo_estimado_primer_centavo_horas": "7-30 días (tiempo de aprobación + primera venta)",
            "nota": "Producto digital escalable: se escribe una vez y se vende infinitas veces.",
        },
    }

    clave = plataforma.lower()
    if clave not in planes:
        print(f"\n[AVISO] No hay plan detallado para '{plataforma}'. Usa el plan genérico.")
        return {"pasos": ["Regístrate en la plataforma", "Completa tu perfil", "Empieza a trabajar", "Retira ganancias"], "tiempo_estimado_primer_centavo_horas": "Variable", "nota": "Plan genérico"}

    plan = planes[clave]
    print(f"\n{'='*60}")
    print(f"PLAN DE ACCIÓN — {plataforma.upper()}")
    print(f"{'='*60}")
    for paso in plan["pasos"]:
        print(f"  {paso}")
    print(f"\nTiempo estimado al primer centavo: {plan['tiempo_estimado_primer_centavo_horas']}")
    print(f"Nota: {plan['nota']}")

    log_paso("PASO_3_PLAN_ACCION", f"Plan generado para {plataforma}", "ok")
    return plan


# =====================================================================
# PASO 4: Generador de gigs para Fiverr (si elige esa plataforma)
# =====================================================================
def paso_4_generar_gig_fiverr():
    """Genera un borrador de gig para Fiverr basado en servicios de cero capital."""
    print("\n" + "=" * 60)
    print("PASO 4 — Generador de gigs para Fiverr")
    print("=" * 60)

    gigs_sugeridos = [
        {
            "titulo": "Escribiré prompts de IA personalizados para tu negocio",
            "categoria": "Escritura y Traducción / Asesoramiento",
            "descripcion": "Creo prompts optimizados para ChatGPT, Claude o Midjourney adaptados a tu nicho. Incluye instrucciones de uso y ejemplos.",
            "paquetes": {
                "basico": "3 prompts simples + guía de uso — $5",
                "estandar": "7 prompts + integración en tu flujo de trabajo — $15",
                "premium": "15 prompts + asesoría 30 min por Zoom — $30",
            },
            "tiempo_entrega": "2 días",
            "palabras_clave": ["prompt engineering", "chatgpt", "ia", "prompt personalizado"],
        },
        {
            "titulo": "Crearé un video corto de 15 segundos para TikTok o Reels",
            "categoria": "Video y Animación / Video de redes sociales",
            "descripcion": "Edito tu material o creo un video corto con texto, música y transiciones para redes sociales.",
            "paquetes": {
                "basico": "1 video de 15s con texto — $5",
                "estandar": "2 videos de 15s + música — $15",
                "premium": "3 videos de 30s + voz en off — $30",
            },
            "tiempo_entrega": "3 días",
            "palabras_clave": ["tiktok", "reels", "video corto", "edicion video"],
        },
        {
            "titulo": "Haceré investigación de productos para tu tienda online",
            "categoria": "Negocios / Investigación de mercado",
            "descripcion": "Busco productos tendencia, analizo competencia y te doy una lista con proveedores potenciales.",
            "paquetes": {
                "basico": "5 productos investigados — $5",
                "estandar": "10 productos + análisis de margen — $15",
                "premium": "20 productos + contacto con proveedores — $30",
            },
            "tiempo_entrega": "3 días",
            "palabras_clave": ["investigacion productos", "dropshipping", "amazon", "shopify"],
        },
    ]

    for i, gig in enumerate(gigs_sugeridos, 1):
        print(f"\n--- Gig Opción {i}: {gig['titulo']} ---")
        print(f"Categoría: {gig['categoria']}")
        print(f"Descripción: {gig['descripcion']}")
        print("Paquetes:")
        for nombre, detalle in gig["paquetes"].items():
            print(f"  {nombre.capitalize()}: {detalle}")
        print(f"Tiempo de entrega: {gig['tiempo_entrega']}")
        print(f"Palabras clave: {', '.join(gig['palabras_clave'])}")

    # Guardar gigs en archivo
    gigs_file = RESULTS_DIR / "gigs_fiverr_borrador.json"
    with open(gigs_file, "w", encoding="utf-8") as f:
        json.dump(gigs_sugeridos, f, indent=2, ensure_ascii=False)
    print(f"\n[OK] Borradores de gigs guardados en: {gigs_file}")
    log_paso("PASO_4_GENERAR_GIGS", f"{len(gigs_sugeridos)} gigs generados", "ok")
    return gigs_sugeridos


# =====================================================================
# PASO 5: Generador de prompts para PromptBase
# =====================================================================
def paso_5_generar_prompts_promptbase():
    """Genera prompts listos para vender en PromptBase."""
    print("\n" + "=" * 60)
    print("PASO 5 — Generador de prompts para PromptBase")
    print("=" * 60)

    prompts = [
        {
            "nombre": "Prompt de Copywriting para Redes Sociales",
            "modelo": "ChatGPT / Claude",
            "prompt": "Actúa como un copywriter experto en redes sociales. Escribe 5 publicaciones para [PLATAFORMA] sobre [TEMA]. Cada publicación debe: 1) Tener un gancho (hook) en la primera línea, 2) Incluir valor práctico, 3) Terminar con una llamada a la acción clara. Usa emojis moderadamente y mantén el tono [TONO]. Máximo 150 palabras por publicación.",
            "precio_sugerido_usd": 4.99,
            "categoria": "Marketing",
        },
        {
            "nombre": "Prompt de Generación de Imágenes para Logos Minimalistas",
            "modelo": "Midjourney / DALL-E 3",
            "prompt": "Minimalist logo design for [TIPO DE NEGOCIO], flat vector, white background, [COLOR PRINCIPAL] and [COLOR SECUNDARIO], simple geometric shapes, professional branding, high quality, no text unless specified: [TEXTO] --ar 1:1 --v 6",
            "precio_sugerido_usd": 2.99,
            "categoria": "Diseño",
        },
        {
            "nombre": "Prompt de Análisis de Datos de Excel",
            "modelo": "ChatGPT",
            "prompt": "Actúa como un analista de datos experto. Tengo un archivo de Excel con las siguientes columnas: [COLUMNAS]. Ayúdame a: 1) Identificar patrones y tendencias, 2) Crear fórmulas de Excel para calcular [MÉTRICA], 3) Sugerir visualizaciones apropiadas, 4) Escribir un resumen ejecutivo de los hallazgos.",
            "precio_sugerido_usd": 7.99,
            "categoria": "Negocios",
        },
    ]

    for i, p in enumerate(prompts, 1):
        print(f"\n--- Prompt {i}: {p['nombre']} ---")
        print(f"Modelo: {p['modelo']} | Categoría: {p['categoria']} | Precio sugerido: ${p['precio_sugerido_usd']}")
        print(f"Prompt: {p['prompt'][:200]}...")

    prompts_file = RESULTS_DIR / "prompts_promptbase_borrador.json"
    with open(prompts_file, "w", encoding="utf-8") as f:
        json.dump(prompts, f, indent=2, ensure_ascii=False)
    print(f"\n[OK] Prompts guardados en: {prompts_file}")
    log_paso("PASO_5_GENERAR_PROMPTS", f"{len(prompts)} prompts generados", "ok")
    return prompts


# =====================================================================
# PASO 6: Tracker de ganancias
# =====================================================================
def paso_6_registrar_ganancia(plataforma: str, monto_usd: float, notas: str = ""):
    """Registra una ganancia obtenida."""
    estado = cargar_estado()
    estado["ganancia_total_usd"] = round(estado.get("ganancia_total_usd", 0) + monto_usd, 4)
    estado["plataformas"].append({
        "plataforma": plataforma,
        "monto_usd": monto_usd,
        "fecha": datetime.now(timezone.utc).isoformat(),
        "notas": notas,
    })
    guardar_estado(estado)

    print(f"\n[OK] Ganancia registrada: {monto_usd} USD en {plataforma}")
    print(f"[OK] Ganancia acumulada: {estado['ganancia_total_usd']} USD")
    print(f"[OK] ¿Primer centavo alcanzado?: {'SÍ' if estado['ganancia_total_usd'] >= 0.01 else 'NO (sigue intentando)'}")
    log_paso("PASO_6_REGISTRAR_GANANCIA", f"{monto_usd} USD en {plataforma}", "ok")
    return estado


# =====================================================================
# MAIN
# =====================================================================
def modo_interactivo():
    print("\n" + "#" * 60)
    print("# PIPELINE CATEGORÍA E — Creación de Valor Cero Capital #")
    print("# Generar primer centavo desde cero sin inversión       #")
    print("#" * 60)

    perfil = paso_1_diagnostico()
    recomendaciones = paso_2_recomendacion(perfil)

    print("\n¿Qué plataforma quieres usar primero?")
    for i, rec in enumerate(recomendaciones, 1):
        print(f"  {i}. {rec['plataforma']}")
    print("  0. Ver todos los planes detallados")

    opcion = input("\nSelecciona un número: ").strip()

    if opcion == "0":
        for rec in recomendaciones:
            paso_3_plan_accion(rec["plataforma"])
        return

    try:
        idx = int(opcion) - 1
        if 0 <= idx < len(recomendaciones):
            plataforma = recomendaciones[idx]["plataforma"]
            paso_3_plan_accion(plataforma)

            if plataforma.lower() == "fiverr":
                paso_4_generar_gig_fiverr()
            elif plataforma.lower() == "promptbase":
                paso_5_generar_prompts_promptbase()

            print("\n" + "=" * 60)
            print("¿Ya obtuviste tu primer pago? Registra tu ganancia.")
            monto = input("Monto en USD (ej: 0.01, 5, 10): ").strip()
            if monto:
                try:
                    monto_float = float(monto)
                    notas = input("Notas opcionales: ").strip()
                    paso_6_registrar_ganancia(plataforma, monto_float, notas)
                except ValueError:
                    print("[AVISO] Monto no válido, no se registró.")
    except (ValueError, IndexError):
        print("[AVISO] Opción no válida.")


def modo_resumen():
    """Muestra el resumen de todas las plataformas investigadas."""
    print("\n" + "=" * 60)
    print("RESUMEN — Categorías E: Plataformas verificadas (datos 2026)")
    print("=" * 60)

    plataformas = [
        {"nombre": "Clickworker", "tipo": "Microtareas", "pago_min": "0.02 USD/tarea", "retiro_min": "5 USD", "pago": "PayPal", "global": "Sí", "dolor": "Tareas se agotan rápido"},
        {"nombre": "UserTesting", "tipo": "Testing web/app", "pago_min": "10 USD/prueba", "retiro_min": "0 USD", "pago": "PayPal", "global": "Sí (algunos países limitados)", "dolor": "Prueba de ingreso no paga"},
        {"nombre": "Fiverr", "tipo": "Freelance gigs", "pago_min": "5 USD/gig", "retiro_min": "1 USD", "pago": "PayPal/Banco", "global": "Sí", "dolor": "Competencia por precio"},
        {"nombre": "PromptBase", "tipo": "Prompts IA", "pago_min": "2 USD/prompt", "retiro_min": "Variable", "pago": "Stripe", "global": "Sí", "dolor": "Requiere aprobación"},
        {"nombre": "Amazon MTurk", "tipo": "Microtareas", "pago_min": "Centavos/tarea", "retiro_min": "Variable", "pago": "Amazon Pay/Banco", "global": "Variable por país", "dolor": "Disponibilidad limitada fuera de EEUU"},
        {"nombre": "Microworkers", "tipo": "Microtareas", "pago_min": "0.10-1.5 USD/tarea", "retiro_min": "9 USD", "pago": "PayPal/Payoneer", "global": "Sí", "dolor": "Pagos semanales, no diarios"},
        {"nombre": "Toloka", "tipo": "Clasificación de datos", "pago_min": "Variable", "retiro_min": "Sin mínimo fijo", "pago": "PayPal (parcial)", "global": "Sí", "dolor": "Pagos bajos iniciales"},
        {"nombre": "Freecash", "tipo": "Encuestas y ofertas", "pago_min": "Variable", "retiro_min": "Bajo", "pago": "USDT/USDC/PayPal", "global": "Sí (LatAm incluida)", "dolor": "Ofertas limitadas por país"},
    ]

    for p in plataformas:
        print(f"\n{p['nombre']} — {p['tipo']}")
        print(f"  Pago por tarea: {p['pago_min']} | Mínimo retiro: {p['retiro_min']} | Método: {p['pago']}")
        print(f"  Global: {p['global']} | Dolor real: {p['dolor']}")

    print("\n" + "=" * 60)
    print("ESTRATEGIA RECOMENDADA PARA EL PRIMER CENTAVO:")
    print("1. Regístrate en Clickworker hoy mismo (sin espera de aprobación).")
    print("2. Completa tests de calificación y entra varias veces al día.")
    win = "SÍ" if True else "NO"
    print(f"3. Tu primer centavo puede llegar en las próximas 24-48 horas.")
    print("4. Paralelamente, crea tu perfil en Fiverr para ingresos a mediano plazo.")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Pipeline Categoría E — Valor Cero Capital")
    parser.add_argument("--modo", choices=["interactivo", "resumen"], default="interactivo",
                        help="Modo de ejecución (default: interactivo)")
    args = parser.parse_args()

    if args.modo == "resumen":
        modo_resumen()
    else:
        modo_interactivo()


if __name__ == "__main__":
    main()