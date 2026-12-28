# DICTAMEN ChatGPT — E72 → E73 (2026-12-28)

> Fuente: chat ChatGPT "Evaluación de automatización"
> (chatgpt.com/c/6b32656e-69b8-83b5-8962-044c0bd9d99d), respondido al reporte
> de continuidad Muse Ember con evidencia del E2E de a46 v3 (QC 100/100) y el
> feedback negativo del usuario sobre el resultado visual.
> Guardado local; SIN push (decisión explícita del dictamen: "sin push todavía").

## 1. Veredicto general
- Avanzar hacia un **sistema híbrido** de producción audiovisual con agentes de
  IA; NO seguir mejorando indefinidamente el renderizador actual.
- El E2E de a46 v3 resolvió el objetivo **técnico** (Remotion, voz comercial,
  subs, cobertura de audio, QC 100/100). El objetivo **comercial** (que un
  cliente prefiera la pieza) NO está demostrado.
- 100/100 de QC técnico NO equivale a 100/100 de calidad publicitaria:
  se requieren **dos sistemas de puntuación independientes**.

## 2. Automatización de Flow / Veo / Higgsfield
Reglas no negociables del dictamen:
- Automatizar preparación/coordinación/procesamiento: SÍ.
- Automatizar interfaces web con sesión legítima del usuario: posible, sujeto
  a las condiciones de cada servicio.
- ELUDIR captcha/límites/anti-bot/cuota: NO.
- Cuentas adicionales o multiples identidades para explotar créditos: NO.

### Google Flow — APTO PARA EXPERIMENTAR (primer motor)
- Disponible en Argentina sin contratar Google AI.
- **50 créditos diarios** para usuarios sin suscripción.
- Clips de **3 a 10 segundos** según modelo/función.
- Text-to-Video, Frames-to-Video y referencias.
- Restricción usuarios gratuitos ~**14:00–17:00 UTC (11:00–14:00 ARG)** en alta
  demanda.
- Fuentes citadas: Disponibilidad por país, Acceso gratuito, Modelos y
  funciones, Créditos y límites (docs oficiales de Google).

### Higgsfield — OPCIONAL, NO depende de él el costo cero
- El plan gratuito NO garantiza asignación diaria/mensual de créditos.
- Generaciones gratuitas web no se trasladan a MCP; MCP consume créditos.
- Restricciones de automatización y uso compartido de cuenta en sus ToS.

## 3. Arquitectura propuesta: módulo a47 (NO implementada)
A. Director creativo (brief → guion → storyboard → prompts cinematográficos)
B. Orquestador de proveedores (Flow, Higgsfield, recursos autorizados)
C. **PUERTA HUMANA**: abrir herramienta oficial, revisar prompt/créditos,
   confirmar generación, descargar resultado (CLIC HUMANO).
D. Ingesta automatizada (carpeta vigilada → validación → metadatos → clasificación)
E. Postproducción (Remotion/a29 + Kokoro + sound design + subs + color + montaje)
F. QC dual (a37 técnico + evaluación audiovisual independiente)
G. Entrega (MP4 + informe + evidencia + autorización de publicación)

Automatización por función: guion/storyboard/prompts/preparar sesión Flow =
COMPLETA; generar = **CLIC HUMANO**; descargar/importar = semiautomática;
clasificar/montaje/sonido/QC técnico = COMPLETA; evaluación creativa = IA +
humano; publicación = aprobación humana.

Nota clave: "no necesitamos una extensión de navegador para empezar. Una
carpeta de intercambio y un lanzador local son más sencillos, seguros y
mantenibles".

## 4. Nuevo sistema de evaluación CREATIVA (100 pts, ponderación propuesta)
- Calidad cinematográfica 25, Movimiento y realismo 20, Fotografía/iluminación
  15, Narrativa y emoción 15, Edición y ritmo 10, Diseño sonoro 10, Identidad
  comercial 5.
- Criterios de aceptación: mínimo **85/100 creativo** para un piloto; NINGUNA
  escena principal basada en tarjetas sobre el fractal; movimientos de cámara
  coherentes; continuidad visual; protagonista reconocible; audio/montaje con
  intención publicitaria.
- Comparar contra **anuncios reales de referencia**, no solo renders propios.
- A partir de E73: ningún video se aprueba comercialmente solo por a37 100/100.

## 5. Fiverr
- ToS 8.8 prohíbe bots/automatizaciones de terceros no autorizadas; 8.11 solo
  agentes expresamente autorizados por Fiverr.
- NO automatizar la publicación. Resolver PXCR10002539 por el procedimiento
  normal, entrar manualmente, revisar cada campo, publicar, guardar evidencia.
- "No sacrificaría una cuenta comercial por automatizar un clic."
- No modificar el copy preparado sin revisarlo primero.

## 6. GitHub (4 commits locales: 981fb5d, 1f1d2ec, 83412db, 1941282)
- SIN push todavía. Antes de cualquier push exigir: rama/HEAD confirmado,
  git status limpio, secuencia de commits verificada, diff acumulado revisado,
  regresión + evidencia E2E, backup recuperable, sin credenciales/videos
  pesados/temporales.
- Sin squash, sin merge a main, sin activar Actions por iniciativa propia.
- Recomendaría publicar primero en rama de trabajo existente tras verificar.

## 7. Plan E73 (4 etapas)
- **E73.1 — Validación creativa de Google Flow**: anuncio automotriz 15–20 s,
  4–6 escenas, generación MANUAL con créditos gratuitos, descarga de originales,
  evaluación de realismo/movimiento/continuidad/calidad comercial. Resultado:
  evidencia de que Flow produce imágenes superiores al resultado rechazado.
- **E73.2 — Integración de material externo**: importador de clips (resolución,
  duración, FPS, códec), manifiesto JSON con procedencia/licencia, integración
  en a29/a46 manteniendo Kokoro/subs/QC.
- **E73.3 — Construcción de a47**: orquestador, director creativo, preparador
  de prompts, interfaz de intervención humana, importador/clasificador,
  registro de créditos.
- **E73.4 — Validación comercial**: comparación vs anuncios de referencia,
  evaluadores independientes, demo comercial, derechos de uso, oferta Fiverr.

## 8. Independencia (respuesta a la pregunta del usuario)
- **Independencia operativa: SÍ, realista.** fractal-film dirige agentes,
  genera prompts, coordina proveedores, importa, edita, evalúa y entrega sin
  administrar cada paso.
- **Independencia de los modelos: NO prometer.** No se puede reproducir Veo o
  Higgsfield con código local y costo cero en el hardware actual.
- Lo que vale la pena construir: **arquitectura intercambiable** (si Flow
  funciona se usa; si aparece otro proveedor gratuito se incorpora; si uno
  deja créditos se reemplaza). Director creativo, editor, voz, QC y gestión
  siguen siendo propios.

## 9. Decisión recomendada (orden)
1. E73.1 Google Flow (demostrar calidad visual superior con material real).
2. E73.2 importador audiovisual.
3. E73.3 a47.
4. GitHub: verificar/preparar push de los 4 commits, SIN push todavía.
5. Fiverr: desbloqueo + publicación MANUAL de G4/G6.

Reglas innegociables: USD 0; ninguna automatización que arriesgue cuentas;
ninguna etapa INTEGRADA/OPERADA sin evidencia.

Objetivo del próximo resultado: "un anuncio automotriz que, al verlo, no
parezca hecho por un generador de diapositivas, sino por un equipo audiovisual
profesional". ChatGPT se ofrece a preparar la especificación técnica de E73.1
y sus pruebas de aceptación (sin push, sin publicación externa).
