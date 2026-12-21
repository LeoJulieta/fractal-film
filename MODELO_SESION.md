# Modelo de la sesión (respuesta corta y permanente)

## ¿Qué modelo soy?
Esta sesión corre con:

- **Proveedor:** `kilo` (nombre mostrado: "Auto Free")
- **Modelo:** `kilo-auto/free`
- **ID interno:** `kilo-auto/free`

En las interacciones del proyecto (ChatGPT, informes) nos referimos a este modelo como
**"Muse Ember"**. No soy Nemotron ni MiMo: esos son modelos de otros proveedores que
usamos para los subagentes.

## Subagentes (modelos que sí usan ellos)
| Rol | Modelo | ID exacto en opencode.json |
|-----|--------|----------------------------|
| Campeón (tareas grandes) | Nemotron 3 Ultra 550B (free, 1M ctx) | `openrouter-free/nemotron-3-ultra` |
| Challenger (tareas atómicas) | Qwen4 35B A3B (NIM) | `llm-gateway/qwen4-35b` |
| Fallback de campeón | Qwen 3.8 27B (Groq) | `groq/...` (ver `opencode.json`) |
| Ollama local (sin internet) | Qwen 3.5 4B / coder-rapido | `ollama/...` |

IDs canónicos de los modelos base:
- Nemotron: `nvidia/nemotron-3-ultra-550b-a55b:free` (OpenRouter free)
- Qwen4: `nim/qwen/qwen4-35b-a3b` (NIM, vía gateway local)

## Limitaciones de esta sesión
- Este modelo **no soporta input de imágenes**: no puedo ver imágenes adjuntas.
  Si me mandás una, pedime que la describas o que me diga qué hacer con ella.
- No creo cuentas ni ejecuto transacciones. Todo lo financiero/manual es del usuario.

## Dónde verificar
- `opencode.json` (proveedores y modelos).
- `GUIA_MODELOS_GRATUITOS.md` (cómo cambiarlos y errores conocidos).

Actualizado: 2026-12-21. Costo USD 0.