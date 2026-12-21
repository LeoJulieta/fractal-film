# Oferta única - Shorts cinematográficos verticales (agente de Shorts)

Estado: documento unificado de la oferta comercial del agente de Shorts.
Fecha: 2026-12-21. Costo interno: USD 0. Preparado para mostrar/ofrecer; **no publicado, no enviado, sin cuentas nuevas y sin contactos**.

Fuentes (no modificadas): `out/paquete_comercial_shorts/OFERTA.md`, `out/portfolio_p1/OFERTA_P1.md`, `out/paquete_comercial_shorts/ESPECIFICACIONES_TECNICAS.md`, `out/paquete_comercial_shorts/FACULTADES_HONESTAS.md`, `out/paquete_comercial_shorts/GUIA_ENTREGA.md`, `out/paquete_comercial_shorts/MUESTRAS.md`, `out/portfolio_p1/INFORME.md`.

## (a) Escalera única de 3 niveles

| Nivel | Qué entrega | Precio USD | Precio por pieza | Plazo | Revisiones |
|---|---|---|---|---|---|
| **Piloto** | 1 Short 30-60 s + guion + SRT + QC | 75 | 75.00 | 72 h | 2 rondas |
| **Trio** | 3 Shorts 30-60 s + guiones + SRT + QC | 190 | 63.33 | 7-10 días | 2 rondas por pieza |
| **Serie** | 10 Shorts 30-60 s + guiones + SRT + QC + 1 versión de prueba | 590 | 59.00 | 3-4 semanas | 2 rondas por pieza |

Condiciones de la escalera:
- Moneda: USD. Precio de lanzamiento: se mantiene mientras no haya 3 clientes pagando; después se revisa.
- Aprobación de guion + storyboard antes de renderizar; sin aprobación no se renderiza.
- Plazos tal cual la fuente (72 h, 7-10 días, 3-4 semanas). El plazo de render empieza con el brief y el guion/storyboard aprobados.

**Unificación respecto de los dos documentos fuente:**
- `OFERTA.md` y `OFERTA_P1.md` coinciden en precios (75 / 190 / 590 USD), plazos (72 h / 7-10 días / 3-4 semanas) y contenido de cada nivel: **no hubo diferencia de importes que unificar; no cambió ningún precio**.
- Unificaciones de forma: grafía única "30-60 s"; "2 rondas de revisión por pieza" explícito en los 3 niveles; el precio por pieza es derivado (precio / cantidad) y no figuraba en la fuente.
- "1 versión de prueba" (solo Serie) se conserva textual: la fuente no define su alcance; precisarlo en el brief.

## (b) Qué incluye y qué NO incluye por nivel

### Incluido en los 3 niveles (por pieza)
- MP4 final **1080x1920** (9:16), 30 fps, H.264 + AAC, subtítulos quemados.
- **Motor Remotion** (composición WebGL real 1080x1920) + facultades FFmpeg: movimientos de cámara (push, pull, pan, zoom punch), looks (cine, lujo, oro, platino, teal_orange, halación, grano, viñeta, letterbox/barras suaves), color selectivo por hue, slow motion, cortes al beat, sound design sintético (riser/hit/transición), ducking de música bajo voz.
- **Sin watermark**.
- Guion original + storyboard (por tema/señal/ángulo; no se copian videos ajenos).
- Voz neural propia y consistente (es / en / pt-BR; 24 kHz mono).
- Música/SFX propios (sintéticos) o B-roll gratuito con licencia verificable (Pollinations siempre; Pexels/Unsplash con clave opcional) o fondos generados.
- Subtítulos quemados en el video; SRT separado cuando se pide.
- Informe QC breve (duración, resolución, audio, score 0-100) + SHA-256 de los archivos entregados.

| Nivel | Cantidad de piezas | Extras específicos | Precio por pieza |
|---|---|---|---|
| Piloto | 1 | Ninguno (paquete de entrada) | 75.00 |
| Trio | 3 | Mismas condiciones por pieza | 63.33 |
| Serie | 10 | + 1 versión de prueba (alcance a precisar en el brief) | 59.00 |

### NO incluido en ningún nivel
- **Lip sync** con personas reales, actores o voces de terceros.
- **Héroes reales** generados en GPU gratuita (Backlot en Colab free muere por OOM; A11 no supera a Higgsfield hoy).
- **Audio 48 kHz/estéreo**: la voz TTS sale a 24 kHz mono; se entrega tal cual con la limitación declarada.
- Resolución mayor a 1080x1920.
- Voz clonada de terceros o de locutores reconocidos sin consentimiento.
- Derechos de stock pagado; solo B-roll gratuito/verificable o generado.
- Garantía de viralidad, ventas o alcance.
- Cambios de fondo del brief después de aprobado; cambios extra o piezas extra se cotizan.
- Entrega en horas: el plazo real mínimo es 72 h por pieza (incluye guion, render y QC).
- Publicación en redes, gestión de cuentas o pauta publicitaria.

Nota honesta: el QC 100/100 aplica al caso medido, no es garantía universal.

## (c) Prueba: 2 muestras reales de 60 s (cine / no-cine)

Mismo tema ("Auditoría n8n: 3 errores ocultos que rompen tu automatización"), misma duración, distinto look. Hashes verificados contra los archivos reales el 2026-12-21.

| Muestra | Archivo | SHA-256 | Duración | Formato | Audio | QC | Tamaño |
|---|---|---|---|---|---|---|---|
| Cine (A13 APPLIED) | `out/portfolio_p1/muestras/cine_60s.mp4` | `dd50a97aa60d44445aa0525758ba650b500f93bb79c1cde9d436ef36207eefbe` | 60.10 s | 1080x1920, H.264 + AAC 1ch 24 kHz | cobertura 100%, mean -23.0 dB, max -2.7 dB (sin clipping) | 100/100 EXCELENTE | 44,751,822 bytes |
| No-cine (A13 DISABLED) | `out/portfolio_p1/muestras/nocine_60s.mp4` | `501f0835b9f93bd883c8f550376335e7cd4c1a9e404f4f72a2abe1588250b173` | 60.10 s | 1080x1920, H.264 + AAC 1ch 24 kHz | cobertura 100%, mean -22.8 dB, max -4.3 dB (sin clipping) | 100/100 EXCELENTE | 183,064,649 bytes |

- La muestra cine es la pieza de referencia con look de producción publicitaria; la no-cine es la contraprueba del mismo tema sin cine (video base 45 s llevado a 60 s por loop; A13 DISABLED).
- Hashes coinciden con `out/paquete_comercial_shorts/MUESTRAS.md` y `out/portfolio_p1/MANIFIESTO_SHA256.txt`.
- Vista previa: `out/portfolio_p1/index.html` (autocontenido, offline, 2 videos, 0 URLs externas).

## (d) Evidencia E2E 18/18

- Script: `scripts/e2e_cierre_60s.py`. Resultado: `out/e2e_cierre/informe_20261221_112628.json` -> `gates_ok=18`, `gates_total=18`, `aprobado=true`.
- Manifiesto: `out/e2e_cierre/MANIFIESTO_SHA256.txt` (contiene los 2 SHA-256 de las muestras).

| Gates | Qué verifica | Resultado (cine / no-cine) |
|---|---|---|
| G1 existe | Archivo presente | PASS / PASS (44,751,822 / 183,064,649 bytes) |
| G2 resolución | 1080x1920 | PASS / PASS |
| G3 duración | 55-65 s | PASS / PASS (60.1 s) |
| G4 códecs | h264 / aac | PASS / PASS |
| G5 audio por contenido | estado OK, subscore 40/40 | PASS / PASS (cobertura 100%, sin clipping, sin pistas duplicadas, sync 0.00 s) |
| G6 A13 coherente | APPLIED (cine) / DISABLED (no-cine) | PASS / PASS |
| G7 calidad | score >= 70 y listo_para_publicar | PASS / PASS (100/100, listo_para_publicar=True) |
| G8 SHA-256 | hash del entregable | PASS / PASS |
| G9 regresión | 40 PASS / 0 FAIL (rc=0) | PASS |
| G10 comparación | PSNR cine vs no-cine < 45 dB | PASS (26.97 dB = diferencia real de píxeles) |

- 8 gates x 2 runs + G9 + G10 = **18/18 PASS**. Límites: el QC 100/100 corresponde al caso medido y no es garantía universal; la regresión 40/40 y la comparación PSNR sí son verificables de forma reproducible.

## (e) FICHA_DE_ENTREGA (1 página)

> **Shorts cinematográficos verticales - ficha de entrega**
>
> **Qué recibe el cliente (por cada pieza):**
> - Video MP4 **1080x1920** (9:16), 30 fps, H.264 + AAC, subtítulos quemados, **sin watermark** (motor Remotion + acabado FFmpeg).
> - Guion/voz usado (texto y notas de dirección) + storyboard aprobado.
> - Subtítulos SRT separados (cuando se piden o para edición propia).
> - Informe QC breve (duración, resolución, audio, score 0-100) y SHA-256 de los archivos entregados.
> - Voz neural propia y consistente (es / en / pt-BR), música/SFX propios, B-roll gratuito con licencia verificable o fondos generados.
>
> **Cuánto y en cuántos días** (precios de lanzamiento en USD, desde la aprobación de brief + guion/storyboard):
> | Nivel | Piezas | Precio | Plazo |
> |---|---|---|---|
> | Piloto | 1 Short 30-60 s | 75 USD | 72 h |
> | Trio | 3 Shorts 30-60 s | 190 USD | 7-10 días |
> | Serie | 10 Shorts 30-60 s + 1 versión de prueba | 590 USD | 3-4 semanas |
>
> **Revisiones:** 2 rondas incluidas **por pieza** (una lista de cambios consolidada por ronda). Cambios dentro del brief aprobado se incluyen; cambio de brief o piezas extra se cotizan.
>
> **Formato de entrega:** archivos digitales por el canal acordado (archivo y/o enlace): MP4 maestro + SRT (si se pidió) + guion + informe QC + SHA-256. Sin render previo a la aprobación del guion/storyboard.
>
> **El cliente aporta:** brief (marca/producto, público, mensaje, tono, duración 30-60 s, idioma, materiales opcionales propios), aprobación de guion/storyboard y confirmación escrita de conformidad.
>
> **No incluye:** lip sync, héroes reales, audio 48 kHz/estéreo (voz 24 kHz mono), resolución mayor a 1080x1920, stock pagado, garantía de viralidad/ventas/alcance, entrega en horas, publicación o pauta.
>
> **Pago y contacto:** por el canal acordado con el cliente; facturación/emisión según país y trámite del usuario. No se publica ni se contacta a nadie sin autorización del usuario. Precio de lanzamiento vigente mientras no haya 3 clientes pagando.
