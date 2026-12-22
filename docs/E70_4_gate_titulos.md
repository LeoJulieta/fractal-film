# E70.4 — Gate preventivo de títulos duplicados (canal YouTube)

- **Fecha:** 2026-12-22
- **Etapa:** **PROBADO** (pruebas individuales satisfactorias). **NO INTEGRADO** al flujo real de publicación del agente privado (ver §5).
- **Artefacto:** `scripts/gate_titulos_duplicados.py` v1.0.0 (solo stdlib Python, sin red, sin pagos).
- **Costo:** USD 0. Sandbox. Sin push. Sin publicar nada. Sin responder comentarios.

## 1. Contexto

La auditoría del 2026-12-22 (YouTube Studio) encontró **3 Shorts con el mismo título
"The Secret History Behind Christmas"** (4/3/10 vistas) = señal de spam para el canal.
Este gate impide de forma preventiva publicar títulos duplicados o excesivamente
parecidos y deja evidencia de cada coincidencia para aprobación humana.

## 2. Qué hace

Mantiene un registro histórico de títulos en `out/gate_titulos/registry.jsonl`
(campos: `titulo`, `titulo_normalizado`, `fecha` ISO-8601 UTC, `sha256` del título
normalizado, `video_id` opcional) y compara cada título nuevo contra él con dos mecanismos:

1. **Exacto** — normalización: minúsculas, espacios colapsados, NFKD sin acentos
   (más cruce por sha256 del normalizado).
2. **Similar** — `difflib.SequenceMatcher(autojunk=False).ratio() >= 0.85`.

**Anti falsos positivos (diferencia semántica clave):** si el par similar tiene
números/distintos (p. ej. "5 datos" vs "10 datos") o contenido extra significativo
(contención con palabra ≥3 letras no-stopword, p. ej. "... del ajo" vs "... del ajo
en Argentina"), se emite **WARN** (exit 0, publicado, pero registrado). Solo los
exactos o los `ratio >= 0.85` sin diferencia semántica clave **bloquean** (exit 1).

Toda coincidencia (EXACTO / SIMILAR / CONTENCION, severidad BLOQUEADO/ADVERTENCIA)
queda registrada en `out/gate_titulos/coincidencias.jsonl` con ratio, motivo, títulos,
fecha/video_id del existente y acción.

Registro **fail-closed**: cualquier línea corrupta del registry produce exit 2
(no se revisa ni se lista contra datos corruptos).

## 3. CLI y códigos de salida

```
python scripts/gate_titulos_duplicados.py --revisar "TÍTULO"      # 0=OK, 1=DUPLICADO, 2=error
python scripts/gate_titulos_duplicados.py --registrar --titulo X [--video-id Y]
python scripts/gate_titulos_duplicados.py --listar
python scripts/gate_titulos_duplicados.py --test                  # 0=todas PASS, 1=alguna FAIL
python scripts/gate_titulos_duplicados.py --demo                  # sandbox temporal, no toca registry real
[--base-dir DIR]   opcional (por defecto la raíz de fractal-film)
```

| Código | Significado en `--revisar` | Acción |
|--------|---------------------------|--------|
| 0 | OK (limpio) o WARN (parecido legítimo registrado) | Se puede publicar |
| 1 | DUPLICADO (exacto o similar sin diferencia clave) | **BLOQUEAR y pedir aprobación humana** |
| 2 | Error (registro corrupto, argumento inválido, IO) | No publicar, investigar |

## 4. Evidencia de `--test` (ejecutado 2026-12-22)

`py_compile` OK. Salida real de `--test` (sandbox con `--base-dir` temporal por caso):

```
=== E70.4 gate_titulos_duplicados --test (v1.0.0) ===
[PASS] positivo_exacto_duplicado_exit1        registrar rc=0, revisar duplicado rc=1 (esperado 1), log EXACTO=True
[PASS] similar_distinto_WARN_exit0            revisar variante rc=0 (esperado 0=WARN), log WARN=True
[PASS] negativo_limpio_exit0                  revisar limpio rc=0 (esperado 0), sin coincidencias=True
[PASS] registrar_y_listar                     registrar rc=0, listar rc=0, sha256_ok=True, contenido_ok=True
[PASS] archivo_corrupto_exit2                 registry corrupto: revisar rc=2, listar rc=2 (esperado 2/2)
[PASS] numeros_distintos_WARN_exit0           '5 datos' vs '10 datos' rc=0 (esperado 0=WARN por dato distinto)
[PASS] similar_sin_diferencia_exit1           typo/casi idéntico rc=1 (esperado 1=BLOQUEADO)
RESULTADO: 7/7 PASS
EXIT=0
```

**7/7 PASS.** Casos obligatorios de la directiva: positivo exacto (exit 1), similar
distinto "5 datos del ajo" vs "5 datos del ajo en Argentina" (WARN exit 0), negativo
limpio (exit 0), registrar+listar (sha256 verificado), archivo corrupto (exit 2).
Extras: números distintos (WARN) y casi-idéntico sin diferencia clave (exit 1).

`--demo` también OK (5/5 pasos en sandbox temporal; el registry real no fue tocado).

Verificación read-only contra el registry real (vacío): `--listar` exit 0,
`--revisar "<título cualquiera>"` exit 0 y **no se creó** `out/gate_titulos/`
(comportamiento read-only confirmado).

## 5. Integración al flujo de publicación del agente privado (SOLO DOCUMENTADA — NO hecha)

La integración real al repo privado (`LeoJulieta/agente-autonomo`, agente de Shorts)
requiere aprobación y **NO se hizo** (sandbox: sin push, sin tocar código productivo).
Diseño propuesto:

1. **Antes de subir** cada Short, el agente ejecuta:
   `python scripts/gate_titulos_duplicados.py --revisar "<titulo>"`.
2. **exit 0** (limpio o WARN) → continúa la publicación (WARN queda registrado).
3. **exit 1** → **no publica**; encola el título en una cola de aprobación humana
   (p. ej. `out/gate_titulos/pendientes_aprobacion.jsonl`) y notifica. Nunca publica
   por su cuenta un título bloqueado.
4. **exit 2** → detiene el ciclo de publicación de ese video (fail-closed) y reporta.
5. **Tras publicar con éxito** → `--registrar --titulo "<titulo>" --video-id "<id>"`
   para alimentar el registry histórico.

Puntos de anclaje candidatos en el agente privado: antes del paso de upload de
`youtube_shorts_agent.py` (y del flujo `viral_followup`/`TOPIC_OVERRIDE`, que fueron
el origen de las republicaciones duplicadas detectadas).

## 6. Limitaciones

- Solo compara **texto de título**; no detecta contenido duplicado con títulos
  diferentes (eso es política de republicación, no de este gate).
- Heurística de "diferencia semántica clave" basada en números + contención con
  palabras significativas: puede dejar pasar (WARN) pares que un humano consideraría
  duplicados, o bloquear (exit 1) pares con formulaciones casi idénticas pero
  intención distinta (ej. misma frase con signo de exclamación distinto → bloquea,
  lo cual es intencional y conservador).
- Listado de stopwords corto (es/en básico); no es un NLP completo.
- Escaneo lineal O(n) por revisión: suficiente para cientos/miles de títulos;
  para registros muy grandes convendría índice por prefijo/hash.
- Registry local por máquina: no deduplica entre canales distintos ni con lo ya
  publicado en YouTube (no se consulta la API de YouTube).
- No responde comentarios ni publica automáticamente (por directiva E70.4).

## 7. Estado

| Componente | Estado |
|---|---|
| `scripts/gate_titulos_duplicados.py` | CREADO, py_compile OK, 7/7 PASS |
| `--demo` | OK (sandbox temporal) |
| Registry real `out/gate_titulos/` | NO creado aún (se crea al primer `--registrar`) |
| Integración agente privado | SOLO DOCUMENTADA (§5), requiere aprobación, NO hecha |
| Push / publicación | NO (sandbox) |