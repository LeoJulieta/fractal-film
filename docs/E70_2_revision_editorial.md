# E70.2 — Revisión editorial del Short "3 automatizaciones con IA" (E69)

**Fecha:** 2026-12-22 · **Etapa:** PREPARADO (revisión a nivel guion/brief/SRT; el video NO fue visto frame-a-frame) · **Pieza evaluada:** `out/orquestador_shorts/run_20261222_014737_c3a8ec/video_final.mp4` (QC técnico 100/100 ≠ calidad editorial, según directiva ChatGPT)

## Guion analizado (fuente llm_groq, 5 líneas/30s)
1. 0-3s "Deja de perder horas. Mira esta automatización."
2. 3-10s "Conecta tu web a un chatbot de IA."
3. 10-17s "Error: usa preguntas abiertas. Solución: define respuestas exactas."
4. 17-24s "Resultados: corre transcripciones y envía correos solos."
5. 24-30s (cierre/CTA)

## Dictamen editorial: NO LISTO PARA PUBLICAR TAL CUAL

| Criterio | Evaluación |
|---|---|
| **Gancho inicial (0-3s)** | DÉBIL: "Deja de perder horas" es cliché genérico, sin número específico ni curiosity gap concreto. Rank 9/10 del último Short publicado sugiere que el problema de retención es real y este gancho no lo resuelve. |
| **Promesa del título vs contenido** | DESCOINCIDENTE: el título promete "3 automatizaciones" pero el guion mezcla 1 chatbot + consejos + transcripciones/correos sin estructurar 3 ítems claros. Riesgo de clickbait y de abandono. |
| **Utilidad real** | PARCIAL: la línea 3 (preguntas abiertas vs respuestas exactas) es consejo útil y específico. El resto es vago. |
| **Afirmaciones verificables** | NO HAY: sin nombres de herramientas, sin números, sin casos. La regla del propio brief exige "verificar todos los hechos con fuentes antes de publicar" — el guion actual no afirma hechos verificables, pero tampoco los sustenta. |
| **Imágenes vs relato** | DESACOPLADAS: el fondo es el raymarch fractal WebGL (identidad del motor), abstracto y no relacionado con chatbots/negocios. No hay b-roll (`--broll` no se usó en esta corrida). Para un tutorial de automatizaciones, el desajuste imagen-relato resta credibilidad. |
| **Originalidad** | BAJA: consejo genérico generado por LLM compite con miles de shorts de "tips de IA". Falta ángulo propio (dato inesperado, error real documentado, antes/después con números). |
| **Competitividad** | El canal tiene 20 subs y el último Short hizo 0 vistas / 0% retención. Este formato genérico no compite con contenido profesional. |
| **Detalles de calidad** | El SRT muestra dobles puntos ".." al unir cues (artefacto de puntuación del guion al segmentar). Menor, pero se nota. |

## Acciones propuestas (para próxima corrida, sin publicar nada aún)
1. **Alinear título y contenido**: o "3 automatizaciones…" con 3 ítems numerados claros, o cambiar título a lo que el guion realmente dice (1 automatización + error común + solución).
2. **Gancho con especificidad**: número o resultado concreto ("Una panadería ahorró 6 horas semanales con esto") — requiere hecho verificable con fuente.
3. **Nombrar herramientas reales** (n8n/Make/Custom GPT) y verificar cada afirmación con fuente antes de publicar (regla del propio brief).
4. **Usar `--broll`** (descarga gratis Pollinations/Pexels, ya implementado en a29) para imagens relacionadas al relato en vez de solo fractal abstracto.
5. **Fix puntuación SRT**: limpiar dobles ".." al generar cues desde el guion.
6. **Gate de títulos** (E70.4, en construcción por subagente) antes de cualquier subida.

## Limitaciones
- Revisión a nivel texto (guion/brief/SRT). No se evaluó la locución escuchada, la sincronía palabra-audio (E70.3 pendiente, requiere ASR) ni la percepción visual frame-a-frame.
- No declara calidad cinematográfica ni editorial como demostradas; el PSNR 26.97 y el QC 100/100 son métricas técnicas, no editoriales.
