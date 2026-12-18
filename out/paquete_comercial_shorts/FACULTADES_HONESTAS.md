# Facultades honestas (qué se puede y qué no se puede prometer)

## Sí, hoy
- Guion original y storyboard por tema/señal/ángulo (no copiar videos ajenos).
- Composición cinematográfica vertical 1080x1920 con fondos/escenas generadas (Remotion).
- Movimientos de cámara por FFmpeg: push, pull, pan, zoom punch (por frame).
- Looks: cine, lujo, oro, platino, teal_orange, halación, grano, vineta, letterbox/barras.
- Color selectivo por hue (rojo/azul/verde/amarillo/naranja/morado), slow motion,
  cortes al beat (rápido/dinámico), sound design sintético (riser/hit/transición).
- Ducking automático de música bajo voz.
- B-roll gratuito (Pollinations siempre; Pexels/Unsplash con clave opcional) preparado vertical.
- Voz neural es/en/pt-BR (Brasil), propia y consistente; música/SFX propias.
- Subtítulos quemados o SRT, QC 0-100 y hashes.

## No, o no hoy
- Lip sync sincronizado con personas/actores reales (no hay modelo gratis probado para esto).
- Héroes reales generados en GPU gratuita: Backlot en Colab free muere por OOM
  (MiniMax H3 no entra en la RAM del tier gratis); A11 no supera a Higgsfield hoy.
- Stock con licencia pagada; solo libre/verificable o generado.
- Voz de terceros reconocidos o clonada sin consentimiento.
- Garantía de viralidad, ventas o alcance.
- Audio 48 kHz/estéreo (actual 24 kHz mono TTS) y resolución >1080x1920.
- Entrega en horas: el pipeline incluye generación/render/QC; plazo real 72 h por pieza.

## Riesgos técnicos declarados
- Backlot/Colab free: cuota y OOM; si falla, se cae a Remotion/fallback y se registra
  FAILED_FALLBACK (nunca se dice APPLIED si no se aplicó).
- Servicios externos (TTS/b-roll) pueden fallar por red/cuota; el pipeline es fail-soft
  con registro y, cuando aplica, fallback local.
- Plataformas comprimen; el archivo entregado es el maestro 1080x1920.