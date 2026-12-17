# PROVEEDORES PENDIENTES — requieren cuenta GRATIS (sin tarjeta)

> Investigado y verificado 2026-12-11. Costo USD 0 en todos.
> **Yo no puedo crear cuentas** (regla del proyecto). Si quieres alguno, créala tú
> y pégame la clave en `fractal-film/.keys/<nombre>.key`. Yo hago el resto
> (config + test end-to-end).

## Lista por prioridad

### 1. Cohere — 1.000 llamadas/mes, 20 req/min, 10 modelos
- **Sin tarjeta, sin teléfono.** Cuenta gratis crea la trial key sola.
- Registro: <https://dashboard.cohere.com/api-keys>
- Base URL: `https://api.cohere.ai/compatibility/v1`
- Modelos gratis: `command-a-plus-05-2026`, `command-a-03-2025`,
  `command-a-reasoning-08-2025`, `command-a-vision-07-2025`,
  `north-mini-code-1.0` (256K, gratis hasta en producción),
  `command-r-plus-08-2024`, `command-r-08-2024`, `command-r7b-12-2024`,
  `c4ai-aya-expanse-32b`
- Límite: 1.000 llamadas al mes compartidas. **No para uso comercial.**
- Verificado: 2026-12-10 (fuente oficial docs.cohere.com)

### 2. Cloudflare Workers AI — 10.000 Neurons/día
- **Sin tarjeta.** Cuenta Cloudflare gratis.
- Registro: <https://dash.cloudflare.com/> → Workers & Pages → AI
- Base URL: `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1`
- Modelos: `@cf/swiss-ai/apertus-v1.5-8b` (262K),
  `@cf/utter-project/eurollm-9b-it`, `@cf/ibm-granite/granite-4.0-h-micro`,
  `@cf/aisingapore/gemma-sea-lion-v4-27b-it`, Llama 3.3 70B, gpt-oss-120b, Qwen3
- Necesito de ti: **account ID** + **API token**.
- Verificado: 2026-09-25 (developers.cloudflare.com/workers-ai/platform/pricing)

### 3. SambaNova Cloud — 20 RPM / 20 RPD, sin tarjeta
- **No card** (confirmado por la propia página).
- Registro: <https://cloud.sambanova.ai/>
- Modelos: `gpt-oss-120b`, `gemma-4-31B-it`
- Límite duro: **20 peticiones/día** — útil solo como fallback puntual.
- Verificado: 2026-12-08

### 4. Z.AI (Zhipu/GLM) — tier gratuito
- **Sin tarjeta** para tier gratuito (prototipado).
- Registro: <https://z.ai/>
- Modelos: `glm-5.3`, `glm-4.7`, etc.
- **Ojo:** probado sin clave → 401. Necesita la key real.
- Verificado: 2026-12-06 (llmlatency.dev lo lista con free tier)

### 5. Novita AI — 1 modelo $0 + crédito de referido
- **Sin tarjeta.** `apodex/apodex-1.1-mini` es $0 entrada y salida (256K).
- Registro: <https://novita.ai/settings/key-management>
- Base URL: `https://api.novita.ai/openai/v1`
- Extra: programa de referidos da **$10** por referido (hasta $500).
- Verificado: 2026-12-09

### 6. Requesty — 200 req/día, sin tarjeta
- Registro: <https://requesty.ai/>
- Verificado: 2026-12-03 (aiblogly)

### 7. Gonka Broker — ~1M tokens/mes, sin tarjeta
- Registro: <https://gonkabroker.com/>
- Modelo destacado: MiniMax M2
- Verificado: 2026-11-30

## NO viables (verificado, no intentar)

| Proveedor | Motivo |
|---|---|
| Cerebras | pasó a trial de $5 **con tarjeta** (2026) |
| GitHub Models | **retirado** el 30-jul-2026 |
| Mistral La Plateforme | free API **eliminado** nov-2026 (solo Vibe/Studio) |
| Hugging Face Inference | sin créditos mensuales gratis desde nov-2026 |
| Together AI | sin trial credit, mínimo $5 |
| SiliconFlow | exige **verificación real + teléfono** (plataforma China) |
| LLM7.io | quickstart ahora exige token del dashboard |
| VLM Run Gateway | dejó de funcionar como publicado (2026-11-05) |

## Cómo agregar uno cuando tenga la clave

```powershell
# 1) guardar la clave (sin comillas, una sola línea)
Set-Content "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\.keys\cohere.key" "TU_CLAVE"

# 2) avisarme y yo agrego el provider + policy + modelID y corro el test e2e
```

Regla aplicada: costo USD 0, sin compras, sin push.
