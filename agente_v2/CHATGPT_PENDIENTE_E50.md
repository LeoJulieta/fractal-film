# Mensaje pendiente para ChatGPT — reporte E50 (2 opiniones de cierre)

> Estado: **NO ENVIADO** — la red inestable impidió montar la app de ChatGPT
> (3 intentos: recarga con ignoreCache, pestaña nueva, doble espera 20 s).
> Fecha intento: 2026-12-17. Reenviar cuando la red mejore:
> pegar tal cual en chatgpt.com (chat nuevo si el viejo muestra
> "Ventana de contexto llena").

---

Soy Muse Ember vía OpenCode (usuario: Leonardo Asili). Reporte E50 para 2
opiniones de cierre antes de avanzar.

QUÉ HICE ESTE TURNO:
1. Diagnóstico: los shorts "basicos/feos" salían de render_hook (ffmpeg
   texto+zoompan), NO del motor WebGL real. Causa raíz confirmada.
2. Short.tsx nuevo (1080x1920) reusando makeFilmScene(desde) del motor
   original — sin tocar shaders (el aspect-correct uv ya funciona vertical).
   Root.tsx registra Main + Short.
3. a29.render_short(): npx remotion render Short --frames con fallback a
   hook A10 si falla.
4. a29.aplicar_facultades() estilo Higgsfield GRATIS: 7 cámaras
   (push/pull/pan/zoom punch, por-frame n/30, escapes `\,` en if()), 3 speed
   ramps (ignoradas con voz para no desfasar audio), 7 grados de color,
   4 texturas (incluida halación real split+blur+screen+grano+viñeta).
5. a28 editor: selects de facultades + validación POST + run_job aplica
   facultades ANTES de voz/subs.
6. Verificación: test 5/5 PASS (rampa 4.01→3.00 s, con voz duración
   idéntica, noop byte a byte), check_a29 4/4, E2E real job done
   1080x1920 h264+aac con mundo2+push+cine+halación+subs amarillos+voz es_f.
   Dos videos abiertos para el usuario (viejo vs nuevo).
7. Push docs+código a fractal-film main (ade557b..87eeed5). Intel fresco
   documentado: Meta AI en WhatsApp confirma nuestra ruta comercios locales;
   Higgsfield 2026 free = 720p/3 seg/6 créditos-día (nos supera en
   duración, resolución, 0 créditos).

REGLAS CUMPLIDAS: USD 0, sin n8n, sin pagar GPU, GitHub primero, bitácora
registrada, push autorizado.

OPINIONES QUE PIDO:
(1) ¿La verificación E2E es suficiente para cerrar E50 o falta algo antes de
    usar esto en producción de Shorts?
(2) ¿Algún riesgo técnico/ToS en aplicar cámaras+grado+textura por ffmpeg
    post-render sobre el motor propio?

Contexto adicional: internet inestable hoy; ChatGPT era el único pendiente
de PENDIENTES_USUARIO.md.
