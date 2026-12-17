# CANON DEL PROYECTO (lo que el usuario fijo y no cambia)

> Leer SIEMPRE antes de trabajar. Actualizado 2026-12-17.

## 1. Origen: TODO se genera desde ARGENTINA
- Los prompts, la ejecucion, el render y la voz se producen desde Argentina.
- El hosting puede estar en Estados Unidos (YouTube, GitHub, Fiverr, etc.):
  eso esta OK y no cambia el canon.
- Implicaciones practicas:
  * Pagos/cobros internacionales: rutas Wise/Payoneer (OC-13v2, EN PAUSA por
    orden del usuario) — pensadas para cobrar EUR/USD desde Argentina.
  * Fiverr: perfil/gig operado por el usuario (Leo Asili) desde Argentina.
  * Canal YouTube (Daily Info Trend): contenido generado en Argentina.
  * Zonas horarias por defecto en automatizaciones: America/Argentina/Buenos_Aires.

## 2. "Ferrari / Lamborghini / Rolex" = NIVEL DE CALIDAD DE EDICION
- Cuando el usuario pide "estilo Ferrari/Lamborghini/Rolex" se refiere al
  NIVEL DE EDICION de esas publicidades, no a la ubicacion ni a la marca:
  * Rolax: camaras lentas y deliberadas, macro/primeros planos, ritmo
    contenido, cortes sincronizados con musica/voz, negros profundos.
  * Lamborghini: color selectivo (desatura todo salvo el color de marca).
  * Ferrari: grado que complementa el color del producto.
  * General (INSEAD 12 experimentos): el slow motion en el momento del
    producto AUMENTA la percepcion de lujo.
- Traduccion a nuestro stack gratis (verificado E52):
  * camara push = push-in lento (movimiento dentro del plano).
  * grado "lujo" = negros aplastados + altas luces doradas.
  * grados "oro"/"platino"/"teal_orange" = looks de catalogo.
  * textura "halacion" = derrame de brillo premium.
  * marco "letterbox"/"bars_suaves" = ventanas de cine.
  * ducking en mux_voz = la musica baja bajo la voz (mezcla publicitaria).
  * PENDIENTE E53: color selectivo por hue (Lamborghini), slow motion del
    momento producto (sin voz), cortes al beat, sound design (risers/hits).

## 3. Reglas de oro (no negociables)
- Costo USD 0 en todo (sin APIs pagas, sin nube paga, sin licencias de costo).
- Sin n8n instalado. Sin tocar baselines congelados (A06/A07/A08).
- GitHub primero: documentar ahi antes de seguir.
- Bitacora perpetua: registrar TODO turno en BITACORA_VIVA.md via
  scripts\registrar.ps1.
- Verificacion previa obligatoria (sandbox/simulacion) antes de declarar OK.
- 2 opiniones de ChatGPT antes de cerrar tareas grandes (mensaje pendiente
  en agente_v2/CHATGPT_PENDIENTE_E50.md).
- Voz: NUNCA clonar locutores reconocidos; solo voz propia del usuario
  (consentimiento). ZONOS3-Mini (Apache 2.0, clip 60s) es la ruta elegida.
- Captchas/antibot (PXCR): NUNCA se saltan ni se reintentan en bucle; los
  pasa el usuario en su pestana.
- Estafas Fiverr: no abrir adjuntos HTML, no responder; denunciar + bloquear.
- REA: solo mejorar productos referenciados, nunca copiar; solo software
  propio/autorizado; sin saltar licencias/DRM.
- Portugues = BRASIL (pt-BR), no Portugal.
- Max 1 tarea/plataforma cada 20 min en microtareas; MOCKUPS en pausa;
  OC-13v2 en pausa (orden del usuario).
