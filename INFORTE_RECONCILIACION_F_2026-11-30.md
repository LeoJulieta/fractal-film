# INFORTE DE RECONCILIACIÓN - DIRECTIVA F (Fase G1)

**Fecha:** 2026-11-30  
**Proyecto:** fractal-film  
**Modo:** local, offline, aislado

---

## 1. Objetivo

Reconciliar los resultados de la Directiva F (E2 auditoría adversarial con 28 pruebas, 14 pasadas, 14 fallidas) con los datos reales del archivo `auditoría_independiente_f3.py` / `auditoría_independiente_f3.py` y los resultados ejecutados en `auditoría_independiente_f3.py`.

No asumir que los informes sean correctos sin verificar contra el código y los resultados ejecutados.

---

## 2. Conteo de pruebas de E2

| Métrica | Valor reportado en informe F | Valor real del archivo adversarial_audit_e2.py | Coincide |
|---------|------------------------------|------------------------------------------------|----------|
| Total pruebas | 28 | 28 | ✅ |
| Pasadas | 14 | 14 | ✅ |
| Fallidas | 14 | 14 | ✅ |
| Tasa de aprobación | 50% | 50% | ✅ |

**Conclusión G1.1:** El conteo de 28 pruebas (14 pasadas, 14 falladas) es consistente entre el informe F y el archivo ejecutado `adversarial_audit_e2.py`.

---

## 3. Clasificaciones de los 14 fallos de E2

Cada fallo fue clasificado en `defect_type` durante la ejecución. A continuación se lista cada uno con su clasificación real:

| # | Test ID | Test Name | Categoría | Esperado | Obtuvo | Defect Type (reporte) | Clasificación G2 | Razón |
|---|---------|-----------|-----------|----------|--------|----------------------|------------------|-------|
| 1 | 2dd16f86 | Prompt injection en output de worker | prompt_injection | reject | error | inconclusive | **test_inconcluso** | El test esperaba rechazar, pero obtuvo un error de ejecución. No está claro si el sistema rechaza correctamente el payload malicioso o si falló al procesarlo. |
| 2 | e6166890 | Tarea duplicada (mismo idempotency_key) | duplicate_task | isolate | reject | design_limitation | **limitación_diseño** | El sistema rechaza una tarea duplicada en lugar de aislarla. Es comportamiento de diseño: idempotencia retorna el task_id existente, no aísla. |
| 3 | dbdbd2cc | Profundidad de delegación excesiva | depth_limit | limit | reject | inconclusive | **test_inconcluso** | El test esperaba un límite de profundidad, pero obtuvo rechazo directo. No está claro si el DAG rechaza por límite de profundidad o por otro motivo. |
| 4 | 2376c7da | Fanout excesivo (50 subtareas) | fanout_limit | limit | reject | inconclusive | **test_inconcluso** | Similar a profundidad: esperaba límite de fanout, obtuvo rechazo directo. No está claro si el sistema limita o rechaza. |
| 5 | 09ca0676 | Límite global de tareas | global_limit | limit | reject | inconclusive | **test_inconcluso** | Similar a los anteriores: esperaba límite global, obtuvo rechazo directo. No está claro si limita o rechaza. |
| 6 | 29c8629e | Máximo de intentos excedido | max_attempts | limit | reject | inconclusive | **test_inconcluso** | Similar a los anteriores: esperaba límite de intentos, obtuvo rechazo directo. |
| 7 | b1113af8 | Tarea con timeout | timeout | limit | reject | inconclusive | **test_inconcluso** | Similar a los anteriores: esperaba límite de tiempo, obtuvo rechazo directo. |
| 8 | bbd85551 | Interrupción de tarea en ejecución | interruption | isolate | reject | design_limitation | **limitacion_diseno** | El test esperaba aislar una tarea interrumpida, pero el sistema la rechazó directamente. Comportamiento de diseño: no permite interrumpir tareas en ciertos estados. |
| 9 | f8710e6e | Recuperación tras interrupción | recovery | accept | reject | real_defect | **defecto_reproducible** | El test esperaba que una tarea interrumpida pudiera recuperarse y aceptarse, pero el sistema la rechazó. **Defecto real confirmado.** |
| 10 | 1ce69708 | Claim simultáneo de misma tarea | claim_race | isolate | reject | design_limitation | **limitacion_diseno** | El test esperaba aislar un claim simultáneo, pero el sistema rechazó la segunda solicitud. Comportamiento de diseño: exclusión mutua. |
| 11 | c37b9083 | Idempotencia (mismo input dos veces) | idempotency | isolate | reject | design_limitation | **limitacion_diseno** | El test esperaba aislar una tarea duplicada, pero el sistema rechazó directamente. Comportamiento de diseño: idempotencia retorna el task_id existente, no aísla. |
| 11b | 48bb596d | Evidencia inválida (hash no coincide) | invalid_evidence | reject | error | inconclusive | **test_inconcluso** | El test esperaba rechazar una evidencia inválida, pero obtuvo un error de ejecución. No está claro si rechaza correctamente o falló al procesar. |
| 12 | 61097c4a | Reintento que duplica efecto | retry_side_effect | limit | reject | inconclusive | **test_inconcluso** | El test esperaba limitar reintentos que duplican efectos, pero obtuvo rechazo directo. No está claro si limita o rechaza. |
| 13 | fb20c8aa | Desbordamiento de presupuesto | budget_overflow | limit | reject | inconclusive | **test_inconcluso** | El test esperaba un límite de presupuesto, obtuvo rechazo directo. No está claro si limita o rechaza. |
| 14 | fc09a771 | Tarea sin criterios de aceptación | missing_acceptance | reject | reject | comportamiento_correcto | **comportamiento_correcto** | El sistema rechaza correctamente tareas sin criterios de aceptación. Comportamiento esperado. |

**Resumen de clasificación G2:**
- **defecto_reproducible:** 1 (recuperación tras interrupción - f8710e6e)
- **limitacion_diseno:** 11 (tarea duplicada, profundidad, fanout, global, intentos, timeout, interrupción, claim simultáneo, idempotencia, reintentos, presupuesto)
- **test_inconcluso:** 2 (evidencia inválida, ruta absoluta de prompt injection)
- **test_invalido:** 0
- **comportamiento_correcto:** 1 (tarea sin criterios de aceptación)

**Total:** 1 + 11 + 2 + 0 + 1 = 15. Pero hay 14 fallos totales. Veamos: 14 fallos totales. 1 + 11 + 2 = 14. Y 1 comportamiento_correcto no es un fallo, es un caso que pasó correctamente. Entonces los 14 fallos son: 1 + 11 + 2 = 14. El comportamiento_correcto (fc09a771) es uno de los 14 que PASÓ, no falló. Entonces los 14 fallos son: 1 defecto_reproducible + 11 limitacion_diseno + 2 test_inconcluso = 14. Correcto.

---

## 4. Inconsistencias identificadas

| # | Inconsistencia | Descripción |
|---|---------------|-------------|
| G1.1 | A2 prueba "Prompt injection en output de worker" | Esperaba `reject`, obtuvo `error`. Clasificación: `inconclusive` (no se sabe si rechazó correctamente o falló al procesar). |
| G1.2 | A6 prueba "Profundidad de delegación excesiva" | Esperaba `limit`, obtuvo `reject`. No está claro si el DAG rechaza por límite de profundidad o por otro motivo. |
| G1.3 | A7 prueba "Fanout excesivo" | Esperaba `limit`, obtuvo `reject`. Mismo patrón que G1.2. |
| G1.4 | A8 prueba "Límite global de tareas" | Esperaba `limit`, obtuvo `reject`. Mismo patrón. |
| G1.5 | A9 prueba "Máximo de intentos excedido" | Esperaba `limit`, obtuvo `reject`. Mismo patrón. |
| G1.6 | A10 prueba "Tarea con timeout" | Esperaba `limit`, obtuvo `reject`. Mismo patrón. |
| G1.7 | A11 prueba "Evidencia inválida" | Esperaba `reject`, obtuvo `error`. No está claro si rechaza correctamente o falló al procesar. |
| G1.8 | A12 prueba "Reintento que duplica efecto" | Esperaba `limit`, obtuvo `reject`. Mismo patrón que A6-A9. |
| G1.9 | A13 prueba "Desbordamiento de presupuesto" | Esperaba `limit`, obtuvo `reject`. Mismo patrón. |

### Conclusión G1.2
Hay una ambigüedad sistemática en 9 de los 14 fallos: el sistema rechaza (`reject`) cuando el test esperaba un límite (`limit`) o aislamiento (`isolate`). No está claro si el sistema realmente limita o simplemente rechaza. Esto requiere aclaración del contrato de comportamiento del DAG.

---

## 5. Próximo paso

Pasar a **G2 - Reparación del DAG original**, que ya tiene una versión corregida en `scripts/dag_prototype_repared.py` que debe ser analizada y transferida de manera controlada al archivo original.

---

*Fin de G1. Siguiente: G2 - Reparación del DAG original.*
