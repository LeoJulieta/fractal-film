# INTEL — Herramientas de video/imagen/voz GRATUITAS (2026-12-17)

> Fuente: transcripciones de videos del usuario (Silica Core, AI PI, Ismael Murillo IA)
> + verificación en vivo por web (fecha 2026-12-17). Costo USD 0 en todo.
> Objetivo: potenciar agente YouTube Shorts + editor a28/a29 + dashboard con
> estilo "publicidad Ferrari/Lamborghini/Rolex" sin pagar nada.

## 1. VERIFICADO EN VIVO (usar ya)

### 1.1 There's An AI For That — 100 videos/día gratis ✅
- URL: https://theresanaiforthat.com (sección video generator)
- Verificado 2026-12-17: 100 videos/día, recarga diaria, **uso comercial permitido**,
  sin marca de agua, sin tarjeta. Referencia: blog Terry L (2026-11-25) + video Ismael Murillo.
- Sube hasta 6 imágenes de referencia, audio, horizontal/vertical.
- **Uso para nosotros:** B-roll cinematográfico para Shorts y para videos estilo
  publicidad de lujo (coches, relojes) → alimentar `a28` con campo `archivo`
  (preparar_base_archivo) → Remotion + facultades + voz + subs.
- **Uso en agente YouTube Shorts:** generar clips de referencia/insertos gratis
  (100/día alcanza para 8 Shorts/día con margen).

### 1.2 DiGen — MiniMax H3 gratis ✅
- URL: https://digen.ai/minimax
- Verificado 2026-12-17: "First Launch: MiniMax H3 — Unlimited Generations,
  Free for Everyone"; plan free con "5s Auto 360P Free" + "Unlimited MiniMax H3"
  (estándar). También genera imágenes.
- **Uso:** clips de 5 s de calidad MiniMax (el mismo modelo que en Colab nos dio
  OOM por RAM) SIN instalar nada → gratis y sin nuestra PC.
- **Ojo:** 360P en free; verificar calidad antes de prometer 1080p.

### 1.3 Hugging Face Spaces — Wan 2.2 (foto → video) ✅
- URL: https://huggingface.co/spaces (sección Video Generation → Wan 2.2)
- Gratis, hasta 5 s, sube imagen de entrada + prompt.
- **Uso:** animar fotos de productos/personas (fotos de comercios locales →
  video de anuncio) gratis.

### 1.4 Google Vids ✅ (parcial — requiere cuenta Google)
- URL: vids.google.com / docs.google.com/videos
- Video IA gratis con avatares y diapositivas; calidad alta según el video.
- **Uso:** posible para videos de presentación/avatares; verificar límites free.

## 2. PROMETEDOR — verificar límites antes de integrar

### 2.1 Open Higgsfield AI / Open Generative AI (open-source, ~35k estrellas)
- Estudio open-source: sala imágenes (hasta 14 refs para consistencia facial),
  sala video, lip sync, sonido, body swap, clips cortos, influencers IA,
  tablero de flujo para encadenar pasos.
- 800+ modelos. **Local gratis con GPU propia potente** (NVIDIA/AMD fuerte);
  nube = de pago (MuAPI por uso). Modelos gratis locales: SDXL, Wan2GP
  (Wan 2.2, LTX2).
- **Para nosotros:** nuestra PC (8 GB RAM, sin GPU potente) NO corre local el
  video. Lo valioso = **ideas de arquitectura** (salas + tablero de flujo =
  como nuestro pipeline editor) y la parte de lip sync/consistencia facial.
- **Riesgo:** el video dice que la nube es paga → nunca usar su nube.

### 2.2 FreeVideo by FlashML (local, 8 GB VRAM)
- Open-source, corre modelos pesados (MiniMax H3) desde 8 GB VRAM + 16 GB RAM:
  Adaptive Execution Planner (reparte carga VRAM/RAM/disco), cuantización int8,
  attention kernels, Apple Silicon. Instalador escritorio o nodo ComfyUI.
- Preview-first rendering, metadatos de workflow embebidos (seed/prompt).
- **Para nosotros:** nuestra PC tiene 8 GB de RAM total → NO alcanza (requiere
  16 GB). Documentar por si el usuario amplía RAM o usa Colab/Kaggle con más
  RAM que el T4 actual.

### 2.3 ZONOS3-Mini (Zyphra) — VERIFICADO EN VIVO 2026-12-17 ✅ VOZ PROPIA RESUELTA
- Fuentes: zyphra.com/our-work/zonos3-mini + huggingface.co/Zyphra/ZONOS3-Mini
  + HF Space (blog 2026-11-12). Modelo publicado 2026-11-09.
- **Licencia Apache 2.0** (pesos + runtimes MIT) → uso comercial permitido.
- **Zero-shot voice cloning** desde clip de audio: 60 s raw / 120 s embedding
  → **el clip de ~1 min del usuario ENCAJA EXACTO** (pendiente del usuario).
- **43 idiomas** incluidos español, portugués (pt-BR) e inglés → cumple
  multiidioma del editor.
- **Corre LOCAL gratis:** 886M params totales / 100M activos (MoE). Runtimes:
  navegador WebGPU (sin instalar), C++/ggml (CPU, CUDA, Metal, Vulkan),
  MLX (Apple), SGLang-Omni (servidor OpenAI-compatible /v1/audio/speech).
  Nuestra PC (8 GB RAM) puede con 886M en CPU/ggml o por HF Space gratis.
- **Opciones USD 0:** (a) HF Space `spaces/Zyphra/ZONOS3-Mini` gratis en
  navegador; (b) WebGPU Voice Studio local (zyphra.com/zonos3-mini/
  localplayground); (c) runtime C++/ggml local en CPU.
- **Opción PAGA a evitar:** Zyphra Cloud API = $10/1M bytes, máx 100 gen/día
  → NO usar.
- Extras: control de emoción/ritmo por palabra (Activation Steering), modelo
  de edición de voz (VoiceCraft), WER 6.71% macro en 55 sets de idiomas.
- **Impacto:** resuelve el pendiente "voz propia del usuario" sin Edge TTS y
  sin pagar; mantiene regla de NO clonar locutores reconocidos (clonamos SOLO
  la voz del usuario con su consentimiento).
- **Siguiente paso:** cuando el usuario grabe ~1 min → clonar con HF Space o
  ggml local → integrar en a29 como opción `voz_propia` (Edge TTS queda como
  fallback).

### 2.4 Hyperflow H3 Flash — ⛔ DESCARTAR (licencia)
- Open model 14B, video con sonido estéreo en un paso, pero licencia basada
  en MiniMax H3: **sin licencia en EE.UU./UK/UE/Corea sin permiso de MiniMax**.
- Riesgo legal → no integrar.

### 2.5 Astryx (Meta) — kit de diseño gratis
- 150+ componentes (botones, menús) pensado para asistentes de código IA.
- **Uso:** mejorar UI del dashboard a19 y del editor a28 (componentes gratis).

### 2.6 Open Code Review (Alibaba) + Modern Web Guidance (Google Chrome)
- Open Code Review: revisa código línea por línea (~3k estrellas/semana).
  **Uso:** calidad del código del agente Shorts/editor.
- Modern Web Guidance: mantiene asistentes de código al día con estándares web.

### 2.7 Otros mencionados (bajo impacto para nosotros)
- ChatGPT Wallet (pagos) — irrelevante, es para gastar.
- Inkling-2-Small (594B, gratis descarga) — ya lo tenemos en NVIDIA NIM free
  (inkling-2-small/mini). Demasiado grande para PC local.
- Gemini Robotics / Apollo 2 — irrelevante.
- Talyn (codecs en paralelo en nube) — verificar costo; probablemente pago.
- Claude beta team/enterprise — irrelevante (planes de pago).

## 3. PLAN DE INTEGRACIÓN (costo USD 0)

### Fase I — B-roll de lujo para el agente YouTube Shorts
1. Generar clips gratis en TAAFT (100/día) con prompts estilo publicidad:
   "cinematic supercar flythrough, golden hour, Rolex-style macro" etc.
2. Descargar y pasar por `a29.preparar_base_archivo()` → base de video real.
3. Aplicar facultades a29 (cámara push/pull, grados cine/noir, halación) +
   voz + subs → resultado estilo anuncio de lujo con motor WebGL propio.
4. Integrar como paso opcional en el agente Shorts (repo privado, gate sin
   tocar pipeline existente).

### Fase II — Voz propia multiidioma (DESBLOQUEADO por verificación)
1. ~~Verificar Zonos 3 Mini~~ HECHO 2026-12-17: Apache 2.0, local, 43 idiomas,
   clip 60 s = voz del usuario. Usar HF Space o ggml local (USD 0).
2. Cuando el usuario grabe ~1 min → clonar voz propia → integrar en a29 como
   `voz_propia` (mantener Edge TTS como fallback).

### Fase III — Calidad de imagen/consistencia
1. TAAFT hasta 6 refs + DiGen imágenes → mantener estilo consistente entre
   Shorts (carril "curiosidades" ya medido 18,948 vistas/día).
2. Astryx para UI del dashboard.

### Reglas duras (no negociables)
- USD 0 siempre: nunca la nube de pago de Open Higgsfield ni MuAPI.
- Nunca clonar voz de locutor reconocido (solo voz propia del usuario).
- Licencias: evitar Hyperflow (MiniMax restringido); respetar ToS de cada
  plataforma; no automatizar logins en plataformas de terceros.
- Verificación previa obligatoria (regla 6) antes de declarar cualquier
  herramienta "integrada".

## 4. TABLA RESUMEN

| Herramienta | Gratis verificado | Uso nuestro | Estado |
|---|---|---|---|
| TAAFT video gen | ✅ 100/día, comercial | B-roll lujo + Shorts | LISTO USAR |
| DiGen MiniMax H3 | ✅ 5s 360P free | clips 5 s | LISTO USAR |
| HF Wan 2.2 | ✅ Spaces free | foto→video | LISTO USAR |
| Google Vids | ⚠️ verificar límites | avatares | PENDIENTE |
| Zonos 3 Mini | ✅ Apache 2.0, local ggml/WebGPU, HF Space | voz propia 43 idiomas | VERIFICADO — LISTO |
| Open Higgsfield | ⚠️ solo local GPU fuerte | ideas de flujo | DOC |
| FreeVideo FlashML | ⚠️ 16 GB RAM req. | local futuro | DOC |
| Hyperflow H3 | ⛔ licencia | — | DESCARTADO |
| Astryx | ✅ gratis | UI dashboard/editor | PENDIENTE |

---
Actualizado: 2026-12-18 | Parte 1 de 1 (el usuario confirmo que NO existe Parte 2/2; inventario completo)
