# ESTRATEGIA MULTIPLATAFORMA UNIFICADA — 2026-12-29

> Fuentes cruzadas: (1) investigación de "Sola Mini" (resumen del usuario),
> (2) mediciones empíricas propias de esta sesión (Flow 12cr/4s, Vids promo
> 240s, descargas resueltas, anuncio QC 93/100), (3) auditoría YouTube Studio
> 2026-12-29 (canales Daily Info Trend UCaoWCpHRMff22BFMLg146cw).
> Reglas vigentes: USD 0, sin cuentas nuevas sin aprobación, GitHub primero,
> etapas honestas PREPARADO/PROBADO/INTEGRADO/OPERADO, QC dual (técnico +
> creativo min 85/100), no-gaming de métricas.

## 1. Auditoría YouTube Studio (2026-12-29)

### Métricas del canal (28 días)
| Métrica | Valor | Tendencia |
|---|---|---|
| Visualizaciones | 4,4 K | ⬇️ (era 7,2 K el 12-dic) |
| Tiempo de visualización | 7,6 h | ⬇️ (era 12,1 h) |
| Suscriptores | 20 (+3) | estable-baja |
| Vistas 48 h | 65 | — |

### Shorts recientes (todos 0-1 vista)
- 28-dic: "🚨 5 Shocking New Year Traditions..." ×2 (duplicado) — 1 y 0 vistas
- 28-dic: "🔥 Secrets Behind New Year Nobody Tells You" — 0 vistas
- 27-dic: "🚨 5 Shocking New Year Traditions..." (3era vez) — 0 vistas
- 27-dic: "🔥 Secrets Behind New Year..." (duplicado) — 0 vistas
- Top históricos cayendo: Jessica Biel 🤖 25/16 vistas, Premier League 4.

### Diagnóstico honesto
1. **Duplicación masiva**: los mismos títulos se publican 2-3 veces (el gate
   de dedup del agente privado no frena las republicaciones virales). YouTube
   los penaliza con 0 vistas.
2. **Títulos clickbait con emojis** (🚨🔥🤖): apariencia spam, CTR bajo, riesgo
   de señal de spam.
3. **Descripciones IA genéricas** ("A jaw-dropping look at...") sin valor único.
4. **Monetización lejana**: 20 subs (requiere 500-1000) + 7,6 h/28d.
5. **Conclusión estratégica**: el pipeline auto-Shorts actual NO funciona como
   canal de crecimiento. El activo real es la CALIDAD nueva (anuncio automotriz
   Vids/Flow, QC 93/100) — vender servicios/productos, no perseguir views.

### Obligación de divulgación IA (importante)
- YouTube exige marcar "Contenido alterado/sintético" (Altered content) en
  videos con video IA realista (Veo/Omni/Vids/Flow). Los Shorts actuales
  (imágenes stock + guion IA) probablemente no lo requieren; los nuevos clips
  de Vids/Flow SÍ.
- El checkbox está en el flujo de SUBIDA (no en Studio). El agente NO sube
  automáticamente videos con clips IA hasta implementar el disclosure.

## 2. Matriz de plataformas (rol unificado)

| Plataforma | fortaleza medida | rol en la estrategia | costo |
|---|---|---|---|
| **Google Vids** | 10s verticales 9:16 NATIVOS + audio generado; promo 25 videos hasta 31-ene-2027 (~17 clips restantes este mes) | **Motor principal de clips hero verticales** ( Short/Reels/TikTok + anuncios) | USD 0 |
| **Google Flow** | 50 cr/día; Omni Flash 1.2 (3cr/s 720p); Veo 3.1 Lite 8s; agent + Scenebuilder | Clips hero diarios cortos + experimentación (4s/720p = 12cr ≈ 4 clips/día) | USD 0 |
| **Fabrica PIL local (a46)** | 15 categorías, sin límites, offline | Fondo/texturas cuando los clips IA no rinden o se acaba el cupo | USD 0 |
| **Pollinations** | circuit breaker caído (402) | Solo si vuelve; nunca dependiente | USD 0 |
| **Pexels/Unsplash** | stock libre (keys opcionales) | B-roll complementario | USD 0 |
| **Kling** (a registrar) | ~66 cr/día, 5s/720p, watermark, **SIN uso comercial en free** | Solo cutaways de prueba interna (no monetizados) | USD 0 |
| **Pika** (a registrar) | uso comercial SÍ en free (resolución menor) | Cutaways comerciales-safe 1-2s | USD 0 |
| **PixVerse/Hailuo/Luma/Runway** | free one-time/limitado | Backup experimental | USD 0 |
| **CapCut/DaVinci** | edición manual | NO necesarios: a48/a29/a37 cubren montaje+QC automatizado | USD 0 |
| **Kokoro TTS** | Apache-2.0, 6 voces, local | Voz comercial (regla E70.1b vigente) | USD 0 |
| **Whisper local** | subtitles + sync ASR | Subtítulos y validación acústica | USD 0 |

### Matemática de créditos Flow (verificada empíricamente)
- Omni Flash 1.2: 720p = 3 cr/segundo → 4s = 12cr (MEDIDO: "cuesta 12 puntos")
- 50 cr/día = 4 clips de 4s/720p, o 1 clip de 10s/360p (10cr), o mixto
- Refresh diario con la PRIMERA generación; no acumulan
- Hora punta 14-17 UTC (11-14 ARG): generar temprano o después

### Matemática de cupo Vids (verificada empíricamente)
- Promo cuenta personal: 250s = 25 clips de 10s hasta 31-ene-2027
- Usados: 70s (7 clips) → **restante ~170s = 17 clips este mes**
- Reset mensual; los clips de Vids SÍ se pueden exportar sueltos (metodo
  pestaña nueva resuelto y probado 6 veces — corrige el reporte de Sola Mini)

## 3. Flujo de producción unificado (propuesto)

```
IDEA (google_trends.py / competencia_shorts.py / dolores reales)
  → GUION (Groq/Cohere/OpenRouter free, a32)
  → CLIPS:
      hero vertical 10s con audio  → VIDS (cupo promo, 9:16 nativo)
      hero corto 4s diario         → FLOW (12cr, Omni Flash)
      cutaway interno 5s           → Kling (solo pruebas, no comercial)
      cutaway comercial 1-2s       → Pika (free con licencia comercial)
      b-roll/fondo                 → Pexels/Pollinations/fábrica PIL
  → ENSAMBLE (a48: trim+xfade+acrossfade+manifiesto; o a38 completo)
  → VOZ (Kokoro, regla E70.1b) + SUBS (Whisper + quemar_subs)
  → QC DUAL: a37 técnico (>=90) + creativo (>=85, juicio humano/IA)
  → DISCLOSURE: marcar "Contenido alterado" SIEMPRE que haya clips IA realistas
  → PUBLICACIÓN: Shorts del canal (con gate de dedup E70.4 arreglado)
     y/o entrega comercial (Fiverr G1/G2 video ads, copy en agente_v2/)
```

## 4. Correcciones urgentes recomendadas (orden)

1. **Frenar duplicados**: el agente privado sigue publicando títulos repetidos
   (gate E70.4 existe pero no se integró al repo privado / las republicaciones
   virales lo saltean). Requiere aprobación para tocar el repo privado.
2. **Eliminar títulos emoji-clickbait** del plantillero de títulos (o test
   A/B con títulos limpios tipo "5 datos del Ají" que ya funcionó en tests).
3. **Divulgación IA** obligatoria en todo upload con clips Vids/Flow.
4. **Pivote comercial**: el canal NO es el producto; el producto son los
   anuncios/servicios de video IA (Fiverr G1 AI Video Ads +265% demanda).
   El anuncio automotriz v1 (QC 93/100) es el primer demo vendible.
5. **Registrar Kling/Pika** solo con aprobación explícita del usuario (cuentas
   nuevas) y verificando términos comerciales vigentes antes de usar.

## 5. Licencias comerciales — verificar antes de monetizar

| Fuente | Estado licencia |
|---|---|
| Vids/Flow free tier | ⚠️ VERIFICAR términos de uso comercial de Google (pendiente) |
| Pika free | ✅ comercial según Sola Mini (verificar al registrar) |
| Kling free | ❌ NO comercial en free |
| Pexels/Unsplash | ✅ licencias libres estándar |
| Kokoro | ✅ Apache-2.0 |
| Música | YouTube Audio Library / Pixabay (revisar atribución) |

## 6. Estado actual (honesto)

- E73.1 INTEGRADO: 5 escenas verticales + 2 variaciones, cupo ~17 clips.
- E73.2 INTEGRADO: anuncio automotriz v1 18s QC 93/100 + manifiesto.
- Canal YouTube: en declive, NO es canal de crecimiento; auditoría hecha.
- Fiverr: 3 gigs ACTIVOS (n8n, G4, G6), 0 ventas, 2 estafadores denunciados.
- Pendientes usuario: push GitHub (9 commits), W-9 Fiverr si aplica,
  aprobación para tocar repo privado (dedup), registro Kling/Pika si procede.
