# Auditoría de GitHub y propuesta de fusión — ChatGPT (2026-12-24)

> Fuente: ChatGPT (sesión "Revisión de repositorios" / "Auditoría de GitHub y propuesta de fusión"),
> leída vía extensión browse el 2026-12-24. Petición del usuario: que GPT revise TODOS los repos
> de GitHub, pase información, y fusione/haga sinergia entre (a) lo que ya existe en los repos,
> (b) lo que creó Muse Ember (Qwen4 35B/OpenCode), y (c) el conocimiento de GPT, para lograr algo mejor.
> GPT declara: "No he modificado repositorios, workflows, Supabase ni servicios durante esta auditoría.
> Todo lo anterior es diagnóstico y propuesta."
> Costo USD 0. Este doc PRESERVA la auditoría (no se modifyó ningún repo por ella).

## 0. Repositorios (9 visibles para la cuenta conectada)

| Repo | Visibilidad | Última actividad main | Rol (lectura de GPT) |
|---|---|---|---|
| agente-autonomo | Privado | 23 dic 2026 | **Cerebro de producción** (runtime privado) |
| agente-runner | Público | 16 dic 2026 | **Fábrica experimental** (labs, workflows) |
| fractal-film | Público | 23 dic 2026 | **Laboratorio audiovisual avanzado** (motor A28–A38) |
| opencode-sandbox | Privado | 23 nov 2026 | Zona de pruebas OpenCode + gobernanza (S49–S55 = DISEÑO SOLAMENTE) |
| infraestructura-ia-inventario | Privado | 26 nov 2026 | Centro documental (reglas, hashes, decisiones) |
| Tradingbot | Público | — | Bot trading pequeño. **SEGURIDAD: expone .npm, node_modules, .ssh, config git con correo personal** (authorized_keys vacío, sin clave privada vista). Limpiar. |
| mi-bot-de-trading | — | abr 2025 | Trading anterior (patrones, backtesting) |
| Forex-backtest | — | — | Interfaz HTML/JS simulación |
| Lot | — | — | Vacío |

Insight clave de GPT: "no tienen simplemente un generador de Shorts. Tienen los componentes de una
plataforma de producción audiovisual, análisis de rendimiento, experimentación y autoevolución, con
diferentes niveles de madurez."

## 1. Hallazgos críticos (brechas de integración)

### 1.1 LA divergencia más importante: no hay versión canónica del motor
GPT comparó hashes entre repos:
| Archivo | agente-runner | fractal-film |
|---|---|---|
| A28 | 70a991… | 8b91a9… (DIFIEREN) |
| A29 | 63d5c9… | 54f9d9… (DIFIEREN) |
| LLM router | 1caf2d… | ea0bf2… (DIFIEREN) |
| Orquestador v2 | 40100f… | 40100f… (IGUAL) |

- A31–A38 están en fractal-film pero NO en agente-runner/main.
- **`motor_render.py` de agente-autonomo tiene el hash del A29 MÁS ANTIGUO (el de agente-runner),
  no el del motor audiovisual actualizado de fractal-film.** Coincide con la limitación E70.2b:
  el motor simplificado del agente privado conserva la lógica de mux anterior y necesita alinearse.
- Conclusión: "la nueva arquitectura audiovisual y el motor utilizado por el agente operativo todavía
  no tienen una única versión canónica."

### 1.2 ASR FULL no integrado en el camino programado de YouTube
- `youtube_shorts.yml` instala `requirements_shorts.txt`, que incluye edge-tts pero NO openai-whisper ni torch.
- `video_generator.generar_video_con_motor` llama al verificador SIN entregarle un SRT.
- `youtube_uploader.subir_video` también llama con `srt=None`.
- → En Actions cae a LITE (mide cobertura + silencios, PERO no sincronía acústica palabra-subtítulo
  ni análisis completo de cola). "No debemos afirmar que el pipeline programado está haciendo esa
  misma validación [FULL]."

### 1.3 El enjambre no tiene ejecución periódica acreditada
- De los 31 workflows YAML de agente-runner, NINGUNO invoca `enjambre_evolutivo.py`. Tampoco
  `youtube_shorts_agent.py`. La herramienta tiene CLI y puede correr, pero falta conectar su ejecución
  recurrente con Actions + entregarle videos/títulos/métricas reales.

### 1.4 Aprobaciones: dos debilidades a corregir (P0)
- `approval_manager.py`: `verificar_aprobaciones()` marca solicitudes como resueltas ANTES de que
  `ejecutar_aprobacion()` complete su tarea. Si la acción falla, queda aprobación "procesada" sin cambio ejecutado.
- `notify-approval/index.ts`: no verifica autenticación alternativa ni firma del webhook; el workflow
  despliega con `--no-verify-jwt`; los campos del payload se interpolan directo en HTML sin escapar.
- Recomendación: cola con estados PENDING → CLAIMED → EXECUTING → COMPLETED/FAILED, id de ejecución,
  bloqueo atómico, vencimiento de lease, auditoría del aprobador. Reintentos sin duplicar efectos.

### 1.5 Política de voz comercial (E70.1b) no gobierna el runtime privado
- En fractal-film se define Kokoro + allowlist de fuentes comerciales (excluye Edge TTS).
- Pero los requisitos del runtime privado (agente-autonomo) todavía incluyen edge-tts y NO Kokoro.
- "No está demostrado que la política de voces comerciales de fractal-film esté gobernando la ruta
  programada de YouTube."

### 1.6 Workflows a reconciliar
- `agente_v2.yml` y el antiguo `ejecutar_agente.yml` aparecen ambos ejecutados recientemente, aunque
  el README de v2 dice que reemplaza al anterior. v2 despliega/configura notify-approval durante el
  ciclo periódico. Reconciliar propósito antes de ampliar disparadores.

### 1.7 fractal-film: evidencia local vs remota
- El fix E70.2b (8708869) está en main y documentado. PERO el historial de Actions de fractal-film
  muestra último render exitoso el 17 dic (anterior a los cambios del 23 dic). No hay evidencia de que
  el nuevo mux haya pasado por ese workflow. Además `render.yml` ejecuta Remotion directo
  (`npx remotion render src/index.ts Main out/film.mp4`) — no prueba el motor Python A29 ni el fix de audio.

## 2. Monetización: ya existen 3 líneas (no mezclar con el agente de video)
1. **Venta de producción audiovisual**: fractal-film `out/paquete_comercial_shorts/` (OFERTA, MUESTRAS,
   PROSPECTOS, MANIFIESTO_SHA256) + A25 minero Fiverr (agente-runner).
2. **Contenido/afiliados/publicaciones**: agente-autonomo `monetizacion.py` (afiliados, Blogger, SEO, newsletter).
3. **Landings para negocios**: `landing_generator.py` (SEO comercios WhatsApp Hub, Netlify).
- Recomendación: unir en un sistema de inteligencia comercial + medición, NO mezclar dentro del agente de video.

## 3. La fusión propuesta: "una plataforma, cinco responsabilidades"
GPT: NO haría monorepo ni fusión física (arriesgado, duplicación). Fusión LÓGICA y FUNCIONAL, una
responsabilidad principal por repo:
1. **agente-autonomo** → Runtime privado: agente principal, tendencias, guiones, publicación, métricas, aprobaciones, aprendizaje.
2. **fractal-film** → Motor audiovisual: A28–A38, render, dirección creativa, fotografía, montaje, sonido, color, QC.
3. **Calidad y derechos** → Verificación: ASR, SRT, silencios, cobertura, cola de audio, autorización de voz, publicación.
4. **agente-runner** → Orquestación y experimentación: workflows, jobs, labs, hipótesis, mediciones, receipts.
5. **Enjambre evolutivo** → Análisis y propuestas: detecta fallos, descubre mejoras, mide resultados, propone evoluciones.
- Infraestructura/gobernanza: inventario central fija reglas; opencode-sandbox aporta pruebas aisladas + revisión independiente.
- **Supabase = memoria** de métricas y evidencia (resultados, observaciones, genealogía, versiones, aprobaciones). "Ninguna mejora se considera probada solamente por haber sido propuesta por un agente."

### 3.A El contrato común (la pieza que más falta hace)
Un `video_job_id` + registro JSON por producción: `source_commit`, `render_engine_version`,
`script_hash`, `voice_source`, `audio_coverage`, `silence_metrics`, `asr_mode` (FULL/LITE),
`sync_verdict`, `tail_loop`, `qc_score`, `rights_gate`, `publication_status`, `performance_metrics`.
→ Todos los componentes hablan el mismo idioma sin duplicar lógica + reconstruir qué versión produjo
un video y qué evidencia justificó su publicación.

### 3.B El motor audiovisual debe tener UNA sola versión de referencia
- **fractal-film = propietario de la versión canónica A28–A38.**
- agente-autonomo = consumidor del motor, integrado mediante versión/commit FIJADO.
- agente-runner = ejecuta controles y pruebas. agente-autonomo = mantiene credenciales y publicación.
- NO sincronizar copiando carpetas enteras: publicar una versión identificable del motor y que el
  agente privado consuma esa versión exacta. Elimina el "A29 nuevo en un repo y antiguo en otro".

### 3.C Calidad antes de publicar (máquina de estados)
`DISCOVERED → SCRIPTED → RENDERED → QC_VALIDATED → AUDIO_VALIDATED → RIGHTS_VALIDATED →
HUMAN_APPROVAL (cuando corresponda) → PUBLISHED → METRICS_RECORDED → EXPERIMENT_REVIEW`
- Distinción esencial: `ACOUSTIC_SYNC_VALIDATED` requiere ASR FULL + subtítulos. `AUDIO_LITE_CHECKED`
  = solo pasaron las verificaciones LITE. **Nunca usar el segundo para afirmar sincronía acústica validada.**
- Fallos de calidad y de autorización de voz deben DETENER la publicación. Errores de observabilidad se
  registran como pendientes, nunca como validación ficticia.

### 3.D El enjambre debe aprender de experimentos reales
- Los 5 agentes son un buen PRIMER equipo. NO crear otros 10 de inmediato. Primero conectar los 5 con
  los módulos audiovisuales existentes:
  - `sync_audio` → verificador ASR + A37.
  - `titulos` → gate de duplicados + métricas históricas.
  - `contenido` → tendencias, evergreen, análisis de competencia.
  - `rendimiento` → datos reales de retención, vistas, CTR.
  - `integrador` → cruza resultados con los laboratorios P/L/D/E.
- Cada agente entrega observación estructurada: evidencia original, métrica medida, tamaño de muestra,
  baseline, resultado + nivel de confianza, limitaciones, cambio propuesto, prueba necesaria.
- El integrador registra PROPUESTAS (no cambios producidos). La promoción se hace mediante PR + tests +
  aprobación humana.

## 4. Prioridades (qué haría GPT primero)
"No empezaría construyendo más agentes. Ya hay suficiente maquinaria. El mayor retorno ahora está en
conseguir que lo construido trabaje unido y que su rendimiento sea comprobable."

- **P0 — Seguridad y gobernanza (CRÍTICA)**: corregir autenticación notify-approval, escapar HTML,
  hacer atómica la toma de aprobaciones, no marcar completada antes de ejecutar.
- **P1 — Unificación de motores (ALTA)**: alinear A29 de fractal-film con motor_render.py del agente
  privado. Pruebas de regresión del mux, cobertura, cola de voz, música, silencios, subtítulos.
- **P2 — Calidad FULL en producción (ALTA)**: resolver Whisper/SRT en el camino programado, política de
  publicación inequívoca, allowlist comercial de voz gobernando el runtime privado.
- **P3 — Orquestación sin duplicaciones (MEDIA)**: reconciliar agente_v2.yml y ejecutar_agente.yml,
  revisar monitorización/publicación concurrentes, separar despliegue Edge Function del ciclo ordinario.
- **P4 — Enjambre operativo (EXPANSIÓN)**: conectar los 5 agentes a un ciclo programado, videos +
  métricas reales, receipts, propuestas de PR.
- **P5 — Inteligencia comercial (CRECIMIENTO)**: integrar resultados audiovisuales, conversiones,
  clientes, afiliados y landings en un tablero de ingresos reales + coste por entrega.

## 5. Conclusión de GPT + recomendación inmediata
"Lo que falta no es principalmente más inteligencia artificial. Es consolidación, conexión y cierre de
las brechas entre lo probado localmente y lo operado de forma recurrente."

Visa: un agente encuentra oportunidad → otro evalúa potencial → se genera guion → directores
especializados producen → motor renderiza → verificador comprueba audio/subs/calidad → gate comercial
valida derechos → proceso autorizado publica → agentes de rendimiento observan → laboratorio compara con
hipótesis/baselines → enjambre propone mejoras → PR con cambio + evidencia → aprobación humana decide.
"Eso sí sería una plataforma de producción audiovisual que mejora con cada ciclo, en lugar de un conjunto
de scripts independientes."

**Recomendación inmediata**: iniciar **E71 = reconciliación y unificación del pipeline productivo**.
Primero fijar versiones canónicas, cerrar P0 y P1, y demostrar que un video generado por el camino real
de GitHub atraviesa todos los controles. Después conectar el enjambre al ciclo recurrente.
**Empezar con un manifiesto de versiones y dependencias entre los 5 repos principales**, para que Muse
Ember y los demás agentes trabajen sobre una única arquitectura verificable en vez de copias divergentes.

## 6. Estado que GPT puede acreditar (tabla consolidada)
| Capacidad | Situación |
|---|---|
| Agente de tendencias y Shorts | Operado |
| Workflows de GitHub Actions | Ejecuciones recientes confirmadas |
| Laboratorios de hipótesis | Infraestructura existente |
| Evolution Engine | Código integrado |
| Motor cinematográfico A29 | Probado localmente |
| Fix E70.2b de audio | Prueba local registrada |
| ASR FULL | Probado localmente |
| ASR FULL en Actions | Pendiente |
| Cinco agentes del enjambre | Código integrado |
| Ejecución programada del enjambre | Pendiente |
| Unificación A29 privado y audiovisual | Pendiente |
| Gate comercial de voz en runtime privado | No demostrado |
| Seguridad y recuperación de aprobaciones | Necesita corrección |

GPT: "No interpreto un success de GitHub Actions como prueba automática de que un video fue efectivamente
publicado, que recibió visualizaciones o que generó ingresos. Es evidencia de que el job terminó exitosamente."
