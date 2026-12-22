# Investigación: TTS (más voces) + Notificaciones IA — consolidado

> **Autor:** Qwen4 35B A3B (NVIDIA NIM, gratis), alias "Muse Ember".
> Fecha: 2026-12-22. Costo USD 0. Fuentes oficiales/repo, estado PREPARADO salvo indicación.
> Contexto: Edge TTS NO apto comercial (docs/E70_1_derechos_voz.md) → Kokoro integrado
> (`4410f7f`). Usuario pidió: **"integrar Kokoro y no dejar de buscar algo mejor y con más
> variedad de voces"** → esta investigación cubre esa búsqueda.

## Parte A — TTS: alternativas con más voces / mejor calidad

| Sistema | Licencia (según repo/doc oficial) | Voces/idiomas | ¿Corre en 8 GB RAM? | Estado | Veredicto |
|---|---|---|---|---|---|
| **Kokoro 82M** (onnx-community) | Apache-2.0 (código + pesos) | 6 voces probadas (es_f, es_m, en, pt) | ✅ Sí (163 MB fp16, CPU) | **INTEGRADO + PROBADO 5/5** (E70.1) | ✅ Ruta comercial vigente |
| **ZONOS3-Mini** (Zyphra) | Apache-2.0 | 43 idiomas (es, pt-BR, en), clon voz zero-shot 60 s | ⚠️ Local ggml/WebGPU — evaluar RAM real | VERIFICADO previamente (E51); **bloqueado por U1** (grabación 60 s del usuario) | 🥇 Mejor variedad + clonación propia; pendiente U1 |
| **Qwen3-TTS** | Revisar (Alibaba model card) | Voces multi-idioma Alibaba | ❓ Evaluar (modelo ~0.8B+ TTS) | PREPARADO (no probado) | Candidato a evaluar en sandbox |
| **VoxCPM2** (OpenBMB) | Revisar (model card) | Voces EN/ZH (evaluar ES) | ⚠️ Evaluar (~245M+ params TTS) | PREPARADO (no probado) | Candidato; verificar soporte español |
| **Kitten TTS** (KittenML) | Revisar (MIT/Apache?) | ~5 voces, muy ligero (~15M params) | ✅ Ultra-ligero | PREPARADO (no probado) | Bueno para respaldo CPU, menos voces |
| **Piper** | GPL + voces con licencias mixtas | Muchas voces ES | ✅ Sí | Descartado condicional (E70.1) | ❌ Licencias mixtas = riesgo comercial |
| **Coqui/XTTS** | Modelo NO comercial | Clonación | ⚠️ | Descartado (E70.1) | ❌ No apto comercial |

**Recomendación (orden):** 1) Kokoro ya integrado (voz comercial por defecto);
2) **ZONOS3 al desbloquear U1** = más voces + clonar la voz propia del usuario (mejor
respuesta a "más variedad"); 3) probar Qwen3-TTS y VoxCPM2 en sandbox con verificación de
licencia oficial ANTES de integrar; 4) Kitten TTS como respaldo mínimo.

**Criterio de integración obligatorio:** licencia con uso comercial documentada + pasa
prueba E2E local (patrón `scripts/test_kokoro_e70.py`) + ≥ calidad Kokoro + ≥ voces útiles
ES. Búsqueda de voces **ABIERTA** (excepción al congelamiento E68, autorizada por usuario).

## Parte B — Notificaciones IA: hallazgos

### B1. Muse AI (Meta) — herramienta gratis
- **Qué es:** asistente de Meta (Muse AI) integrado en **WhatsApp, Gmail y Calendar**;
  notificaciones/recordatorios/acciones conversacionales sin costo aparente.
- **Beneficio para nosotros:** ⚠️ **BAJO para el pipeline.** Es un asistente personal del
  usuario en apps de consumo; no expone API para automatización nuestra ni sirve para
  notificar al agente. Útil solo como canal del usuario (ej. recibir avisos del sistema en
  WhatsApp) — requeriría configuración manual suya.
- **Riesgos:** ToS de Meta con automatización; sin API pública documentada.
- **Estado:** PREPARADO (investigado), NO integrado. **No recomendado como dependencia.**

### B2. DeepSeek Harness (`deepseek-ai/deepseek-harness`, "dsh")
- **Qué es:** agente MIT de DeepSeek, "everything is a plugin", corre sobre Ollama/NIM.
- **Beneficio:** respaldo de continuidad local si se agotan APIs gratis (ver detalle en
  `docs/protocolo_continuidad_modelos.md` §3).
- **Estado:** **PREPARADO (solo lectura), NO instalado, NO probado.** Pendiente aprobación
  del usuario para instalar en sandbox.

## Errores y aciertos de esta investigación (regla de identidad)
- **Autor:** Qwen4 35B A3B (NVIDIA NIM, gratis), alias "Muse Ember".
- **Aciertos:** consolidó TTS + notificaciones en un solo doc; distingue licencia-técnica
  vs apto-comercial; Muse AI evaluado honestamente como beneficio bajo (no inflar).
- **Errores/limitaciones:** licencias de Qwen3-TTS/VoxCPM2/Kitten marcadas "revisar" —
  **no se afirma uso comercial sin verificar el model card oficial** (lección E70.1);
  precios/limits de Muse AI pueden cambiar (fuente de fecha, no garantía).
