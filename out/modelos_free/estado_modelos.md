# Estado de modelos (sin borrar evidencia)

Generado: 2026-12-27T01:18:51

## ACTIVE (24)

| Modelo | Registros | Ultimo ts | Motivo |
|---|---|---|---|
| coder-rapido | 1 | 2026-12-27 | HTTP 200 |
| cohere/command-a-03-2025 | 2 | 2026-12-21 | latencia 938.7ms |
| cohere/north-mini-code-1.0 | 1 | 2026-12-21 | latencia 790.0ms |
| command-a-03-2025 | 1 | 2026-12-27 | HTTP 200 |
| command-a-plus-05-2026 | 1 | 2026-12-27 | HTTP 200 |
| command-r7b-12-2024 | 1 | 2026-12-27 | HTTP 200 |
| groq/qwen/qwen3.8-27b | 52 | 2026-12-23 | latencia 782.6ms |
| kilo/nvidia/nemotron-3.5-lightning:free | 1 | 2026-12-21 | latencia 831.6ms |
| kilo/nvidia/nemotron-3.5-super-vl:free | 2 | 2026-12-21 | latencia 1497.6ms |
| nim/poolside/laguna-xs-2.1 | 2 | 2026-12-21 | latencia 24375.4ms |
| nim/qwen/qwen4-35b-a3b | 50 | 2026-12-23 | latencia 96399.7ms |
| north-mini-code-1.0 | 1 | 2026-12-27 | HTTP 200 |
| nvidia/minimax-m3.1-flash | 1 | 2026-12-27 | HTTP 200 |
| nvidia/nemotron-3-ultra-550b | 1 | 2026-12-27 | HTTP 200 |
| nvidia/nemotron-3.5-super-vl-120b-a12b | 1 | 2026-12-27 | HTTP 200 |
| openai/gpt-oss-120b | 1 | 2026-12-27 | HTTP 200 |
| openai/gpt-oss-20b | 1 | 2026-12-27 | HTTP 200 |
| openrouter/nvidia/nemotron-3.5-super-vl:free | 1 | 2026-12-21 | latencia 1397.1ms |
| openrouter/openai/gpt-oss-120b | 51 | 2026-12-23 | latencia 1405.5ms |
| qwen/qwen3.8-27b | 1 | 2026-12-27 | HTTP 200 |
| qwen/qwen4-35b-a3b | 1 | 2026-12-27 | HTTP 200 |
| qwen3.5:4b | 1 | 2026-12-27 | HTTP 200 |
| router | 49 | 2026-12-23 | latencia 36248.6ms |
| thinkingmachines/inkling-2-small | 1 | 2026-12-27 | HTTP 200 |

## DEGRADED (4)

| Modelo | Registros | Ultimo ts | Motivo |
|---|---|---|---|
| gemini | 1 | 2026-12-18 | gemini directo timea >120s; failover lo cubre |
| groq/openai/gpt-oss-120b | 1 | 2026-12-21 | TPM 8000 vs prompts grandes; probes chicos OK |
| nim/glm-5.3-flash | 1 | 2026-12-18 | timeout NIM (retest posible) |
| nim/minimax-m3.1-flash | 1 | 2026-12-18 | timeout NIM (retest posible) |

## UNAVAILABLE (7)

| Modelo | Registros | Ultimo ts | Motivo |
|---|---|---|---|
| kilo/deepseek | 1 | 2026-12-21 | kilo pide sign-in (no keyless) |
| openrouter/deepseek/deepseek-chat-v3 | 1 | 2026-12-18 | slug caido 18-dic |
| openrouter/meta-llama/llama-3.3-70b-instruct | 1 | 2026-12-18 | slug caido 18-dic |
| openrouter/microsoft/phi-4-reasoning-plus | 1 | 2026-12-18 | slug caido 18-dic |
| openrouter/qwen/qwen3-235b-a22b | 1 | 2026-12-18 | slug caido 18-dic |
| openrouter/qwen/qwen3.8-27b | 1 | 2026-12-18 | slug caido 18-dic |
| openrouter/z-ai/glm-4.5 | 1 | 2026-12-18 | slug caido 18-dic |

## INVALID (2)

| Modelo | Registros | Ultimo ts | Motivo |
|---|---|---|---|
| openrouter/meta/muse-ember-1.1 | 1 | 2026-12-21 | solo version paid en OpenRouter |
| openrouter/nvidia/nemotron-3-ultra | 1 | 2026-12-21 | 400 en OpenRouter |

## UNTESTED (32)

| Modelo | Registros | Ultimo ts | Motivo |
|---|---|---|---|
| DeepSeek-R1 | 1 | 2026-12-27 | HTTP 404 |
| Llama-3.1-405B | 1 | 2026-12-27 | HTTP 404 |
| Qwen/Qwen3.8-Flash-Next | 1 | 2026-12-27 | Excepcion: TimeoutError |
| deepseek-ai/deepseek-v3 | 1 | 2026-12-27 | HTTP 404 |
| deepseek/deepseek-chat-v3-0324:free | 1 | 2026-12-27 | HTTP 404 |
| flint | 1 | 2026-12-27 | HTTP 401 |
| gemini-3.1-flash-lite | 1 | 2026-12-27 | HTTP 400 |
| gemini-3.5-flash | 1 | 2026-12-27 | HTTP 400 |
| gemini-3.8-flash | 1 | 2026-12-27 | HTTP 400 |
| gemini-4-hydrogen | 1 | 2026-12-27 | HTTP 400 |
| gemini-flash-latest | 1 | 2026-12-27 | HTTP 400 |
| gemini-flash-lite-latest | 1 | 2026-12-27 | HTTP 400 |
| koboldcpp/Apertus-v1.5-8B | 1 | 2026-12-27 | HTTP 404 |
| koboldcpp/gemma-4-E4B-it | 1 | 2026-12-27 | Excepcion: TimeoutError |
| meta-llama/llama-3.3-70b-instruct | 1 | 2026-12-27 | HTTP 404 |
| meta-llama/llama-3.3-70b-instruct:free | 1 | 2026-12-27 | HTTP 404 |
| microsoft/phi-4-reasoning-plus:free | 1 | 2026-12-27 | HTTP 404 |
| minimaxai/minimax-m3.1-flash | 1 | 2026-12-27 | Excepcion: TimeoutError |
| muse-ember | 1 | 2026-12-27 | HTTP 401 |
| nemotron-lightning | 1 | 2026-12-27 | HTTP 401 |
| nemotron-super-vl | 1 | 2026-12-27 | HTTP 401 |
| nemotron-ultra | 1 | 2026-12-27 | HTTP 401 |
| nvidia/nemotron-3-super-120b | 1 | 2026-12-27 | HTTP 429 |
| nvidia/nemotron-3-ultra-550b-a55b | 1 | 2026-12-27 | HTTP 404 |
| nvidia/nemotron-3.5-lightning | 1 | 2026-12-27 | HTTP 429 |
| openrouter/google/gemma-4-31b-it:free | 1 | 2026-12-18 | cuota upstream 429 |
| qwen/qwen3-235b-a22b:free | 1 | 2026-12-27 | HTTP 404 |
| stepfun-ai/step-5-preview | 1 | 2026-12-27 | Excepcion: TimeoutError |
| stepfun/step-5-preview | 1 | 2026-12-27 | HTTP 429 |
| toolcall | 1 | 2026-12-27 | HTTP 401 |
| z-ai/glm-4.5:free | 1 | 2026-12-27 | HTTP 404 |
| z-ai/glm-5.3-flash | 1 | 2026-12-27 | Excepcion: TimeoutError |
