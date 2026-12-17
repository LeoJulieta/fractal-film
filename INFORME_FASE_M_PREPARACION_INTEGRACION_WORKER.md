# INFORME FASE M — PREPARACIÓN DE INTEGRACIÓN REAL MISSION → WORKER → RECEIPT

**Fecha:** 2026-11-27  
**Alcance:** Recuperación documental, inspección, análisis, diseño y documentación únicamente.  
**Límites:** No dispatch remoto, no nuevos runs de GitHub Actions, no ejecución en Kaggle, no push, no merge, no instalaciones, no descargas, no cambios de configuración, no modificaciones de repositorios, no despliegues, sin efectos externos.

---

## Resumen ejecutivo

Se recuperó la documentación acumulativa del proyecto `opencode-sandbox` (Registry v0.9, MissionIntegrator, Executor, verify_receipt.py, run_mission_pack.py, vertical slice, scout ampliado) y se analizó la brecha para integrar un worker real (prioridad: GitHub Actions; secundario: Kaggle GPU). El sistema Mission/Receipt ya existe localmente y funciona con MockProvider offline. La integración con un worker externo requiere un **Worker Adapter** que traduzca la misión al formato del worker, dispache, recoja el artefacto y genere el receipt. No se ha probado aún con un worker real.

**Decisión recomendada:** APTO CON LIMITACIONES para diseñar el piloto; NO autorizar ejecución del piloto hasta que se resuelvan las brechas de autenticación, idempotencia y verificación independiente remota.

---

## M1 — Recuperación documental y probatoria

### Archivos recuperados y leídos íntegramente

| Archivo | Rol en la arquitectura |
|---------|------------------------|
| `swarm_registry.py` | Registry v0.9: máquina de estados (enqueued→claimed→started→attempted→completed→verified→accepted), claim atómico con lease+fencing, heartbeat, idempotency, eventos append-only |
| `swarm_mission.py` | MissionEnvelope, MissionReceipt, MissionIntegrator (ciclo completo claim→...→accept/fail) |
| `swarm_executor.py` | Executor con 8 operaciones: describe_capabilities, validate, estimate, prepare, execute, cancel, collect_evidence, health |
| `swarm_proto.py` | Pipeline 3 roles (planificador/ejecutor/verificador), `run_mission()`, MockProvider, OpenAICompatibleProvider |
| `opencode_adapter.py` | Adaptador OpenCode CLI con preflight, deny-all por rol, 3 sesiones separadas |
| `run_mission_pack.py` | Ejecutor local del mission pack (verificación de integridad SHA-256, determinista, sin inferencia) |
| `verify_receipt.py` | Verifier independiente del receipt (recalcula SHA-256, veredicto ACCEPT/REJECT/INSUFFICIENT_EVIDENCE) |
| `mission_pack.json` | Misión productiva: verificación de integridad de 8 archivos, idempotency_key `prod-2026-11-25-001` |
| `mission_pack.receipt.json` | Receipt ejecutado: overall_status `all_ok`, 8/8 ok, veredicto ACCEPT |
| `vertical-slice-mission.json` | Misión vertical slice: mission_id `550e8400-e29b-41d4-a716-446655440001`, adjudicación ACEPTADO |
| `vertical-slice-report.json` | Reporte vertical slice: artifact_sha256, verifier_output_sha256, 7 eventos, criterios todos true |
| `examples/github-mission.manifest.template.json` | Plantilla de manifiesto para dispatch vía GitHub (schema_version 1, mission_id, task, created_at, max_attempts) |
| `examples/missions.sample.json` | Ejemplo de batch de misiones |
| `test_receipt.json` | Receipt de prueba |

### Evidencias de runs previos (contexto, no prueba de integración actual)

| Run | Plataforma | Artefacto | Verificación | Estado |
|-----|-----------|-----------|--------------|--------|
| GitHub Actions 41070373494 | GitHub Actions (2-core, sin GPU) | `film.mp4` | ffprobe: h264 1920x1080@30fps, audio AAC, 45.013s, 2.59MB | Éxito (5h0m44s) |
| Kaggle run 5 | Kaggle (GPU T4 x2, swangle) | `film.mp4` | ffprobe: h264 1920x1080@30fps, audio AAC, 45.013s, 2.47MB | Éxito (~7.5h) |

**Nota:** Estos runs demuestran que los workers pueden producir artefactos, pero **no demuestran** que el flujo Mission/Receipt actual esté integrado con ellos. No hay receipt generado por el worker para esos runs, ni verificación independiente a través del contrato Mission/Receipt.

### Limitaciones documentadas previas (INFORTE_ACUMULATIVO_FINAL.md, Sección 7)

| Brecha | Descripción | Severidad | Estado |
|--------|-------------|-----------|--------|
| L3 | Constructor de `Executor` crea `MissionRegistry` inmediatamente (efecto secundario al instanciar) | MEDIUM | Documentado, no corregido |
| H2 residual | Sin `verifier_provider` explícito, el verifier usa la misma instancia de proveedor que el executor (no es independencia de proveedor real) | HIGH | Parcial (inyectable, pero por defecto mismo proveedor) |
| Runtime externo | Ningún runtime externo confirmado para worker autónomo | CRITICAL | No hay candidato confirmado in situ |

---

## M2 — Análisis de brecha

### Componentes existentes (reutilizables)

| Componente | Estado | Lista para worker externo |
|------------|--------|---------------------------|
| Registry v0.9 (estados, claim, lease, fencing, heartbeat, idempotency) | Implementado | Sí (base local) |
| MissionEnvelope + MissionReceipt | Implementado | Sí (contrato de entrada/salida) |
| MissionIntegrator (ciclo completo) | Implementado | Sí (delega a provider) |
| Executor (8 operaciones) | Implementado | Sí (interfaz uniforme) |
| verify_receipt.py (verifier independiente) | Implementado | Sí (verificación local de hashes) |
| run_mission_pack.py (ejecutor local) | Implementado | Sí (tarea tipo verificación) |
| MockProvider (offline, determinista) | Implementado | Sí (solo para pruebas locales) |
| OpenCodeHTTPProvider (adaptador OpenCode CLI) | Implementado | Requiere OpenCode Desktop local, no remoto |

### Componentes que FALTAN (brechas para worker real)

| Brecha | Descripción | Impacto en integración GitHub Actions |
|--------|-------------|--------------------------------------|
| **Worker Adapter para GitHub Actions** | No existe un adapter que traduzca MissionEnvelope → workflow dispatch de GitHub Actions → monitoreo de run → descarga de artefacto → receipt | Crítico: sin adapter no se puede despachar a GitHub Actions |
| **Worker Adapter para Kaggle** | No existe adapter para Kaggle CLI | Crítico si se quiere usar Kaggle como secundario |
| **Identificador de ejecución remota** | No hay mapeo mission_id → run_id de GitHub Actions/Kaggle | Crítico para trazabilidad |
| **Estados de worker remoto** | El registry conoce estados locales (enqueued→claimed…), no estados remotos (queued/running/completed/failed de GitHub Actions) | Alto: necesita capa de traducción de estados |
| **Timeout y recuperación remota** | No hay manejo de timeout de workflow GitHub Actions ni recuperación ante fallo de run remoto | Alto |
| **Recuperación ante efectos ambiguos** | No hay mecanismo de idempotencia para acciones remotas que puedan haberse ejecutado parcialmente | Alto (riesgo de duplicación) |
| **Verificación independiente remota** | verify_receipt.py verifica localmente; no hay verifier que ejecute en el worker remoto y firme el receipt | Medio |

### Análisis de costos y límites gratuitos (GitHub Actions, prioridad)

| Concepto | Valor (GitHub Free, repositorio público) |
|----------|------------------------------------------|
| Compute | Ilimitado (runners estándar, sin GPU) |
| Duración máxima por trabajo | 6 horas |
| Almacenamiento de artefactos | 500 MB (compartido con Packages) |
| Caché | 10 GB por repositorio |
| Trabajos concurrentes | 20 (5 en macOS) |
| Autenticación | Cuenta GitHub (gratuita, sin tarjeta para público) |
| Red de salida | Sí (permite descargar dependencias y subir artefactos) |

---

## M3 — Diseño del piloto (descartable, sintético)

### Objetivo del piloto

Probar el flujo completo Mission → Worker Adapter → Worker (GitHub Actions) → Artefacto → Receipt → Verificación independiente → Acceptance, usando una misión sintética de bajo riesgo que no requiera secretos ni modificaciones de producción.

### Misión sintética

| Campo | Valor |
|-------|-------|
| mission_id | UUID generado (ej. `pilot-2026-11-27-001`) |
| task | "Crea un archivo de texto llamado `pilot-artifact.txt` con el contenido 'PILOT-OK-2026-11-27' y calcula su SHA-256. Devuelve un JSON con path, expected_sha256, actual_sha256, status 'ok'." |
| max_attempts | 1 |
| context_files | [] |
| grants | filesystem (lectura/escritura en /tmp), sin red, sin shell, sin herramientas externas |
| resource_limits | max_execution_seconds: 60, max_memory_mb: 64, no_network: true |

### Flujo del piloto (10 pasos)

1. **Recepción de misión:** OpenCode recibe la misión sintética (envelope validado).
2. **Validación del contrato:** Executor.validate() verifica el envelope (task no vacío, ≤48000 chars, max_attempts 1-10).
3. **Selección del worker:** Se selecciona GitHub Actions como worker (prioridad definida en Fase L).
4. **Registro en Registry:** Executor.prepare() registra la misión como ENQUEUED en SQLite local (idempotency key).
5. **Dispatch:** Worker Adapter traduce la misión a un workflow dispatch de GitHub Actions (workflow_dispatch con inputs: mission_id, task, expected_sha256).
6. **Ejecución remota:** GitHub Actions ejecuta el workflow (task reproducible: crear archivo, calcular SHA-256, subir artefacto).
7. **Generación de artefacto:** El worker sube `pilot-artifact.txt` como artefacto de GitHub Actions (retención 30 días).
8. **Generación de receipt:** El worker produce un receipt JSON con: mission_id, overall_status, files[{path, expected_sha256, actual_sha256, status}], summary, timestamps, artifact_sha256.
9. **Verificación independiente:** verify_receipt.py recalcula SHA-256 del artefacto descargado y compara con el receipt (veredicto ACCEPT/REJECT/INSUFFICIENT_EVIDENCE).
10. **Acceptance y registro:** Si veredicto ACCEPT, Registry.transition VERIFIED→ACCEPTED. Si REJECT, →FAILED. Evidencias registradas en BITACORA_VIVA.md.

### Datos del receipt: generados por worker vs. verificados externamente

| Dato | Generado por | Verificado externamente |
|------|-------------|------------------------|
| mission_id | Worker (del envelope) | Verifier (coincide con pack) |
| overall_status | Worker | Verifier (recalculado) |
| files[].path | Worker | Verifier (presente en manifiesto) |
| files[].expected_sha256 | Worker (del manifiesto) | Verifier (coincide con pack) |
| files[].actual_sha256 | Worker | **Verifier (recalculado independientemente)** |
| files[].status | Worker | Verifier (recalculado vs expected) |
| summary.total/ok/mismatch/missing | Worker | Verifier (recontado) |
| execution_started_at / finished_at | Worker | Verifier (coherencia temporal) |
| artifact_sha256 | Worker | Verifier (hash del artefacto descargado) |

---

## M4 — Seguridad

### Controles definidos

| Control | Mecanismo | Aplicación al piloto |
|---------|-----------|---------------------|
| **Idempotencia** | Registry.enqueue con idempotency_key + fingerprint; re-enqueue con misma clave devuelve misión existente | Se usa idempotency_key `pilot-2026-11-27-001` para evitar duplicación |
| **Reintentos** | Registry.fail() con retryable y max_attempts (1-10); no hay retry automático infinito | max_attempts=1 (piloto de un solo intento) |
| **Efectos ambiguos** | Worker debe usar idempotency externa para acciones remotas que puedan ejecutarse parcialmente (ej. subir artefacto dos veces) | El adapter verifica si el artefacto ya existe antes de subir |
| **Autorización** | Ninguna credencial de push/merge/despliegue; solo lectura del manifiesto y escritura de artefacto en el worker remoto | Sin push, sin merge, sin despliegue; artefacto se queda en GitHub Actions (30 días) |
| **Límites de recursos** | resource_limits en mission_pack (max_execution_seconds, max_memory_mb, max_files_to_verify, no_network) | 60s, 64 MB, 1 archivo, sin red |
| **Artefactos maliciosos** | verify_receipt.py rechaza payloads (claves content/text/data/payload en receipt); verifica solo hashes | Receipt contiene solo hashes, no contenido del archivo |
| **Integridad** | verify_receipt.py recalcula SHA-256 independiente y compara con expected del manifiesto y actual del receipt | Tres vías: manifest expected vs receipt actual vs independent recalculated |
| **Trazabilidad** | Registry eventos append-only (claim, start, attempt, complete, verify, accept/reject) con fencing token | Todos los estados registrados en SQLite local |
| **Interrupción** | Registry.interrupt() (INTERRUPTED, recuperable) sin requerir lease válido | Disponible para detener el piloto ante fallo |
| **Recovery** | Registry.recover() transita INTERRUPTED→ENQUEUED para reclamar nuevamente | Disponible si el worker remoto falla a mitad |

### Límites del piloto (no autorizados)

- Sin permisos de push, merge, despliegue ni acceso a credenciales.
- El worker remoto no modifica el checkout local.
- No se generan efectos externos al PC local salvo descarga del artefacto (30 días en GitHub Actions).

---

## M5 — Documentación del contrato propuesto

### Contrato Mission → Worker → Receipt

#### MissionEnvelope (entrada al adapter)
```json
{
  "mission_id": "<uuid>",
  "task": "<string, ≤48000 chars>",
  "idempotency_key": "<string>",
  "depends_on": [],
  "max_attempts": 1,
  "context_files": [],
  "source_commit": null,
  "created_at": "<ISO 8601>",
  "grants": {"filesystem": true, "network": false, "shell": false, "tools": []},
  "acceptance_criteria": ["..."],
  "resource_limits": {"max_execution_seconds": 60, "max_memory_mb": 64, "no_network": true},
  "recovery": {"idempotency_key": "...", "retry_on_failure": false, "max_retries": 0}
}
```

#### Worker Adapter (interfaz uniforme)
| Operación | Descripción |
|-----------|-------------|
| `dispatch(envelope)` | Traduce envelope a formato del worker (GitHub Actions workflow_dispatch), devuelve remote_run_id |
| `poll(remote_run_id)` | Consulta estado del run remoto (queued/running/completed/failed) |
| `fetch_artifact(remote_run_id)` | Descarga artefacto producido por el worker |
| `build_receipt(envelope, artifact_path, remote_run_id)` | Genera receipt con hashes y metadatos |
| `map_status(remote_status)` | Traduce estado remoto a estados del registry (enqueued/claimed/started/attempted/completed/failed) |

#### Receipt (salida del worker, entrada al verifier)
```json
{
  "schema_version": 1,
  "mission_id": "<uuid>",
  "overall_status": "all_ok|partial|failure",
  "execution_started_at": "<ISO 8601>",
  "execution_finished_at": "<ISO 8601>",
  "duration_seconds": <float>,
  "files": [
    {"path": "<rel>", "expected_sha256": "<hex>", "actual_sha256": "<hex>", "status": "ok|mismatch|missing", "error": null, "note": ""}
  ],
  "summary": {"total": <n>, "ok": <n>, "mismatch": <n>, "missing": <n>},
  "resource_usage": {"files_verified": <n>},
  "remote_run_id": "<github-actions-run-id>",
  "worker": "github-actions",
  "artifact_sha256": "<hex>"
}
```

#### Veredicto (verify_receipt.py)
- **ACCEPT:** receipt consistente, hashes coinciden, overall_status correcto, sin payloads.
- **REJECT:** cualquier hallazgo (hash mismatch, mission_id mismatch, path not allowed, payload detectado, summary mismatch).
- **INSUFFICIENT_EVIDENCE:** receipt inválido o datos incompletos.

---

## Riesgos identificados

| Riesgo | Severidad | Mitigación |
|--------|-----------|------------|
| No existe Worker Adapter para GitHub Actions | CRITICAL | Desarrollar adapter antes de cualquier dispatch |
| Sin verificación independiente remota | HIGH | verify_receipt.py verifica localmente tras descarga del artefacto |
| Efectos ambiguos en subida de artefacto | MEDIUM | Idempotency externa; verificar existencia antes de subir |
| Timeout de 6h en GitHub Actions | MEDIUM | Diseñar misión que complete en <60s; checkpointing para tareas largas |
| H2 residual (verifier no independiente de proveedor) | MEDIUM | Para piloto sintético sin inferencia, no aplica (verificación de hashes es determinista) |
| L3 residual (Executor crea DB al instanciar) | LOW | Documentado; no afecta al piloto |

---

## Decisión recomendada sobre autorización de ejecución del piloto

**RECOMENDACIÓN: APTO CON LIMITACIONES para diseño; NO autorizar ejecución aún.**

Razones:
1. **Falta el Worker Adapter para GitHub Actions** — componente crítico que no existe y debe desarrollarse.
2. **No hay identificador de ejecución remota mapeado** — mission_id ↔ run_id de GitHub Actions no está implementado.
3. **H2 residual sin resolver** — para misiones con inferencia, el verifier no es independiente de proveedor (aunque para este piloto sintético de hashes no aplica).
4. **Autenticación pendiente** — se requiere cuenta GitHub con capacidad de workflow_dispatch (paso manual del usuario, fuera de alcance de esta fase).

### Siguiente paso (cuando se autorice)

1. Desarrollar Worker Adapter para GitHub Actions (dispatch, poll, fetch_artifact, build_receipt).
2. Ejecutar el piloto sintético en entorno descartable (directorio Temp, sin credenciales, sin push).
3. Generar receipt y verificar con verify_receipt.py.
4. Registrar evidencias en BITACORA_VIVA.md.

---

*Fin de la Fase M. Detenido según autorización: investigación, inspección, análisis, diseño y documentación únicamente.*
