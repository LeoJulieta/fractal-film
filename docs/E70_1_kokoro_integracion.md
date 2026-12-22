# E70.1 — Integración de Kokoro TTS en el motor de render (a29)

Fecha: 2026-12-22 · Etapa: **PROBADO + INTEGRADO** · Costo USD 0

## Contexto

- `docs/E70_1_derechos_voz.md` dictaminó **Edge TTS NO apto comercial**
  (acceso técnico gratis ≠ autorización comercial; sin evidencia documental).
- Kokoro-82M ONNX (`onnx-community/Kokoro-82M-v1.0-ONNX`, **Apache-2.0**
  código + pesos) probado E2E 5/5 en `scripts/test_kokoro_e70.py`.
- Usuario aprobó: *"OK para integrar Kokoro y no dejar de buscar algo mejor
  y con más variedad de voces."*

## Cambio aplicado

`agente_v2/tools/a29_motor_render.py`:

- Nuevo `_kokoro_sintetizar(texto, out_path, voz_key)`:
  - Imports **lazy** (numpy, wave, kokoro_onnx, onnxruntime) → fail-soft.
  - Modelo y voces en `out/e70_1_kokoro/models/` (163MB fp16 + 6 voices .bin).
  - Caché de tokenizer/sesión/estilos (no recarga el modelo por llamada).
  - Fonemas con fallback de idioma; tokens ≤500; estilo indexado por largo
    (README oficial onnx-community).
  - WAV 24kHz → conversión ffmpeg a MP3 44.1kHz (extensión que esperan los
    llamadores: `voz.mp3`).
- `generar_voz()` cadena actualizada (fail-soft en cada eslabón):
  1. **Kokoro** (local, sin internet, apto comercial) ← nuevo
  2. Edge TTS (internet, NO apto comercial — solo respaldo)
  3. Sintético ffmpeg sine 440Hz
  4. Silencio

Mapeo de voces (6 claves `VOCES`, mismas que Edge TTS):

| voz_key | Kokoro | Idioma espeak |
|---------|--------|---------------|
| es_f | ef_dora | es |
| es_m | em_alex | es |
| en_f | af_heart | en-us |
| en_m | am_adam | en-us |
| pt_f | pf_dora | pt-br |
| pt_m | pm_alex | pt-br |

Llamadores `a38` (es_f) y `a28` (voz del job) funcionan sin cambios.

## Verificación (2026-12-22)

- `py_compile` a29 → OK.
- E2E es_f: `integracion_es_f.mp3` 38052 bytes, 4.70s, mp3, 9.9s (1ra llamada con carga de modelo) → OK.
- E2E en_m: `integracion_en_m.mp3` 40142 bytes, 4.95s, mp3, 6.4s → OK.
- Fallback con `_KOKORO_DIR` inexistente: `generar_voz` cae a Edge/sintético
  → `fallback_test.mp3` 15408 bytes → OK (cadena intacta).
- Regresión general: **40 PASS, 0 FAIL**.

## Limitaciones / pendientes

- Voz propia (ZONOS3, U1 usuario) sigue pendiente; Kokoro no la reemplaza.
- Búsqueda de "algo mejor y con más variedad de voces" sigue ABIERTA
  (Qwen3-TTS, VoxCPM2, Kitten TTS, etc. — consolidar en doc TTS).
- Etapa OPERADO requiere corridas sostenidas del orquestador con evidencia.
