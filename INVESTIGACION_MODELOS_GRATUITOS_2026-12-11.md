# Investigación de Modelos Gratuitos — 2026-12-11

## Resumen ejecutivo

Se investigaron **42+ proveedores** de LLM con tier gratuito. Resultado:
- **3 nuevos modelos Google** agregados a la config (verificados por HTTP)
- **1 modelo eliminado** (gemini-4-argon, 404 retirado)
- **0 nuevos endpoints keyless** encontrados (BlockRun/Kilo/OVH/AI Horde siguen siendo los únicos)
- **7 proveedores gratuitos** identificados que requieren registro sin tarjeta

---

## Modelos agregados hoy (verificados por HTTP)

| Modelo | Proveedor | Test | Estado |
|---|---|---|---|
| `gemini-4-hydrogen` | Google | `GEMINI_HYDROGEN_OK` | ✅ PASS |
| `gemini-3.1-flash-lite` | Google | `GEMINI_HYDROGEN_OK` | ✅ PASS |
| `gemini-3-flash-preview` | Google | `GEM` (respondió) | ✅ PASS |

## Modelo eliminado

| Modelo | Razón |
|---|---|
| `gemini-4-argon` | 404 — retirado por Google (desde 15-dic-2026) |

---

## Proveedores gratuitos SIN registro (keyless) — completos

Los únicos 4 que existen en dic-2026:

| Proveedor | Endpoint | Límites | Modelos | Estado |
|---|---|---|---|---|
| **BlockRun** | `blockrun.ai/api/v1` | Sin límite público | 9 (Nemotron, MiniMax, Step, Laguna, Inkling) | ✅ Configurado |
| **Kilo Gateway** | `ai-gateway.kilo.ai/api/v1` | 200 req/h por IP | 7 (`:free`) | ✅ Configurado |
| **OVHcloud** | `oai.endpoints.kepler.ai.cloud.ovh.net/v1` | **2 req/min por modelo** | 18 (Qwen397B, DeepSeek, GPT-OSS, Llama33...) | ✅ Configurado |
| **AI Horde** | `oai.aihorde.net/v1` | Cola baja prioridad | 3 | ✅ Configurado (NO usable: 8K ctx) |

**Hallazgo:** No hay más endpoints anónimos. LLM7.io eliminado (20-nov-2026), VLM Run muerto, HuggingFace Spaces inestable.

---

## Proveedores gratuitos CON registro (sin tarjeta) — requieren acción del usuario

### Tier 1 — Recomendados (modelos fuertes + límites generosos)

| Proveedor | Modelos gratis | Límites | Registro | URL | Estado |
|---|---|---|---|---|---|
| **Cohere** | Command A, Command A+, Command R7B, North Mini Code | **1,000 calls/mes**, 20 RPM | Sin tarjeta | dashboard.cohere.com | ✅ **INTEGRADO 2026-12-12** |
| **Google AI Studio** | Gemini 4 Hydrogen, 3.8/3.6 Flash, 3.5/3.1 Flash-Lite | 200 RPM, 50K TPM, 10K RPD | Sin tarjeta (ya configurado) | aistudio.google.com | ✅ Configurado |
| **Cloudflare Workers AI** | Llama, Mistral, Gemma | $5/día en créditos | Sin tarjeta | dash.cloudflare.com | ⚠️ Token activo, 0 cuentas |

### Tier 2 — Buenos pero con límites más bajos

| Proveedor | Modelos gratis | Límites | Registro | URL | Estado |
|---|---|---|---|---|---|
| **SambaNova** | GLM-5.3, MiniMax, gpt-oss, gemma | 402 payment required | Sin tarjeta | cloud.sambanova.ai | ❌ No gratis |
| **Novita AI** | Varios open-weight | Cuota gratuita inicial | Sin tarjeta | novita.ai | Pendiente |
| **Z.AI (Zhipu)** | GLM-4.x | Cuota gratuita | Sin tarjeta | open.bigmodel.cn | Pendiente |
| **Requesty** | Multi-modelo | Free tier disponible | Sin tarjeta | requesty.ai | Pendiente |

### NO viables (confirmado hoy)

| Proveedor | Razón |
|---|---|
| Together AI | Requiere $5 mínimo |
| Fireworks AI | Sin crédito gratis, 10 RPM sin tarjeta |
| Cerebras | $5 trial pero requiere método de pago |
| Hyperbolic | 404 en endpoint público |
| GMI Cloud | DNS no resuelve (no es API pública) |
| 10 Fortytwo / BF16 / Kado | DNS no resuelve o 401 |

---

## Modelos gratis más fuertes dic-2026 (por escala)

| Modelo | Parámetros | Dónde gratis | ¿Ya lo tengo? |
|---|---|---|---|
| **Qwen3.5-397B** | 397B | OVHcloud (keyless) | ✅ `elite-anon/qwen397b` |
| **Nemotron 3 Ultra** | 550B | BlockRun (keyless) | ✅ `elite-anon/nemotron-ultra-550b` |
| **DeepSeek V4.1 Flash** | — | OVHcloud (keyless) | ✅ `elite-anon/deepseek-v41-flash` |
| **Gemini 4 Hydrogen** | — | Google AI Studio (free) | ✅ `google/gemini-4-hydrogen` |
| **GPT-OSS 120B** | 120B | OVHcloud (keyless) | ✅ `elite-anon/gptoss-120b` |
| **Llama 3.3 70B** | 70B | OVHcloud (keyless) | ✅ `elite-anon/llama33-70b` |
| **Command A+** | — | Cohere (trial, requiere registro) | ❌ Pendiente registro |

---

## Catálogo actual en OpenCode

| Proveedor | Modelos | Tipo |
|---|---|---|
| `ollama` | 2 | Local |
| `google` | **10** (+3 hoy) | API key |
| `openrouter-free` | 11 | API key |
| `groq` | 3 | API key |
| `nvidia` | 10 | API key |
| `llm-router` | 1 | Local |
| `omniroute` | 1 | Local |
| `youtube` | 1 | API key |
| `elite-google` | 2 | API key |
| `elite-nvidia` | 3 | API key |
| `elite-groq` | 1 | API key |
| `blockrun` | 9 | Keyless |
| `kilo` | 7 | Keyless |
| `ovhcloud` | 18 | Keyless |
| `aihorde` | 3 | Keyless |
| `elite-anon` | 8 | Keyless |
| **TOTAL** | **~100 modelos** | **16 proveedores** |

---

## Siguiente paso recomendado

1. **Registrar en Cohere** (dashboard.cohere.com) → pegar trial key en `fractal-film/.keys/cohere.key` → yo agrego Command A+ y Command R+
2. **Registrar en Cloudflare** (dash.cloudflare.com) → Workers AI free tier → Llama/Mistral/Gemma
3. **Probar `elite-anon/qwen397b`** cuando OVH rate limit se libere (2 min)

---

*Investigación realizada por MiMo-V2.6-Flash usando OpenCode. Costo: USD 0.*
*Fuentes: ai.google.dev, docs.cohere.com, freellmapi.co, llmlatency.dev, pricepertoken.com, docs.fireworks.ai — todas verificadas 2026-12-11.*
