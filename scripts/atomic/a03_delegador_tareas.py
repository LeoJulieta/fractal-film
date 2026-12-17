# -*- coding: utf-8 -*-
"""A03 - Delegador de prompts para subagentes (atomico, costo $0).

Reutiliza el patron de a01_diagnostico.py (rutas via Path(__file__).resolve(),
print seguro cp1252, argparse, try/except global). Genera LISTOS los prompts
de delegacion para subagentes, de modo que cualquier tarea se delegue sin
gastar tokens del modelo principal redactandola.

Catalogo EMBEBIDO (dict Python) de tareas delegables tipicas del proyecto.
Cada tarea tiene: id, titulo, prompt_plantilla (con placeholders {directorio}
y {parametro}), restricciones_fijas y criterio_verificacion.

Uso:
    python scripts/atomic/a03_delegador_tareas.py --listar
    python scripts/atomic/a03_delegador_tareas.py --generar escaneo_comercios --parametro "Sevilla"
    python scripts/atomic/a03_delegador_tareas.py --listar-salidas

Salida de --generar: out/atomic/prompts_delegacion/<id>_<YYYYMMDD_HHMM>.md
(y bloque exacto para copiar-pegar en la herramienta subagent).

Reglas: costo $0, sin push, sin cuentas, sin archivos _registrar_*.ps1,
sin tocar BITACORA_VIVA.md ni opencode.json ni el router :1100.
Nunca devuelve exit != 0 salvo error real (argumentos invalidos).
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

# Rutas absolutas derivadas del propio script (NUNCA rutas relativas)
BASE = Path(__file__).resolve().parent.parent.parent
PROMPTS_DIR = BASE / "out" / "atomic" / "prompts_delegacion"

# ---------------------------------------------------------------------------
# Restricciones fijas del proyecto (van SIEMPRE en todo prompt generado)
# ---------------------------------------------------------------------------
RESTRICCIONES_FIJAS = [
    "Costo $0: nada que cueste dinero (no APIs pagas, no cloud pago, no licencias).",
    "Sin crear cuentas ni registros en plataformas de terceros.",
    "SIN git push / SIN git commit (prohibido publicar).",
    "NO modificar BITACORA_VIVA.md (la bitacora la escribe el coordinador).",
    "NO modificar opencode.json.",
    "NO tocar el router LLM :1100 ni sus backends.",
    "NO crear archivos _registrar_*.ps1.",
    "NO duplicar subagentes activos: antes de empezar revisa out/ y logs/ y, si la "
    "tarea ya esta en curso por otro subagente, detente y reportalo.",
    "Escribir todos los archivos en UTF-8 (nunca cp1252), con rutas absolutas "
    "basadas en Path, y usar solo comandos nativos de PowerShell en local.",
    "Reporte final MAXIMO 10 lineas: que hiciste, archivos creados y verificacion.",
]

# ---------------------------------------------------------------------------
# Catalogo embebido de tareas delegables
# ---------------------------------------------------------------------------
CATALOGO = {
    "escaneo_comercios": {
        "titulo": "Escanear comercios locales sin web (OSM) y generar mockups + contacto frio",
        "prompt_plantilla": (
            "Escanea comercios de tipo '{parametro}' en {directorio} usando el pipeline "
            "demo-first del proyecto: (1) consulta Overpass OSM para negocios SIN web y CON "
            "telefono, (2) genera mockup HTML + captura PNG por comercio con "
            "scripts/generador_mockup.py, (3) genera los mensajes de contacto Dia 0/3/8 con "
            "scripts/generador_contacto_frio.py. Limita a 5 comercios. Guarda todo bajo "
            "{directorio} y reporta nombre + telefono + archivo de mockup de cada uno."
        ),
        "criterio_verificacion": (
            "Existen 5 archivos .html y 5 .png de mockups y 5 mensajes .md; los HTML "
            "contienen el nombre real del comercio; se ejecuta sin errores de encoding."
        ),
    },
    "mejora_producto_digital": {
        "titulo": "Mejorar copy/precio/CTA de un producto digital existente",
        "prompt_plantilla": (
            "Revisa el producto digital ubicado en {directorio} referido por '{parametro}' y "
            "genera una version mejorada: headline enfocado en dolor, subheadline, 3-5 bullets "
            "de beneficio, precio gancho + upsell, garantia y CTA urgente. Incluye tabla "
            "comparativa antes/después y estimacion de ganancia. Escribe el resultado como "
            "archivo .md nuevo (no sobrescribas el original)."
        ),
        "criterio_verificacion": (
            "Se creo un .md nuevo con headline, precio, CTA y garantia; el original quedo "
            "intacto (misma fecha/hash); sin inventar cifras sin fuente."
        ),
    },
    "generar_oferta_fiverr": {
        "titulo": "Generar oferta/gig completo para Fiverr en una categoria",
        "prompt_plantilla": (
            "Genera un gig completo de Fiverr para la categoria '{parametro}' basandote en "
            "scripts/gig_generator_fiverr.py y en los datos de out/estadisticas_mercados_2026.md. "
            "Incluye: titulo optimizado, descripcion con bullets, 3 paquetes con precios "
            "(gancho/estandar/premium), tiempo de entrega, politica de revisiones, 10 tags y "
            "galeria sugerida. Guarda el JSON en {directorio} y resume en consola."
        ),
        "criterio_verificacion": (
            "JSON valido con titulo, 3 paquetes con precios, 10 tags y descripcion; "
            "precios dentro del rango documentado del proyecto."
        ),
    },
    "revisar_scripts": {
        "titulo": "Auditar/analizar un script del proyecto y proponer mejoras priorizadas",
        "prompt_plantilla": (
            "Analiza el script {parametro} dentro de {directorio}: compila (py_compile), "
            "revisa rutas absolutas, manejo de encoding cp1252/UTF-8, try/except y cumplimiento "
            "de las reglas del proyecto. Devuelve una matriz priorizada (impacto/esfuerzo) de "
            "mejoras concretas con el parche sugerido por mejora, sin aplicar cambios todavia. "
            "Guarda el informe como .md en {directorio}."
        ),
        "criterio_verificacion": (
            "El script compila OK; informe .md con >=3 mejoras priorizadas y parche sugerido; "
            "NO se modifico el script original."
        ),
    },
    "contenido_multimedia": {
        "titulo": "Generar activos multimedia (guion, SRT, audio TTS, grafico PNG)",
        "prompt_plantilla": (
            "Genera el kit multimedia del proyecto para el tema '{parametro}' en {directorio}: "
            "(1) guion .md de 10s para Shorts, (2) subtitulos .srt, (3) audio .wav con "
            "System.Speech TTS (fallback gratis), (4) grafico CTA 1080x1080 con Pillow. "
            "Herramientas 100% gratuitas y locales. Reporta tamanio de cada archivo generado."
        ),
        "criterio_verificacion": (
            "4 archivos presentes (md, srt, wav, png) con tamanio > 0; el PNG mide 1080x1080; "
            "el SRT tiene timestamps validos."
        ),
    },
    "monitoreo_canales_youtube": {
        "titulo": "Monitorear canales YouTube y transcribir videos nuevos",
        "prompt_plantilla": (
            "Ejecuta el monitor de YouTube del proyecto con los canales listados en {directorio} "
            "para el filtro '{parametro}': usa scripts/youtube_monitor_ciclo.py (yt-dlp + "
            "whisper), descarta los videos ya procesados y genera JSON + transcripcion de los "
            "nuevos en out/youtube_monitor/. No subas ni publiques nada."
        ),
        "criterio_verificacion": (
            "Se procesaron solo videos nuevos (sin duplicados), cada uno con JSON y "
            "_transcripcion.txt; el ciclo termino sin errores y sin publicaciones."
        ),
    },
    "analisis_competencia_precios": {
        "titulo": "Analizar competencia y precios de un nicho (Fiverr/Gumroad/Etsy)",
        "prompt_plantilla": (
            "Investiga la competencia y precios del nicho '{parametro}' a partir de los archivos "
            "de {directorio} (estadisticas, dolores verificados, ofertas existentes) y, si "
            "hay internet, fuentes publicas. Entrega: precios practicados (min/mediana/max), "
            "que hacen mejor los que venden mas, errores a evitar y 3 recomendaciones de "
            "precio para el proyecto. Guarda el informe .md en {directorio}."
        ),
        "criterio_verificacion": (
            "Informe con rango de precios, analisis de copy/reseñas de competencia y 3 "
            "recomendaciones; toda cifra con fuente o marcada como estimada."
        ),
    },
    "diagnostico_mejoras_cruzadas": {
        "titulo": "Leer mejoras de out/mejoras/ y aplicar mejoras cruzadas (retroalimentador)",
        "prompt_plantilla": (
            "Lee los archivos de mejora en {directorio} (y logs/mejoras.jsonl si existe) sobre "
            "el tema '{parametro}', identifica patrones recurrentes, aplica mejoras cruzadas "
            "entre subagentes y escribe un plan de accion unificado .md con KPIs y riesgos. "
            "No repitas mejoras ya documentadas."
        ),
        "criterio_verificacion": (
            "Se creo un .md de plan unificado con >=5 mejoras cruzadas referenciando su origen; "
            "sin duplicados de mejoras ya presentes."
        ),
    },
}


# Cada tarea expone id y restricciones_fijas (compartidas, pero visibles por tarea)
for _tid, _t in CATALOGO.items():
    _t["id"] = _tid
    _t["restricciones_fijas"] = RESTRICCIONES_FIJAS


def p(msg):
    """Print seguro en consola Windows cp1252."""
    try:
        sys.stdout.write(str(msg) + "\n")
        sys.stdout.flush()
    except UnicodeEncodeError:
        sys.stdout.buffer.write((str(msg) + "\n").encode("utf-8", errors="replace"))


def bloque_restricciones():
    lineas = ["## RESTRICCIONES FIJAS (obligatorias, no negociables):"]
    for i, r in enumerate(RESTRICCIONES_FIJAS, 1):
        lineas.append("%d. %s" % (i, r))
    return "\n".join(lineas)


def construir_prompt(tarea_id, parametro, directorio):
    """Devuelve el prompt final completo (plantilla + restricciones + criterio)."""
    t = CATALOGO[tarea_id]
    cuerpo = t["prompt_plantilla"].format(directorio=directorio, parametro=parametro)
    partes = [
        "# PROMPT DE DELEGACION - %s (%s)" % (t["titulo"], tarea_id),
        "",
        "## TAREA:",
        cuerpo.strip(),
        "",
        bloque_restricciones(),
        "",
        "## CRITERIO DE VERIFICACION (se reporta al final):",
        t["criterio_verificacion"],
        "",
        "## SALIDA ESPERADA:",
        "Reporte MAXIMO 10 lineas: archivos creados, resultados y verificacion ejecutada.",
    ]
    return "\n".join(partes)


def cmd_listar():
    p("=== A03 CATALOGO DE TAREAS DELEGABLES (%d) ===" % len(CATALOGO))
    p("Base: %s" % BASE)
    for tid, t in CATALOGO.items():
        p("- %s | %s" % (tid, t["titulo"]))
    p("")
    p("Uso: python scripts/atomic/a03_delegador_tareas.py --generar <id> --parametro \"<texto>\"")
    return 0


def cmd_generar(tarea_id, parametro, directorio):
    if tarea_id not in CATALOGO:
        p("ERROR: id '%s' no existe. Usa --listar para ver los disponibles." % tarea_id)
        return 1
    if not parametro:
        p("ERROR: --parametro es obligatorio para '%s'." % tarea_id)
        return 1

    prompt = construir_prompt(tarea_id, parametro, directorio)
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    salida = PROMPTS_DIR / ("%s_%s.md" % (tarea_id, stamp))
    salida.write_text(prompt, encoding="utf-8")

    p("=== BLOQUE PARA COPIAR-PEGAR EN LA HERRAMIENTA SUBAGENT ===")
    p("Prompt generado: %s" % salida)
    p("-" * 60)
    p(prompt)
    p("-" * 60)
    p("Listo. Copia el bloque de arriba y pegalo en el subagente.")
    return 0


def cmd_listar_salidas():
    p("=== A03 PROMPTS GENERADOS ===")
    if not PROMPTS_DIR.exists():
        p("Sin prompts todavia (carpeta no existe): %s" % PROMPTS_DIR)
        return 0
    archivos = sorted(PROMPTS_DIR.glob("*.md"))
    if not archivos:
        p("Sin prompts todavia en: %s" % PROMPTS_DIR)
        return 0
    for f in archivos:
        p("- %s (%d bytes)" % (f.name, f.stat().st_size))
    p("Total: %d prompt(s) en %s" % (len(archivos), PROMPTS_DIR))
    return 0


def main():
    ap = argparse.ArgumentParser(description="A03 delegador de prompts para subagentes (atomico, costo $0)")
    ap.add_argument("--listar", action="store_true", help="mostrar tareas del catalogo")
    ap.add_argument("--generar", metavar="ID", help="id de la tarea a generar")
    ap.add_argument("--parametro", default="", help="parametro concreto de la tarea")
    ap.add_argument("--directorio", default=str(BASE / "out"),
                    help="directorio de trabajo (por defecto: out/ del proyecto)")
    ap.add_argument("--listar-salidas", action="store_true", help="prompts ya generados")
    args = ap.parse_args()

    if args.generar:
        return cmd_generar(args.generar, args.parametro, args.directorio)
    if args.listar_salidas:
        return cmd_listar_salidas()
    if args.listar:
        return cmd_listar()
    ap.print_help()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:  # error real -> exit 1
        p("ERROR A03: %s: %s" % (type(e).__name__, e))
        sys.exit(1)
