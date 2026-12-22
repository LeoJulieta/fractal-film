# E70.1b — Cadena de voz en modo comercial (ChatGPT, 2026-12-22)

> Modelo que ejecutó: **Qwen4 35B A3B (NVIDIA NIM, gratis), alias Muse Ember**.
> Etapa: **INTEGRADO** (código en producción + tests E2E), costo USD 0.

## Directiva original (ChatGPT)

La cadena `Kokoro → Edge → sintetico → silencio` era inconsistente con el dictamen
E70.1 (Edge TTS NO apto comercial). Corregir a modo comercial
`Kokoro → sintetico autorizado → silencio`, con Edge deshabilitado en producción
comercial salvo autorización específica, registrando la fuente explícitamente e
impidiendo que una pieza con voz no autorizada pase el gate de publicación.

## Cambios implementados

### 1. `agente_v2/tools/a29_motor_render.py`
- `VOZ_AUTORIZADA_COMERCIAL = ("kokoro", "sintetico_ffmpeg", "sintetico_ffmpeg_fallback", "silencio")`
  — fuente única de verdad de fuentes aptas para producción comercial.
  **Edge TTS no está en la lista** (ver `docs/E70_1_derechos_voz.md`).
- `generar_voz(..., modo_comercial=True)` (default):
  - `True` (producción): `Kokoro → sintetico ffmpeg → silencio`. **Edge se salta.**
  - `False` (dev/interno con autorización explícita): conserva Edge en la cadena.
- `ULTIMA_VOZ_FUENTE` se registra en cada rama (kokoro / edge_tts / sintetico_ffmpeg / silencio).
- **Defecto real encontrado y corregido**: el fallback sintético escribía
  `-c:a pcm_s16le` dentro de un contenedor `.mp3` → `rc != 0` y el fallback
  caía **siempre a silencio**. Fix: codec por defecto del contenedor (libmp3lame).

### 2. `agente_v2/tools/a37_control_calidad.py` (gate de publicación)
- Import de `VOZ_AUTORIZADA_COMERCIAL` con copia fail-safe (si a29 cambia, a37 no rompe).
- `evaluar(..., voz_fuente=None)`:
  - fuente en allowlist → `voz_gate = OK`
  - fuente fuera de allowlist (ej. `edge_tts`) → `voz_gate = FALLA` →
    **`listo_para_publicar = False`** aunque el score sea 100.
  - sin fuente (`None`) → `NO_EVALUADO` (no altera el score; compatibilidad
    con llamadores viejos y con `scripts/test_regresion_autoevolucion.py`).
- Recomendación explícita "VOZ NO AUTORIZADA COMERCIAL" + CLI `--voz-fuente`.

### 3. `agente_v2/tools/a38_orquestador_shorts.py`
- Pasa `voz_fuente=resultados.get("voz_fuente") or "desconocida"` al QC:
  fuente faltante/desconocida **sí bloquea** la publicación (seguro por defecto).

### 4. `agente_v2/tools/a28_editor_interactivo.py` (editor local)
- Llama `generar_voz` en modo comercial (default).
- Registra `job["voz_fuente"]`, marca `job["aviso_voz"]` si la fuente no está
  autorizada y **muestra la fuente en la tabla de trabajos de la UI**.

## Verificación (reproducible)

| Prueba | Resultado |
|---|---|
| Cadena comercial con `edge_tts` envenenado (import que revienta) | **PASS**: Kokoro → `sintetico_ffmpeg`, nunca toca Edge |
| Cadena sin Kokoro (monkeypatch `_kokoro_sintetizar=False`) | **PASS**: cae a `sintetico_ffmpeg` (tras fix del codec) |
| Gate a37 con `voz_fuente="edge_tts"` | **PASS**: `FALLA` + `listo_para_publicar=False` (score 100 no salva) |
| Gate a37 con `voz_fuente="kokoro"` | **PASS**: `OK` |
| Gate a37 sin `voz_fuente` | **PASS**: `NO_EVALUADO`, no altera el resultado |
| Allowlist | `edge_tts` NOT in `VOZ_AUTORIZADA_COMERCIAL` |
| `a28 --test` E2E (short_voz voz+subs) | **PASS** (2,771,675 bytes) |
| `test_regresion_autoevolucion.py` | **40 PASS, 0 FAIL** |
| `test_regresion_a28.py` | **20 PASS, 0 FAIL** |
| py_compile a28+a29+a37+a38 | **OK** |

## Limitaciones honestas

- La sincronía acústica palabra-audio sigue `NO_VALIDADA` (falta E70.3 ASR).
- El gate cubre la **fuente de voz**; no valida contenido editorial (E70.2b).
- `modo_comercial=False` sigue existiendo para uso interno/dev: cualquier pieza
  generada así debe tratarse como **no autorizada** hasta documentación expresa.
