# PROGRESO — fractal-film

> **Documento de arranque autónomo.** Si estás en una sesión NUEVA: lee este
> archivo, inspepciona los archivos listados abajo, y continúa desde el
> checklist. Todo el código vive en disco; nada depende de una conversación
> previa.

Película fractal raymarched (45 s, 1350 frames @30fps, 1920×1080) con coro
sintético + narración TTS local (2 voces). 100% local y gratis.

## Prompt de arranque para sesión nueva
```
Continuá el proyecto en "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film".
Primero leé PROGRESO.md (este archivo) y los archivos fuente listados ahí.
Seguí el checklist en orden bajo el protocolo: 1 turno = 1 unidad de trabajo,
con reporte corto (qué hice / qué verifiqué / qué sigue). No reesbas archivos
existentes sin leerlos.
```

---

# ESTADO ACTUAL — 2026-12-01/02 (leer esto primero)

> Resumen ejecutivo para retomar sin leer toda la bitácora.
> Memoria completa: `BITACORA_VIVA.md` (UTF-8 válido, reparado 2026-12-01).
> Reglas: `REGLAS.md` · Crítico: `BITACORA_CRITICA.md`.

## M-17 COMPLETADA (2026-12-08/09) — validación estadística de A08 v1.6.0
- **Veredicto: APTO CON LIMITACIONES.** Todo en `out/integracion_modelos/M17/`.
- 3 conjuntos separados: regresión 60 (M-16), validación 55 y holdout ciego 55 = **170 workflows**
  (110 adversariales nuevos), hashes congelados en `artifacts/congelacion_fase1.json`.
- Métricas binarias perfectas en los 3 conjuntos (TP/FP/TN/FN: 30/0/30/0, 30/0/25/0, 28/0/27/0),
  precisión/recall/F1/TNR = 1.0 con IC 95% Wilson (inferiores 0.8668–0.8865). **No es garantía
  universal** (corpus sintético, n chico).
- Acuerdo a nivel de hallazgo 152/170 (89.4%): 18 discrepancias clasificadas en
  `M17_DISCREPANCIAS.md` (10 regex `require` heredada de A07, 5 f-string del corpus de A08,
  3 error de etiquetado M-17). Baseline **no** corregido (hash `906c55f1…` intacto).
- Revisión independiente real: DeepSeek 10/10 y MiMo 10/10 sobre muestra ciega (reveal 10/10 ambos).
- Verificación independiente **17/17 PASS** (`scripts/m17_verificar_independiente.py`);
  manifiesto **206 OK, 0 FALLO**; receipt 1/1 PASS.
- Límite clave: el holdout es ciego para el proceso de ejecución (V06/V07 verificables) pero el
  mismo coordinador preparó las etiquetas → no se declara "validación ciega" absoluta.

## M-18 COMPLETADA (2026-12-09) — ejecutor integral A06 → A07
- **Veredicto: APTO CON LIMITACIONES.** Todo en `out/integracion_modelos/M18/`.
- **Ejecutor CLI:** `out/integracion_modelos/M18/cli/ejecutor_auditoria.py` — recibe workflow JSON
  de n8n, corre A06+A07, consolida hallazgos sin duplicar lógica, genera informe MD + receipt +
  manifiesto SHA-256. No modifica originales A06/A07/A08.
- **Pruebas E2E (FASE C):** 61/61 OK (100%), 0 errores de contrato, 0 duplicados.
- **Reproducibilidad (FASE D):** 10/10 idénticos en 2 ejecuciones.
- **Manifiesto:** 19 OK, 0 FALLO (`MANIFIESTO_SHA256.txt` verificado con `verificar_manifiesto.py`).
- **Revisión cooperativa:** NO DISPONIBLE (límite créditos OpenCode para DeepSeek/MiMo;
  Ollama local sin respuesta válida). Documentado como "no disponible", no se fingió colaboración.
- **Baseline intacto:** A06 `019e467e…`, A07 `834fc522…`, A08 `906c55f1…` sin modificar.
- **Costo USD 0, sin n8n, sin push, sin credenciales.** Registrado en BITACORA_VIVA.md.

## M-19 COMPLETADA (2026-12-09) — ejecutor portable A06 → A07
- **Veredicto: APTO CON LIMITACIONES.** Todo en `out/integracion_modelos/M19/`.
- **Ejecutor portable:** `out/integracion_modelos/M19/distribucion/cli/ejecutor_auditoria_portable.py` —
  busca módulos A06/A07 relativo a su propia ubicación (no 5 niveles arriba del repo).
  Puede ejecutarse desde cualquier workspace.
- **Distribución autocontenida:** `distribucion/` con cli/, modulos/ (A06+A07 copiados), schemas/,
  corpus/ (ejemplo_workflow.json), docs/.
- **Probado desde workspace aislado:** `workspace_prueba/` — 7 hallazgos (1C/4A/2I),
  errores manejados (JSON malformado, archivo inexistente, sin nodos).
- **Reproducibilidad:** hashes de contenido idénticos en 2 ejecuciones (`63e4f2e4…`).
- **Manifiesto:** 15 OK, 0 FALLO (`MANIFIESTO_SHA256.txt` verificado).
- **Alcance explícito A06+A07:** No se afirma integración de A08 (no participa en el ejecutor).
- **Costo USD 0, sin n8n, sin push, sin credenciales.** Registrado en BITACORA_VIVA.md.
- No se inició M-20 (según directiva M-19 sección 12).

## M-19.1 COMPLETADA (2026-12-09) — cierre de evidencia portabilidad/seguridad/independencia
- **Veredicto: APTO CON LIMITACIONES.** Todo en `out/integracion_modelos/M19_1/`.
- **5 documentos:** DISCREPANCIAS, PRUEBAS_SEGURIDAD, INTEGRIDAD, INDEPENDENCIA, DECISION.
- **7 pruebas de seguridad** desde workspace limpio (todas PASS o DOCUMENTADO): JSON vacío, caracteres especiales, ruta ../, ruta absoluta salida, escritura fuera workspace, directorio salida inexistente, integridad de entrada.
- **Manifiesto:** 5 OK, 0 FALLO (`MANIFIESTO_SHA256.txt` verificado).
- **Receipt:** `receipts/m191_receipt.json` con baselines verificados.
- **Independencia parcial:** hashes independientes (SHA-256), contenido de hallazgos depende del ejecutor.
- **Baselines intactos:** A06 `019e467e…`, A07 `834fc522…`, A08 `906c55f1…` sin modificar.
- **Costo USD 0, sin n8n, sin push, sin credenciales.** Registrado en BITACORA_VIVA.md.
- Listo para revisión de ChatGPT antes de autorizar M-20.

## M-20 PREPARADA (bloqueada por insumo) — Piloto controlado de auditoría sobre workflow real anonimizado
- **Veredicto: BLOQUEADA POR INSUMO.** Todo en `out/integracion_modelos/M20/`.
- **ChatGPT autorizó M-20** tras revisar M-19.1, pero requiere workflow n8n real anonimizado del usuario (no se inventa ni busca privado).
- **8 documentos creados** (regla acumulativa - cada uno deja capacidad reutilizable):
  - `M20_PREFLIGHT.md` — Documentación de continuidad, baselines verificados, reglas de autorización
  - `M20_ANONIMIZACION_Y_PRIVACIDAD.md` — Procedimiento reutilizable de anonimización + preflight (checklist, reglas de seguridad, plantilla de workflow)
  - `M20_RESULTADO_AUDITORIA.md` — Formato normalizado de hallazgos, casos de regresión, medición de calidad del auditor
  - `M20_REVISION_HUMANA.md` — Mecanismo de revisión humana independiente (clasificación: Confirmado/Probable/Falso positivo/Requiere contexto externo/No verificable)
  - `M20_DISCREPANCIAS.md` — Formato normalizado de discrepancias ejecutor vs humano
  - `M20_REPRODUCIBILIDAD.md` — Medición de calidad del auditor (precisión, recall, F1, TNR a lo largo del tiempo)
  - `M20_LIMITACIONES.md` — Limitaciones técnicas y de alcance
  - `M20_DECISION.md` — Veredicto final (bloqueada por insumo)
- **Script de preflight reutilizable:** `out/integracion_modelos/M20/preflight_validar_workflow.py` (compila OK) — valida JSON, detecta secretos, calcula SHA-256 de entrada
- **Manifiesto:** 8 OK, 0 FALLO (`MANIFIESTO_SHA256.txt` verificado)
- **Capacidades reutilizables dejadas:** procedimiento de anonimización, formato normalizado de hallazgos, mecanismo de revisión humana, formato de discrepancias, medición de calidad del auditor, casos de regresión, script de preflight
- **Baselines intactos:** A06 `019e467e…`, A07 `834fc522…`, A08 `906c55f1…` sin modificar
- **Costo USD 0, sin n8n, sin push, sin credenciales.** Registrado en BITACORA_VIVA.md.
- **Siguiente paso:** Usuario debe proporcionar workflow n8n real anonimizado para desbloquear ejecución de fases 2-5.

## Router LLM `:1100` — OPERATIVO
- Iniciar: `python scripts\llm-router.py --port 1100`
- Verificar: `Invoke-WebRequest localhost:1100/health` (esperado HTTP 200)
- Health actual: **kaggle=listo, gemini=listo, ollama=listo**
  (groq=sin-clave, colab=sin-url).
- Failover: `kaggle → groq → gemini → colab → ollama`, con detección de
  errores reintentables ITPM/size ("too large", "token limit", "ITPM",
  "maximum context") — un 400 de Groq saltea al siguiente backend.
- Modelo Gemini: **gemini-3.8-flash** (gemini-2.5-flash ya no existe).
- Kaggle backend: lee `out/kaggle/llm-endpoint.json` (URL tunel + token),
  timeout 120s, agrega `/v1` a rutas dynamic, warm-up + `keep_alive=-1`
  vía `scripts/fijar_modelo_kaggle.py`.

## Claves (`.env`)
- `GEMINI_API_KEY` → presente, verificada ("listo" en /health).
- `BYBIT_API_KEY` / `BYBIT_API_SECRET` → presentes, `BYBIT_TESTNET=true`
  (cero riesgo: solo testnet, sin retiros).
- `GROQ_API_KEY` → **sin clave** (opcional; el failover la saltea).
- Verificación: `python scripts\verificar_claves.py`.

## Subagentes: 12 COMPLETADOS (costo $0, modo demo)
- **5 estrategias originales**: Fiverr IA, comercios locales, productos
  digitales, Clickworker, monitoreo/arbitraje demo.
- **7 mejora continua** (ecosistema): mejorador_productos,
  alternativas_gratuitas, mejorador_comercios, generador_multimedia,
  escaneo_oportunidades, conector_github, retroalimentador_general.
- Salida consolidada: **`out/mejoras/` = 69 archivos** (planes, rankings,
  precios, mejoras v2, código actualizado, estrategias YouTube…).

## Entregables verificados en disco (con conteo)
| Carpeta | Contenido |
|---|---|
| `out/contacto_frio/` | **20 contactos** (15 peluquería + 5 dentista, Madrid) en 55 archivos de lotes |
| `out/mockups/` | **39 archivos** (HTML + PNG demo-first por comercio) |
| `out/bybit_demo/` | **6** (estrategias_avanzadas, plan_operaciones, gestión_riesgo, mejoras…) |
| `out/multimedia/` | **7** (audio WAV, guion, SRT, PNG CTA, análisis herramientas) |
| `out/productos/` | **58** · `out/ofertas/` = **90** (26 dolores → producto + oferta) |
| `out/mejoras/` | **69** (12 subagentes) |
| `out/youtube_kit/` | **9** (VIDEO_1_short/: guion, 5 títulos CTR, descripción, 27 tags, SRT, pasos de subida; PLAN_30_DIAS_RESUMEN.md — 19 Shorts + 7 largos) |
| `out/film.mp4` | Película entregada (1350 frames, 45 s, audio integrado) |

## Scripts nuevos (2026-12-01)
- `scripts/youtube_monitor_agent.py` — monitoreo YouTube con
  **yt-dlp + whisper + ffmpeg, todos instalados y verificados**.
- `scripts/bybit_estrategias_demo.py` — estrategias demo Bybit testnet.
- `scripts/ecosistema_mejora.py` — orquestador de los 7 subagentes de
  mejora continua (uso: `--ejecutar <nombre_subagente> --objeto "<tema>"`).

## Reparaciones de integridad (2026-12-01)
- `BITACORA_VIVA.md` era UTF-8 inválido (bytes cp1252 sueltos) → reparado
  con `scripts/_fix_bitacora_encoding.py`; **respaldo `.bak_cp1252`**.
  La herramienta `edit` vuelve a funcionar sobre él.
- `scripts/registrar.ps1` fixeado: **verifica la escritura antes de imprimir
  "REGISTRADO"** (fallback .NET UTF8 sin BOM; exit 1 si falla).
  Uso: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\registrar.ps1 -Tipo avance -Mensaje "..."` (mensaje ASCII).

## Dinero (honestidad)
- **Ganancia real: $0.00.** Los $575.1459 que muestra `profit_tracker.py`
  son **DEMO/simulación**, no dinero real. Cualquier reporte debe distinguir
  demo vs real.

## Automatizaciones activas
- `pipeline-auto-arbitraje` (ID `aut_2315a5ddf001FmJBxG3jEIhRBa`): corre
  `pipeline_auto.py` **cada 1 h** (arb → scheduler → profit → IA → resumen).
- `watchdog-llm-kaggle` (ID `aut_231c82763001uVM6GG9AmjNSP8`): cron
  `0 */6` (cada 6 h, America/Argentina/Buenos_Aires), corre
  `llm-watchdog --once`, expira 2026-12-31.

## Kaggle
- **3/3 pushes agotados hoy** (ventana móvil 24 h, ETAPA 3) — no hacer push
  hasta que libere cupo.
- El kernel LLM puede seguir vivo: endpoint en `out/kaggle/llm-endpoint.json`
  (`ep_alive` flag). Si está vivo, NO relanzar kernel.

## Errores conocidos pendientes
- **Ninguno crítico.**
- Gemini 503 "Service Untransitorio" → transitorio de Google en tier
  gratuito; el failover lo cubre (kaggle/ollama responden).
- Groq sin clave (opcional, no bloquea).

## Cómo retomar (comandos clave)
```powershell
cd "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
# Router LLM
python scripts\llm-router.py --port 1100
Invoke-WebRequest localhost:1100/health
# Pipeline automático (5 pasos manuales)
python scripts\pipeline_auto.py
# Claves
python scripts\verificar_claves.py
# Prospección (1 comando)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\iniciar-primer-centavo.ps1 -Ciudad "Madrid" -Tipo "peluqueria"
# Registro en bitácora
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\registrar.ps1 -Tipo avance -Mensaje "..."
```

## Siguientes pasos (pendientes del USUARIO — acciones manuales)
1. **Clickworker**: registrarse, completar tests, tomar tareas
   (`out/clickworker_plan.md`; `task_scheduler.py` respeta 20 min/tarea).
2. **Fiverr**: publicar gig `agente_ia` (`out/fiverr_plan_agente_ia.md`,
   paquetes $10/$35/$75).
3. **Comercios**: mandar los 20 contactos de `out/contacto_frio/`
   (máx 15/día; ver `out/comercios_plan_contacto.md`).
4. **Gumroad**: subir top 3 productos (`out/productos_top3.md`).
5. Elegir oportunidad top de `out/mejoras/ranking_redes.md` o
   `out/mejoras/ranking_viabilidad.md`.

---

# PARTE HISTÓRICA — Proyecto película (fractal-film)

## Protocolo de trabajo (acordado con el usuario)
- **1 turn = 1 unidad concreta** + reporte corto al final.
- Archivos grandes: **un `write` por turn** (evita cortes por límite de salida).
- Verificar cada etapa con un still antes de avanzar.
- Estado siempre refrescado en este archivo (mover ítems a ✓ al completarlos).
- **EVITAR PAUSAS / LÍMITES** (principio): maximizar todo gratis y evolucionar.
  El límite de uso del servicio es del proveedor (openrouter); NO configurable
  aquí. **Solución implementada = protocolo de alta densidad:** esta sesión
  usa 1 turno = 1 unidad concreta + archivo grande escrito por turno +
  verificación con still antes de avanzar = mínimo mensajes por resultado.
  Además: trabajo 100% local (Kokoro, música sintetizada, render Remotion) →
  sin dependencias externas de generación, resistente a cortes de API.
- **Potenciar**: si se requiere más velocidad de render, usar la nube (Colab
  / Kaggle GPU gratuita) solo para la fase 4, no para audio (ya óptimo local).

## Entorno (verificado)
- Carpeta: `C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film`
- Comando base (siempre preceder a node/npm/npx en PowerShell):
  `$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")`
- Remotion 4.0.539, `remotion.config.ts`: jpeg, `angle-egl`, concurrency null, delayRender 120000.
- **GPU**: GeForce 210 sin D3D11 FL11+ → ANGLE usa **WARP (software D3D11)** — es normal, no bug.
- **Benchmark**: ~0.3–0.5 s/frame a 1080p con 96 pasos (10 frames = 7.7 s con bundle). 1350 frames ≈ 10–20 min. ✅
- **Python 3.12 INSTALADO** (winget). venv en `.venv-kokoro` con **Kokoro-82M**
  (Apache 2.0, 82M params, corre en CPU). `kokoro>=0.9.4 soundfile` + torch CPU.
- **TTS = Kokoro** (no Piper): mejor calidad que corre en CPU. Español
  `lang_code='e'`, G2P vía espeak-ng (en `espeakng-loader`). Voces es:
  `em_alex` (masc), `ef_dora` (fem), `em_santa` (masc). 24 kHz mono.
- **Verificado**: `em_alex` sintetizó "Toda forma nace de una sola ecuación." →
  2.8 s audio en 2.08 s (**1.35× tiempo real en CPU**), peak 0.38 RMS 0.049.
  Prueba: `scripts/test_kokoro.py` → `out/audio/test_es.wav`.
- El proyecto `remotion-video` (video 1, entregado) está al lado y NO se toca.

## Mapa de archivos
| Archivo | Estado | Qué es |
|---|---|---|
| `src/lib/gl.ts` | ✅ | Pass (programa+uniforms+draw), createTarget (FBO), createGL (preserveDrawingBuffer + log del renderer) |
| `src/components/GLCanvas.tsx` | ✅ | Canvas determinista: delayRender por frame + useLayoutEffect (dibuja antes del paint) |
| `src/timeline.ts` | ✅ | MORPHS, worldAt(), CAM_KEYS (12 keyframes), cameraAt() Catmull-Rom |
| `src/shaders/film.ts` | ✅ sin probar | SCENE_FRAG (4 mundos+morph+reflexiones+glow) + PRESENT_FRAG (ACES+gamma+viñeta). Salida LINEAL |
| `src/shaders/world1.ts` | ✅ | Prueba mandelbulb (superada por film.ts, queda como referencia) |
| `src/Main.tsx` | ✅ | Ahora sí: `<GLCanvas scene={filmScene}>` (dejó de ser el test) |
| `src/Root.tsx` | ✅ | durationInFrames=1350, fps 30, 1920×1080 |
| `src/lib/filmScene.ts` | ✅ | Escena: scene→FBO lineal→present→pantalla, lee cameraAt/worldAt de timeline |
| `PROGRESO.md` | ✅ | este archivo |

## Decisiones de diseño (Fase 2 — pipeline)
- Passes por frame: **scene(FBO lineal 1920×1080) → bright(umbral 0.6, media) →
  blurH → blurV(cuarto) → composite(scene+bloom+aberración+viñeta+gamma) →
  FXAA+grano → pantalla**.
- Componente nuevo `FilmCanvas` (misma mecánica que GLCanvas pero con la cadena
  de passes). Mantener delayRender por frame + useLayoutEffect.
- Escena sale LINEAL; PRESENT ya hace ACES+gamma — reutilizarlo como base del
  composite (agregar bloom+aberración).
- FXAA: versión corta (3.11 console), grano DESPUÉS del FXAA.
- Sombreado: reflexiones solo en mundos ≥2 (suelo/agua), con marcha de reflejo
  de 56 pasos (GLSL sin recursión → `baseShade` sin reflejos para el bounce).
- Uniformes de escena: uRes, uTime, uCamPos, uCamTgt, uFov, uWorld.
- Globales del shader: gTrap (órbita), gMat (0 normal/1 suelo/2 agua), gGlow.

## Checklist

### Fase 0 — Entorno (HECHO)
- [x] Scaffold + npm install + typecheck limpio
- [x] gl.ts + GLCanvas.tsx (canvas determinista)
- [x] Prueba mandelbulb (out/test.png) + benchmark OK
- [x] timeline.ts (mundos, morphs [300-360][630-690][960-1020], cámara CR)
- [x] film.ts: shader de los 4 mundos (ESCRITO, SIN RENDERIZAR)

### Fase 1 — Verificación de mundos (HECHO ✅)
- [x] FilmCanvas (`src/lib/filmScene.ts`) + Main real + Root 1350 frames
- [x] Stills de verificación: frames 150 / 500 / 830 / 1180 — los 4 mundos renderizan
- [x] W0 mandelbulb: espectacular (out/w0.png)
- [x] W1 corredor KIFS: corregido — añadí bounding sphere + **túnel de cámara**
      (fractal menos cilindro) y bajé el glow que saturaba a rosa. Ahora es un
      túnel fractal con vacío oscuro al frente (out/w1.png)
- [x] W2: **rediseñado** de mandelbox (se veía mancha lechosa) a **campo de
      columnas Menger** en rejilla + suelo reflectante + cielo con sol bajo.
      Cámara eje del pasillo. Bajo contraste → el contraste global se afinará
      en el composite (Fase 2), no por mundo (out/w2.png)
- [x] W3 mar/agujas: quité la bounding sphere que generaba un **disco falso**
      con anillos; ahora aguja KIFS detallada sobre agua reflectante (out/w3.png)

### Fase 2 — Post completo (HECHO ✅)
- [x] bright + blur H/V (bloom ¼ res, umbral 0.62, knee 0.25)
- [x] composite: aberración radial + bloom + exposición + ACES + contraste 1.14
      + saturación 1.18 + viñeta
- [x] FXAA (consola 3.11) + grano de película (0.035)
- [x] Cableado en `filmScene.ts`: 5 targets / 5 passes encadenados. Typecheck OK.
- [x] Stills post: W0 (halo cian con bloom real), W2 (catedral oscura con
      contraste), W3 (atardecer cálido + reflejos) — verificados.
- [x] **Fix W1**: con el post se quemaba a magenta/blanco. La emisión de bordes
      `edgeCol*edge` con `edge=exp(-trap*2.2)` era ≈1 en TODA la pared. Cambios:
      `edge=exp(-trap*6.0)` (solo bordes reales), `edgeCol` desaturado hacia
      blanco cálido (`mix(edgeCol,vec3(1),0.45)`), emisión 0.70, rim*rim. Ahora
      es un túnel de cristal perlado con filamentos incandescentes (out/w1_post.png)

### Fase 3 — Audio (HECHO ✅)
- [x] **TTS = Kokoro-82M instalado y verificado** (Python 3.12 + `.venv-kokoro`,
      español `lang_code='e'`, voces `em_alex` masc / `ef_dora` fem). 1.35× realtime en CPU
- [x] `scripts/generate-voices.py`: las 4 frases → `out/audio/voice{1..4}.wav` (24 kHz,
      12.7 s de habla: 2.85/3.33/3.23/3.30 s). Normalizadas a pico 0.89
- [x] `scripts/generate-music.mjs`: score 45 s → `out/audio/music.wav` (44.1 kHz stereo).
      Verificado por RMS: impacts en 11/21/32 s (picos), swell final 40-41 s,
      ducking en ventanas de voz, sin silencios. Capas = drone + coro formantes
      (aah/ooh) + impacts + risers + pulso + swell + reverb Schroeder
- [x] `<Audio>` integrado en Main (music.wav 45s stereo, ducking en voces, still OK)
- [x] `REGLAS.md` creado y leído — 5 reglas para todo modelo / sesión
- [x] Potenciación verificada (CPU i5-14400F, 7.8 GB RAM, 105 GB libre, GPU 210/WARP); nube gratuita (Colab/GPU) como fallback documentado
- [x] Render completo `out/film.mp4` entregado (1350 frames, 45 s, 1.94 MB, h264, audio integrado)

### Fase 4 — Composición final (PENDIENTE — única fase abierta de la película)
- [ ] Textos: apertura mínima + tarjeta final (google-fonts, delayRender en Main)
- [ ] Typecheck + stills de control + verify audio
- [ ] Render completo → out/film.mp4 → ffprobe (duración/fps/audio) → entrega

## Guion narración (borrador)
- Voz A (masc) ~4 s: "Toda forma nace de una sola ecuación."
- Voz B (fem) ~13.5 s: "Pliega, repite, escala — y el abismo toma cuerpo."
- Voz A ~24 s: "Cada frontera esconde la misma infinitud."
- Voz B ~35 s: "No dibujamos el infinito: lo dejamos calcular."
- Tarjeta final ~41 s: "INFINITO — un filme generado por fórmulas"

## Estructura temporal (1350 frames)
- W0 mandelbulb: [0,300) · morph [300,360) → W1
- W1 corredor KIFS: [360,630) · morph [630,690) → W2
- W2 monolitos: [690,960) · morph [960,1020) → W3
- W3 mar/agujas: [1020,1350)

## Comandos útiles (película)
```powershell
cd "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
npx.cmd tsc --noEmit -p tsconfig.json
npx.cmd remotion still src/index.ts Main out\w0.png --frame=150
npx.cmd remotion render src/index.ts Main out/film.mp4
```

## Errores ya resueltos (no repetir)
- `background-clip:text` en spans con hijos transformados no pinta en Chrome →
  tintear por glifo (video 1). Aquí no aplica, pero cuidado con trucos de CSS.
- npm.ps1 bloqueado por execution policy → siempre `npm.cmd`/`npx.cmd` + PATH.
- ffmpeg de Remotion no tiene `volumedetect`/muxer null → usar `loudnorm` o
  extraer WAV y medir con Node.
- **Emisión por `exp(-trap*k)` con k chica** tiñe TODA la superficie, no solo
  bordes (W1 se quemaba de magenta con el post). Subir el exponente concentra
  el glow en bordes reales; desaturar la paleta hacia blanco evita el color
  plano saturado.
- Escena sale LINEAL; el tonemap (ACES) + contraste/sat van en el composite de
  post, NO en el shader de escena (evita doble tonemap y control por frame).

---

## Estado 2026-10-30 — Pipeline "PC como mando, nube como músculo" (IMPLEMENTADO)

Entregable: `out/film.mp4` (1350 frames, 45 s) — render local verificado + render Colab T4
confirmado por el usuario (captura). Pendiente del usuario: descarga desde Colab
(clic usuario, no automatizable) o re-render por cualquiera de las rutas nube nuevas.

Rutas de nube GRATUITAS implementadas (todas verificadas con sandbox):
1. **Colab T4** — `scripts/colab-film.ipynb` (7 celdas, JSON validado). Ya ejecutado con éxito.
2. **Kaggle 30 h/semana GPU** — `scripts/kaggle-film.ipynb` (8 celdas, generado con
   `build-kaggle-nb.py` via json.dump, accelerator GPU en metadata). Pendiente: prueba
   real por el usuario (requiere login Kaggle + subir fractal-film.zip).
3. **GitHub Actions 2000 min/mes** — `.github/workflows/render.yml` (YAML validado con
   yaml.safe_load; 6 pasos; triggers push a main + workflow_dispatch; artifact 30 días).
   Helper: `scripts/push-a-nube.ps1 -RemoteUrl <repo>` (sintaxis validada).
   Pendiente del usuario: crear repo en GitHub y hacer push (credenciales = su clic).

Cambio de código que habilitó esto: `src/Main.tsx` usa ahora
`staticFile('music.wav')` en vez de `http://localhost:8888/music.wav` → el audio funciona
en local, Colab, Kaggle y Actions sin servidor local. Typecheck verificado OK.

Alivio de PC: `scripts/aliviar-pc.ps1` (sintaxis validada; ejecutado 2026-10-30,
liberó 1279 MB de temporales; RAM 4.1 GB libre; no mata procesos). Los `.ps1` se ejecutan
con `powershell.exe -NoProfile -ExecutionPolicy Bypass -File`.

Medición de PC (2026-10-30): i5-14400F 10C/16T OK; RAM 7.84 GB (cuello de botella);
GPU 210 WARP (nunca render local pesado); disco C: 95 GB libres.

---

## Estado 2026-12-01 — Proyecto "Primer Centavo" (Categoría E, costo $0)

Plan maestro: `COMO_CONSEGUIR_EL_PRIMER_CENTAVO.md` (3 rutas con fuentes).
Memoria viva: `BITACORA_VIVA.md` (leer antes de continuar).

### Pipeline de prospección — CONSTRUIDO Y VERIFICADO (1 comando)
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\iniciar-primer-centavo.ps1 -Ciudad "Madrid" -Tipo "peluqueria"
```
| Paso | Script | Verificación |
|---|---|---|
| Escaneo OSM sin web + con teléfono | `escaner_comercios.py --con-contacto` | ✅ Madrid: peluquería 15, cafetería 5, pizzería 5 |
| Mockups demo-first HTML + PNG | `generador_mockup.py --png` (Edge headless) | ✅ 15+15, PNG revisado visualmente |
| Contactos ritmo humano (15/día, pausas 90-300 s, 3 toques) | `generador_contacto_frio.py` | ✅ end-to-end, mensajes en pasado con mockup |
| Gig Fiverr IA (mejor ratio +938%) | `gig_generator_fiverr.py --servicio agente_ia` | ✅ JSON UTF-8 en `out/gigs_fiverr_generados.json` |

Errores ya corregidos (no repetir): sintaxis Overpass `["a"|"b"]` NO válida
(usar líneas separadas en unión); `;` = AND en tags; alias OSM en inglés
(`dentist`, no `dentista`); consola cp1252 → `safe_print`/`PYTHONIOENCODING=utf-8`.

### Kaggle LLM (nube gratis, qwen3:32b en T4) — ✅ OPERATIVO (2026-12-01)
- **End-to-end verificado**: `localhost:1100/v1/chat/completions` → tunel →
  proxy Bearer → Ollama T4 → `qwen3:32b` responde (15.1s, `KAGGLE_OK`).
- Push #3 exitoso: warm-up + auth 401 + autotest real sin reintentos.
- `scripts/fijar_modelo_kaggle.py` fija el modelo (`keep_alive=-1`) para que
  Ollama no lo descargue a los 5 min. Repetir si el kernel se relanza.
- Router: backend kaggle habilitado, `/v1` agregado a backends dynamic,
  timeout 120s, envía `Authorization: Bearer <token>` desde llm-endpoint.json.
- Lecciones: CLI 2.2.5 `kernels logs` da vacío en RUNNING → usar `-f`;
  qwen3 en modo thinking consume max_tokens → pedir >=600.
- Límite ETAPA 3: 3/3 intentos usados hoy (ventana móvil 24h).
- Router: failover automático agregado para errores de token/size (ITPM, "too large", "token limit", "maximum context") — antes solo saltaba 429/5xx; ahora un 400 de Groq ITPM saltea a Kaggle/Ollama automáticamente.
- Gemini: GEMINI_API_KEY agregada en .env y verificada ("listo" en /health). Modelo actualizado a gemini-3.8-flash (gemini-2.5-flash ya no existe en el catálogo de Google).

### Errores resueltos (2026-12-01)
| Error | Causa | Solución |
|---|---|---|
| "No cookie auth credentials found" | No proviene del proyecto; algún cliente intenta login con cookies de navegador | El router usa API keys (`GROQ_API_KEY`, `GEMINI_API_KEY`) o Bearer token dinámico (Kaggle/Colab). Nunca cookies. Usar API keys o dejar que el router gestione el Bearer. |
| Groq ITPM: "Request too large ... Limit 7000, Requested 55824" | Tier gratuito on_demand limita a 7000 tokens/min de entrada | `try_backend()` detecta "too large"/"token limit"/"ITPM"/"maximum context" y hace failover automático al siguiente backend. |
| BITACORA_VIVA UTF-8 inválido (byte 44987) | 14 bytes cp1252 sueltos; `edit` no podía escribir | `scripts/_fix_bitacora_encoding.py` (surrogateescape → cp1252 → UTF-8), respaldo `.bak_cp1252` |
| registrar.ps1 imprimía "REGISTRADO" con fallo de escritura | Add-Content fallaba sin detener el script | Fix: verifica escritura antes de imprimir (fallback .NET UTF8 sin BOM, exit 1 si falla) |

### Rutas al primer centavo (documentadas, costo $0)
- `out/clickworker_plan.md` · `out/fiverr_plan_agente_ia.md` ·
  `out/productos_top3.md` · `out/comercios_plan_contacto.md` ·
  `out/monitoreo_resumen.md` · `COMO_CONSEGUIR_EL_PRIMER_CENTAVO.md`
- Rankings de oportunidades: `out/mejoras/ranking_viabilidad.md`,
  `out/mejoras/ranking_redes.md` (empate #1: Custom GPT y propuestas anti-IA).

---

*Actualizado: 2026-12-01/02 — sección ESTADO ACTUAL agregada al inicio.*
*Actualizaciones previas del histórico: 2026-10-30 (nube), 2026-12-01 (primer centavo).*


---

# ESTADO ACTUAL (2026-12-22) — AYUDA MEMORIA PARA CUALQUIER MODELO/SESIÓN

> Leer esto + BITACORA_VIVA.md (últimas 30 líneas) + BITACORA_CRITICA.md antes de trabajar.

## Identidad y reglas vigentes
- Modelo de sesión: Qwen4 35B A3B (NVIDIA NIM, gratis 40 RPM). Alias proyecto: Muse Ember via OpenCode.
- Regla 1: USD 0 SIEMPRE. Regla: no asumir que Kaggle funciona (guardia de vigencia 12h en router, E68-fix).
- Protocolo: GitHub primero, evidencia reproducible, backups, sin efectos externos sin autorización del usuario.

## Directiva ChatGPT vigente (E68-DIRECTIVA, 22-dic)
- CONGELADA la búsqueda de modelos gratuitos (catálogo completo: todo lo gratis >= MiMo está integrado).
- Orden: E68 resiliencia (midiendo) -> E69 producción (INTEGRADO logrado) -> E70 calidad comercial (PENDIENTE) -> E71 distribución/ingresos.
- Etapas honestas: PREPARADO -> PROBADO -> INTEGRADO -> OPERADO. No declarar E69/E70 completas por respuestas de modelos.
- Verdadero objetivo: piezas publicables + oportunidades comerciales verificables, NO cantidad de modelos.

## Estado técnico verificado (evidencia en bitácora)
- Router :1100: failover honesto (E67: 401/403 siempre reintenable; pipelines horarios con IA=respondio sostenido).
- Gateway: probe 4/4 OK (groq ~0.7s, gpt-oss ~1.2s, qwen4-35b ~1.7-5.2s, router ~1.1s). Log: out/gateway_latencia.jsonl.
- Regresión: 40/40 PASS + test_regresion_a28.py 20/20 PASS.
- Watchdog standby: cada 20 min (pedido usuario 22-dic), modelo deepseek-v4.1-flash-free, mide E68 en out/e68_resiliencia.jsonl, rota retry de modelos 429 con memoria en out/watchdog_retry_state.json.
- Modelos: 4 fallbacks subagente verificados E2E (hy4-flash-free, iceman-free, subq-savant-1.4-free, big-pickle). Cadena: deepseek/mimo -> esos 4 -> nemotron-ultra/qwen4-35b -> gemini. Nunca inferior a MiMo.
- E69 INTEGRADO: Short 30s '3 automatizaciones con IA' pipeline 7/7, QC 100/100, video out/orquestador_shorts/run_20261222_014737_c3a8ec/video_final.mp4 (SHA256 FE73DE7B...). NO declarado OPERADO ni E70.
- Guardia disco a29: guardia_disco(min_gb=5) en render_main/render_short (E66, aprobado usuario).
- Manifest modelos versionado: docs/manifest_modelos_free.json. Guía: GUIA_MODELOS_GRATUITOS.md (secciones E61/E62/E65).

## Pendientes BLOQUEADOS por el usuario
- U1 ZONOS3-Mini: grabación 60s de voz del usuario.
- W-9 Fiverr + verificaciones de identidad (para publicar gig).
- M-20: workflow n8n real anonimizado del usuario.
- OC-13v2 Wise/Payoneer: EN PAUSA por orden explícita del usuario (7-dic).
- Responder comentario YouTube @MrChiptatum (3 semanas) y publicar Short E69: efectos externos, requieren OK.

## Pendientes del agente (no bloqueados)
- E70 calidad comercial: derechos voz Edge TTS, contenido, derechos recursos, sincronía acústica (ASR).
- Gate de título-duplicado antes de subir a YouTube (auditoría 22-dic: 3 duplicados = señal spam; último Short 0 vistas).
- E69 hacia OPERADO: corridas sostenidas con evidencia.
- Kaggle LLM_ENDPOINT crónico (kernel muere sin endpoint 45min): NO asumir funcional; watchdog kaggle sigue intentando.
- Repo privado agente-runner/agente-autonomo: sin evolucionar esta sesión.
- vids.google.com: auditado como bloqueado por Google; requiere re-login manual (usuario dice re-logueado 22-dic, pendiente retomar).

## Hallazgos importantes (no repetir errores)
- BlockRun lista 124 modelos pero los nuevos son PAGOS (HTTP 402 x402/USDC) — excluidos por regla 1.
- particle-1 y ernie-5.5: YA NO EXISTEN en OpenRouter (lista del router estaba stale; retirados E66).
- glm-5.3:free e intellect-4:free: 429 upstream temporal (no muertos; watchdog rota con memoria).
- Kilo: 401 sin API key (no se crean cuentas).
- NIM: los 20 'nuevos' fuera de catálogo son embeddings/guards/chicos 8-15B (inferiores a MiMo).
- a28/a29 viven en agente_v2/tools/ NO en scripts/.
- ChatGPT: cerrar diálogo Plus si tapa el composer; botón Enviar = el visible (clones ocultos aria-disabled); fill sobre ref fresco post-snapshot.

*Actualizado: 2026-12-22 (E61-E69, directiva ChatGPT, auditoría YouTube).*


### Actualizacion 2026-12-22 (E70.1 dictamen derechos voz)
- **Edge TTS: NO APTO para uso comercial** (ver docs/E70_1_derechos_voz.md, 13 fuentes). El paquete edge-tts (LGPL/MIT) cubre solo el codigo, NO voces/audios; Microsoft Q&A: uso sin Azure puede violar ToS. Los videos del pipeline con voz es_f/pt_m etc. NO deben publicarse comercialmente con esa voz.
- **Alternativas recomendadas**: Kokoro TTS (Apache-2.0 codigo+pesos, CPU, prueba real en curso scripts/test_kokoro_e70.py) y ZONOS3-Mini (Apache-2.0, 43 idiomas, clonacion 60s = voz propia del usuario, bloqueado por U1).
- **Descartadas**: Coqui/XTTS (modelo no comercial, empresa cerrada), Piper condicional (GPL + voces mixtas).
- E70.2 (revision editorial): Short E69 NO listo para publicar (gancho debil, titulo desalineado, imagenes desacopladas) + ahora sin voz comercial. docs/E70_2_revision_editorial.md.
- E70.4 gate titulos duplicados: en construccion (subagente). E68 continuo cada 20 min (alerta: picco NIM 26.6s en corrida 4).


### Actualizacion 2026-12-22 (E70.1 Kokoro PROBADO)
- **Kokoro TTS PROBADO 5/5 E2E local**: voces es (ef_dora, em_alex), pt (pf_dora, pm_alex) y control en (af_heart) sintetizadas con audio real 3.4-5.0s. Modelo: onnx-community/Kokoro-82M-v1.0-ONNX model_fp16 163MB (Apache-2.0, descargas directas OK; el repo hexgrad-ONNX da 401/gated, NO usar). Script: scripts/test_kokoro_e70.py (espeak-ng de kokoro-onnx + onnxruntime puro + style vector por voz indexado len(tokens)). Evidencia+SHA256: out/e70_1_kokoro/evidencia.json.
- **Ruta comercial de voz CONFIRMADA**: Kokoro reemplaza Edge TTS (NO APTO comercial) sin costo, sin U1, corre en CPU (8GB OK).
- **SIGUIENTE (requiere OK usuario)**: integrar Kokoro como voz en a29.generar_voz/a38 (cambio de codigo productivo). Escuchar wavs de prueba primero.
- E68: NIM free-tier degradado sostenido (4to picco 90.8s) - failover intacto (groq/openrouter primer y segundo). Watchdog cada 20min, metrica linea 7.
- E70.2 NO listo para publicar (gancho debil, titulo desalineado, imagenes desacopladas) y ahora ademas sin voz comercial valida: proxima corrida debe usar Kokoro + broll + titulo alineado + gate E70.4.


### Actualizacion 2026-12-22 (Kokoro INTEGRADO + registro de voz + docs continuidad/TTS)
- **Kokoro INTEGRADO en a29.generar_voz** (commit 4410f7f): cadena Kokoro -> Edge -> sintetico ffmpeg -> silencio. a38 registra ahora `voz_fuente` (kokoro/edge_tts/sintetico_ffmpeg/silencio), `voz_bytes` y `voz_archivo_ok` en resumen_run.json; E2E verificado: FUENTE=kokoro BYTES=14019. Si voz_fuente=edge_tts el video NO es publicable comercialmente (leccion E70.1).
- **docs/protocolo_continuidad_modelos.md**: cadena de failover 11 niveles (opencode free -> groq -> openrouter :free -> google -> NIM -> cohere -> cloudflare -> gateway :8787 -> router :1100 -> ollama local -> blockrun/kilo/aihorde) + procedimiento auto-proveerse de modelos + evaluacion solo lectura de DeepSeek Harness (MIT, respaldo candidato, NO instalado). Regla: ningun modelo frena la tarea (usuario 2026-12-22).
- **docs/investigacion_tts_y_notificaciones.md**: TTS con mas voces (Kokoro integrado, ZONOS3 pendiente U1 = 43 idiomas+clonacion, Qwen3-TTS/VoxCPM2/Kitten candidatos sin licencia verificada) + Muse AI Meta (beneficio BAJO, sin API, no recomendado) + DeepSeek Harness. Búsqueda de voces ABIERTA (excepcion E68 autorizada).
- **E70.4 gate titulos**: scripts/gate_titulos_duplicados.py v1.0.0, 7/7 tests PASS, PROBADO NO INTEGRADO (docs/E70_4_gate_titulos.md).
- **Identidad de modelo (regla usuario)**: autor de estas tareas = Qwen4 35B A3B (NVIDIA NIM, gratis), alias "Muse Ember". Aciertos/errores documentados en cada doc.

### Actualizacion 2026-12-26 (E71 P0: maquina de estados + lease para aprobaciones)
- **MÁQUINA DE ESTADOS IMPLEMENTADA** en `approval_manager.py` (commit `77321a1`, pushed a `agente-autonomo` main):
  - Flujo completo PENDING -> CLAIMED -> EXECUTING -> COMPLETED / FAILED con lease TTL 10min.
  - Columnas nuevas (migracion E71 aplicada en Supabase `btvfhopootvkqnpbctsq`, `upToDate=true`): `estado`, `lease_expira_en`, `reclamado_en`, `id_ejecucion`, `intentos` + index.
  - `verificar_aprobaciones()` ahora DEVUELVE items claimables (`status=approved`, `resolved_at IS NULL`, `estado=PENDING`, lease libre/vencido) **SIN marcar `resolved_at` prematuramente** — cierra el bug P0 de perder aprobaciones si la ejecucion falla.
  - `claim_aprobacion()` (PENDING->CLAIMED, lease+id_ejecucion+intentos=0), `renovar_lease()`, `marcar_ejecutando()` (CLAIMED->EXECUTING), `marcar_completado()` (EXECUTING->COMPLETED+resolved_at), `marcar_fallido()` (EXECUTING->FAILED o vuelve a PENDING si quedan intentos, max 3), `reclamar_leases_vencidos()` (recupera item de agente muerto), `ejecutar_aprobacion()` orquesta claim->execute->complete/fail.
  - `asegurar_estados_iniciales()` backfill idempotente (filas con estado=NULL -> PENDING).
  - `py_compile OK`. Costo USD 0.
- **NOTA**: `verificar_aprobaciones()` ya no marca resolved_at; `ejecutar_aprobacion()` es ahora el unico punto que cierra el item (COMPLETED solo con exito). El wrapper P0 anterior (libera reclamo en fallo) fue reemplazado por el flujo completo con lease.
- **Smoke test mock (commit `e3d49ab`, pushed)**: `scripts/test_estados_e71.py` con supabase fake en memoria (sin secretos, sin escritura a produccion) — 15/15 PASS. Valida: T1 verificar NO marca resolved_at (fix P0), T2 ejecutar->COMPLETED+resolved_at+lease liberado, T3 lease vencido->PENDING recuperado, T4 fallo->PENDING con intentos++ y 3er fallo->FAILED. **Fix clave**: `claim_aprobacion` ya NO resetea `intentos` (antes bucle infinito; ahora respeta el maximo de 3). Requiere `PYTHONIOENCODING=utf-8` (consola cp1252 no imprime la check).
- **Pendientes E71**: (1) smoke contra Supabase REAL (necesita service role key del runtime, no presente local; `sbp_` token no sirve para PostgREST) — validar transiciones con un item real y limpiarlo; (2) actualizar docs/P0_SEGURIDAD_APROBACIONES.md con la maquina de estados; (3) reportar a ChatGPT.

### Actualizacion 2026-12-26 (CIERRE DE FASE E71/E72/E73/E75 - maquina de estados aprobaciones)
**Directiva ChatGPT (chat 'Evaluacion y pruebas E72'): cerrar la fase de validacion mock. Autorizacion: cerrar. Estado final: fase mock CERRADA, E2E real PENDIENTE.**

**Clasificacion final:**
- E71 (maquina de estados + lease): **PROBADO** (15/15 mock).
- E72 (concurrencia + idempotencia): **PROBADO** (T1-T5, 23 checks mock).
- E73 (contrato de integracion Supabase): **PROBADO** (4/4 mock/estatico).
- E75 (integracion con orquestador): **PROBADO** (23/23 mock, recorrido solicitud-aprobacion-claim-ejecucion-resultado-liberacion).
- E74 (E2E real): **BLOQUEADO POR DEPENDENCIA EXTERNA** (falta credencial service role en el runtime; no se solicita ni se consigue, acorde directiva).

**Commit local (rama e72_concurrencia_idempotencia, agente-autonomo):** `ee1e359d90d63ee367c0e49303c6b1c42e6d87fc` - 7 archivos, +1421/-95. **SIN PUSH** (requiere aprobacion del usuario; la directiva dice 'no desplegar'). HEAD previo de la rama: 6195a62.

**Archivos del commit:**
- `approval_manager.py` (M): short-circuit COMPLETED (T2) y FAILED (T5), fencing por token `reclamado_en`, idempotencia parcial T4 (`effect_already_applied = id_ejecucion y intentos==0`), lock compartido a nivel _Client.
- `scripts/test_estados_e71.py` (M): smoke 15/15, fix `_match` or_.
- `scripts/test_estados_e72.py` (A): T1-T5, fake Supabase con or_ y lock compartido.
- `scripts/test_contrato_supabase_e73.py` (A): valida esquema/indices/transiciones/restricciones.
- `scripts/test_integracion_orquestador_e75.py` (A): recorrido completo T1-T7 (23/23).
- `supabase/migrations/20261226_E71_maquina_estados_approvals.sql` (A): migracion E71 ahora versionada (antes aplicada solo en Supabase, no en git).
- `docs/P0_SEGURIDAD_APROBACIONES.md` (M): secciones 5 (E72) y 6 (E75) con limitaciones.

**Cambios pendientes SIN versionar (documentados, intencionales):**
- `supabase/.temp/` y `supabase/config.toml`: estado local de la CLI de Supabase (solo project-ref btvfhopootvkqnpbctsq, sin secretos). NO se versionan.

**Limitaciones documentadas expresamente (directiva):**
1. Mock Supabase no replica PostgREST real (validacion estatica + mock en memoria).
2. RLS (Row Level Security) pendiente de verificacion: la migracion E71 no crea politicas RLS; el acceso se maneja a nivel de aplicacion.
3. Fencing basado en timestamps (`reclamado_en`): si el reloj del servidor retrocede, un lease podria re-validarse incorrectamente.
4. Idempotencia externa NO garantizada: no es exactly-once; el efecto debe ser idempotente por `id_ejecucion` o cuarentena/revision manual.
5. Ausencia de E2E real: todas las pruebas son mock; no se toco Supabase de produccion ni se ejecuto el efecto real (agregar_fuente, merge PR, etc.).

**Hallazgo de diseño (no es bug):** `reclamado_en` (token de fencing) se CONSERVA al cerrar un item (COMPLETED/FAILED) como traza de auditoria; solo se limpia cuando el item vuelve a ser claimable (reintento/recuperacion a PENDING). Patron coherente en marcar_fallido/reclamar_leases_vencidos vs marcar_completado.

**Regresion:** E71 (15/15) + E72 (T1-T5) + E73 (4/4) + E75 (23/23) OK tras los cambios. `approval_manager.py` compila (py_compile).

**Condicion de reapertura:** disponibilidad de un entorno Supabase de pruebas AUTORIZADO (con credencial service role) para ejecutar E74 (E2E real controlado: crear registro de prueba, ejecutar, verificar, limpiar).

**Reglas cumplidas:** costo USD 0 (regla 1), verificacion previa sandbox/mock (regla 6), registro perpetuo (regla 7), sin push/publicacion sin aprobacion (regla 9), no se inicio otra etapa de desarrollo de la maquina de estados sin necesidad concreta (directiva).

**Proximo objetivo (directiva ChatGPT):** retomar la evolucion comercial de fractal-film y la obtencion del primer ingreso. La maquina de aprobaciones queda en PAUSA con limitaciones documentadas y ruta clara para retomarla.

*Actualizado: 2026-12-26 (cierre de fase E71/E72/E73/E75).*

---

## a46_video_imagenes_reales.py — PEXELS ELIMINADO, solo infraestructura propia (2026-12-28)

**Objetivo cumplido:** quitar todo rastro de Pexels y dejar la fabrica propia (PIL + Remotion) como unica fuente de b-roll, con concordancia texto narrado / voz / visuales.

**Cambios aplicados:**
- `_descargar_pexels` ELIMINADA (36 lineas, 60221 -> 58803 bytes). `_http_get` y `_pollinations_disponible` conservados.
- Docstring v4 actualizado: grep `pexels|Pexels` = **0 coincidencias**. Ya no menciona "fuente 5 del v1" con claves API externas.
- `main()` corregido: `a = ap.parse_args()` (antes no existia -> causa raiz del crash) + `crear_video(a.tema, a.duracion, a.voz, a.angulo)`.
- Orden de fuentes v2.1: **1. fabrica local PIL (`_generar_imagen_local`) -> 2. Pollinations (circuit breaker tras 2 fallos) -> 3. Remotion fractal (`_clip_respaldo`) -> negro.**
- Fabrica PIL con categorias por palabra completa (peso 2): comida, deporte, mundo, negocio, tecnologia, naturaleza, etc.

**E2E FINAL verificado EXIT=0** (run_20261228_020717_e7501a):
- `video_final.mp4` 766132 bytes, 11.67s, 1080x1920 H264/AAC.
- 5/5 imagenes reales (`local_<categoria>`). Fuentes: `pollinations=0, local=5, remotion=0, respaldo=0`.
- Guion LLM groq 5 lineas, voz Kokoro 11.65s (autorizada comercial E70.1b), subs APPLIED.
- Circuit breaker Pollinations disparo correctamente (402/400 -> caido -> fabrica PIL toma el relevo).

**Commit:** `981fb5d` (local, SIN push — requiere aprobacion del usuario).

**Reglas cumplidas:** costo USD 0 (regla 1), verificacion previa sandbox/E2E (regla 6), registro perpetuo BITACORA_VIVA.md (regla 7), sin push sin aprobacion (regla 9).

*Actualizado: 2026-12-28 (a46 Pexels eliminado, E2E EXIT=0).*
