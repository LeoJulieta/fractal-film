# INFORME AUDITORÍA CHATGPT BRIDGE + RALPH — FASE K

**Fecha:** 2026-11-27  
**Alcance:** Investigación, inspección estática, diseño y documentación únicamente.  
**Límites:** No instalación, no descargas, no ejecución de scripts, no modificación del checkout, sin credenciales, sin acceso a sesiones de navegador, sin push/merge/despliegue, sin efectos externos.

---

## K1 — Inventario de artefactos

### Archivos encontrados (creados en esta sesión)

| Ruta | Existe | Descripción |
|------|--------|-------------|
| `fractal-film/scripts/install-chatgpt-bridge.ps1` | SÍ | Instalador del bridge DrA1ex (Node.js + npm install + extensión Chrome) |
| `fractal-film/scripts/install-ralph.ps1` | SÍ | Instalador de Ralph (Go + go install o clon + build) |
| `fractal-film/PLAN_AUTOMATIZACION.md` | SÍ | Plan de 6 pasos para automatización continua |
| `fractal-film/scripts/monitor-chatgpt.ps1` | SÍ | Monitoreo cada 5 min (automatización ya activa) |
| `fractal-film/scripts/start-bridge.ps1` | NO | No existe como archivo separado; se genera dinámicamente por install-chatgpt-bridge.ps1 (líneas 86-94) |

### Archivos que los scripts invoquen (referenciados, no creados)

| Referencia | Tipo | Existe localmente | Notas |
|------------|------|-------------------|-------|
| `winget install OpenJS.NodeJS.LTS` | Comando de sistema | N/A | Requiere winget (disponible en Windows) |
| `git clone https://github.com/DrA1ex/chatgpt-bridge.git` | Git clone | N/A | Git instalado en el sistema |
| `Invoke-WebRequest https://github.com/DrA1ex/chatgpt-bridge/archive/refs/heads/main.zip` | Descarga ZIP | N/A | Fallback si git no disponible |
| `npm install` | npm | N/A | Requiere Node.js instalado |
| `npm run extension:install` | npm script | N/A | Instala extensión de Chrome |
| `npm start` | Inicio del bridge | N/A | Ejecuta el bridge en puerto 8080 |
| `winget install Golang.Go` | Comando de sistema | N/A | Requiere winget |
| `go install github.com/kylemclaren/ralph/cmd/ralph@latest` | Go install | N/A | Requiere Go instalado |
| `git clone https://github.com/kylemclaren/ralph.git` | Git clone | N/A | Fallback para Ralph |
| `go build -o ralph.exe ./cmd/ralph` | Go build | N/A | Compilación de Ralph |
| `ralph init` | Comando Ralph | N/A | Inicializa PRD en directorio destino |
| `ralph run --agent opencode` | Ejecución loop | N/A | Ejecuta OpenCode en loop |

### Archivos faltantes

- `start-bridge.ps1` no existe como archivo independiente; solo se crea en tiempo de ejecución por `install-chatgpt-bridge.ps1`.
- No existen archivos de configuración del bridge (`.env`, `bridge.workflow.example.json` no están descargados localmente).
- No existen archivos de configuración de Ralph (`ralph.yaml`, `.ralph/prd.json`, `.ralph/progress.txt`) localmente.

---

## K2 — Verificación de procedencia

### 1. DrA1ex/chatgpt-bridge

| Campo | Valor |
|-------|-------|
| Nombre | chatgpt-bridge |
| Autor | DrA1ex |
| Repositorio oficial | https://github.com/DrA1ex/chatgpt-bridge |
| ¿Es original o fork? | Original (no es fork indicado) |
| Licencia | MIT (archivo LICENSE presente) |
| Estrellas / Watchers / Forks | 13 / 2 / 8 |
| Commits | 146 en rama main |
| Última actividad | Repositorio activo con 146 commits |
| Dependencias declaradas | Node.js 20+, npm, Chrome/Chromium, sesión de ChatGPT logueada |
| Mecanismo de instalación | `npm install`, `npm link`, `npm run extension:install`, `bridge` o `npm start` |
| API expuesta | `http://127.0.0.1:8080` (HTTP, SSE, JSON-RPC, OpenAI-compatible `/v1/chat/completions`) |
| Dependencia de API oficial | NO — usa la interfaz web de ChatGPT vía extensión de Chrome y sesión autenticada existente |
| Mecanismo no oficial | Extensión de Chrome cargada descomprimida, token BRIDGE_TOKEN pegado manualmente en la UI de ChatGPT |
| Riesgos conocidos | Sesión de navegador expuesta a extensión local; token de puente expuesto en UI; versión experimental (13 estrellas, pocos mantenedores visibles) |

### 2. Serjik85/chatgpt-browser-bridge

| Campo | Valor |
|-------|-------|
| Nombre | chatgpt-browser-bridge |
| Autor | Serjik85 |
| Repositorio oficial | https://github.com/Serjik85/chatgpt-browser-bridge |
| ¿Es original o fork? | Original |
| Licencia | MIT |
| Estrellas / Watchers / Forks | 5 / 0 / 0 |
| Commits | 16 en rama main |
| Dependencias declaradas | Python 3.10+, FastAPI, Playwright, Chromium, sesión de ChatGPT logueada, entorno de escritorio |
| Mecanismo de instalación | `pip install fastapi uvicorn playwright`, `python -m playwright install chromium`, `chromium --remote-debugging-port=9222`, `uvicorn chatgpt_proxy:app` |
| API expuesta | `http://127.0.0.1:8080/chat` y `/v1/chat/completions` |
| Dependencia de API oficial | NO — usa Playwright + Chromium Remote Debugging sobre interfaz web de ChatGPT |
| Mecanismo no oficial | Chromium con puerto de depuración remoto (:9222), automatización de Playwright sobre DOM de ChatGPT |
| Riesgos conocidos | Muy poca adopción (5 estrellas, 0 forks), solo Linux/Raspberry Pi documentado, requiere escritorio gráfico |

### 3. kylemclaren/ralph

| Campo | Valor |
|-------|-------|
| Nombre | ralph |
| Autor | kylemclaren |
| Repositorio oficial | https://github.com/kylemclaren/ralph |
| ¿Es original o fork? | Original |
| Licencia | MIT |
| Estrellas / Watchers / Forks | 11 / 0 / 0 |
| Commits | 16 en rama main |
| Lenguaje | Go |
| Dependencias declaradas | Go toolchain, agente de IA (OpenCode, Claude Code, Amp, Codex) |
| Mecanismo de instalación | `go install github.com/kylemclaren/ralph/cmd/ralph@latest` o clon + `go build` |
| Mecanismo de ejecución | `ralph init`, `ralph add`, `ralph run --agent opencode` |
| Dependencia de API oficial | NO — ejecuta binarios de agentes locales (opencode CLI) |
| Riesgos conocidos | Muy poca adopción (11 estrellas, 0 forks), 16 commits, mantenimiento incierto, basado en metodología "Ralph Wiggum Loop" no estándar |

### Conclusión K2

Todos los repositorios son originales (no forks), con licencia MIT. Ninguno tiene adopción masiva (máximo 13 estrellas). El bridge de DrA1ex es el más documentado y completo (146 commits, documentación extensa, arquitectura definida). Ralph es el más simple (16 commits, loop básico). Todos dependen de mecanismos no oficiales (extensiones de Chrome, sesión de navegador autenticada, puertos de depuración remota) en lugar de APIs oficiales de OpenAI/ChatGPT.

---

---

## K3 — Auditoría de seguridad (inspección estática)

### Instalación de dependencias

| Comando | Archivo fuente | Riesgo |
|---------|---------------|--------|
| `winget install OpenJS.NodeJS.LTS` | install-chatgpt-bridge.ps1 | Instala software de Microsoft Store; requiere confianza en winget y en el paquete de Node.js |
| `winget install Golang.Go` | install-ralph.ps1 | Instala Go desde Microsoft Store; requiere confianza en winget y en el paquete de Go |
| `npm install` | install-chatgpt-bridge.ps1 | Ejecuta scripts de paquetes npm (posibles preinstall/postinstall con código arbitrario) |
| `go install github.com/kylemclaren/ralph/cmd/ralph@latest` | install-ralph.ps1 | Descarga y compila código Go de repositorio externo; `go install` puede ejecutar código durante la compilación |
| `git clone https://github.com/DrA1ex/chatgpt-bridge.git` | install-chatgpt-bridge.ps1 | Clona repositorio completo; historial y ramas pueden contener código malicioso |
| `git clone https://github.com/kylemclaren/ralph.git` | install-ralph.ps1 | Clona repositorio completo |
| `Invoke-WebRequest ...main.zip` | install-chatgpt-bridge.ps1 | Descarga ZIP sin verificación de hash SHA-256; susceptible a MITM si no se valida |

### Ejecución de código descargado

- `npm start` ejecuta el servidor del bridge (código Node.js descargado de GitHub).
- `npm run extension:install` ejecuta scripts de empaquetado de extensión de Chrome.
- `go build -o ralph.exe ./cmd/ralph` compila y produce un ejecutable que luego se ejecuta.
- `ralph run --agent opencode` ejecuta OpenCode CLI, que a su vez ejecuta comandos del sistema según lo que el modelo decida.

### Permisos de extensiones

La extensión de Chrome del bridge (DrA1ex) requiere cargarse en "Modo desarrollador" desde `chrome://extensions`. Esto implica:
- Acceso a todas las páginas visitadas en el navegador (según manifiesto de la extensión).
- Posible acceso a cookies, almacenamiento local y sesión de ChatGPT.
- Inyección de scripts en el DOM de chatgpt.com.
- No se revisó el manifiesto de la extensión localmente (no está descargado).

### Acceso a sesiones, tokens y credenciales

| Elemento | Mecanismo | Riesgo |
|----------|-----------|--------|
| Sesión de ChatGPT | Cookie de navegador existente | La extensión lee el DOM de chatgpt.com donde la sesión está activa |
| BRIDGE_TOKEN | Pegado manualmente en UI de ChatGPT | Token expuesto en pantalla; posible interceptación por otras extensiones |
| API_TOKEN | Usado por clientes HTTP del bridge | Almacenado en configuración local; sin cifrado mencionado |
| Chromium Remote Debugging (:9222) | Serjik85 bridge | Puerto de depuración expuesto; cualquier proceso local puede conectarse |

### Endpoints locales, puertos y binding

| Puerto | Servicio | Binding | Autenticación |
|--------|----------|---------|---------------|
| 8080 | Bridge API (DrA1ex) | 127.0.0.1 (por defecto) | API_TOKEN (header) |
| 8080 | Bridge API (Serjik85) | 0.0.0.0 (ejemplo) o 127.0.0.1 | No especificada claramente |
| 9222 | Chromium debugging (Serjik85) | localhost | Sin autenticación por defecto |

### Exposición a LAN y otros procesos

- El bridge se vincula a `127.0.0.1` por defecto (documentado en seguridad de DrA1ex).
- Si se cambia `HOST=0.0.0.0`, quedaría expuesto a toda la LAN.
- El puerto 9222 de Chromium (Serjik85) típicamente bind a localhost, pero depende de cómo se inicie Chromium.

### Prompt injection y ejecución indirecta

- El bridge reenvía prompts de clientes locales a ChatGPT. Si un cliente malicioso envía un prompt con instrucciones de inyección, ChatGPT podría ejecutar acciones no deseadas dentro de su sesión.
- Ralph ejecuta comandos del agente (OpenCode) que pueden modificar archivos, hacer commit, etc., basado en lo que el modelo decida.

### Persistencia y tareas programadas

- DrA1ex incluye archivos `systemd/` para servicios y watchdog de Chromium (Linux).
- Serjik85 incluye `systemd/` para servicio del proxy y watchdog de Chromium.
- No se identificaron tareas programadas de Windows en los scripts de instalación creados localmente.

### Telemetría y transmisión de datos

- No se identificó telemetría explícita en los repositorios revisados.
- Los datos de conversación fluyen del cliente local al bridge a ChatGPT (servidores de OpenAI).
- No se identificó transmisión de datos a terceros más allá de OpenAI/ChatGPT.

### Acciones de Git y efectos externos

- `git clone` descarga repositorios externos (efecto de red).
- `ralph run` puede ejecutar `git commit`, `git push`, `git merge` según lo que el agente decida (configurable en `ralph.yaml` hooks).
- `install-ralph.ps1` ejecuta `ralph init` en el directorio del sandbox (modificaría ese directorio si se ejecutara).

---

## K4 — Auditoría del loop Ralph

### Inicio y terminación del loop

| Aspecto | Mecanismo |
|---------|-----------|
| Inicio | `ralph run` lee `.ralph/prd.json`, encuentra la historia de mayor prioridad con `passes: false` |
| Iteración | Ejecuta el agente configurado (ej. `opencode`) con prompt conteniendo PRD + progress.txt |
| Detección de finalización | Todas las historias tienen `passes: true`, o se alcanza `maxIterations`, o el agente emite `<promise>COMPLETE</promise>` |
| Parada manual | `Ctrl+C` o `ralph stop` |
| Parada por error | `stopOnFirstFailure: true` detiene en primera falla (configurable) |

### Límites de iteración, tiempo y recursos

| Límite | Valor por defecto | Configurable |
|--------|------------------|--------------|
| maxIterations | 25 | Sí (CLI `--max-iterations` o env `RALPH_LOOP_MAXITERATIONS`) |
| sleepBetween | 2s | Sí (config `ralph.yaml`) |
| timeout por iteración | 30m | Sí (config `agent.timeout`) |
| stopOnFirstFailure | false | Sí |

### Registro de evidencias

- `progress.txt`: acumula aprendizajes entre iteraciones.
- `prd.json`: estado de cada historia (id, título, descripción, criterios de aceptación, prioridad, passes, notas).
- Git commits: cada historia completada = un commit (si el agente hace commit).
- Hooks: `onComplete`, `onFailure` pueden ejecutar comandos de registro.

### Ejecución de comandos arbitrarios

- Sí. Ralph ejecuta el comando del agente configurado (ej. `opencode`) con argumentos. El agente puede ejecutar cualquier comando del sistema.
- Hooks (`onStart`, `onIteration`, `onComplete`, `onFailure`) ejecutan comandos de shell arbitrarios definidos en `ralph.yaml`.

### Modificación de archivos, commit, push, despliegue

- Modificar archivos: Sí, el agente (OpenCode) puede modificar archivos del proyecto.
- Commit: Sí, si el agente lo hace; Ralph no hace commit automático por sí mismo, pero el agente puede.
- Push: Sí, si el agente lo hace; Ralph no lo prohíbe ni lo permite por defecto (depende del agente).
- Despliegue: Sí, si el agente lo hace; no hay restricciones inherentes de Ralph.

### Fallo del agente

- Si el agente falla (exit code != 0), Ralph registra en `progress.txt` y continúa o se detiene según `stopOnFirstFailure`.
- Hook `onFailure` puede ejecutar comandos de notificación o recuperación.

### Parada manual y prevención de acciones irreversibles

- `ralph stop` detiene el loop gracefulmente.
- `ralph run --once` ejecuta una sola iteración (modo revisión).
- `ralph run --dry-run` muestra lo que haría sin ejecutar.
- No hay mecanismo automático para prevenir acciones irreversibles (push, rm, formateo, etc.); depende del agente y de los hooks configurados.

### Directorio descartable

- Sí, Ralph puede funcionar en cualquier directorio. `ralph init` crea `.ralph/` y `ralph.yaml` en el directorio actual.
- Se puede usar en un directorio temporal aislado sin afectar otros proyectos.

---

---

## K5 — Evaluación de la arquitectura

### Rol de cada componente

| Componente | Rol propuesto | Observación |
|------------|---------------|-------------|
| ChatGPT | Planificador, dispatcher, auditor, priorizador | A través del bridge, recibe prompts y devuelve respuestas; no tiene control directo sobre ejecución local |
| OpenCode | Executor | Ejecuta comandos locales, modifica archivos, comitea; requiere turno activo del modelo LLM |
| Ralph | Motor de iteración controlada | Orquesta llamadas al agente; gestiona PRD, progreso, límites de iteración |
| GitHub | Persistencia de evidencia | Requiere `git push` (no autorizado actualmente; fuera de alcance de Fase K) |
| Receipt | Evidencia verificable | No es un componente nativo de Ralph ni del bridge; requeriría implementación adicional |
| Workers | Capacidad ampliada | No es un concepto nativo de Ralph ni del bridge |
| Compute gratuito | Prioridad absoluta | Ninguna de las herramientas provee compute gratuito; dependen de recursos locales |
| PC local | Recurso limitado | Todas las herramientas se ejecutan localmente; consumen CPU, RAM, red |

### ¿Es realmente necesario el bridge?

**No estrictamente.** El bridge solo es necesario si se quiere que OpenCode (o cualquier agente local) se comunique con ChatGPT mediante su interfaz web sin API key oficial. Alternativas:

| Alternativa | Ventaja | Desventaja |
|-------------|---------|------------|
| API oficial de OpenAI | Estable, documentada, sin extensiones de navegador | Requiere tarjeta de crédito/costo (infringe regla 1: costo cero) |
| Modelos gratuitos en cloud (Groq, Gemini, OpenRouter :free, etc.) | Costo cero, API estable, sin navegador | Requieren claves API gratuitas, registro de cuenta |
| Modelos locales (Ollama) | Costo cero, sin red, sin cuentas | Limitado por RAM de la PC (8 GB), sin GPU |
| Bridge de navegador | Sin API key, usa sesión existente | Mecanismo no oficial, frágil, depende de DOM de ChatGPT, requiere sesión activa |

**Conclusión:** El bridge no es necesario si se usan modelos gratuitos en cloud o locales. Es una opción solo si se quiere evitar completamente claves de API y se acepta la fragilidad de automatizar la interfaz web de ChatGPT.

### Arquitectura recomendada

```
Usuario → OpenCode (modelo gratuito cloud o local) → Tareas locales → Commit → (push opcional)
```

El bridge y Ralph añaden complejidad y fragilidad sin beneficio claro para el objetivo actual (integración de verify_receipt.py ya completada).

### Riesgos de la arquitectura bridge + Ralph

1. **Fragilidad:** El bridge depende del DOM de ChatGPT, que puede cambiar sin previo aviso.
2. **Sesión expuesta:** Extensión de Chrome tiene acceso a la sesión de ChatGPT.
3. **Sin contexto entre turnos:** El modelo LLM no existe entre iteraciones; Ralph debe recrear el contexto cada vez.
4. **Adopción baja:** Todos los repositorios tienen <15 estrellas y pocos commits.
5. **Mantenimiento incierto:** Proyectos experimentales sin roadmap claro.

---

## K6 — Propuesta de piloto (completamente descartable)

### Diseño

| Elemento | Especificación |
|----------|----------------|
| Directorio | `C:\Users\Usuario\AppData\Local\Temp\opencode\pilot-chatgpt-bridge-ralph\` (aislado, temporal) |
| Proyecto sintético | Carpeta con 3 archivos `.txt` y un `script.py` trivial (sin lógica real) |
| Credenciales | Ninguna. No se usa API key, no se loguea en ChatGPT durante el piloto de diseño. |
| Repositorios reales | Ninguno. No se clona, no se hace push, no se accede a GitHub. |
| Push | Prohibido explícitamente. |
| Producción | No hay despliegue. |
| Servicios persistentes | No se instala ningún servicio de sistema. |
| Instalación | No se instala nada hasta decisión posterior. |

### Ciclo a probar (en diseño)

1. **Planificación:** Crear `prd.json` con 2 historias sintéticas (ej. "crear archivo de prueba", "verificar contenido").
2. **Ejecución:** Simular llamada a agente que crea los archivos y verifica su existencia.
3. **Verificación:** Comprobar que los archivos existen y tienen el contenido esperado.
4. **Receipt:** Generar archivo `.receipt.json` con hash SHA-256 de los archivos creados, timestamp, y veredicto (PASS/FAIL).
5. **Iteración:** Si falla, repetir con corrección; si pasa, marcar historia como completada.
6. **Terminación:** Cuando todas las historias pasan o se agotan las iteraciones, detener y generar informe final.

### Criterios de éxito del piloto

- Todos los archivos sintéticos creados con el contenido correcto.
- Receipts generados con hashes verificables.
- Loop termina por sí solo (no infinito).
- No se modifican archivos fuera del directorio piloto.
- No hay efectos de red ni credenciales expuestas.

---

## Entregable — Decisión propuesta

### Veredicto: APTO CON LIMITACIONES

La arquitectura ChatGPT Bridge + Ralph es **técnicamente factible pero no recomendada para este proyecto** por las siguientes razones:

1. **No aporta valor incremental:** La integración de verify_receipt.py ya está completada (Fase I, commit `4cae5f6`). El bridge y Ralph no son necesarios para el objetivo actual.
2. **Fragilidad operativa:** Dependencia del DOM de ChatGPT, extensiones de navegador, y sesión autenticada expuesta.
3. **Adopción baja:** Repositorios experimentales con <15 estrellas y mantenimiento incierto.
4. **Costo cero comprometido:** Ninguna de las herramientas provee compute gratuito; todas dependen de recursos locales (PC con 8 GB RAM) o cuentas externas.
5. **Complejidad innecesaria:** Añade capas (bridge → Playwright → Chromium → ChatGPT → Ralph → OpenCode) sin beneficio claro.

### Recomendación

**No proceder con la instalación ni activación del bridge ni de Ralph.** Mantener el estado actual:
- verify_receipt.py integrado y commiteado (Fase I + Fase J completadas).
- Automatización de monitoreo cada 5 min ya activa (sin lectura de contenido de ChatGPT).
- Bitácora local actualizada.

Si en el futuro se desea automatización continua, alternativas más seguras y robustas:
- Modelos gratuitos en cloud (Groq, Gemini, OpenRouter :free) vía API estable.
- Modelos locales (Ollama con qwen3.5:4b) como fallback sin internet.
- Scripts de automatización simples sin depender de la interfaz web de ChatGPT.

---

*Fin del informe FASE K. Detenido según autorización.*


