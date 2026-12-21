# Integracion de hallazgos recientes en el agente de Shorts (2026-12-21)

Alcance: solo lectura + este archivo. No se modifico a29_motor_render.py,
a38_orquestador_shorts.py ni evolution_engine.py. Sin push, sin cuentas, costo USD 0.
Fuentes leidas: out/modelos_free/redundancia_20261218.md,
out/remotion_vs_higgsfield_20261218.md, out/vps_free/plan_20261218.md,
out/portfolio_p1/INFORME.md, agente_v2/ESCALONES.md (E55-E56) y BITACORA_VIVA (E57).

---

## (a) Hallazgos YA integrados (verificables en el repo)

| Hallazgo | Donde esta integrado | Evidencia |
|---|---|---|
| Gateway con 6 proveedores / 20 modelos (groq, openrouter, nim, kilo, cohere, workers-ai) | scripts/llm_gateway.py, MANIFESTO_MODELOS (5+4+3+3+2+3 = 20) | E57: E2E 7/7, --probe 4/4, 12 PASS en vivo (groq qwen3.8 y gpt-oss, kilo lightning y super-vl, cohere command-a y north-mini, openrouter super-vl y lightning, nim super-vl) |
| Redundancia de modelos >= MiMo (Nemotron 550B, Qwen4 35B, DeepSeek V4.1 Flash, Qwen 3.8 27B, GPT-OSS 120B, Cohere, Kilo) | gateway + agente_v2/llm_router.py (chat_campeon con failover) | E55 y E57; regresion 40/40 PASS |
| Remotion como motor base; Higgsfield descartado para produccion gratis | a29 + a38 (1080x1920, sin watermark, uso comercial, automatizacion) | out/remotion_vs_higgsfield_20261218.md, veredicto "Remotion gana por amplio margen" |
| Auditoria de audio por contenido (no solo por presencia de stream) | scripts/audio_validacion.py + a37 (visual_tecnico 0-60 / audio_integridad 0-40) | E56 correccion 1 |
| A13 verificado por PSNR (no solo invocado) | a38.verificar_a13 + a13_evidencia en resumen_run.json (APPLIED / FAILED_FALLBACK / DISABLED) | E56 correccion 2 |
| Latencia LLM medida y registrada | scripts/llm_gateway.py -> out/gateway_latencia.jsonl + --probe | E56: groq 735 ms, openrouter 1367 ms, nim 17050 ms, router 1350 ms |
| Gates E2E 60 s | scripts/e2e_cierre_60s.py (G1-G10) sobre out/e2e_60s | 18/18 APROBADO (E56), EVIDENCIA_60S.md/.json presentes |
| Paquete comercial y portfolio con muestras reales | out/paquete_comercial_shorts/ (OFERTA, ESPECIFICACIONES, FACULTADES_HONESTAS, GUIA_ENTREGA, MUESTRAS, PROSPECTOS) y out/portfolio_p1/ (index.html, OFERTA_P1, METODO_PROECCION, verify.py, manifiesto) | P1 cerrado: cine_60s SHA-256 dd50a97a..., nocine_60s SHA-256 501f0835..., verify PASS 8 archivos |
| Plan VPS gratis (Cloudflare Workers AI / Kaggle T4x2 / Hostless) | documentado y diferido a P2 | E55: despliegue solo si hay necesidad real de agentes externos |

---

## (b) Falta integrar (archivo -> accion concreta)

1. `scripts/llm_gateway.py` (MANIFESTO_MODELOS) -> quitar o marcar como no disponibles las
   rutas que fallaron en E57 (slugs openrouter 404, nemotron-ultra 400, NIM glm/minimax
   timeout) y dejar en el manifiesto solo los 12 modelos con PASS reproducible; re-ejecutar
   `python scripts/llm_gateway.py --test` y `--probe`.
2. `agente_v2/ESCALONES.md` -> falta la seccion E57 (existe E55 y E56). Agregar E57 con los
   12 PASS / 4 FAIL y el commit fa0b0d5 para que la documentacion no quede desfasada.
3. `agente_v2/tools/a19_dashboard.py` -> no tiene seccion de gateway ni de E2E: agregar
   bloque con modelos del gateway, ultima latencia (out/gateway_latencia.jsonl), resultado
   E2E (18/18) y estado del portfolio P1; luego `--test`.
4. `agente_v2/tools/a32_director_creativo.py` -> hoy usa solo llm_router (local). Para
   GitHub Actions no hay localhost: agregar fallback opcional a `LLM_GATEWAY_URL` +
   `LLM_GATEWAY_TOKEN` (mismo contrato OpenAI) con fail-soft al router.
5. `out/portfolio_p1/index.html` -> no enlaza la evidencia de calidad: copiar
   out/e2e_60s/EVIDENCIA_60S.md dentro de portfolio_p1 y referenciarla (sin URLs externas,
   manteniendo verify.py en PASS).
6. `out/paquete_comercial_shorts/FACULTADES_HONESTAS.md` -> agregar la tabla Remotion vs
   Higgsfield como respaldo de "sin watermark / uso comercial / 1080x1920", sin prometer
   nada que el motor no haga (sin lip sync, sin heroes reales, audio no 48 kHz estereo).
7. `out/paquete_comercial_shorts/PROSPECTOS.md` y `out/portfolio_p1/METODO_PROECCION.md` ->
   son plantillas: revalidar datos publicos (OSM/web) antes de cualquier uso. Hoy 0
   contactos, 0 publicaciones.
8. `scripts/llm_gateway.py` (modelos nuevos del catalogo) -> Z.AI / SambaNova / Cloudflare
   Workers AI siguen fuera del gateway por falta de clave del usuario; agregar solo tras
   verificar HTTP 200 con clave real (no agregar a ciegas).
9. Despliegue VPS gratis (plan_20261218.md) -> bloqueado por el usuario: falta
   CLOUDFLARE_ACCOUNT_ID en `.env` y KAGGLE_API_TOKEN vigente. Sin eso no hay gateway 24/7
   ni burst GPU; el circuito actual funciona en local.
10. `scripts/e2e_cierre_60s.py` -> los gates validan el caso 60 s; falta un caso corto
    (15-20 s) para el formato Short real que se vende en el paquete Piloto, con los mismos
    G1-G10 (duracion ajustada).

---

## (c) Top 3 acciones de mayor impacto para el circuito de ingresos (P1: calidad real + primer cliente Fiverr)

1. **Cerrar la oferta y el entregable que se puede cobrar hoy (USD 0 de costo).**
   Archivos: `out/paquete_comercial_shorts/OFERTA.md` + `out/portfolio_p1/OFERTA_P1.md`.
   Accion: dejar UNA sola escalera de precios coherente (Piloto / Trio / Serie), con las 2
   muestras de 60 s y la evidencia 18/18 como prueba, y una ficha de entrega de 1 pagina
   (que recibe el cliente, en cuantos dias, cuantas revisiones, que NO incluye). Sin esto
   no hay nada que publicar ni cotizar; con esto el unico paso restante es del usuario
   (verificacion fiscal de Fiverr + clic de publicacion).
2. **Subir la calidad real donde el QC aun es ciego (evita reembolsos y reseñas malas).**
   Archivos: `scripts/audio_validacion.py` + `a29` (accion documentada, no ejecutada aqui).
   Accion: medir y luego exigir salida 48 kHz estereo en el mux, y agregar al QC un chequeo
   de sincronia voz/subtitulo (deriva maxima tolerada). Hoy el QC 100/100 no distingue un
   audio 24 kHz mono ni una deriva de subtitulos, y eso es exactamente lo que un cliente
   nota primero.
3. **Medir el circuito completo, no la pieza tecnica.**
   Archivo: `agente_v2/tools/a19_dashboard.py` + `out/portfolio_p1/INFORME.md`.
   Accion: un solo tablero con 5 numeros: muestras producidas, gates E2E aprobados,
   prospectos revalidados, ofertas publicadas, USD cobrados. Hoy el tablero muestra estado
   tecnico y "Fiverr ACTIVO" pero no une calidad -> oferta -> cliente -> cobro, asi que no
   se puede saber si el sistema avanza comercialmente o solo produce videos.

---

## Declaracion final

- 0 archivos del motor modificados (a29, a38, evolution_engine.py intactos).
- 0 contactos, 0 publicaciones, 0 cuentas, 0 USD.
- Este documento es el unico archivo creado.
