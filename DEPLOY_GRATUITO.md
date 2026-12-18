# Despliegue gratuito del gateway LLM (USD 0, sin tarjeta)

Estado 2026-12-18: gateway local PROBADO en 3 rutas (OpenRouter gpt-oss-120b,
NIM nemotron-550b-a55b + qwen4-35b-a3b, router con failover). Auth probada:
401 sin token, 200 con GATEWAY_TOKEN. Worker de Cloudflare listo para desplegar
(falta crear la cuenta Cloudflare: el token API existe pero hoy tiene 0 cuentas
asociadas). Kaggle alternativa GPU burst.

## 1. Que resuelve

Hoy los agentes usan el router local :1100 (solo en esta PC) y modelos gratis
por proveedor. Con el gateway se puede:
- Usar los mismos modelos gratis desde cualquier dispositivo (OpenCode remoto,
  GitHub Actions, agentes dentro del repo).
- Tener UNA URL + un token en vez de claves por proveedor en cada cliente.
- Failover automatico entre NIM / OpenRouter / Workers AI / router local.

## 2. Opcion A - Local (ya funciona, 2 minutos)

```powershell
cd C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film
python scripts\llm_gateway.py --port 8787
```

Probar:

```powershell
curl http://127.0.0.1:8787/health
curl http://127.0.0.1:8787/v1/models
```

Probed E2E: `openrouter/openai/gpt-oss-120b`, `nim/nvidia/nemotron-3-ultra-550b-a55b`,
`nim/qwen/qwen4-35b-a3b`, `router` (failover). Todos devuelven contenido real.
Auth: `GATEWAY_TOKEN` opcional; si se define, exige Bearer (probado 401/200).

En OpenCode ya esta agregado el proveedor `llm-gateway` en opencode.json
(backup: opencode.json.bak_20261218_gateway). Con el gateway corriendo:
`/models` -> elegir `llm-gateway/nemotron-550b`, `llm-gateway/qwen4-35b`,
`llm-gateway/gpt-oss-120b` o `llm-gateway/router`.

## 3. Opcion B - Cloudflare Workers (publico, gratis, para GitHub agents)

Requiere UNA cuenta Cloudflare (crear en dashboard.cloudflare.com, sin tarjeta).
El token API actual existe pero hoy tiene 0 cuentas asociadas, asi que hay
que crear la cuenta y reasignar/reissue el token si aplica.

Pasos (en scripts/):

```powershell
npx wrangler login
# secretos (el valor se pega cuando pide; GATEWAY_TOKEN es un string aleatorio)
npx wrangler secret put CLOUDFLARE_ACCOUNT_ID
npx wrangler secret put CLOUDFLARE_API_TOKEN
npx wrangler secret put GATEWAY_TOKEN
npx wrangler deploy
```

Tras el deploy sale la URL tipo https://llm-gateway.<subdominio>.workers.dev
Verificacion:

```powershell
curl https://<URL>/health
curl -X POST https://<URL>/v1/chat/completions -H "Authorization: Bearer <GATEWAY_TOKEN>" -H "Content-Type: application/json" -d "{\"model\":\"workers-ai/@hf/meta-llama/Llama-3.3-70B-Instruct\",\"messages\":[{\"role\":\"user\",\"content\":\"OK\"}],\"max_tokens\":20}"
```

Sin GATEWAY_TOKEN secreto, el worker abre (para uso local); con secreto,
exige Bearer (protege puerto publico para agents remotos).

Limpieza: los secretos van por API, NO al repo (wrangler.toml no los contiene).

## 4. Opcion C - Kaggle T4x2 + Ollama + cloudflared (burst GPU)

Ya hay notebook leosedassi/opencodeinterpreter y el watchdog LLM. El gateway
puede correr dentro del kernel y exponerse por el tunnel trycloudflare
(mismos marcadores LLM_ENDPOINT/LLM_TOKEN que llm-router.py). Util para
modelos grandes (70B+) que no caben en Workers AI. Limitacion: la sesion
caduca; para GitHub Actions preferir el Worker (HTTPS publico).

## 5. Conectar agentes dentro de GitHub (agente-runner / agente-autonomo)

Secrets del repo (Settings > Secrets and variables > Actions):
- LLM_GATEWAY_URL = URL del Worker o del tunnel
- LLM_GATEWAY_TOKEN = valor de GATEWAY_TOKEN

En su llm_router.py / config, agregar un backend tipo OpenAI-compatible:
```json
{ "name": "gateway", "url": "%LLM_GATEWAY_URL%/v1/chat/completions",
  "api_key": "%LLM_GATEWAY_TOKEN%",
  "default_model": "workers-ai/@hf/meta-llama/Llama-3.3-70B-Instruct" }
```

El worker ya valida Bearer cuando GATEWAY_TOKEN esta definido. Alternativa
sin cambios de codigo: apuntar LLM_ENDPOINT al gateway y usar su formato
OpenAI (el router actual ya es OpenAI-compatible).

## 6. Lmites y costos (verificar en dashboard; gratis sin tarjeta)

- Workers AI: ~10.000 Neuronas/dia y 100.000 req/dia (plan free).
- NVIDIA NIM: creditos gratis por clave (modelos concretos); 410/404 si el
  modelo no esta disponible (verificado: gpt-oss-120b 410, deepseek-v3.1 404,
  nemotron-550b PASS, qwen4-35b PASS).
- OpenRouter: solo modelos :free (11 actuales); sin tarjeta.
- SambaNova: 4 modelos listos pero la cuenta NO esta activada para chat
  (402 balance_units=0) -> pendiente activacion por el usuario.
- Al llegar a limite: el gateway/router hace failover al siguiente backend.

## 7. Checklist de verificacion

- [ ] gateway local: /health OK, /v1/models 9 modelos, 3 rutas chat PASS
- [ ] auth: 401 sin token, 200 con GATEWAY_TOKEN (a44r)
- [ ] Worker deployado (opcion B) o alternativa Kaggle (opcion C)
- [ ] OpenCode: /models muestra llm-gateway/*
- [ ] GitHub agent: 1 llamada real al gateway con secretos
- [ ] bitacora + push actualizado

## Archivos

- scripts/llm_gateway.py (gateway local, OpenAI-compatible)
- scripts/cloudflare_worker_proxy.js + scripts/wrangler.toml (Worker)
- scripts/deploy_gateway_cloudflare.ps1 (deploy con secretos por stdin)
- opencode.json: proveedor llm-gateway (models: nemotron-550b, qwen4-35b,
  gpt-oss-120b, nemotron-3.5-super-vl, router)
- agente_v2/tools/a43*.py (pruebas de proveedores) + out/a43_*.json
- agente_v2/tools/a44i/a44k/a44o (pruebas del gateway en tareas reales)