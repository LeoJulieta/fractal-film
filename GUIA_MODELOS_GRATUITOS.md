# GUÍA — Modelos GRATUITOS en OpenCode (solo free)
> Creada: 2026-12-11 · Costo: USD 0 · Verificada 5/5 tests end-to-end
> Última ampliación: **2026-12-15** (+5 e2e PASS, +2 en config, 3 descartados)

## Qué está configurado

**OpenCode solo muestra proveedores gratuitos** (18 permitidos; cohere habilitado con policy V2 corregida 2026-12-27, los pagados están OCULTOS por policy).
Catálogo vivo verificado 2026-12-11: **203 modelos visibles** → 2026-12-15: **547 visibles**
(ojo: incluye el catálogo fusionado de `kilo` con modelos de pago — usar solo los `:free`/`-free`).

## Ampliación 2026-12-15 — modelos a la altura de MiMo o superior

**Agregados a `opencode.json` (prueba HTTP en vivo PASS):**

| Modelo | Proveedor | Prueba |
|---|---|---|
| `nvidia/qwen/qwen4-35b-a3b` | NIM 40 RPM | ✅ HTTP PASS (nuevo 2026-12-15) |
| `openrouter-free/free-auto` → `openrouter/free` | auto-router solo-free | ✅ HTTP PASS (fallback resiliente) |

**Nativos `opencode/` — ya en el catálogo vivo SIN tocar config (test e2e con subagente real):**

| Modelo | Nivel | Test |
|---|---|---|
| `opencode/deepseek-v4.1-flash-free` (1214) | AA 32.4 > MiMo 26.8 | ✅ `DEEPSEEK_1214_OK` |
| `opencode/muse-ember-1.1-free` | AA 40.8 > MiMo | ✅ `MUSE_EMBER_OK` |
| `opencode/hy4-flash-free` | Tencent Hy4 (nuevo) | ✅ `HY4_FLASH_OK` |
| `opencode/iceman-free` | 262k ctx | ✅ `ICEMAN_OK` |
| `opencode/subq-savant-1.4-free` | 4M ctx (beta) | ✅ `SUBQ_SAVANT_OK` |

**Descartados (NO agregados — regla: solo PASS en vivo):**

- `z-ai/glm-5.3:free` y `~z-ai/glm-latest:free` (OpenRouter) → 429 upstream persistente (6+ intentos)
- `gemini-4-carbon`, `gemini-4-neon` → 429 cuota agotada en nuestra key
- `kilo/~z-ai/glm-latest:free` → 401 `PAID_MODEL_AUTH_REQUIRED`

### Base (con clave o local)

| Proveedor | Modelo sugerido | Límite free | Nota |
|---|---|---|---|
| `opencode` | `mimo-v2.6-flash-free` (principal) | gratis | el que uso yo |
| `google` | 10: `gemini-4-hydrogen` ✅, `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash`, `gemini-3.1-flash-lite` ✅, `gemini-3-flash-preview` ✅, `gemini-flash-latest`, `gemini-flash-lite-latest`, `gemma-4-26b`, `gemma-4-31b` | AI Studio free | gemini-4-argon eliminado (404, retirado) |
| `groq` | `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` | 8000 TPM | NO sirve para subagentes con system prompt enorme (se pasa de 77k tokens) |
| `nvidia` | `nemotron-3.5-super-vl-120b`, `minimax-m3.3-flash`, `glm-5.3-flash`… (17) | 40 RPM | NIM gratis, key en `.keys/nvidia.key` |
| `openrouter-free` | 11 modelos `:free` (muse-ember, flint, gemma-4, nemotron…) | 20 RPM / 50 RPD | catálogo pagado OCULTO |
| `ollama` | `coder-rapido`, `qwen3.5:4b` | local | fallback sin internet |
| `llm-router` | `auto-failover` (:1100) | multi-gratis | solo si el router está levantado |

### Anónimos — SIN API key (los mejores para delegar barato)

| Proveedor | Modelos | Límite free | Test e2e |
|---|---|---|---|
| `blockrun` | 9 (Nemotron 3 Super 120B, Ultra 550B, Lightning, nano-omni…) hasta 1M ctx | ilimitado aparente; si el modelo pedido está ocupado sirve **otro** → mirar campo `model` | ✅ `BLOCKRUN_OK` |
| `kilo` | 7 `:free` (nemotron-ultra 550b, lightning, super-vl, muse-ember, flint, toolcall) | 200 req/h por IP | ✅ `KILO_OK` |
| `aihorde` | 3 (Qwen3.8 Flash Next, Apertus 8B, Gemma 4 E4B) | cola anónima lenta | ⚠️ **NO usable en OpenCode**: ctx 8K < 85K del prompt. Solo HTTP directo |
| `cohere` | 4: `command-a-03-2025` ✅, `command-a-plus-05-2026` ✅, `command-r7b-12-2024` ✅, `north-mini-code-1.0` ✅ | **1,000 calls/mes**, 20 RPM, trial free | ✅ HTTP PASS 2026-12-12 |

### Élite (Tier S — superiores a MiMo)

| Proveedor | Modelos | Estado |
|---|---|---|
| `elite-nvidia` | `mistral-large-4` ✅ e2e, `nemotron-3-ultra-550b` ✅ e2e, `kimi-k3.1-pro` | kimi = TIMEOUT x2 → no fiable en OpenCode, solo HTTP directo |
| `elite-google` | `gemini-pro-latest`, `gemini-3.1-pro-preview` | 429 cuota diaria AGOTADA 2026-12-11 → reintento ~11h30 |
| `elite-groq` | `gpt-oss-120b` | TPM 8000 < 79k del prompt → NO sirve en OpenCode, solo HTTP directo |

### `elite-anon` — Tier S **sin API key** (los mejores para delegar)

Un solo proveedor que agrupa los 3 endpoints anónimos; cada modelo lleva su
propio `settings.baseURL` (función `settings` a nivel de modelo, verificada).

| Modelo | Endpoint | Calidad |
|---|---|---|
| `elite-anon/nemotron-ultra-550b` | BlockRun | 550B, 1M ctx, ✅ e2e |
| `elite-anon/nemotron-super-120b` | BlockRun | 120B, 1M ctx |
| `elite-anon/nemotron-lightning` | BlockRun | rápido, ✅ e2e |
| `elite-anon/muse-ember` | Kilo | 1M ctx |

**Uso:** `subagent(model="elite-anon/nemotron-ultra-550b", prompt="...")`

### Cambio 2026-12-27 — política cohere reparada

La policy de cohere (índice 17) usaba el formato V1 roto
`{"action": "allow", "resource": "provider.cohere"}` y se la corrigió a V2
`{"action": "provider.use", "resource": "cohere", "effect": "allow"}` en
`fractal-film/opencode.json` y `opencode.json` (raíz), sincronizados y con
hot-reload confirmado vía `tools.opencode.models`. Cohere ahora aparece como
proveedor usable en `/models` (4 modelos: command-a-03-2025, command-a-plus-05-2026, command-r7b-12-2024, north-mini-code-1.0).

> ⚠️ **OVHcloud eliminado 2026-12-12**: cuota anual agotada (x-ratelimit-limit-year: 1, reset ~20 días). Modelos qwen397b, deepseek-v41-flash, gptoss-120b, llama33-70b removidos de elite-anon.

## Cómo cambiar de modelo (en OpenCode)

1. Escribe **`/models`** en el chat de OpenCode
2. Selecciona el proveedor permitido → el modelo
3. Listo. La config se recarga en caliente (sin reiniciar)

Para ver TODOS los disponibles: `/models` muestra solo los proveedores permitidos; los de pago no aparecen.

**Mejores para delegar en subagentes (baratos y con contexto suficiente):**
0. `opencode/deepseek-v4.1-flash-free` (AA 32.4, ✅ e2e 2026-12-15 — default recomendado) y `opencode/muse-ember-1.1-free` (AA 40.8, ✅ e2e 2026-12-15) — nativos, sin key
1. `blockrun/nvidia/nemotron-3-ultra-550b` (550B, 1M ctx, sin key, ✅ e2e)
2. `kilo/nemotron-ultra` (550B vía Kilo, 1.7s, sin key, ✅ e2e)
3. `ovhcloud/qwen35-397b` (397B, aguantó 86.7k tokens, sin key)
4. `openrouter-free/*`, `nvidia/*`, `google/*`, `opencode/*` (con key en `.keys/`)

**Evitar en subagentes:** `groq` y `elite-groq` (TPM 8000), `aihorde` (ctx 8K), `elite-google` (cuota diaria).

## Cómo usar un modelo gratis para una tarea (subagente)

Ejemplo real verificado — delegar trabajo sin gastar mis tokens:

```
subagent(model="openrouter-free/muse-ember-1.1", prompt="...")
subagent(model="nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b", prompt="...")
subagent(model="google/gemini-3.5-flash", prompt="...")
```

**Regla práctica:** para subagentes usa `blockrun`, `kilo`, `ovhcloud`, `openrouter-free`, `nvidia`, `google` u `opencode`. **Evita `groq`/`elite-groq`** (8000 TPM), **`aihorde`** (8K ctx) y **`elite-google`** (cuota diaria).

## Cómo agregar un modelo gratis nuevo (checklist)

1. Verificar el modelo en vivo por HTTP antes de agregarlo (regla del proyecto):
   ```powershell
   $k = (Get-Content fractal-film\.keys\openrouter.key)
   Invoke-RestMethod -Uri "https://openrouter.ai/api/v1/chat/completions" `
     -Method Post -Headers @{ Authorization = "Bearer $k" } `
     -ContentType "application/json" `
     -Body '{"model":"PROVEEDOR/MODELO:free","messages":[{"role":"user","content":"hola"}]}'
   ```
2. Editar `opencode.json` → bloque del proveedor → `models`
3. **Reglas de sintaxis V2 (si no, falla):**
   - Campo `package` (NO `npm`)
   - Campo `settings` con `apiKey`/`baseURL` (NO `options`)
   - Key de modelo SIMPLE + `modelID` con el ID real:
     ```json
     "mi-modelo": { "modelID": "proveedor/real-id:free", "name": "..." }
     ```
4. Guardar → hot-reload automático → probar con un subagente

## Cómo renovar una clave (cuando caduque)

Las claves viven en **`fractal-film/.keys/`** (NO en `.env` — OpenCode no lee `.env`):

```
fractal-film/.keys/gemini.key
fractal-film/.keys/groq.key
fractal-film/.keys/nvidia.key
fractal-film/.keys/openrouter.key
```

1. Pegar el valor nuevo en el archivo `.key` correspondiente (sin comillas, sin `=`)
2. Guardar → hot-reload → probar

## Cómo verificar que todo sigue funcionando

```
/tools  →  opencode.models (provider: "openrouter-free")
```
Debe dar: 11 modelos, 0 no-free. Si un proveedor desaparece, revisar `policies` en `opencode.json` (debe haber `allow` para ese proveedor).

## Errores conocidos ya resueltos (NO repetir)

| Error | Causa | Solución aplicada |
|---|---|---|
| `Unsupported package` | campo V1 `npm` | usar `package` |
| `Unsupported package` (en proveedor NUEVO) | `npm` V1 solo carga si el proveedor existía al arrancar el servidor; los agregados en caliente lo rechazan | usar `package: "@opencode/ai/providers/openai-compatible"` |
| `OpenAI-compatible providers require a baseURL` | `baseURL`/`apiKey` en el nivel raíz del proveedor | meterlos dentro de `settings: {baseURL, apiKey}` |
| `authentication failed` / `token is invalid` en proveedor anónimo | el proveedor acepta llamadas SIN header, pero OpenCode envía `Authorization: Bearer <clave falsa>` y lo rechaza | **quitar** `apiKey` de `settings` (solo `baseURL`) |
| `The model X does not exist` | la **key** del modelo en `models` no coincide con el ID real del proveedor (ej. key `qwen35-397b` vs ID `Qwen3.5-397B-A17B`) | agregar `"modelID": "<ID real>"` dentro de esa entrada |
| `Invalid API Key` | campo V1 `options` no aplica la clave | usar `settings` |
| `No cookie auth credentials found` | `{env:}` vacío (OpenCode no lee `.env`) | usar `{file:fractal-film/.keys/x.key}` |
| `404` en NVIDIA | prefijo doble `nvidia/nvidia/` | modelo con `nvidia/` simple |
| Subagente Groq "Request too large" | TPM 8000 < 77k tokens del prompt | usar otro proveedor en subagentes |


## Testeo en vivo 2026-12-21 (redundancia + gateway)

### Gateway local :8787 ampliado a 6 proveedores / 20 modelos
Rutas nuevas: \kilo/<modelo>\ (sin auth, 200 req/h) y \cohere/<modelo>\ (trial 1000 calls/mes).
E2E gateway 7/7 PASS: kilo super-vl/lightning, cohere command-a/north-mini-code, groq qwen3.8-27b,
openrouter super-vl, nim laguna-xs.
Probe 4/4 OK (groq 862ms, openrouter 781ms, nim 30.7s, router 1.07s).

### PASS verificados en vivo (2026-12-21)
| Modelo | Proveedor | Latencia |
|---|---|---|
| qwen/qwen3.8-27b | groq | 0.5s |
| openai/gpt-oss-120b | groq | 0.6s |
| openai/gpt-oss-20b | groq | PASS |
| nemotron-3.5-lightning:free | kilo | 1.3s |
| nemotron-3.5-super-vl:free | kilo | 1.5s |
| command-a-03-2025 | cohere | 1.0s |
| command-a-plus-05-2026 | cohere | 2.2s |
| north-mini-code-1.0 | cohere | 0.8s |
| nvidia/nemotron-3.5-super-vl:free | openrouter | 1.1s |
| nvidia/nemotron-3.5-lightning:free | openrouter | 0.8s |
| nvidia/nemotron-3.5-super-vl-120b-a12b | nvidia NIM | 2.5s |
| command-a-03-2025 | cohere directo | 1.1s |

### FAIL / caidos (NO usar hasta re-test)
- openrouter: gpt-oss-120b/20b, qwen3.8-27b, glm-4.5, deepseek-chat-v3, llama-3.3-70b,
  qwen3-235b, phi-4-reasoning -> 404/400 (slugs retirados); gemma-4-31b -> 429 (rate limit).
- nemotron-3-ultra-550b: 400 provider error en openrouter/kilo/nvidia (ya documentado).
- NIM glm-5.3-flash y minimax-m3.1-flash: timeout 15-30s (retest pendiente).
- pplx-decider: modelo de decisiones, no sirve para chat.

### Modelos para SUBAGENTES de OpenCode (leccion 2026-12-21)
Los IDs del gateway (kilo/, cohere/) NO sirven como model de subagente en OpenCode:
- `kilo/deepseek/...` -> "You need to sign in" (Kilo pide login en OpenCode).
- `groq/openai/gpt-oss-120b` -> TPM 8000 de Groq rechaza prompts grandes (123k tokens).
- `cohere/command-a-plus-05-2026` -> "Model not available" (no esta en catalogo OpenCode).
- `opencode/flint-v1.1-free` -> contexto 262k, se excede si el subagente lee archivos grandes.
SI funcionan para subagentes (verificados): `opencode/deepseek-v4.1-flash-free`,
`opencode/muse-ember-1.1-free` (evitar lectura de BITACORA_VIVA/logs grandes: acotar prompt).
Regla: subagente = ID del catalogo OpenCode (`opencode/*`), prompts acotados (<10k tokens
de instruccion), sin leer archivos gigantes.

### Redundancia por familia (min 2 proveedores por modelo grande)
- Nemotron 3.5 Super VL: groq?/kilo/openrouter/nim (4 vias)
- Nemotron 3.5 Lightning: kilo/openrouter (2 vias)
- Qwen3.8 27B: groq (principal) + gateway router fallback
- GPT-OSS 120B: groq + openrouter + workers-ai (3 vias)
- Command A: cohere directo + gateway


## E62 (2026-12-21) Barrido multi-proveedor
- NIM: 33 modelos; los 20 nuevos fuera de catalogo son embeddings/guards/chicos (inferiores a MiMo) -> nada que agregar.
- BlockRun: lista 124 modelos pero los nuevos (gpt-6.x, claude-opus-5.x, deepseek-v4-pro) son PAGOS (HTTP 402 x402/USDC) -> EXCLUIDOS por regla 1. Solo los 9 OSS gratis (ya en catalogo).
- Kilo: 401, requiere API key (no se crean cuentas).
- OpenRouter free: 14 modelos; toolcall-fast:free AGREGADO (PASS con tools); glm-5.3:free e intellect-4:free = 429 upstream temporal, watchdog reintenta cada 2h.
- CONCLUSION: catalogo actual cubre todo lo gratuito >= MiMo. Fallback: Nemotron Ultra 550B > Qwen4 35B > Qwen3 235B > DeepSeek free > gemini.


## E65 (2026-12-21) Barrido catalogo vivo OpenCode (331 modelos, 54 gratis)
- Nuevos fallback gratis para subagentes (built-in, sin config): opencode/hy4-flash-free, opencode/iceman-free, opencode/subq-savant-1.4-free, opencode/big-pickle.
- kilo/prime-intellect/intellect-4:free = 429 mismo upstream que OpenRouter (temporal).
- particle-1 y ernie-5.5 (lista del router :1100) YA NO EXISTEN en OpenRouter: lista stale, no agregar.
- Descartados por inferiores a MiMo o no-chat: groq/allam-2-7b, riva-translate-4b, ising-calibration-1.5-31b.
- Cadena de fallback subagentes: deepseek-v4.1-flash-free / mimo -> hy4-flash-free / iceman-free / subq-savant-1.4-free -> nunca inferior a MiMo.
