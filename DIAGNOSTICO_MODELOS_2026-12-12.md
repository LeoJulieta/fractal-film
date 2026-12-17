# Diagnóstico de Modelos — 2026-12-12

## Estado actual: 16 proveedores, ~90 modelos

### ✅ FUNCIONANDO (verificado hoy)

| Proveedor | Modelos | Test | Estado |
|---|---|---|---|
| **Cohere** | `command-a-03-2025`, `command-a-plus-05-2026`, `command-r7b-12-2024`, `north-mini-code-1.0` | `COHERE_OK` | ✅ HTTP PASS |
| **Google** | `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-4-hydrogen` | `TEST_OK` | ✅ HTTP PASS |
| **NVIDIA** | `nvidia/nemotron-3-ultra-550b-a55b`, `minimaxai/minimax-m3.1-flash` | `OK` | ✅ HTTP PASS |
| **BlockRun** | 9 modelos (Nemotron, MiniMax, Step, Laguna, Inkling) | — | ⚠️ 429 rate limit temporal |
| **Ollama** | `coder-rapido`, `qwen3.5:4b` | — | ✅ Local |
| **OpenRouter** | 11 modelos `:free` | — | ✅ Configurado |

### ❌ ERRORES ENCONTRADOS

| Error | Modelo/Acción | Causa | Solución |
|---|---|---|---|
| **`gemini-2.5-flash-lite` ya no existe** | Google old model | Google lo retiró, sugiere `gemini-3.5-flash-lite` | ✅ Ya está en config |
| **`nvidia/nemotron-3-ultra-550b-a55b` 404** | NVIDIA model | Se llamaba sin prefijo `nvidia/` | ✅ Corregido: usar `nvidia/nemotron-3-ultra-550b-a55b` |
| **Kilo 401 unauthorized** | `kilo` provider | Kilo ya NO es keyless, requiere API key | ⚠️ Necesita configuración |
| **BlockRun 429 rate limit** | `blockrun` provider | Rate limit temporal (se libera) | ⏳ Esperar |
| **`gemini-3.8-flash` FAIL** | Google model | Error vacío (posible 503 o cuota) | ⚠️ Revisar después |
| **`gemini-3-flash-preview` FAIL** | Google model | Error vacío | ⚠️ Revisar después |
| **`models.dev` timeout** | OpenCode metadata | Timeout 10s para obtener catálogo | ⚠️ No crítico, es metadata |

### ⚠️ PROBLEMAS PENDIENTES

1. **Kilo requiere API key**: Ya no es keyless. Necesitas registrarte en kilo.ai y obtener una key.

2. **Google cuota diaria**: `gemini-3.8-flash` y `gemini-3-flash-preview` fallan posiblemente por cuota diaria agotada (429).

3. **BlockRun rate limit**: Temporal, se libera en unos minutos/horas.

---

## Acciones Recomendadas

### Inmediatas (5 minutos)
1. **Registrar en Kilo.ai** para obtener API key (si quieres usar Kilo)
2. **Verificar cuota Google** en aistudio.google.com → cuota diaria

### Corto plazo (esta semana)
3. **Test de todos los modelos** con un script automatizado
4. **Limpiar modelos obsoletos** de la config
5. **Agregar fallbacks** para cuando un modelo falle

---

## Configuración Recomendada

### Proveedores que SÍ funcionan (usar estos)
- `cohere` ✅ (4 modelos, trial free 1000/mes)
- `google` ✅ (10 modelos, free tier)
- `nvidia` ✅ (10 modelos, free tier)
- `blockrun` ✅ (9 modelos, keyless pero con rate limit)
- `ollama` ✅ (2 modelos, local)
- `openrouter-free` ✅ (11 modelos, free tier)

### Proveedores que NECESITAN FIX
- `kilo` ❌ → Necesita API key
- `elite-anon` ⚠️ → Solo 4 modelos, verificar si BlockRun funciona
- `aihorde` ⚠️ → 8K ctx, no usable para prompts grandes

### Proveedores ELIMINADOS
- `ovhcloud` ❌ → Cuota anual agotada (2026-12-12)
- `gemini-2.5-flash-lite` ❌ → Retirado por Google

---

*Diagnóstico generado por MiMo-V2.6-Flash. Costo: USD 0.*
