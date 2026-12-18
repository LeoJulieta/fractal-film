# Especificaciones técnicas (estado real del pipeline)

## Video
- Formato: vertical 9:16, 1080x1920, 30 fps.
- Codificación: H.264 (High), AAC. Compatible con YouTube Shorts, Instagram Reels, TikTok.
- Duración: coincide con el storyboard aprobado (tolerancia ±1 s en renders recientes).
- Bitrate típico: 4-6 Mbps (60 s ~35-45 MB).
- Márgenes: letterbox 16:9 o barras suaves opcionales (E52), verificados por pixel.
- Subtítulos: quemados en el video (estilo destacado); SRT separado cuando se solicita.
  Fix E49: SRT puro sin cabeceras ASS, color amarillo real, tamaño medido.

## Audio
- Voz: TTS neural en español, inglés o portugués (Brasil). Voz propia y consistente;
  NO se clona voz de terceros ni de locutores reconocidos.
- Música/SFX: generados localmente (sintéticos) o B-roll/audio libre con licencia verificable.
- Niveles: objetivo sin clipping. En el E2E de 60 s: mean -23.3 dB, max -4.3 dB (sin clipping).
- **Limitación actual:** la voz TTS sale a 24 kHz mono. Para entrega premium se puede
  ampliar a 48 kHz/estéreo si se aprueba el cambio de motor; hoy se entrega tal cual,
  con ese detalle declarado.

## Control de calidad (a37)
- Check: existencia, duración, resolución, codecs, audio y cobertura de audio (≥90%),
- tamaño, planos/storyboard cuando aplica, listo_para_publicar.
- Escala 0-100. El E2E de 60 s dio 100/100 en su caso; no es garantía universal
  (ChatGPT lo dejó explícito).

## Evidencia
- SHA-256 de video final, versión con cine, voz y resumen.
- Logs del run y JSON de QC reproducibles.
- Comparación cine vs --no-cine con mismos temas/duración.

## Lo que NO es garantía
- Que el video suene/behave igual en cualquier app de redes (compresión de plataforma).
- Que la resolución se mantenga tras re-subir a plataformas con límites propios.
- Que el audio 24 kHz se convierta en 48 kHz por la plataforma.