# GUÍA LLMS — agente siempre activo con modelos 100% gratuitos
> Objetivo del usuario: que el agente NUNCA se detenga por límite de cuota, sin pagar nada
> y sin cargar la PC local. Mediciones reales 2026-10-30 (API de OpenCode, nada inventado).

## 1. Rotación de modelos gratis en NUBE (plan principal — 0 USD, 0 carga local)

### Groq (agregado por el usuario 2026-10-30 — integrado en OpenCode)

Provider `groq` visible en OpenCode con 4 modelos (medido vía API):
`qwen/qwen3.8-27b` (beta), `openai/gpt-oss-safeguard-20b` (beta),
`meta-llama/llama-prompt-guard-2-22m` (beta), `allam-2-7b` (active).

**Ventaja de contexto (docs oficiales de Groq, console.groq.com/docs/models):**
- Modelos production de Groq: **131,072 tokens de contexto** (llama-3.1-8b-instant,
  llama-3.3-70b-versatile, gpt-oss-120b, gpt-oss-20b) y max completion hasta 65,536.
- Desventaja de los 4 visibles vía OpenCode: `llama-prompt-guard-2-22m` es solo un
  filtro de prompts (512 ctx, NO sirve para conversación/código). Los útiles:
  `qwen3.8-27b` (131k ctx) y `allam-2-7b`.

**Cómo ampliar el contexto efectivo (lo importante):**
1. **Compaction de OpenCode** (config `opencode.json` raíz): resume automáticamente el
   contexto viejo → la conversación efectiva NO está limitada por la ventana del modelo.
   Verificado en docs V2: `compaction.auto` (default true) + `keep.tokens` + `buffer`.
2. **Elegir modelos por ventana**: para tareas largas usar modelos con 131k+ (Groq
   production, o los free de opencode). Evitar modelos < 32k para sesiones de código.
3. **Memoria externa = solución definitiva**: `BITACORA_VIVA.md` + `PROGRESO.md` ya
   son el contexto persistente que sobrevive a cualquier límite de ventana — cualquier
   modelo nuevo arranca leyendo esos archivos (config `instructions`), no la historia
   cruda.

### Nuevos providers GRATIS configurados (2026-10-30 — ampliación de rotación)

Para eliminar la dependencia de pocos modelos, se agregaron a `opencode.json`
(bloque `providers`) dos fuentes gratis con decenas de modelos:

| Provider | Paquete | Models gratis | Contexto | Activa con |
|---|---|---|---|---|
| `openrouter` | `@opencode/ai/providers/openrouter` (**nativo**, docs V2) | ~83 modelos catalogados, ~8 `:free` validos (pareto-code, nemotron-3.5-super-vl:free, recursive/flint-v1.0:free…) | varios con 100k+ ctx | `OPENROUTER_API_KEY` |
| `google` | `@opencode/ai/providers/google` | gemini-4-argon / gemini-3.8-flash / **gemma-4-26b-a4b-it (free)** | gemini-4 Argon ~1M ctx aprox | `GEMINI_API_KEY` |

**Pasos para activar (una sola vez, gratis):**
1. **OpenRouter**: https://openrouter.ai/keys → crear cuenta (Google/GitHub) → "Create Key"
   → guardar la key.
2. **Gemini**: https://aistudio.google.com/apikey → cuenta Google → "Create API key".
3. Poner la key en OpenCode: `/connect` → elegir `openrouter` (o `google`) → pegar la key.
   (Alternativa: variable de entorno `OPENROUTER_API_KEY` / `GEMINI_API_KEY` — el config
   ya las referencia con `{env:VAR}`.)
4. Verificar: `/models` debe listar `openrouter/<modelo-openrouter>:free` y `google/<modelo>`.

**Errores detectados y corregidos (2026-10-30):**
- Los primeros modelos configurados (`deepseek/deepseek-chat-v3.1:free`, `qwen3-coder:free`,
  `glm-4.6:free`, `kimi-k2:free`, `mistral-small-3.2-24b:free`) **YA NO EXISTEN** en el catálogo
  OpenRouter actual (83 modelos con IDs nuevos como `deepseek/deepseek-v4.1-flash-1017`,
  `qwen/qwen3.8-27b`, `z-ai/glm-5.3-prime`). → Error "model not found".
- Google: `gemini-2.5-flash` / `gemini-2.5-pro` NO existen en el catálogo actual (ahora: gemini-4-argon,
  gemini-3.8-flash, gemma-4-26b-a4b-it). → Error "Model unavailable".
- OpenRouter: se corrigió usando el **runtime nativo** `@opencode/ai/providers/openrouter` (docs V2:
  "OpenRouter uses its native runtime and catalog"), NO openai-compatible con baseURL custom.
- Estado actual del config: `opencode.json` → openrouter (native + env) / google (native + env + modelos
  vigentes). JSON validado (node JSON.parse OK).

**Límites free tier (medidos por fuentes oficiales 2026):** OpenRouter 20 RPM; Gemini
15 RPM — suficiente para un agente de código (la rotación con `/models` distribuye el uso).

### Otras fuentes gratis (sin configurar aún — reserva futura)

- **Mistral La Plateforme** (free tier, console.mistral.ai) — modelos Mistral/Codestral gratis.
- **Cerebras** (cloud.cerebras.com) — inferencia ultrarrápida con free tier.
- **NVIDIA NIM** (build.nvidia.com) — 1000+ modelos gratis con rate limit.
- **Cloudflare Workers AI** (10k tokens/día gratis, workers.cloudflare.com).
- **HuggingFace Inference Providers** (free tier con modelo free del hub).

### Modelos free del provider `opencode` (medidos vía API de OpenCode)

El provider `opencode` tiene 7 modelos activos GRATIS (verificado con la API de modelos):

| Modelo ID | Nombre | Ventana | Rol sugerido |
|---|---|---|---|
| `opencode/mimo-v2.6-flash-free` | MiMo-V2.6-Flash Free | 9 rotables | Principal (coding rápido) |
| `opencode/deepseek-v4.1-flash-free` | DeepSeek V4.1 Flash Free | 8 rotables | Alternativa 1 (razonamiento) |
| `opencode/glm-5.3-flash-free` | GLM-5.3-Flash Free | 8 rotables | Alternativa 2 |
| `opencode/flint-40b-free` | Flint 40B Free | 8 rotables | Alternativa 3 |
| `opencode/beam-free` | Beam Free | 8 rotables | Alternativa 4 |
| `opencode/nemotron-3.5-super-vl-free` | Nemotron 3.5 Super VL Free | 8 rotables | Alternativa 5 (con visión) |
| `opencode/big-pickle` | Big Pickle | 8 rotables | Alternativa 6 (backup) |

**Protocolo de rotación (si el modelo actual llega a su límite):**
1. No perder el hilo: el contexto vive en disco (`BITACORA_VIVA.md`, `PROGRESO.md`,
   `REGLAS.md`) y se carga solo en toda sesión nueva gracias a `opencode.json`
   (campo `instructions`) — el modelo entrante arranca con las reglas y la bitácora.
2. Ejecutar `/models` en OpenCode y elegir el siguiente de la lista (p. ej. deepseek-v4.1-flash-free).
3. Continuar desde lo que indique `BITACORA_VIVA.md` (última entrada con fecha).
4. Retomar sesiones previas: `/sessions` o `Ctrl+X` luego `L` (recientes).

**Nota honesta:** OpenCode no tiene cambio automático de modelo al agotar cuota (las docs
V2 no definen fallback automático). La rotación es un clic (`/models`) y la continuidad
está garantizada por la bitácora, no por el modelo. Esto cumple el objetivo práctico:
el AGENTE (el proyecto + sus registros + cualquier modelo) sigue evolucionando sin pausa.

### Protocolo de rotación ampliado (múltiples fuentes, no pocos modelos)

Con los providers nuevos (`openrouter`, `google`) + el provider `opencode` (7 gratis) +
Groq, el abanico pasa a ~30+ modelos rotables gratis:

1. **Quedan activos** (esperando keys del usuario): OpenRouter (20 `:free`), Gemini (free
   tier), Mistral, Cerebras, NVIDIA NIM, HF Inference → ~30 modelos.
2. **Rotación simple**: `/models` → elegir siguiente fuente/modelo.
3. **Si la fuente expira**: saltar a otra del mismo provider o al `opencode` free.
4. **Contexto en cualquier modelo**: compaction `auto` (OpenCode) + instrucciones con
   bitácoras (`opencode.json` → `instructions`) → el modelo entrante NO pierde el hilo.

## 2. Ollama local — ÚLTIMO RECURSO (solo sin internet)

Medido en esta PC (2026-10-30 y 2026-11-01):
- Instalado: `qwen3.5:4b` (3.3 GB), `gemma4:12b` (8 GB) y `gemma4:26b` (18 GB) en puerto 11434.
- RAM total de la PC: 7.84 GB. **gemma4:26b es imposible** (18 GB > RAM total).
  **gemma4:12b saturaría** la RAM y forzaría swap continuo → PC inutilizable.

### Modelo optimizado `coder-rapido` (creado 2026-11-01, verificado)
- Modelfile: `fractal-film/scripts/Modelfile-coder-rapido` → `ollama create coder-rapido -f <archivo>`
- Base `qwen3.5:4b` (Q4_K_M, 4.2 B) + `num_ctx 4096` + `num_thread 10` + `temperature 0.2`.
- Hardware medido (2026-11-01): CPU **i5-14400F = 10 núcleos físicos / 16 lógicos**,
  RAM 7.84 GB, disco **SSD** 240 GB (`HS-SSD-WAVE`).

### Rendimiento REAL medido (nada inventado — 2026-11-01, scripts/medir-ollama.py)
| Métrica | Prompt corto | Respuesta de código larga |
|---|---|---|
| Generación pura | **10.2 tok/s** | **5.4 tok/s** |
| Prompt (eval) | 256 tok/s | 302 tok/s |
| Wall-clock/respuesta | 3.0 s | 139 s |

- **A/B de hilos verificado** (`scripts/ab-ollama.py`): `num_thread 10` = `num_thread 16`
  (5.44 vs 5.43 tok/s → idéntico). **10 (físicos) ya es óptimo**; los hilos lógicos no aportan.
- ~5 tok/s es **límite de hardware** (CPU sin GPU dedicada), no de configuración.
- **Lección de RAM:** un modelo de 3.3 GB deja 0.74 GB libres si queda residente
  (`keep_alive=-1`) → va a disco. Liberar con `ollama stop coder-rapido` (recuperó 3.6 GB).
  Nunca cargar `gemma4:12b` (8 GB) con OpenCode + Edge abiertos.
- **`thinking` de qwen3.5 activo por defecto**: desactivar con `"think": false` en la API
  o infla enormemente el tiempo de respuesta.
- Conclusión: NO usar Ollama como plan principal (violaría REGLAS regla 3: aliviar la PC).
  Solo si no hay internet. Es un **fallback verificado**, no un reemplazo de la nube gratis
  (30+ modelos rotables le dan 10-50x más velocidad).

## 3. Configuración ya implementada (no repetir)

- `opencode.json` en la raíz del proyecto (`C:\Users\Usuario\Documents\Proyecto predeterminado\`):
  modelo por defecto `opencode/mimo-v2.6-flash-free` + `instructions` que cargan
  REGLAS.md, BITACORA_CRITICA.md y BITACORA_VIVA.md en TODA sesión (cualquier modelo).
  → Soluciona el problema del usuario de "perder el hilo al cambiar de modelo/cuenta".
- `fractal-film/BITACORA_VIVA.md`: registro perpetuo (regla 7 de REGLAS.md).
- `fractal-film/scripts/registrar.ps1`: helper de registro con fecha automática.

---

## 4. RAMIFICACIÓN GRATUITA 2026-12-03 (delegación de tokens a subagentes)

> Objetivo: que los SUBAGENTES trabajen con modelos gratis y el coordinador solo
> verifique. Todo verificado HOY (2026-12-03) contra `https://openrouter.ai/api/v1/models`
> (catálogo real, no inventado) y docs oficiales de límites.

### 4.1 OpenRouter `:free` — 12 modelos EXISTENTES hoy (IDs exactos, verificados vía API)

| Modelo ID (exacto) | Contexto | Modalidad | Caso de uso delegable |
|---|---|---|---|
| `nvidia/nemotron-3.5-super-vl:free` | 1M | texto+imagen+video | **Auditoría con VISIÓN**: capturas mockups, screenshots YouTube/Studio, PNG evidencia |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | 1M | texto | **Razonamiento profundo**: OC-03 gate legal, análisis arbitraje triangular P2P RD |
| `nvidia/nemotron-3.5-lightning:free` | 1M | texto | Informes largos rápidos (3B act — muy barato en rate limit) |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | 256k | texto+audio+imagen+video | Multimodal: transcripción+visión, razonamiento corto |
| `baidu/ernie-5.5-flash-preview:free` | 1M (1.02M) | texto | Generación de informes largos / research |
| `google/gemma-4-26b-a4b-it:free` | 262k | imagen+texto+video | **Ya referenciado en config** — revisión de mockups/miniaturas |
| `google/gemma-4-31b-it:free` | 262k | imagen+texto+video | Código + visión (30.7B dense) |
| `particle-ai/particle-1:free` | 1M | texto+imagen | **Agentic coding** (post-train DeepSeek V4.1) — arreglar scripts |
| `recursive/flint-v1.1:free` | 262k | texto | Coding (2.5B act de 39.8B) |
| `~recursive/flint-latest:free` | 262k | texto | Alias siempre-última versión Flint |
| `scaledown/toolcall:free` | 1M | texto | **Tool-calling restringido** — scraping/automatización con herramientas |
| `liquid/lfm-3-1.7b:free` | 262k | texto | Micro-tareas (clasificación, extracción JSON) |

**Límites OpenRouter `:free` (docs oficiales 2026):** 20 req/min y **50 req/día**
(1,000/día solo tras comprar ≥$10 de créditos — NO aplica: regla 1 = gratis →
planificar con **50 llamadas/día** entre TODOS los subagentes).

⚠️ **IDs obsoletos NO usar** (ya no existen, causan "model not found"):
`deepseek/deepseek-chat-v3-0324:free`, `qwen/qwen3-235b-a22b:free`,
`google/gemini-2.5-flash-exp:free`, `meta-llama/llama-3.3-70b-instruct:free`,
`mistralai/mistral-small-3.1-24b:free`.

### 4.2 Providers con free tier verificado (NO abiertos aún — parche propuesto)

| Provider | Free tier verificado | Requiere | Para qué delegar |
|---|---|---|---|
| **NVIDIA NIM** (build.nvidia.com) | 40 RPM + 1,000 créditos, 100+ modelos $0 | Cuenta gratis + API key (`nvapi-`) | Nemotron 3.5 SUPER VL 120B (`nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b`) — visión SIN consumir cupo OpenRouter |
| **Google AI Studio** | ~10-15 RPM, ~1,500 RPD (2026); Gemini 3.8/3.6 Flash y Gemma 4 gratis | `GEMINI_API_KEY` (YA en .env) | Informes largos + visión (provider `google` YA existe en config) |
| **Groq** | 30 RPM, 1,000 req/día, 8K TPM, **200K TPD por modelo** (30-nov-2026) | `GROQ_API_KEY` (opcional) | `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, `openai/gpt-oss-20b` — código rápido |
| **opencode (nativo)** | 7 modelos free rotativos | ya integrado | `opencode/nemotron-3.5-super-vl-free`, `deepseek-v4.1-flash-free`, etc. — SIN API key |
| **Ollama local** | ilimitado, $0 | ya integrado | Último recurso sin internet (ver sección 2) |

### 4.3 Estado de integración en `opencode.json` y `scripts/llm-router.py` (actualizado 2026-12-03)

- ✅ `opencode.json` actualizado con los 12 modelos `:free` en `openrouter` (incluyendo `particle-ai/particle-1:free`, post-train de DeepSeek V4.1), provider `groq` (200K TPD por modelo), provider `nvidia` (NIM 40 RPM), `google` completado (`gemini-3.6-flash` + `gemini-3.8-flash` + `gemma-4-26b-a4b-it`), y provider `llm-router` apuntando a `http://localhost:1100/v1`.
- ✅ `opencode/mimo-v2.6-flash-free` (modelo por defecto en `opencode.json`) y `opencode/deepseek-v4.1-flash-free` siguen disponibles vía el provider nativo `opencode` (sin API key extra).
- ✅ `scripts/llm-router.py` ampliado con rotación multi-modelo por provider y failover `kaggle → groq → openrouter → nvidia → gemini → colab → omniroute → ollama` (verificado con `scripts/test_llm_router.py`: 4/4 PASS).
- ⚠️ **Nota importante sobre límites reales:** OpenRouter `:free` mantiene un tope de plataforma de **20 RPM y 50 req/día** (sin créditos comprados). Ninguna configuración local puede hacer que OpenRouter sea ilimitado por sí solo; la continuidad en paralelo a costo `$0` se logra repartiendo carga entre múltiples providers (`opencode`, `google`, `openrouter`, `groq`, `nvidia`, `kaggle`, `ollama`) y cargando las API keys gratuitas faltantes en `.env` (`OPENROUTER_API_KEY`, `GROQ_API_KEY`, `NVIDIA_API_KEY`).
