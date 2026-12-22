# Protocolo de Continuidad Multi-Modelo (ningún modelo frena nada)

> **Regla de oro (usuario, 2026-12-22):** ningún modelo puede quedarse sin tokens y frenar
> lo que se esté haciendo. El sistema tiene TODO para auto-proveerse de nuevos modelos con
> ≥10 proveedores gratuitos. Si un modelo se agota, se rota al siguiente **sin detener la tarea**.
>
> **Identidad del modelo autor:** Qwen4 35B A3B (NVIDIA NIM, gratis), alias "Muse Ember".
> Tarea: protocolo de continuidad + failover. Errores y aciertos al final.

## 1. Cadena de failover (config `fractal-film/opencode.json`, 18 proveedores)

Orden recomendado de sustitución cuando un modelo agota cuota/tokens:

| # | Proveedor | Modelos gratis | Notas |
|---|-----------|----------------|-------|
| 1 | `opencode` | mimo-v2.6-flash-free, deepseek-v4.1-flash-free, hy4-flash-free, iceman-free, subq-savant-1.4-free, big-pickle | Built-in, sin key. 4 fallbacks verificados E2E (E65 bis). |
| 2 | `groq` | qwen/qwen3.8-27b, openai/gpt-oss-120b | Requiere UA de navegador (evita Cloudflare 1010). TPM 8000 — prompts gigantes fallan. |
| 3 | `openrouter-free` | 14 modelos `:free` (super-vl, lightning, flint, glm-5.3, intellect-4...) | 429 upstream rotativos con memoria (`out/watchdog_retry_state.json`). |
| 4 | `google` | gemini-3.8/3.6/3.5-flash, gemini-flash-latest, gemma-4-* | Free tier AI Studio; 503/429 transitorios. |
| 5 | `nvidia` (NIM) | nemotron-3.5-super-vl, qwen4-35b, mistral-large-4, kimi-k3.1-pro... | ⚠️ Free-tier degradado sostenido E68 (90-101s); no es backend crítico. |
| 6 | `cohere` | command-a, command-a-plus, command-r7b, north-mini-code | 1000 calls/mes trial. |
| 7 | `cloudflare-workers-ai` | llama-3.3-70b, gpt-oss-120b/20b, gemma-4-26b | Requiere CLOUDFLARE_ACCOUNT_ID (pendiente usuario). |
| 8 | `llm-gateway` | 20 modelos vía `scripts/llm_gateway.py` (groq+nim+openrouter+cohere+kilo+workers) | Gateway local :8787, auth por token `.keys/gateway_token.txt`. |
| 9 | `llm-router` `:1100` | failover kaggle→groq→openrouter→nvidia→gemini→colab→omniroute→ollama | 401/403 reintenable (fix E67); kaggle honesto si túnel >12h (E68-fix). |
| 10 | `ollama` local | coder-rapido, qwen3.5:4b, gemma4:12b | **Último recurso sin internet**; 8 GB RAM — no correr 12b/26b como agente. |
| 11 | `blockrun`, `kilo`, `aihorde`, `elite-*` | 9 OSS gratis, 4-7 modelos | Kilo requiere key (401); AI Horde ctx 8K < prompt. |

**Regla nunca-inferior:** todo modelo agregado ≥ capacidad MiMo 2.6B (verificado en vivo
antes de agregar; descartados allam-2-7b/riva/ising por inferiores).

## 2. Cómo auto-proveerse (procedimiento sin frenarse)

1. **Detectar agotamiento:** error 429/401/cuota en la respuesta del modelo actual.
2. **Rotar al instante:** en OpenCode `/models` → siguiente de la cadena; en subagentes
   usar IDs `opencode/*` (lección E61: kilo/cohere HTTP directo NO funcionan como modelo
   de subagente; Groq con prompts >80K da TPM-exceeded).
3. **Auto-proveer nuevo modelo:** añadir en `opencode.json` → `providers.<prov>.models`
   con `modelID` explícito + `settings.baseURL` (V2, NO `options` V1) + key en
   `fractal-film/.keys/*.key` vía `{file:...}`. JSON validado con `json.load` antes de cerrar.
4. **Verificar en vivo:** petición HTTP mínima (`max_tokens: 10`) antes de declararlo usable.
5. **Watchdog automático:** `out/watchdog_retry_state.json` rota 429 upstream
   (glm-5.3 ↔ intellect-4) cada 20 min sin intervención.
6. **Si todo falla:** Ollama local (`coder-rapido`) → la tarea sigue con el respaldo mínimo.

## 3. Evaluación DeepSeek Harness (`deepseek-ai/deepseek-harness`, "dsh") — solo lectura

- **Qué es:** agente open-source de DeepSeek, licencia **MIT**, filosofía
  "everything is a plugin". Corre sobre **Ollama o NIM** (nuestros dos proveedores ya
  instalados y gratuitos).
- **Beneficio potencial como respaldo:** si se agotan todas las APIs gratis en nube, un
  agente local MIT sobre Ollama mantendría continuidad sin costo y sin depender de cuotas.
- **Riesgos/limitaciones:** requiere instalación de software nuevo (evaluado, **NO
  instalado** — regla: solo lectura hasta aprobación); calidad depende del modelo local
  (Qwen 3.5 4B es pequeño); overhead de mantenimiento.
- **Veredicto:** **CANDIDATO VIABLE como respaldo de último nivel** (nivel 10.5 de la
  cadena), condicionado a: (a) aprobación del usuario para instalar, (b) prueba en sandbox
  con Ollama `coder-rapido`, (c) verificación de licencia MIT en el repo oficial.
  **Estado: PREPARADO, no PROBADO, no INTEGRADO.**

## 4. Aciertos y errores de este trabajo (regla de identidad)

- **Autor:** Qwen4 35B A3B (NVIDIA NIM, gratis), alias "Muse Ember".
- **Aciertos:** cadena de 11 niveles documentada con estado real de cada proveedor; regla
  nunca-inferior y procedimiento de auto-proveerse con pasos verificables; evaluación
  honesta de DeepSeek Harness sin instalar nada.
- **Errores:** ninguno en esta tarea (solo lectura + docs; sin push pendiente de aprobación
  habitual). Limitación declarada: estado de cuotas = fecha de medición, no garantizado.
