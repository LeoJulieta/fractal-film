# MANIFIESTO DE VERSIONES Y DEPENDENCIAS — E71 (2026-12-24)

> Artefacto BASE de E71 (reconciliación y unificación del pipeline productivo), según recomendación
> inmediata de ChatGPT en la auditoría de fusión (`GPT_AUDITORIA_FUSION_2026-12-24.md`).
> Objetivo: que Muse Ember, ChatGPT y los demás agentes trabajen sobre UNA única arquitectura
> verificable, en vez de copias divergentes.
> Hashes = `git hash-object` (blob SHA) verificados LOCALMENTE el 2026-12-24, salvo donde se indica
> "según GPT". Costo USD 0. No se modificó ningún repo para producir este manifiesto.

## 1. Los 5 repositorios principales (roles de la fusión "una plataforma, cinco responsabilidades")

| Repo | Visibilidad | HEAD (main) | Acceso verificado | Rol canónico (fusión GPT) |
|---|---|---|---|---|
| **fractal-film** | Público | `9ccb341` | local (working dir) | **MOTOR AUDIOVISUAL CANÓNICO** (A28–A38, render, dirección, QC) |
| **agente-autonomo** | Privado | `77321a1` | clon local + push OK | **Runtime privado** (agente principal, tendencias, guiones, publicación, métricas, aprobaciones, aprendizaje) |
| **agente-runner** | Público | `9a1634fd66` | ls-remote OK | **Orquestación + experimentación** (workflows, jobs, labs, hipótesis, receipts) |
| **opencode-sandbox** | Privado | `af515bd377` | ls-remote OK | Pruebas aisladas + revisión independiente (S49–S55 = DISEÑO SOLAMENTE) |
| **infraestructura-ia-inventario** | Privado | `c271159446` | ls-remote OK | Centro documental (reglas, hashes, decisiones, autorizaciones) |

Repos secundarios (fuera del núcleo audiovisual): Tradingbot (⚠️ público, expone .ssh/.npm/node_modules —
limpiar), mi-bot-de-trading, Forex-backtest, Lot (vacío).

## 2. Motor audiovisual canónico = fractal-film (hashes verificados LOCALMENTE)

`fractal-film/agente_v2/tools/` (HEAD `9ccb341`):

| Archivo | Blob SHA | Rol |
|---|---|---|
| a28_editor_interactivo.py | `8b91a98246` | Editor interactivo |
| **a29_motor_render.py** | **`54f9d9109c`** | **MOTOR DE RENDER (canónico)** |
| a30_plan_nichos.py | `f2064423d8` | Planificación de nichos |
| a31_evolucion_shorts.py | `9e6d98da95` | Evolución de Shorts |
| a32_director_creativo.py | `c4947dec66` | Dirección creativa |
| a33_director_fotografia.py | `7572c074a1` | Fotografía |
| a34_director_montaje.py | `9bec663247` | Montaje |
| a35_director_sonido.py | `c4c0db30c5` | Sonido |
| a36_colorista.py | `f9140bf696` | Color |
| a37_control_calidad.py | `0749f22841` | Control de calidad |
| a38_orquestador_shorts.py | `d428ebbe86` | Orquestación de Shorts |
| a13_mejoras_cinematograficas.py | `94efd6ba59` | Mejoras cinematográficas |
| a13_nicho_scout.py | `25e0788b7b` | Scout de nichos |
| a14_escenas_cinematograficas.py | `dc38089056` | Escenas |
| a25_minero_fiverr.py | `89635b18a7` | Minero Fiverr (monetización) |

Otros verificados: a06 `f766ff73c9`, a07 `9a7b1f6af4`, a08 `e909084587`, a09 `64c46812d9`,
a10 `29919b57aa`, a12 `3c88e732d6`, a15 `f0e18455ce`, a17 `bc44b3b55d`, a19 `759298e31a`,
a21 `cc44d2d4c4`, a26 `78335b1e87`.

## 3. 🔴 DIVERGENCIA CRÍTICA del motor (la pieza que más falta suma unificar)

| Componente | Repo | Blob SHA | Estado |
|---|---|---|---|
| Motor render | fractal-film `a29_motor_render.py` | `54f9d9109c` | **CANÓNICO** (actual, con fix E70.2b mux + guard Kokoro) |
| Motor del agente | agente-autonomo `motor_render.py` | `63d5c9f3c7` | **VIEJO** (= A29 antiguo de agente-runner) |
| A29 en agente-runner | agente-runner | `63d5c9…` (según GPT) | viejo |
| A28 agente-runner | agente-runner | `70a991…` (según GPT) | ≠ fractal-film `8b91a98246` |

**Confirmado localmente**: `motor_render.py` (agente-autonomo) = `63d5c9f3c7` ≠ a29 canónico
`54f9d9109c`. El agente privado consume un motor con la lógica de mux ANTIGUEOR (loop de voz /
sin cama de música / sin fix sidechaincompress). A31–A38 existen en fractal-film pero NO en
agente-runner/main.

**Resolución (P1)**: fractal-film es dueño de la versión canónica. agente-autonomo debe consumir
una VERSIÓN FIJADA del motor (no copiar carpetas divergentes). Opciones:
- (a) `motor_render.py` del agente pasa a ser un ADAPTADOR fino que importa/proxyea el a29 canónico
  (pinneado por commit), o
- (b) se publica el motor como versión identificable (p.ej. tag/commit de fractal-film) y el agente
  la referencia. NO sincronizar copiando carpetas enteras.

## 4. Dependencias entre repos (grafo lógico)

```
fractal-film (MOTOR canónico A28–A38)
   │  consume (versión fijada)
   ▼
agente-autonomo (runtime privado: video_generator -> motor_render; youtube_uploader; evolution_engine;
   │              approval_manager; verificar_sync_asr; enjambre_evolutivo)
   │  ejecuta pruebas/controles                │ publica (credenciales YouTube)
   ▼                                            ▼
agente-runner (workflows Actions, labs, receipts)   YouTube (canal Daily Info Trend)

infraestructura-ia-inventario = reglas/hashes/decisiones (transversal)
opencode-sandbox = pruebas aisladas + revisión independiente (transversal)
Supabase = memoria de métricas/evidencia/observaciones/aprobaciones (transversal)
```

## 5. Dependencias de runtime (brechas P2 de la auditoría)

| Dependencia | fractal-film | agente-autonomo (requirements_shorts.txt) | Brecha |
|---|---|---|---|
| Voz comercial | **Kokoro** (Apache-2.0, allowlist E70.1b, excluye Edge TTS) | **edge-tts** (NO Kokoro) | 🔴 la política de voz comercial NO gobierna el runtime privado |
| ASR FULL | openai-whisper + torch (instalados local) | NO están (solo edge-tts) | 🔴 ASR FULL cae a LITE en Actions |
| ffmpeg/ffprobe | sí | sí (Actions lo trae) | ok |
| Remotion (npx) | sí (node_modules) | no (el agente usa motor simplificado) | ver §3 |

## 6. Versiones canónicas a fijar (para que todos trabajen sobre una sola arquitectura)

- **Motor audiovisual canónico**: `fractal-film@a29_motor_render.py` blob `54f9d9109c`
  (commit de referencia: `8708869` fix E70.2b; HEAD actual `9ccb341`).
- **Regla**: cualquier repo que renderice audio/video DEBE consumir esta versión (o un commit de
  fractal-film que la incluya), nunca una copia divergente.
- **Verificación de divergencia** (reutilizable):
  `git hash-object <motor>` en cada repo y comparar contra `54f9d9109c`. Si difiere → desalineado.

## 7. Estado de capacidades (tabla consolidada de GPT, actualizada con verificación local)

| Capacidad | Estado verificado |
|---|---|
| Motor A29 canónico (fractal-film) | `54f9d9109c`, con fix E70.2b (mux voz-una-vez + cama música + apad) |
| motor_render.py agente-autonomo | `63d5c9f3c7` = VIEJO → **P1 alinear** |
| verificar_sync_asr.py | e7f7c0f (FULL local probado; LITE en Actions por falta whisper/SRT) |
| enjambre_evolutivo.py | 737fdcf (5 agentes; sin ejecución periódica aún → P4) |
| ASR FULL en camino programado | Pendiente (P2: whisper/torch + pasar SRT) |
| Política voz Kokoro en runtime privado | No demostrada (P2) |
| Aprobaciones atómicas + notify-approval seguro | ✅ MAQUINA DE ESTADOS IMPLEMENTADA (`77321a1` + smoke `e3d49ab`): PENDING->CLAIMED->EXECUTING->COMPLETED/FAILED con lease 10min, claim/complete/fail, recupero de leases vencidos. `verificar_aprobaciones()` NO marca resolved_at prematuramente (fix bug P0). `claim` NO resetea intentos (respeta max 3 -> FAILED). Smoke mock `scripts/test_estados_e71.py` 15/15 PASS (sin secretos). notify-approval P0 (JWT/firma + escapar HTML) desplegado previamente. **PENDIENTE**: smoke E2E REAL contra Supabase (necesita service role key del runtime).

## 8. Próximos pasos de E71 (orden de GPT, aprobado por el usuario)
1. ✅ **Manifiesto** (este doc) — fija versión canónica + divergencias.
2. **P1**: alinear `motor_render.py` (agente-autonomo) con el a29 canónico `54f9d9109c` + pruebas de
   regresión del mux (cobertura, cola de voz, música, silencios, subtítulos).
3. ✅ **P0 - approval_manager**: maquina de estados + lease implementada (`77321a1`, pushed). Verificar ap robaciones ya no marca resuelto antes de ejecutar. `notify-approval` (JWT/firma + escapar HTML) desplegado. **SMOKE E2E REAL contra Supabase = pendiente** (validar transiciones con un item de prueba).
   4. **P2**: Whisper/SRT en el camino programado + allowlist de voz Kokoro gobernando el runtime privado.

## 9. CIERRE E71–E75 (consolidado 2026-12-26, directiva ChatGPT: 3 tareas administrativas)

> Fase E71–E75 cerrada como **PROBADA por mock**. La maquina de estados de aprobaciones queda en
> **PAUSA** (sin conectar a operaciones autonomas que publiquen contenido o modifiquen recursos
> externos sin supervisión). Reapertura condicionada a Supabase de pruebas autorizado.

| Etapa | Alcance | Verificación | Estado |
|---|---|---|---|
| **E71** | Maquina de estados + lease para pending_approvals (PENDING->CLAIMED->EXECUTING->COMPLETED/FAILED, lease 10min, fencing por token, max 3 intentos) | Smoke mock `scripts/test_estados_e71.py` 15/15 PASS | **PROBADO (mock)** — commit `ca8ec94` (rama e72_concurrencia_idempotencia, NO mergeada a main) |
| **E72** | Auditoria adversaria de concurrencia e idempotencia (T1-T5) | `scripts/test_estados_e72.py` T1-T5 validadas (mock), 0 fallos | **PROBADO (mock)** |
| **E73** | Contrato de integracion Supabase (esquema, transiciones atomicas, restricciones unicas) | 4/4 PASS. Advertencia: sin politicas RLS (no critico) | **PROBADO (mock)** |
| **E74** | **E2E REAL contra Supabase** | NO PUDO EJECUTARSE: falta credencial service role del runtime (sbp_ no sirve para PostgREST). Directiva ChatGPT: no perseguir | **NO EJECUTADA** |
| **E75** | Integracion orquestador (recorrido completo solicitud->aprobacion->claim->ejecucion->resultado->liberacion) | 23/23 PASS (mock). Hallazgo: reclamado_en se conserva al cerrar (traza auditoria) | **PROBADO (mock)** |

**Limitaciones declaradas (conservadas de PROGRESO.md):**
1. Mock Supabase no replica PostgREST real (validacion estatica + mock en memoria).
2. RLS (Row Level Security) pendiente de verificacion.
3. Fencing por timestamps (reclamado_en) no es token fuerte frente a workers distribuidos.
4. Exactly-once NO garantizado (documentado expresamente en E72).
5. Sin ejecucion real de efectos externos (E74 no ejecutada).

**Respaldo git**: rama `e72_concurrencia_idempotencia` commit `ee1e359` en
`LeoJulieta/agente-autonomo` (pusheada, NO mergeada, NO PR). Trabajo recuperable.

**Estrategia ChatGPT (26-dic)**: "Primero vender lo que funciona. Despues medir. Finalmente automatizar
la mejora." Los datos de audiencia > auto-puntuaciones del agente. Maquina de aprobaciones en pausa
hasta reabrirse con Supabase de pruebas.
