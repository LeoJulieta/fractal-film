# E70.1 — Dictamen de derechos de voz para Edge TTS (y alternativas gratuitas)

> Proyecto: fractal-film. Fecha de consulta: 2026-12-22. Costo USD 0, solo documentación (websearch/webfetch), sin cuentas, sin push.
> Contexto: el pipeline (a29_motor_render.py) genera videos con el paquete python `edge-tts`, voces neuronales de Microsoft (es_f/es_m/pt_f/pt_m).

---

## VEREDICTO

**NO APTO para uso comercial tal como se usa hoy** (Edge TTS vía `edge-tts`).

No existe evidencia documental de que Microsoft autorice el uso comercial del servicio
Read Aloud de Edge consumido por `edge-tts`. Por el contrario, la única declaración
directa encontrada en canales oficiales (Microsoft Q&A) es que usar esos repositorios
que dependen del servicio propietaria de Microsoft "puede violar nuestros términos de
servicio" sin una suscripción Azure válida, y que la vía oficial para derechos
comerciales es Azure AI Speech (de pago) o autorización escrita de Microsoft.

**Distinción clave exigida por la directiva:**
- **Acceso técnico gratuito:** SÍ. `edge-tts` funciona gratis hoy, sin clave, sin límite
  documentado de uso. Eso es un hecho verificado (el pipeline lo usa a diario).
- **Autorización comercial:** NO documentada. Gratis ≠ autorizado. Nada en el repositorio
  (README/LICENSE) ni en documentación oficial de Edge grants derechos comerciales sobre
  los AUDIOS generados; la licencia LGPL/MIT cubre solo el CÓDIGO del wrapper, no las
  voces ni el audio de salida.

**Mejor alternativa recomendada para videos comerciales:**
1. **Kokoro TTS** — código Y pesos Apache-2.0, comercial explícito, 82M params, corre en
   CPU, ~2x tiempo real, sin clonación (usa voces fijas, como es_f actual).
2. **ZONOS3-Mini** — pesos Apache 2.0 + runtimes MIT, 43 idiomas (incluye español y
   pt-BR), clonación zero-shot con 60s, ya VERIFICADO en el proyecto (E51).

---

## 1. Tabla de fuentes (URL + fecha de consulta: 2026-12-22)

| # | Fuente | URL | Qué establece |
|---|--------|-----|---------------|
| F1 | Licencia del paquete edge-tts (PyPI) | https://pypi.org/project/edge-tts | Licencia: **LGPL-3.0-only AND MIT** (MIT solo para `src/edge_tts/srt.py`; resto LGPLv3) |
| F2 | LICENSE del repo rany2/edge-tts | https://github.com/rany2/edge-tts/blob/master/LICENSE | "MIT license is used for src/edge_tts/srt.py only. All remaining files are licensed under the LGPLv3" |
| F3 | Release 7.0.0 (re-licenciamiento) | https://github.com/rany2/edge-tts/releases/tag/7.0.0 | Relicenciado a LGPLv3 "to reduce restrictions on users of this library" |
| F4 | README del paquete | https://raw.githubusercontent.com/rany2/edge-tts/master/README.md | Describe el servicio como "Microsoft Edge's online text-to-speech service". **No menciona en ningún punto derechos de uso comercial de los audios.** Solo acepta el SSML que genera Edge mismo (wrapper no oficial) |
| F5 | Microsoft Q&A (respuesta oficial) | https://learn.microsoft.com/en-us/answers/questions/2088770/are-opensource-edge-tts-free-for-commercial-use | Respuesta (2024-10-07): repos que dependen de servicios propietarios de Microsoft — "commercial use without a valid Azure subscription could be a violation of our terms of service". Recomienda Azure AI Speech para uso comercial |
| F6 | Microsoft Q&A (videos monetizados) | https://learn.microsoft.com/en-us/answers/questions/6102333/is-microsoft-edge-tts-permitted-for-commercial-use | Resumen del hilo: para videos monetizados, "No" como comercialmente despejado; "use Azure AI Speech or obtain written authorization from Microsoft" |
| F7 | Microsoft Q&A (aclaración Edge Read Aloud) | https://learn.microsoft.com/en-us/answers/questions/6073502/commercial-licensing-clarification-edge-read-aloud | Confirma que la vía comercial oficial es Azure AI Speech (pago) |
| F8 | Piper — repo original | https://github.com/rhasspy/piper/blob/master/LICENSE.md | Repo original MIT, **archivado**; voces individuales con licencias propias (algunas no comerciales, ej. en_US-ryan-high CC BY-NC-SA 4.0) |
| F9 | Piper — mantenimiento activo | https://github.com/OHF-Voice/piper1-gpl | Trabajo activo migro a Open Home Foundation bajo **GPL-3.0-or-later** (cambio de licencia en 2025) |
| F10 | Coqui TTS | https://github.com/coqui-ai/TTS | Empresa Coqui **cerró en enero 2024**; repo sin mantenimiento (last push ago-2024); código MPL-2.0; fork comunitario idiap/coqui-ai-TTS; **modelos XTTS v2 bajo Coqui Public Model License = SOLO NO COMERCIAL** |
| F11 | Parler-TTS | https://github.com/huggingface/parler-tts/blob/main/LICENSE | **Apache-2.0** (repo y pesos); uso comercial permitido |
| F12 | ZONOS3-Mini | https://huggingface.co/Zyphra/ZONOS3-Mini | Pesos **Apache 2.0**, runtimes MIT; 43 idiomas; clonación zero-shot; ya verificado en el proyecto (E51) |
| F13 | Kokoro TTS | https://github.com/hexgrad/kokoro/blob/main/LICENSE | Código **Apache-2.0**; pesos Kokoro-82M **Apache-2.0** ("With Apache-licensed weights, Kokoro can be deployed anywhere from production environments"); requiere espeak-ng |

---

## 2. Análisis Edge TTS

### 2.1 Qué es exactamente
`edge-tts` es un wrapper NO oficial que consume el servicio de lectura en voz alta
(Read Aloud) del navegador Microsoft Edge. No es un producto Microsoft publicado ni
tiene contrato de licencia con el usuario: no requiere autenticación, no tiene SLA y
acepta únicamente el SSML que el propio Edge genera.

### 2.2 Lo que la licencia del paquete SÍ cubre
- El CÓDIGO del wrapper está bajo LGPLv3 (MIT solo en un archivo de SRT). LGPLv3 permite
  uso comercial del CÓDIGO (enlazarlo, usarlo en proyectos comerciales) cumpliendo
  condiciones de la licencia.
- **Esto NO transfiere derechos sobre las voces neuronales ni sobre los audios generados.**
  Las voces y el audio son salida de un servicio propietarios de Microsoft.

### 2.3 Lo que la documentación oficial dice (evidencia negativa/ambigua)
- F5 (respuesta canal Microsoft, 2024-10-07): el uso comercial de repos que dependen del
  servicio "could be a violation of our terms of service" sin suscripción Azure.
- F6: para videos monetizados la respuesta es "No" como despejado comercialmente; la ruta
  despejada es Azure AI Speech o autorización escrita.
- F4: el README no otorga NIUN derecho de uso comercial; describe solo el mecanismo técnico.
- No existe (verificado) ninguna página de "Terms of Service de Edge TTS" publicada por
  Microsoft que autorice explícitamente el uso comercial de los audios. Los "terms" que
  aparecen en búsquedas (edge-tts.com, ttsout.com) son sitios de terceros, no Microsoft.

### 2.4 Acceso técnico gratuito vs autorización comercial
| Dimensión | Estado | Evidencia |
|-----------|--------|-----------|
| Acceso técnico (instalación, generación de audio) | **GRATUITO y funcional** | F1, F4, y uso diario del pipeline |
| Licencia del código wrapper | LGPLv3 (permite uso comercial del código) | F1-F3 |
| Derechos comerciales sobre VOCES/audios generados | **NO AUTORIZADO documentalmente; riesgo de violación de ToS según Microsoft** | F5, F6, F7 |
| Vía comercial oficial de Microsoft | Azure AI Speech (DE PAGO) o autorización escrita | F6, F7 |

### 2.5 Riesgos concretos para el proyecto
1. **Riesgo contractual/ToS:** Microsoft indica que el uso comercial sin Azure puede
   violar sus términos. Para videos vendidos a clientes (Piloto/Trio/Serie USD 75-590)
   eso es un riesgo real sobre el entregable.
2. **Riesgo de servicio:** al ser un endpoint no oficial del navegador, Microsoft puede
   cortarlo o cambiarlo sin aviso (el proyecto ya sufrió caídas de red/DNS con endpoints).
3. **Riesgo reputacional al cliente:** entregar videos con voz de un servicio no autorizado
   comercialmente para un cliente que paga.

**Conclusión Edge TTS:** se puede seguir usando para demos, pruebas internas y piezas NO
comerciales (es lo que hace hoy el pipeline). Para piezas vendibles, NO debe declararse
apto sin evidencia documental, y esa evidencia no existe.

---

## 3. Alternativas GRATUITAS con condiciones comerciales verificables

| TTS | Licencia exacta | URL oficial | Fecha consulta | ¿Uso comercial? | Notas |
|-----|-----------------|-------------|----------------|-----------------|-------|
| **Kokoro (Kokoro-82M)** | Apache-2.0 (código Y pesos) | https://github.com/hexgrad/kokoro + https://hf.co/hexgrad/Kokoro-82M | 2026-12-22 | **SÍ, explícito** | 82M params, CPU, ~2x tiempo real, requiere espeak-ng; sin clonación; calidad cercana a modelos grandes; voces fijas (equivalente conceptual a es_f/pt_f) |
| **ZONOS3-Mini** | Pesos Apache-2.0, runtimes MIT | https://huggingface.co/Zyphra/ZONOS3-Mini + https://github.com/Zyphra/ZONOS3-Mini | 2026-12-22 | **SÍ, explícito** | 43 idiomas (es, pt-BR, en), clonación zero-shot 60s, 44.1 kHz; YA verificado en el proyecto (E51); pendiente U1 del usuario |
| **Parler-TTS** | Apache-2.0 (repo y pesos) | https://github.com/huggingface/parler-tts | 2026-12-22 | **SÍ** | Mini/Large v1; fuerte en inglés (descripciones de estilo); menos idiomas que ZONOS3 |
| **Piper** | Repo original MIT (ARCHIVADO); activo en OHF-Voice/piper1-gpl bajo **GPL-3.0-or-later** | https://github.com/rhasspy/piper + https://github.com/OHF-Voice/piper1-gpl | 2026-12-22 | **CONDICIONADO** | GPL-3.0 permite uso comercial pero con obligaciones copyleft si se distribuye; además CADA VOZ tiene su propia licencia (algunas CC BY-NC-SA = no comerciales). Hay que auditar voz por voz |
| **Coqui TTS / XTTS v2** | Código MPL-2.0; empresa cerrada (ene-2024); XTTS v2 pesos = **Coqui Public Model License (solo NO comercial)** | https://github.com/coqui-ai/TTS | 2026-12-22 | **NO** | Abandonado sin mantenimiento; los pesos estrella (XTTS v2) prohíben uso comercial y de salidas comerciales |

---

## 4. Recomendación para videos comerciales

1. **Corto plazo (sin instalar nada nuevo):** mantener Edge TTS SOLO para demos internas
   y piezas no comerciales. Documentar que los audios de piezas vendibles NO deben salir
   de Edge TTS.
2. **Migración recomendada para piezas vendibles:** **Kokoro TTS** como primera opción
   (Apache-2.0 sin condiciones, calidad alta, corre en esta PC de 8 GB sin GPU, voces
   fijas mapeables 1:1 a es_f/es_m/pt_f/pt_m actuales) y **ZONOS3-Mini** como segunda
   opción ya verificada en el proyecto (Apache 2.0, español/pt-BR nativos, clonación
   zero-shot 60s = voz propia del usuario una vez resuelto U1).
3. **Si se quiere voz 100% propia y libre:** ZONOS3-Mini con clip de 60s del usuario
   (pendiente U1) da el máximo control de derechos: la voz es del usuario, el modelo
   Apache-2.0.
4. **Descartar para comercial:** Coqui/XTTS v2 (licencia de modelo no comercial) y,
   salvo auditoría voz por voz, Piper (GPL + licencias de voces mixtas).
5. La alternativa "100% despejada" según Microsoft es Azure AI Speech, pero es DE PAGO:
   contradice la regla 1 (costo cero). Por lo tanto la ruta correcta es una alternativa
   de licencia permisiva (Kokoro / ZONOS3-Mini).

**Integración futura (no ejecutada aquí):** a29_motor_render.py ya tiene arquitectura de
fallback de voz; agregar un backend `kokoro` o `zonos3` detrás de la misma interfaz
(`generar_voz`) sería aditivo y no toca el motor productivo. Requiere aprobación y pruebas
de regresión antes de aplicarse (regla: nada de producción sin aprobación).

---

## 5. Etapa

**PREPARADO** — investigación documental completada con fuentes oficiales y verificadas
(2026-12-22). NO es PROBADO: no hay prueba de uso real de las alternativas (Kokoro /
ZONOS3-Mini en el pipeline) ni migración ejecutada. Para pasar a PROBADO haría falta
generar audio real con la alternativa elegida y compararlo contra el actual.

---

## 6. Limitaciones

1. Las respuestas de Microsoft Q&A (F5-F7) son de la comunidad/soporte, no un dictamen
   legal vinculante ni una página de términos oficial publicada; aun así son la ÚNICA
   declaración directa disponible y es negativa/condicional.
2. No se encontraron Términos de Servicio públicos de Microsoft que cubran explícitamente
   el endpoint Read Aloud consumido por edge-tts; la ausencia de términos públicos ya es
   en sí misma un hallazgo (no hay grant que invocar).
3. Las licencias de voces de Piper y de los pesos de terceros (ej. datasets de voz de
   Kokoro derivados de Common Voice) pueden tener condiciones propias; antes de migrar
   conviene auditar la voz concreta elegida.
4. Este dictamen no es asesoría legal. Para una venta de alto riesgo se sugeriría
   consentimiento escrito del cliente + declaración de herramientas usadas.
5. Costo $0: solo búsquedas y fetch de documentación pública; no se instaló nada, no se
   crearon cuentas, no se hizo push, no se tocó código productivo.
