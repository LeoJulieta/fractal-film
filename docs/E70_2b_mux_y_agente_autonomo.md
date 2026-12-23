# E70.2b — Fix de audio (mux_voz) + Agente YouTube con análisis autónomo

> Fecha: 2026-12-23. Costo USD 0. Autor: Qwen4 35B A3B (NVIDIA NIM), alias Muse Ember.
> Autorización explícita del usuario: "Apruebo TODO lo que haya que solucionar y mejorar".

## 1. El defecto de audio (E70.2b) y su causa raíz MEDIDA

**Síntoma-reported por el usuario:** los videos "no superan lo pedido". Se detectó
que la voz **repetía el gancho al final y cortaba a mitad de frase** (run
`20261222_204309`: voz 25.5 s con hueco de silencio 3.586–8.333 s).

**Cadena de causas raíz (cada una medida, no supuesta):**

1. **Loop de voz** (`a29.mux_voz`): cuando la voz era más corta que el video,
   `-stream_loop -1` se aplicaba a la **voz** → repetía el gancho y cortaba a
   mitad de frase.
2. **Video sin audio:** el render de Remotion (`base.mp4`/`con_cine.mp4`) **no
   trae pista de audio** (verificado con ffprobe). Por eso `mux_voz` caía a
   "solo voz" y la loop-eaba. La música (`public/music.wav`, 45 s) nunca entraba.
3. **`sidechaincompress` trunca (causa raíz principal del fix de música):**
   medido directamente — `sidechaincompress(música 45 s, voz 24.75 s)` produce
   salida de **24.75 s** (trunca a la duración del *sidechain*, la voz). Al
   agregar la cama de música, la cola (24.75–29 s) se quedaba **sin audio**
   (cobertura 85.3 % → FALLA). Ojo: `ffprobe format=duration` del contenedor
   devolvía 29 s (video) y **enmascaraba** que la pista de audio seguía en
   24.75 s — hay que medir `select_streams a:0`.

## 2. El fix (commit fractal-film `8708869`)

`a29_motor_render.mux_voz`:
- **La voz suena UNA sola vez** (eliminado `-stream_loop` de la voz).
- **Nuevo parámetro `musica_archivo`**: cama de música cuando el video no trae
  audio (loop solo si la música es más corta que el video).
- **`apad=whole_dur=dv` de la voz ANTES del `asplit`** → el sidechain mide `dv`
  → `sidechaincompress` ya no trunca → la cama cubre **todo** el video. La cola
  queda sin ducking (correcto: ahí no hay voz que duck-ear).

`a38_orquestador_shorts`: resuelve `public/music.wav` y lo pasa como
`musica_archivo`.

`scripts/audio_validacion.py`: el silencio **final** = end-card intencional (no
penaliza); los huecos del medio > 1.5 s siguen siendo FALLA.

**Verificación end-to-end** (run `20261223_150234_7457b5`): QC **100/100**,
cobertura **100 %** (29.00/29.00 s), **0** silencios inesperados,
`listo_para_publicar=True`. Pista de audio = 29.0 s (medida con
`select_streams a:0`).

## 3. Agente YouTube Shorts: análisis cue-por-cue + cola ASR AUTÓNOMO y autoevolutivo

**Pedido explícito del usuario:** que el agente de GitHub haga solo lo que se
hizo a mano en E70.3 (análisis pista-por-pista + comprobación de la cola del
ASR) y autoevolucione.

**Herramienta nueva** `verificar_sync_asr.py` v1.0.0 (repo `agente-autonomo`,
commit `e7f7c0f`), port del análisis E70.3, reutilizable y autónoma:

| Modo | Cuándo | Qué mide |
|---|---|---|
| **FULL** | whisper + torch disponibles | sincronía palabra-audio vs SRT (`ACOUSTIC_SYNC_VALIDATED`, umbral \|offset\|≤1.0 s), **cola ASR / tail-loop** (compara transcripción de los últimos 6 s vs los primeros 6 s), silencios inesperados, cobertura |
| **LITE** | solo ffmpeg (GitHub Actions sin whisper) | cobertura + silencios; degrada gracefully, **nunca truena** |

- CLI + exit codes: `0=OK · 1=sync FALLA · 2=TAIL-LOOP · 3=silencio · 4=error`.
- **Auto-evolución:** `registrar_en_evolution` + `verificar_y_aprender`
  alimentan `evolution_engine._registrar_observacion("sync_asr_video", ...)` →
  el agente **aprende de la señal real** (qué duraciones/temas/parámetros dan
  mejor sincronía y menos colas repetidas). Fail-soft.

**Integración (2 puntos, ambas fail-soft):**
1. `video_generator.generar_video_con_motor`: verifica post-render (no rompe el
   contrato de retorno).
2. `youtube_uploader.subir_video`: **gate pre-upload** (aprende + registra;
   bloqueo de TAIL-LOOP opcional con env `SYNC_ASR_BLOQUEAR=1`, no bloquea por
   defecto para no arriesgar falsos positivos).

**Verificación local** contra el run E70.2b con el fix de mux:
`estado=OK, cobertura=100%, sync=ACOUSTIC_SYNC_VALIDATED 10/10 cues,
cola_loop=False (similitud 0.198)`. Exit code 0.

## 4. Límites honestos

- La cola ASR (tail-loop) requiere whisper (modo FULL). En GitHub Actions sin
  whisper corre en LITE (cobertura + silencios, sin chequeo de cola por ASR).
  El fix de mux elimina el tail-loop en el origen (fractal-film a29).
- `evolution_registrado=False` local (sin Supabase); en el agente (con
  credenciales Supabase) sí registra. Fail-soft garantizado.
- El gate de subida **no bloquea por defecto** (evita falsos positivos); el
  bloqueo de tail-loop es opt-in (`SYNC_ASR_BLOQUEAR=1`).
- `motor_render.py` del agente (copia simplificada de a29) tiene su propio
  `mux_voz` (loop-ea el *video* cuando la voz es más larga, con `-shortest`);
  NO se tocó en este tramo (riesgo de tocar la ruta de render de producción del
  agente). La verificación autónoma detecta los síntomas de todas formas.
  Follow-up pendiente: alinear `motor_render.py` con el a29 fixado.

## 5. Commits

- fractal-film `8708869`: fix mux_voz + a38 + audio_validacion (pusheado).
- agente-autonomo `e7f7c0f`: verificar_sync_asr.py + integración + evolución
  (pusheado, `13a8bfb..e7f7c0f`).
- fractal-film (bitácora + este doc): siguiente commit.
