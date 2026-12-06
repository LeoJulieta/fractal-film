# Misión local — recuperar informes M-01 originales sin modificar el checkout

Fecha: 2026-12-06
Repositorio documental: `LeoJulieta/fractal-film`
Rama: `docs/continuidad-ollama-2026-12-06`

## Objetivo
Localizar los informes originales M-01 del proyecto local `fractal-film`, determinar su ruta/branch/commit y producir evidencia primaria suficiente para recuperarlos en ChatGPT. Esta misión es exclusivamente de lectura.

## Archivos buscados
Buscar por nombre exacto:
- `INFORME_AUDITORIA_ENTORNO.md`
- `CATALOGO_PROVEEDORES_MODELOS_GRATUITOS.md`
- `INTEGRACION_DEEPSEEK_MIMO.md`
- `REGISTRO_MODELOS_OPENCODE.md`
- `ROUTER_MULTIPROVEEDOR.md`
- `M01_CATALOGO_MODELOS_GRATUITOS.md`
- `M01_PROVEEDORES_EXTERNOS.md`
- `M01_AUDITORIA_OLLAMA.md`
- `M01_BENCHMARK_AUTONOMIA.md`
- `M01_DECISIONES_Y_BLOQUEOS.md`

## Alcance de búsqueda
1. Probar primero las rutas históricas conocidas:
   - `$HOME\Documents\Proyecto predeterminado\fractal-film`
   - `$HOME\Documents\fractal-film`
2. Si una ruta existe, buscar dentro de ese repositorio únicamente. Excluir directorios `.git`, `node_modules`, `.venv*`, `__pycache__`, `out\kaggle` y carpetas de dependencias/artefactos pesados.
3. No escanear todo el disco ni otros repositorios sin autorización adicional.
4. Si ninguna ruta existe, detenerse y devolver `ROOT_NOT_FOUND`; no adivinar rutas alternativas.

## Comprobaciones permitidas
- Comprobar existencia de rutas y archivos.
- Enumerar coincidencias exactas, tamaño, fecha de modificación y ruta relativa.
- Calcular SHA-256 de cada archivo encontrado.
- Consultar, sin modificar:
  - raíz Git (`git rev-parse --show-toplevel`)
  - branch (`git branch --show-current`)
  - HEAD (`git rev-parse HEAD`)
  - estado (`git --no-optional-locks -c core.fsmonitor=false -c core.untrackedCache=false status --porcelain`)
  - si el archivo está trackeado (`git ls-files --error-unmatch -- <ruta-relativa>`)
- Si los archivos no están en el checkout actual, no cambiar de rama ni hacer fetch/pull. Reportar la limitación.

## Prohibiciones
- No escribir, crear, editar, renombrar, mover ni borrar archivos.
- No cambiar de branch, checkout, reset, stash, fetch, pull, commit, push ni abrir PR.
- No ejecutar scripts del proyecto, pruebas, OpenCode, Ollama, modelos, kernels, router ni watchdog.
- No consultar ni imprimir secretos, variables de entorno sensibles, tokens, URLs privadas de túneles o contenido de archivos de credenciales.
- No usar GitHub Actions, Kaggle, proveedores ni red para buscar artefactos.
- No reconstruir documentos a partir de logs o fragmentos.

## Receipt requerido
Entregar en la respuesta:
1. Estado: `FOUND`, `PARTIAL` o `ROOT_NOT_FOUND`.
2. Ruta exacta del checkout y confirmación de que coincide con la raíz Git.
3. Branch y HEAD observados; `git status --porcelain` resumido sin nombres sensibles.
4. Tabla de cada nombre buscado: encontrado/no encontrado, ruta relativa, bytes, fecha y SHA-256.
5. Para cada archivo, confirmar si está trackeado.
6. Confirmar explícitamente que no se modificó ningún archivo, branch ni estado Git.
7. No copiar el contenido completo todavía. La siguiente misión será leer/auditar los archivos hallados, después de verificar sus hashes.

## Criterio de parada
Si hay más de un checkout o más de una versión de un mismo documento, no elegir por intuición: informar todas las coincidencias y sus hashes para resolver la identidad documental.
