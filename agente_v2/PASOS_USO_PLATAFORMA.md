# Pasos de uso de la plataforma (Editor interactivo fractal-film)

**URL:** http://127.0.0.1:8765/  
**Costo:** USD 0 (todo local y gratis). Un render a la vez.

## Paso 1 - Abrí el editor
Entrá a http://127.0.0.1:8765/ desde tu navegador (Chrome, Edge, etc.).

## Paso 2 - Elegí el tipo de video (Preset)
- **Preview 720p 15s (rapido):** para probar rápido antes de renderizar final.
- **Completo 1080p 45s (calidad final):** video largo con motor Remotion original (WebGL).
- **Hook A10 vertical:** clip corto 1080x1920 con texto gancho y movimiento de camara.
- **Short vertical CON VOZ + subtitulos:** ideal para YouTube Shorts/TikTok/Reels (esp/ingles/portugues). Ahora usa el **motor WebGL REAL de Remotion en vertical 1080x1920** (mismo calidad que el video largo; antes era un hook de texto basico). Si Remotion falla, cae solo al hook A10 como respaldo.
- **Video largo 1080p CON VOZ (guion):** para videos largos con locucion y subtitulos.

## Paso 3 - Completá los campos
- **Nombre:** identificador del trabajo.
- **Texto gancho en pantalla:** frase que se muestra en el video (p. ej. "DATO CURIOSO DEL AJO").
- **Describi el material que queres:** tema, estilo, para quien es (queda guardado en `brief.txt` descargable).
- **Guion de voz:** texto que habla la locucion (si no lo escribes, se usa la descripcion).
- **Voz:** Espanol femenina/masculina, English female/male, **Portugues (Brasil) femenina/masculino** (neural, gratis). Ojo: es portugues de BRASIL (pt-BR), no de Portugal.
- **Musica de fondo** (5 opciones):
  - `Original` — pista del proyecto, la voz queda por encima.
  - `Sin musica` — solo la locucion.
  - `Suave` — ambiente relajado (ideal para datos/educacion).
  - `Energetica` — ritmo rapido (ideal para hooks y curiosidades).
  - `Corporativa` — tono institucional (ideal para negocios y servicios).
- **Tipo de subtitulos** (4 opciones):
  - `Ninguno` — sin subtitulos.
  - `Quemados` — clasicos, blanco, fijos en el video.
  - `Destacados` — con color acento, estilo karaoke (resalta la palabra).
  - `Archivo SRT` — no se queman, solo descargable para subirlos a la plataforma.
- **Adjuntar imagen o video:** ruta de un archivo en tu PC (p. ej. `C:/Fotos/mi-foto.jpg` o `C:/Videos/mi-clip.mp4`). Se usa como base del video: si es imagen se anima con movimiento suave; si es video se recorta y escala a vertical.
- **Estilo hook / Segundos hook:** define el estilo visual (Deportes, Datos curiosos, Tecnologia) y la duracion (4s/6s/10s).

### Facultades estilo Higgsfield (gratis, incluidas)
Se combinan entre si. Son filtros FFmpeg sobre nuestro motor WebGL: **USD 0**.
- **Mundo del Short** (solo preset Short): elige en que tramo de la pelicula empieza el fondo — Apertura (orbita), Mundo 1, Mundo 2, Mundo 3. Cada Short puede tener un mundo distinto.
- **Camara:** Sin movimiento, Push-in (acercar), Pull-out (alejar), Pan derecha / izquierda, Subir, Bajar, Zoom punch (golpe de zoom ideal para el gancho inicial).
- **Speed ramp:** Suave (lento→rapido), Fuerte (muy lento→muy rapido), Inversa (rapido→lento, remate dramatico). *Se ignora si hay voz* (cambiaria la duracion y desfasaria el audio).
- **Grado de color:** Natural, Cine (teal-orange), Calido, Frio, Noir (blanco y negro), Vibrante, Vintage.
- **Textura:** Grano + vineta suave, Grano + vineta fuerte, Halacion cinematografica (el brillo se derrama suave, estilo film).

## Paso 4 - Renderizar
Hacé clic en **Renderizar**. El trabajo entra en cola y se procesa uno a la vez.

## Paso 5 - Ver y descargar
Cuando termine (estado `done`), debajo aparece:
- El video para ver online y **descargar video** (video.mp4).
- **descargar brief** (brief.txt con todo lo que pusiste).
- **subtitulos.srt** (si elegiste subtitulos).

## Idiomas para Shorts
El editor soporta nativamente **espanol, ingles y portugues de Brasil (pt-BR)** para la voz y los subtitulos. Elegí la voz que necesites antes de renderizar.

## Variantes de ejemplo generadas (para comparar)
| Demo | Subtitulos | Musica | Voz | Que ver |
|------|-----------|--------|-----|---------|
| resultado-1-curiosidades-ajo | Quemados | Original | Es femenina | version clasica |
| resultado-2-hook-portugues | ninguno | Sin musica | Portugues (Brasil) masculino | hook simple en pt-BR |
| demo3-destacados-suave | Destacados (karaoke) | Suave | Es femenina | subtitulos con color + ambiente relajado |
| demo4-destacados-energetica-pt | Destacados (karaoke) | Energetica | Portugues (Brasil) masculino | subtitulos color + ritmo rapido en pt-BR |

**Recomendacion:** para datos curiosos usa `Destacados + Energetica`; para negocios/servicios `Quemados + Corporativa`; para contenido calmo `Destacados + Suave`.

## Ejemplo de uso (1 minuto)
1. Preset: "Short vertical CON VOZ + subtitulos".
2. Nombre: "dato ajo".
3. Texto gancho: "5 DATOS QUE NO SABIAS DEL AJO".
4. Describi el material: "video corto de curiosidades sobre el ajo, tono educativo, para redes sociales".
5. Guion de voz: "El ajo no solo da sabor. Tiene datos sorprendentes que pocos conocen. A continuacion, 5 curiosidades."
6. Voz: Espanol femenina. Subtitulos: Quemados en el video.
7. Renderizar. Descargar el video y publicarlo.

## Facultades estilo Higgsfield (gratis)
Bloque verde en el mismo formulario. Se combinan entre si:
- **Mundo del Short:** en que tramo del fondo empieza (Apertura / Mundo 1 / Mundo 2 / Mundo 3).
- **Camara:** push-in, pull-out, pan izq/der, subir, bajar, zoom punch (gancho inicial).
- **Speed ramp:** suave, fuerte, inversa (remate dramatico). Se ignora si hay voz (evita desfasar el audio).
- **Grado de color:** natural, cine (teal-orange), calido, frio, noir, vibrante, vintage.
- **Textura:** grano+vineta suave/fuerte, halacion cinematografica (brillo que se derrama).
USD 0. No tocan el motor WebGL: son filtros FFmpeg sobre nuestro render original.

## Novedades de calidad E52 (nivel Ferrari/Lamborghini/Rolex)
- **Grado de color**: nuevos looks de lujo - Oro (hora dorada), Platino
  (frio, negros profundos), Teal & Orange (blockbuster) y LUJO
  (negros aplastados + altas luces doradas, el look Rolex).
- **Marco** (nuevo selector): Letterbox (ventana de cine 16:9) y
  Barras finas (estilo reel de lujo).
- **Ducking automatico**: cuando hay musica + voz, la musica BAJA SOLA
  mientras habla la voz y vuelve cuando calla (mezcla de publicidad real).
  Se activa solo; no hay que configurar nada.
- Receta de anuncio de lujo (probada): camara push + grado LUJO +
  textura Halacion + marco Letterbox + voz + subs destacados.
- Demo generada: out/editor_test/look_lujo_e52.mp4
