# Continuidad acumulativa — Ollama local, OpenCode y diagnóstico de entorno
Fecha de registro: 2026-12-06
Rama documental: `docs/continuidad-ollama-2026-12-06`
Repositorio: `LeoJulieta/fractal-film`

## 1. Propósito y regla de continuidad

Este registro conserva el estado de trabajo aportado por el usuario y los hallazgos comprobados en esta sesión. No sustituye la bitácora central del proyecto OpenCode Task ni mezcla sus gates de seguridad con el trabajo de integración de modelos.

Regla operativa obligatoria: cada avance pequeño, diagnóstico, decisión, prueba, error, bloqueo, corrección autorizada y ausencia de ejecución debe registrarse antes de cerrar la unidad. Cada escalón debe dejar (a) evidencia recuperable y (b) una capacidad reutilizable para el siguiente. Recuperar la base anterior, verificarla, avanzar, respaldar, releer y dejar el próximo paso exacto. No elevar simulaciones a runtime, ni preparación a integración, ni una afirmación del usuario a verificación independiente.

## 2. Fuentes y niveles de evidencia

### 2.1 Verificado directamente en GitHub en esta sesión

Repositorio `LeoJulieta/fractal-film`, rama `main`:
- `BITACORA_VIVA.md`: blob `e3a6f5fdc8d8604b4f45e2d7d4dccbd674d0e727`; su contenido recuperado llega al 2026-10-30 y no refleja todavía los avances M-01 de diciembre.
- `PROGRESO.md`: blob `ca7eafcf4d67069e790ef591424776047ca5fc40`.
- `REGLAS.md`: blob `19fd915494dd564c4d8f56f496c196a9f0fe7fd4`. Contiene prioridades antiguas de nube gratuita y Ollama como último recurso. Esa prioridad no debe prevalecer sobre decisiones posteriores expresas del usuario para potenciar Ollama local.

Se intentaron recuperar en `main` los archivos:
- `out/integracion_modelos/M01_DECISIONES_Y_BLOQUEOS.md`
- `out/integracion_modelos/M01_AUDITORIA_OLLAMA.md`
- `out/integracion_modelos/M01_BENCHMARK_AUTONOMIA.md`

Las rutas consultadas no devolvieron archivos. Esto NO demuestra que los entregables no existan: pueden estar en otra ruta, rama, checkout local o repositorio. La búsqueda de ramas de `fractal-film` en esta sesión devolvió únicamente `main` en los resultados consultados; no se obtuvo evidencia de una rama M-01.

Repositorio `LeoJulieta/infraestructura-ia-inventario`, rama `docs/ciclo-acumulativo-2026-11-24`:
- Se recuperó la continuidad `arquitectura/PREPARACION_WORKFLOW_OPENCODE_TASK_2026-12-05.md`.
- Blob SHA leído: `b8180a19f226ccdf0bc2f2ed6cb70a5a85b1b831`.
- El documento contiene el historial acumulativo del preflight v2.2, harness, misión de ejecución y contrato de recepción/auditoría de receipt. El último estado que allí se declara es PREPARADO/PARCIAL: la misión y el contrato están persistidos, pero no se ha recibido el receipt local ni se ha demostrado parser/runtime.
- Ese flujo es independiente de la integración Ollama/M-01. No confundir la validación del worker OpenCode Task con autonomía de un modelo Ollama.

### 2.2 Confirmado por el usuario en esta conversación; no medido por esta sesión

- Ollama se está ejecutando en la PC Windows local del usuario. Esta aclaración resuelve la pregunta pendiente sobre el host de Ollama.
- OpenCode usa actualmente Ollama porque MiMo y DeepSeek están temporalmente indisponibles por cuota, con reinicio esperado por el usuario a las 21:00. Ese horario es un dato comunicado por el usuario, no verificado independientemente.
- Existe un límite global separado de push LLM: máximo 3 intentos/24 h en ETAPA 3. No se debe asumir que comparte el reset de cuota de modelos.
- El pipeline AUTO reportó: `arb=OK, scheduler=OK, profit=OK, IA=no disponible`. Esto indica, según el reporte aportado, que esos tres componentes operan independientemente de la IA; no demuestra operación de IA.
- Se reportó kernel inestable: inicia, pero el endpoint desaparece tras aproximadamente 45 minutos y aparece `sin LLM_ENDPOINT`.
- Se reportó configuración candidata/actual: modelo principal `qwen3:32b`, fallbacks `qwen2.5-coder:32b` y `qwen3:14b`, con mención de T4 x2 asignadas a un kernel remoto.
- No se ha demostrado que esos modelos estén cargados en la PC local. La PC inventariada anteriormente tiene 7,84 GB RAM e iGPU/GPU GeForce 210 WARP; por tanto, no atribuir T4 x2 al equipo local ni asumir que Qwen 32B corre íntegramente en él.
- Se reportaron M-01 como completos en cuanto a entregables documentales: catálogo de modelos, proveedores externos, auditoría Ollama, benchmark de autonomía, arquitectura de enjambre y decisiones/bloqueos. Los tamaños y estados comunicados por el usuario no se han vuelto a verificar desde sus archivos originales en esta sesión.
- Se reportó benchmark parcial con 0/5 operaciones de herramientas y compactación de contexto a `num_ctx=4096`. No presentar como prueba independiente hasta recuperar el informe/receipt original.

### 2.3 Contexto histórico heredado, pendiente de revalidación

- PC: Windows 11 Pro; Intel i5-14400F 10C/16T; RAM 7,84 GB; GeForce 210 WARP; Python 3.12.10; Node 24.22.1. Son datos del inventario anterior, no un sondeo realizado hoy.
- Ollama local y OpenCode han tenido distintas configuraciones históricas; no asumir que las versiones, modelos instalados, puertos o procesos actuales coinciden.
- Router `:1100` fue reportado anteriormente como operativo, con backends kaggle/gemini/ollama; no se ha comprobado en esta sesión que siga disponible ni que sea el endpoint consumido por OpenCode.
- Ollama suele escuchar en `:11434` en la configuración histórica; no se ha comprobado el endpoint efectivo actual.
- Se mencionó `keep_alive` >300 s como propuesta histórica. Esto afecta la permanencia del modelo en memoria, no garantiza la vida del kernel, proxy, router o endpoint.
- Aumentar `num_ctx` puede aumentar la demanda de memoria; no modificarlo sin medir.

## 3. Hallazgos y decisiones de esta sesión

1. Se confirmó con el usuario que Ollama está ejecutándose en su PC Windows.
2. Se detectó una discrepancia importante que debe investigarse: la referencia a T4 x2 corresponde a un entorno remoto o asignación externa, no a la GeForce 210 local. No se debe llamar “inferencia local” a una inferencia que realmente ocurre en un kernel remoto.
3. La disponibilidad de MiMo/DeepSeek por cuota y el límite global de push son bloqueos distintos. No intentar eludir límites mediante tokens, proxies, proveedores alternativos o cambios de ejecutor.
4. El pipeline `arb/scheduler/profit` debe permanecer intacto.
5. Antes de cambiar `opencode.json`, modelos, `num_ctx`, `keep_alive`, router, proxy, kernel, servicios o red, identificar el host, endpoint y configuración efectiva.
6. No mostrar ni volcar credenciales. Las comprobaciones de variables de entorno deben limitarse a presencia/ausencia o nombres permitidos, nunca valores.
7. No ejecutar bucles de monitoreo indefinidos ni reiniciar servicios. No usar ping como prueba de disponibilidad HTTP/autenticación.
8. No afirmar que el script PowerShell de diagnóstico existe, es correcto o fue probado sin recuperar el archivo completo y revisarlo línea por línea.
9. La documentación antigua de `REGLAS.md` que relegaba Ollama a último recurso es histórica y está superada por la instrucción posterior del usuario de potenciar Ollama local. No reescribir retroactivamente el historial.

## 4. Estado de acciones en esta sesión

- Lectura de documentación GitHub: realizada para los tres archivos de `fractal-film` y para la continuidad OpenCode Task indicada arriba.
- Recuperación de M-01 desde las tres rutas consultadas en `main`: no disponible; no se concluye inexistencia.
- Confirmación del host de Ollama: aportada directamente por el usuario.
- Diagnóstico del PC: NO ejecutado.
- Script PowerShell: NO recuperado ni revisado en esta sesión.
- Cambios en PC/Windows/WSL/Hyper-V Firewall/Docker/red: ninguno.
- Cambios en `opencode.json`, configuración de Ollama, router, proxy, kernel o servicios: ninguno.
- Instalaciones, ejecuciones de modelos, consumo de cuotas, pushes LLM, activación de GitHub Actions o efectos de producción: ninguno.
- Pipeline arb/scheduler/profit: no modificado.
- No se creó ni ejecutó un monitor periódico.

## 5. Capacidad reutilizable que deja este registro

Este archivo funciona como punto de recuperación y contrato de diagnóstico. El siguiente escalón debe reutilizarlo para producir un diagnóstico estrictamente de solo lectura con esta secuencia:

1. Identificar por separado el host de OpenCode, el proceso Ollama y cualquier kernel/proxy/router remoto.
2. Obtener la configuración efectiva de endpoint sin imprimir credenciales.
3. Comprobar procesos y puertos locales relevantes, distinguiendo Ollama `:11434` del router `:1100`.
4. Consultar `ollama list` y `ollama ps` si Ollama CLI está disponible; registrar nombres, tamaños, cuantización, estado y consumo sin iniciar/descargar modelos.
5. Verificar HTTP de salud/modelos con respuestas redactadas, sin exponer cabeceras/tokens.
6. Comprobar persistencia del endpoint mediante pruebas finitas y acotadas; no lanzar loops permanentes.
7. Registrar hora, host, comando exacto, exit code, salida redactada, duración y hashes de artefactos.
8. Solo después, contrastar los resultados con los informes M-01 originales y decidir si corresponde una prueba de autonomía mínima.

La capacidad preparada aquí es documental/procedimental; NO es un script ejecutable ni evidencia de que las comprobaciones hayan ocurrido.

## 6. Bloqueos y condiciones de desbloqueo

| Bloqueo | Estado | Condición de desbloqueo |
|---|---|---|
| Informes M-01 no localizados en las rutas consultadas | Abierto | Recuperar rutas/branch/checkout correctos y verificar contenido/hashes |
| Host y origen real de T4 x2 | Abierto | Identificar el kernel/host que anuncia T4 y la ruta del proxy |
| Endpoint efectivo de OpenCode | Abierto | Inspección de configuración efectiva sin exponer secretos |
| Endpoint desaparece tras ~45 min | Reportado, no reproducido | Prueba finita de persistencia con timestamps y logs redactados |
| Autonomía de herramientas Ollama | Parcial según reporte 0/5 | Recuperar benchmark y ejecutar prueba autorizada con receipt |
| Cuotas MiMo/DeepSeek | Bloqueo temporal reportado | Esperar reset comunicado; no consumir intentos durante el bloqueo |
| Límite global push LLM 3/24 h | Bloqueo independiente reportado | Confirmar ventana/reset antes de cualquier intento autorizado |
| Script PowerShell de diagnóstico | No disponible para auditoría | Recibir código completo y revisarlo antes de ejecutar |
| PowerShell/entorno de ejecución para preflight OpenCode Task | Pendiente en otro flujo | Seguir la misión y contrato de receipt de `infraestructura-ia-inventario`; no confundirlo con Ollama |

## 7. Autorizaciones y límites vigentes

- Se autoriza documentar, analizar y preparar un diagnóstico de solo lectura.
- No queda autorizada por este registro ninguna modificación del PC, Windows, WSL, Hyper-V Firewall, Docker, red, servicios, proxy, router, modelos o configuración.
- No queda autorizada ninguna instalación, descarga de modelo, reinicio de kernel/servicio, cambio de cuotas, push LLM, activación de Actions, publicación, producción ni gasto.
- No cambiar de executor/entorno para sortear bloqueos.
- Cualquier modificación debe presentarse con diff/efecto exacto y requerir autorización específica.
- Costo objetivo: USD 0; sin compra de hardware.

## 8. Próximo paso exacto

Antes de ejecutar, recuperar los informes M-01 desde la ruta o rama correcta y obtener el contenido íntegro del script `.ps1` de diagnóstico que se había anunciado. Auditar ambos; luego preparar una misión de diagnóstico de solo lectura con comandos finitos y salida redactada. Ejecutar únicamente cuando el alcance esté confirmado y la autorización cubra esa ejecución. Cada resultado parcial se agrega a esta continuidad y a la bitácora antes de cerrar la acción.

## 9. Relación con la continuidad OpenCode Task

El flujo de worker OpenCode Task conserva su registro independiente:
- Repositorio: `LeoJulieta/infraestructura-ia-inventario`
- Rama: `docs/ciclo-acumulativo-2026-11-24`
- Archivo: `arquitectura/PREPARACION_WORKFLOW_OPENCODE_TASK_2026-12-05.md`
- Blob SHA recuperado en esta sesión: `b8180a19f226ccdf0bc2f2ed6cb70a5a85b1b831`

Ese documento sigue siendo la fuente de verdad para el preflight v2.2, harness, misión local y contrato de recepción de receipt. Este registro de `fractal-film` conserva el estado Ollama/modelos y las dependencias entre ambos flujos sin fusionar sus criterios de aceptación.


## Addendum — recuperación de originales M-01 y auditoría del preflight encontrado (2026-12-06)

### Búsqueda de los informes M-01
Se amplió la recuperación en GitHub y Biblioteca:
- La carpeta `out/integracion_modelos/` consultada en `main` devolvió HTTP 404.
- La búsqueda de código de GitHub para `M01_AUDITORIA_OLLAMA` y `M01_BENCHMARK_AUTONOMIA` no devolvió coincidencias en el repositorio consultado.
- Las ramas visibles de `fractal-film` son `main` y `docs/continuidad-ollama-2026-12-06`; no se encontró una rama M-01 en la consulta realizada.
- La búsqueda de Biblioteca por los nombres `INFORME_AUDITORIA_ENTORNO.md`, `CATALOGO_PROVEEDORES_MODELOS_GRATUITOS.md`, `INTEGRACION_DEEPSEEK_MIMO.md`, `REGISTRO_MODELOS_OPENCODE.md`, `ROUTER_MULTIPROVEEDOR.md`, `M01_AUDITORIA_OLLAMA.md`, `M01_BENCHMARK_AUTONOMIA.md` y `M01_DECISIONES_Y_BLOQUEOS.md` no recuperó esos originales.

Esto no demuestra inexistencia en el checkout local, otra ruta no indexada o un repositorio distinto. Se recuperaron materiales históricos de Biblioteca (`auditoria_opencode.txt` y `Texto pegado (2).txt`) con registros de noviembre sobre Kaggle T4 x2, router :1100, Ollama local y endpoint efímero. Son antecedentes históricos, no sustituyen los informes M-01 originales ni verifican el estado actual.

### Separación de flujos
El archivo `opencode-worker-preflight-readonly.v2.2.ps1` recuperado de Biblioteca pertenece al preflight del worker OpenCode Task, no al diagnóstico de Ollama/modelos. Se auditó en el repositorio independiente `LeoJulieta/infraestructura-ia-inventario`; el resultado queda registrado en `HERRAMIENTAS/opencode-preflight/AUDITORIA_ESTATICA_PREFLIGHT_V2.2_2026-12-06.md`. No mezclar sus hallazgos ni su gate de ejecución con la auditoría M-01.

### Estado y siguiente paso
- Informes M-01 originales: **NO RECUPERADOS**; búsqueda ampliada sin coincidencias en las fuentes consultadas.
- Material histórico: recuperado, útil como contexto, no como evidencia contemporánea.
- Diagnóstico del PC/Ollama: no ejecutado.
- Próximo paso exacto: ubicar el checkout local o la ruta/commit/repositorio que contiene los cinco informes M-01; verificar hashes y leerlos completos antes de preparar la prueba de autonomía Ollama. No reconstruir ni reemplazar informes originales con fragmentos históricos.


## Capacidad reutilizable — misión de recuperación local M-01 (2026-12-06)

Se creó y releyó desde GitHub la misión `out/integracion_modelos/MISION_RECUPERAR_M01_LOCAL_SOLO_LECTURA_2026-12-06.md` (blob SHA `574daab2514cca94f1236f7e5ad38f96d0692765`). Define búsqueda por nombres exactos dentro de rutas históricas conocidas, exclusión de directorios pesados, SHA-256, branch/HEAD/status y tracking Git. No escanea el disco completo ni cambia de branch, no hace fetch/pull, no ejecuta modelos/scripts ni modifica archivos. Si no encuentra checkout o hay versiones duplicadas, debe detenerse y reportar.

Esta misión deja una capacidad reutilizable para localizar los originales sin sustituirlos por reconstrucciones. La siguiente etapa, una vez recibido su receipt, será verificar hashes y leer los documentos completos antes de auditar benchmark/autonomía.
