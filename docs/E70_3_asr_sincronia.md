# E70.3 — ASR y sincronía palabra-audio-subs (etapa: PROBADO)

> Modelo: Qwen4 35B A3B (NVIDIA NIM, gratis), alias Muse Ember.
> Fecha: 2026-12-22. Costo USD 0. **NO se declara ACOUSTIC_SYNC_VALIDATED: la
> sincronía acústica FALLA en el Short E69 (desfase real confirmado).**

## 1. Objetivo (directiva ChatGPT E70.3)

Investigar e implementar medición de sincronía palabra-audio-subs con Whisper
local (8 GB RAM), midiendo RAM/tiempo/precisión reales. Declarar
`ACOUSTIC_SYNC_VALIDATED` SOLO con prueba real.

## 2. Stack elegido (reutiliza lo instalado)

- **`openai-whisper 20250625` + `torch 2.15.0`** — YA instalados en la PC.
- Sin faster-whisper ni whisper.cpp (directiva: reutilizar componentes existentes).
- CPU FP32 (aviso FP16 benigno). Modelos cacheados: `tiny` (72 MB) y `base`.
- Extracción de audio 16 kHz, `word_timestamps=True`.

## 3. Métricas reales (medidas, no estimadas)

### 3.1 Precisión tiny vs base (demo Kokoro "Tres automatizaciones...")

| Modelo | Carga (1a vez) | Carga (cache) | Inferencia | RAM | Resultado |
|---|---|---|---|---|---|
| `tiny` | 129 s | — | 4.97 s | ~2.35→2.21 GB | **MALA**: "Orran Horascada Semana" |
| `base` | — | 1.29 s | 5.62 s | ~2.3 GB | **PERFECTO**: texto idéntico al guion |

→ **`base` es el mínimo aceptable**; `tiny` descartado por precisión.

### 3.2 Short E69 real (`video_final.mp4` 30 s, voz 23.16 s)

| Métrica | Valor |
|---|---|
| Modelo | `base` |
| Idioma detectado | `es` |
| Palabras ASR | 49 (11 segmentos) |
| Carga modelo | 0.75 s (cache) |
| Inferencia | 10.15 s (RTF ≈ 0.34 → 30 s de audio en 10 s) |
| RAM | 2.66 → 2.01 GB libres (pico ~0.6 GB) |
| Total | 13.57 s |
| Errores ASR | menores: "hueva" vs "web" (guion); SRT con defecto ".." (E70.2) |

**Viable en CPU con 8 GB RAM** sin riesgo.

## 4. Análisis cue-por-cue: desfase SRT vs voz real (scripts/e70_3_analisis_desfase.py)

Salida: `out/e70_3_asr/analisis_desfase.json` (49 palabras ASR, 7 cues SRT).

| Cue | Ventana SRT | Offset real (ASR − SRT) | Palabras en ventana |
|---|---|---|---|
| 1 | 0.00–3.73 | (no emparejada*) | 5 |
| 2 | 3.73–8.07 | **−0.75 s** | 9 |
| 3 | 8.07–12.41 | **−2.21 s** | 6 |
| 4 | 12.41–19.52 | **−3.41 s** | 10 |
| 5 | 19.52–24.94 | **−4.36 s** | 7 |
| 6 | 24.94–29.64 | **−6.32 s** | 10 |
| 7 | 29.64–30.00 | **−7.70 s** | 1 |

\* cue 1: la primera palabra ASR ("Dójade") no empareja con "Deja" por error
de reconocimiento del guion.

- Offset mínimo: −0.75 s | máximo: −7.70 s | medio: **−4.12 s**
- **Veredicto: `DEFASE_CONFIRMADO`** (umbral ±1.0 s superado en 6/6 cues
  emparejados; el error **crece linealmente** de −0.75 s a −7.70 s).

## 5. Causa raíz (defecto real E70, NO corregido aún)

`a29_motor_render.generar_srt(texto, out_srt, dur_total)` (L479) recibe la
**duración del VIDEO (30 s)**, no la **duración de la VOZ (23.16 s)**.
Los cues se distribuyen sobre 30 s mientras la voz termina en 23.16 s →
desfase progresivo creciente (Δ = 6.84 s repartidos en 7 cues → hasta −7.7 s
en el último cue). Los cues 6–7 caen después de que la voz ya terminó.

**Propuesta de fix (requiere autorización — código productivo):**
pasar la duración real de la voz (obtenible con `ffprobe` sobre `voz.mp3`)
a `generar_srt` en vez de la duración del video.

## 6. Etapa honesta

| Etapa | Estado |
|---|---|
| PREPARADO | ✅ stack whisper local + scripts creados |
| PROBADO | ✅ tiny/base medidos; desfase cuantificado con datos reales |
| INTEGRADO | ⬜ pendiente fix de `generar_srt` (requiere OK) |
| OPERADO | ⬜ |
| `ACOUSTIC_SYNC_VALIDATED` | ❌ **NO** — sincronía FALLA (desfase real) |

## 7. Artefactos (evidencia reproducible)

- `scripts/e70_3_asr_test.py` — pruebas whisper CPU (tiny/base, RAM/tiempo/precisión, contraste SRT).
- `scripts/e70_3_analisis_desfase.py` — offset por cue ASR-vs-SRT → veredicto.
- `out/e70_3_asr/asr_tiny_*.json`, `asr_base_demo.json`, `asr_base_e69.json` — evidencia cruda.
- `out/e70_3_asr/analisis_desfase.json` — desfase cue-por-cue.
- Sujeto: `out/orquestador_shorts/run_20261222_014737_c3a8ec/` (video_final.mp4 SHA FE73DE7B…, voz.mp3 23.16 s, subtitulos.srt 7 cues).

## 8. Límites declarados

- Sincronía acústica **no validada** (falla); solo se midió y diagnosticó.
- ASR `base` con errores puntuales ("hueva"); no se usó para re-escribir subs.
- Análisis sobre UN Short (E69); no es estadística de múltiples corridas.
- Sin cambios en código productivo en esta etapa.

---

## 9. ACTUALIZACIÓN 2026-12-23: fix aplicado y VERIFICADO (etapa INTEGRADO)

### 9.1 Fixes aplicados (con autorización del usuario)

1. **`generar_srt` con duración REAL de la voz** (commit `bf3af35`): a38 pasa
   `MOTOR.duracion(voz_mp3)` (ffprobe) en lugar de la duración del video.
2. **Guard de contenido Kokoro en a29** (commit de este tramo): si un chunk
   devuelve NaN o silencio (RMS ≤ 0.004 o >2% NaN), se reintenta con otras
   filas de estilo `[base, 0, n/2, 1, n-1]` y luego parte el chunk a la mitad;
   solo si nada produce contenido se descarta el chunk (nunca NaN→0.0 como
   silencio válido). Si TODOS los chunks fallan, `generar_voz` devuelve False
   y cae al fallback sintético.
3. **Gate a37**: cualquier detalle de audio que empiece con "FALLA" bloquea
   `listo_para_publicar` (antes daba 95/100 y "listo" pese al silencio).

### 9.2 Re-render E70.2b verificado (run `20261223_120256_247598`)

- QC a37: **100/100 EXCELENTE**, "Sin silencios inesperados (total 0.00s = 0.0%)".
- `silencedetect` independiente (−40 dB, d≥0.5 s) sobre `voz.mp3` y
  `video_final.mp4`: **cero silencios**. (El run fallido del 22/12 tenía un
  hueco de 4.746 s en voz.mp3.)
- Voz: Kokoro `es_f`, 24.75 s, 399 chars, fuente registrada `kokoro`.

### 9.3 Test ASR con whisper base (word_timestamps vs SRT)

Script: `scripts/e70_2b_verificar_sync.py` (cue-por-cue, fuzzy match ≥0.75,
ventana ±4 s). Salida cruda: `out/orquestador_shorts/run_20261223_120256_247598/asr_base_e70_2b_fix.json`.

| Métrica | Pre-fix (E69) | Post-fix (E70.2b) |
|---|---|---|
| Offset medio | −4.12 s | **−0.498 s** |
| Offset máximo (abs) | −7.70 s | **0.939 s** |
| Cues con \|offset\| ≤ 1.0 s | 0/6 emparejados | **10/10 emparejados** |
| Veredicto | DEFASE_CONFIRMADO | **ACOUSTIC_SYNC_VALIDATED** |

Offsets por cue: `[0.0, −0.165, −0.214, −0.631, −0.843, −0.708, −0.939, −0.922, −0.142, −0.419]`.
Caveats honestos: (a) el cue 4 ("frecuente") no emparejó por error de
transcripción del ASR ("responde lo frecuente" → "respondelo"), no por
desfase — sus vecinos cue 3 y cue 5 están a −0.214 s y −0.631 s; (b) el
patrón sistemático negativo (−0.5 s medio) indica que la voz va levemente
por delante de sus cues, dentro del umbral ±1.0 s; (c) sigue siendo UN solo
Short, no estadística de múltiples corridas.

### 9.4 Hallazgo NUEVO fuera de alcance (reportado, NO corregido)

**Loop de voz al final del video**: la voz dura 24.75 s pero el video 29.0 s;
`mux_voz` loop-ea la voz corta para cubrir el video (comportamiento desde el
fix del 18/12). El ASR confirma repetición del gancho desde 24.96 s
("tres automatizaciones… Primero,") que **corta a mitad de frase a los 28.9 s**.
Es un defecto editorial para producto comercial, pero corregirlo exige tocar
`mux_voz` (código productivo, fuera del alcance autorizado de este tramo).
Pendiente de decisión del usuario.

### 9.5 Etapa actualizada

| Etapa | Estado |
|---|---|
| PREPARADO | ✅ stack whisper local + scripts |
| PROBADO | ✅ tiny/base medidos; desfase cuantificado |
| INTEGRADO | ✅ **fix generar_srt + guard chunking + gate a37; verificado en render real** |
| OPERADO | ⬜ (requiere corridas sostenidas con evidencia) |
| `ACOUSTIC_SYNC_VALIDATED` | ✅ **SÍ para el run E70.2b post-fix** (caveats 9.3) |
