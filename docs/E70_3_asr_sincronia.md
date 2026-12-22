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
