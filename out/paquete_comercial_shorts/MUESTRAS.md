# Muestras comerciales

Solo muestras reales, con SHA-256 y QC. Sin ejemplos inventados ni videos ajenos.

## Muestra 1 - 60 s con cine (A13) - verificada
- Archivo: out/orquestador_shorts/run_20261218_175415_44ab6e/video_final.mp4
- QC: 100/100 EXCELENTE (producción publicitaria)
- Características: 60.10 s, 1080x1920, H264 + AAC 1ch 24 kHz, audio 60.10 s (cobertura 100%),
  mean -23.0 dB / max -2.7 dB (sin clipping), duración = storyboard.
- SHA-256 video_final: dd50a97aa60d44445aa0525758ba650b500f93bb79c1cde9d436ef36207eefbe
- SHA-256 con_cine (intermedio sin audio): f24d0be6c148eaffd24e14e0aef53d95a3a3ea2ddceddd63635734a984fa4f8f
- SHA-256 voz.mp3: 78c11e7b08befe8b08dd58269d8a42c3dc57501957ed5be2ef8db1bc32b463a6
- Uso: muestra de pieza larga (60 s) con look de producción publicitaria.

## Muestra 2 - 60 s sin cine (--no-cine) - verificada
- Archivo: out/orquestador_shorts/run_20261218_184054_707bf8/video_final.mp4
- QC: 100/100 EXCELENTE (producción publicitaria)
- Características: 60.10 s, 1080x1920, H264 + AAC 1ch 24 kHz, audio 60.10 s (cobertura 100%),
  mean -22.8 dB / max -4.3 dB (sin clipping), video base 45 s hecho loop a 60 s.
- SHA-256 video_final: 501f0835b9f93bd883c8f550376335e7cd4c1a9e404f4f72a2abe1588250b173
- SHA-256 voz.mp3: 43d4ce157d059a4bfa55052e7e2929ad8a5a4addf151370976e4c9570c3eced9
- A13: DISABLED (fallback correcto, no se aplica cine).
- Uso: contraprueba del mismo tema sin look publicitario.

## Notas
- El QC 100/100 aplica al caso medido, no es garantía universal (criterio de ChatGPT).
- con_cine.mp4 es el render intermedio sin audio; la entrega es video_final.mp4 (con voz).
- No se publica ni se envía esta muestra sin autorización del usuario.