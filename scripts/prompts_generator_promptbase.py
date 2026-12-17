"""
Generador de Prompts para PromptBase — Categoría E
Crea prompts listos para vender en PromptBase (mercado de prompts de IA).

Datos reales de PromptBase (2026):
  - Prompts básicos: $2-$5
  - Prompts especializados: $5-$15
  - Sistemas complejos: $15-$50
  - Packs temáticos: $10-$30
  - Comisión de la plataforma: 20%
  - Pago vía Stripe
  - Requiere aprobación de prompts antes de venderse

Uso:
    python scripts/prompts_generator_promptbase.py --listar
    python scripts/prompts_generator_promptbase.py --generar --categoria marketing --cantidad 3
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

RESULTS_DIR = Path("out")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

PROMPTS_FILE = RESULTS_DIR / "prompts_promptbase_generados.json"


def listar_categorias():
    """Lista categorías de prompts con mayor demanda."""
    categorias = {
        "marketing": {
            "nombre": "Marketing y Copywriting",
            "modelos": ["ChatGPT", "Claude"],
            "precio_rango_usd": "3-10",
            "ejemplos": [
                "Prompt para escribir anuncios de Facebook Ads",
                "Prompt para crear secuencias de email marketing",
                "Prompt para generar ideas de contenido viral",
            ],
        },
        "disenio": {
            "nombre": "Diseño y Arte Digital",
            "modelos": ["Midjourney", "DALL-E 3", "Stable Diffusion"],
            "precio_rango_usd": "2-15",
            "ejemplos": [
                "Prompt para logos minimalistas",
                "Prompt para ilustraciones de libros infantiles",
                "Prompt para fondos de pantalla estéticos",
            ],
        },
        "negocios": {
            "nombre": "Negocios y Productividad",
            "modelos": ["ChatGPT", "Claude"],
            "precio_rango_usd": "5-20",
            "ejemplos": [
                "Prompt para análisis de datos de Excel",
                "Prompt para plan de negocio en 1 página",
                "Prompt para negociación de proveedores",
            ],
        },
        "desarrollo": {
            "nombre": "Desarrollo y Código",
            "modelos": ["ChatGPT", "Claude"],
            "precio_rango_usd": "5-25",
            "ejemplos": [
                "Prompt para generar componentes React",
                "Prompt para escribir pruebas unitarias",
                "Prompt para documentar código legacy",
            ],
        },
        "educacion": {
            "nombre": "Educación y Aprendizaje",
            "modelos": ["ChatGPT", "Claude"],
            "precio_rango_usd": "3-12",
            "ejemplos": [
                "Prompt para crear planes de clase",
                "Prompt para explicar conceptos complejos",
                "Prompt para generar exámenes con respuestas",
            ],
        },
    }
    return categorias


def generar_prompt(categoria: str, indice: int) -> dict:
    """Genera un prompt individual para una categoría."""
    base_prompts = {
        "marketing": [
            {
                "nombre": "Generador de Anuncios Facebook Ads",
                "modelo": "ChatGPT",
                "prompt": "Actúa como un experto en publicidad en Facebook Ads. Crea 5 variantes de anuncios para [PRODUCTO/SERVICIO] dirigidos a [AUDIENCIA OBJETIVO]. Cada anuncio debe incluir: 1) Título llamativo (máximo 40 caracteres), 2) Texto del cuerpo (máximo 125 caracteres), 3) Descripción del enlace (máximo 30 caracteres), 4) Llamada a la acción. Usa un tono [TONO: urgente/emocional/racional]. Incluye emojis relevantes. Máximo 200 palabras por variante.",
                "precio": 4.99,
            },
            {
                "nombre": "Secuencia de Email Marketing",
                "modelo": "ChatGPT",
                "prompt": "Escribe una secuencia de 5 emails para una campaña de email marketing sobre [PRODUCTO]. Estructura: Email 1 (presentación y valor), Email 2 (dolor y agravio), Email 3 (solución y prueba social), Email 4 (oferta limitada), Email 5 (última oportunidad). Cada email máximo 150 palabras, tono [TONO], incluye asunto y preheader. Llamada a la acción clara en cada uno.",
                "precio": 7.99,
            },
            {
                "nombre": "Ideas de Contenido Viral TikTok",
                "modelo": "ChatGPT",
                "prompt": "Genera 10 ideas de videos virales para TikTok sobre [NICHO]. Cada idea debe incluir: 1) Concepto del video, 2) Guion breve (gancho, desarrollo, cierre), 3) Tendencia o audio sugerido, 4) Hashtags, 5) Llamada a la acción. Formato corto y dinámico, máximo 60 segundos por video.",
                "precio": 3.99,
            },
        ],
        "disenio": [
            {
                "nombre": "Logo Minimalista Profesional",
                "modelo": "Midjourney",
                "prompt": "Minimalist logo design for [TIPO DE NEGOCIO], flat vector illustration, white background, [COLOR PRINCIPAL] and [COLOR SECUNDARIO], simple geometric shapes, professional branding, high quality, no text unless specified: [TEXTO], symmetrical, clean lines, 8k, --ar 1:1 --v 6 --style raw",
                "precio": 2.99,
            },
            {
                "nombre": "Ilustración Libro Infantil",
                "modelo": "Midjourney",
                "prompt": "Children's book illustration style, [TEMA], cute and friendly characters, soft colors, whimsical atmosphere, high detail, storybook art, white background or simple scene, --ar 16:9 --v 6",
                "precio": 4.99,
            },
            {
                "nombre": "Fondo de Pantalla Estético",
                "modelo": "DALL-E 3",
                "prompt": "Aesthetic wallpaper for phone, [TEMA], pastel colors, minimalist composition, dreamy atmosphere, soft lighting, high resolution, vertical format, 4k, trending on artstation, no text, no watermark",
                "precio": 2.99,
            },
        ],
        "negocios": [
            {
                "nombre": "Análisis de Datos Excel",
                "modelo": "ChatGPT",
                "prompt": "Actúa como analista de datos experto. Tengo datos de Excel con columnas: [COLUMNAS]. Ayúdame a: 1) Identificar los 3 principales patrones y tendencias, 2) Escribir fórmulas de Excel para calcular [MÉTRICA], 3) Sugerir 3 tipos de visualizaciones apropiadas, 4) Redactar un resumen ejecutivo de máximo 200 palabras con los hallazgos clave.",
                "precio": 7.99,
            },
            {
                "nombre": "Plan de Negocio en 1 Página",
                "modelo": "ChatGPT",
                "prompt": "Crea un plan de negocio en 1 página para [TIPO DE NEGOCIO]. Incluye: 1) Propuesta de valor, 2) Mercado objetivo, 3) Fuentes de ingresos, 4) Estructura de costos, 5) Canales de adquisición, 6) Métricas clave. Usa formato conciso, máximo 400 palabras, tono profesional.",
                "precio": 9.99,
            },
            {
                "nombre": "Negociación con Proveedores",
                "modelo": "ChatGPT",
                "prompt": "Actúa como un experto en negociación comercial. Ayúdame a prepararme para negociar con [TIPO DE PROVEEDOR] sobre [PRODUCTO/SERVICIO]. Incluye: 1) Mi posición de fuerza, 2) Objeciones esperadas del proveedor y cómo responder, 3) Tácticas de negociación específicas, 4) Guion para la primera llamada, 5) Cláusulas importantes del contrato.",
                "precio": 6.99,
            },
        ],
        "desarrollo": [
            {
                "nombre": "Generador de Componentes React",
                "modelo": "ChatGPT",
                "prompt": "Escribe un componente React moderno para [TIPO DE COMPONENTE]. Usa TypeScript, Tailwind CSS, mejores prácticas de accesibilidad (a11y), props bien tipadas, y manejo de estados con useState/useEffect. Incluye ejemplos de uso y comentarios explicativos.",
                "precio": 9.99,
            },
            {
                "nombre": "Pruebas Unitarias Automáticas",
                "modelo": "ChatGPT",
                "prompt": "Escribe pruebas unitarias completas para el siguiente código: [CÓDIGO]. Usa Jest y React Testing Library (o pytest para Python). Incluye casos felices, casos edge y manejo de errores. Proporciona explicación de qué está probando cada prueba.",
                "precio": 12.99,
            },
            {
                "nombre": "Documentador de Código Legacy",
                "modelo": "Claude",
                "prompt": "Analiza el siguiente código legacy y genera documentación completa: [CÓDIGO]. Incluye: 1) Propósito del código, 2) Parámetros de entrada y salida, 3) Complejidad temporal y espacial, 4) Posibles bugs o mejoras, 5) Ejemplos de uso, 6) Diagrama de flujo en texto (mermaid).",
                "precio": 14.99,
            },
        ],
        "educacion": [
            {
                "nombre": "Plan de Clase Detallado",
                "modelo": "ChatGPT",
                "prompt": "Crea un plan de clase completo para [ASIGNATURA] de [NIVEL EDUCATIVO] sobre el tema [TEMA]. Duración: [DURACIÓN] minutos. Incluye: 1) Objetivos de aprendizaje, 2) Materiales necesarios, 3) Desarrollo de la clase paso a paso, 4) Actividades para estudiantes, 5) Evaluación formativa, 6) Tareas para casa. Formato claro y usable por docentes.",
                "precio": 5.99,
            },
            {
                "nombre": "Explicador de Conceptos Complejos",
                "modelo": "ChatGPT",
                "prompt": "Explica el concepto de [CONCEPTO COMPLEJO] como si tuviera [EDAD] años. Usa analogías de la vida cotidiana, ejemplos concretos, y evita jerga técnica innecesaria. Incluye un resumen de 3 puntos clave y 3 preguntas de comprensión con sus respuestas.",
                "precio": 3.99,
            },
            {
                "nombre": "Generador de Exámenes con Respuestas",
                "modelo": "ChatGPT",
                "prompt": "Crea un examen de [NÚMERO] preguntas sobre [TEMA] para [NIVEL]. Incluye: 5 preguntas de opción múltiple, 3 preguntas verdadero/falso, 2 preguntas de desarrollo breve. Proporciona la clave de respuestas al final con explicaciones breves. Nivel de dificultad: [DIFICULTAD].",
                "precio": 4.99,
            },
        ],
    }

    prompts = base_prompts.get(categoria, [])
    if indice < len(prompts):
        p = prompts[indice]
        p["categoria"] = categoria
        p["fecha_generacion"] = datetime.now(timezone.utc).isoformat()
        p["instrucciones_venta"] = [
            "1. Regístrate en promptbase.com como creador.",
            "2. Copia el texto del prompt y súbelo para aprobación.",
            "3. Agrega imágenes de ejemplo del resultado del prompt.",
            "4. Fija el precio sugerido o ajusta según la competencia.",
            "5. Espera la aprobación (puede tardar días o semanas).",
            "6. Una vez aprobado, promociona tu tienda en redes sociales.",
            "7. Recibe el 80% de cada venta vía Stripe (PromptBase se queda con 20%).",
        ]
        return p
    return None


def main():
    parser = argparse.ArgumentParser(description="Generador de prompts para PromptBase")
    parser.add_argument("--listar", action="store_true", help="Lista categorías disponibles")
    parser.add_argument("--generar", action="store_true", help="Genera prompts para venta")
    parser.add_argument("--categoria", type=str, default="marketing", help="Categoría de prompts")
    parser.add_argument("--cantidad", type=int, default=3, help="Cantidad de prompts a generar")
    args = parser.parse_args()

    if args.listar:
        cats = listar_categorias()
        print("\nCategorías de prompts disponibles:")
        for cid, c in cats.items():
            print(f"  {cid}: {c['nombre']}")
            print(f"    Modelos: {', '.join(c['modelos'])} | Precio: ${c['precio_rango_usd']} USD")
            print(f"    Ejemplos: {', '.join(c['ejemplos'][:2])}...")
    elif args.generar:
        prompts_generados = []
        for i in range(args.cantidad):
            p = generar_prompt(args.categoria, i)
            if p:
                prompts_generados.append(p)
                print(f"\n--- Prompt {i+1}: {p['nombre']} ---")
                print(f"Categoría: {p['categoria']} | Modelo: {p['modelo']} | Precio sugerido: ${p['precio']}")
                print(f"Prompt: {p['prompt'][:150]}...")
                print("Instrucciones de venta:")
                for instr in p["instrucciones_venta"]:
                    print(f"  {instr}")

        if prompts_generados:
            with open(PROMPTS_FILE, "w", encoding="utf-8") as f:
                json.dump(prompts_generados, f, indent=2, ensure_ascii=False)
            print(f"\n[OK] {len(prompts_generados)} prompts guardados en: {PROMPTS_FILE}")
    else:
        print("Usa --listar para ver categorías o --generar para crear prompts.")


if __name__ == "__main__":
    main()