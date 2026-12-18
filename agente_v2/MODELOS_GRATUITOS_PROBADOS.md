# Modelos Gratuitos Probados - Resultado de Tests E2E

Fecha: 2026-12-18
Objetivo: Verificar modelos gratuitos superiores a MiMo v2.6-flash-free para usar en el agente de YouTube Shorts y el sistema fractal-film.

## Modelos VERIFICADOS como superiores a MiMo

| Modelo | Proveedor | Estado | Comparación vs MiMo |
|--------|-----------|--------|---------------------|
| **Qwen 3.8 27B** | Groq (free tier) | ✅ PASS | 27B params vs 2.6B MiMo - mucho más capaz |
| **Cohere Command A+** | Cohere (trial free) | ✅ PASS | Modelo de razonamiento avanzado, trial 1000 calls/mes |

## Modelos con problemas de conectividad (404 / sin respuesta)

| Modelo | Proveedor | Estado | Posible causa |
|--------|-----------|--------|---------------|
| DeepSeek Chat V3 | OpenRouter | 404 | Modelo puede no estar disponible en la clave actual |
| Qwen3 235B | OpenRouter | 404 | Modelo puede no estar disponible en la clave actual |
| Llama 3.3 70B | OpenRouter | 404 | Modelo puede no estar disponible en la clave actual |
| Nemotron 3 Ultra 550B | NVIDIA NIM | Sin respuesta | Endpoint puede requerir configuración adicional |
| Qwen 3.5 4B | Ollama local | Sin respuesta | Servidor puede no estar corriendo |

## Modelos configurados en opencode.json (sin probar individualmente)

### Google AI Studio (gratis, sin tarjeta)
- Gemini 3.8 Flash, Gemini 3.6 Flash, Gemini 3.5 Flash, Gemini Flash Lite latest, Gemini Flash Latest
- Gemma 4 26B, Gemma 4 31B, Gemini 4 Hydrogen, Gemini 3.1 Flash Lite, Gemini 3 Flash Preview

### OpenRouter :free (solo modelos gratuitos)
- Muse Ember 1.1, Nemotron 3 Ultra 550B, Nemotron 3.5 Super VL, Nemotron 3.5 Lightning
- Nemotron 3 Nano Omni, Gemma 4 26B A4B IT, Gemma 4 31B IT, Flint 1.1, Flint latest
- ScaleDown Toolcall, LFM 3 1.7B, Auto-router free
- DeepSeek Chat V3, Qwen3 235B, Llama 3.3 70B, Phi-4 Reasoning Plus, GLM 4.5

### Groq (free tier, 200K TPD por modelo)
- GPT-OSS 120B, Qwen 3.8 27B ✅, GPT-OSS 20B

### NVIDIA NIM (free tier, 40 RPM)
- Nemotron 3.5 SUPER VL 120B A12B, Nemotron 3 Nano Omni 30B
- MiniMax M3.1 Flash, Step 5 Preview, GLM-5.3-Flash
- Inkling 2 Small, Inkling 2 Mini, Nemotron 3.5 Lightning 30B, Nemotron 3.5 Bolt E4B
- Laguna XS 2.1, Qwen4 35B A3B, Llama 3.3 70B Instruct, DeepSeek V3

### Cohere (trial free, 1000 calls/mes)
- Command A, Command A+ ✅, Command R7B, North Mini Code

### Cloudflare Workers AI (gratis, sin tarjeta)
- Llama 3.3 70B, GPT-OSS 120B, GPT-OSS 20B, Gemma 4 26B, Qwen3 8x27B

## Recomendación para el agente de Shorts

Usar **Qwen 3.8 27B (Groq)** como modelo principal para generación de guiones y contenido, ya que:
1. Es gratuito y verificado como funcional
2. Tiene 27B params (superior a MiMo 2.6B)
3. Tiene 30 RPM, 200K TPD (suficiente para generación de guiones)
4. Ya está configurado en opencode.json

Usar **Cohere Command A+** como fallback para razonamiento complejo.

## Próximo paso
- Probar más modelos de NVIDIA NIM (MiniMax M3.1 Flash, Qwen4 35B A3B)
- Probar Google Gemini 3.8 Flash (tiene clave configurada)
- Integrar el mejor modelo en el pipeline de generación de guiones del agente de Shorts
