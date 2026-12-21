# Estado de modelos (sin borrar evidencia)

Generado: 2026-12-21T12:50:16

## ACTIVE (10)

| Modelo | Registros | Ultimo ts | Motivo |
|---|---|---|---|
| cohere/command-a-03-2025 | 2 | 2026-12-21 | latencia 938.7ms |
| cohere/north-mini-code-1.0 | 1 | 2026-12-21 | latencia 790.0ms |
| groq/qwen/qwen3.8-27b | 5 | 2026-12-21 | latencia 861.7ms |
| kilo/nvidia/nemotron-3.5-lightning:free | 1 | 2026-12-21 | latencia 831.6ms |
| kilo/nvidia/nemotron-3.5-super-vl:free | 2 | 2026-12-21 | latencia 1497.6ms |
| nim/poolside/laguna-xs-2.1 | 2 | 2026-12-21 | latencia 24375.4ms |
| nim/qwen/qwen4-35b-a3b | 3 | 2026-12-21 | latencia 30652.7ms |
| openrouter/nvidia/nemotron-3.5-super-vl:free | 1 | 2026-12-21 | latencia 1397.1ms |
| openrouter/openai/gpt-oss-120b | 4 | 2026-12-21 | latencia 780.5ms |
| router | 2 | 2026-12-21 | latencia 1070.7ms |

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

## UNTESTED (1)

| Modelo | Registros | Ultimo ts | Motivo |
|---|---|---|---|
| openrouter/google/gemma-4-31b-it:free | 1 | 2026-12-18 | cuota upstream 429 |
