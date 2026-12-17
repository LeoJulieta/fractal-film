# PUENTE CHATGPT ↔ OPENCODE — Procedimiento de uso

Este documento explica cómo usar la extensión **OpenCode Browse** (ya instalada en tu Chrome) para leer automáticamente las directivas de ChatGPT y ejecutarlas localmente en OpenCode, sin romper ninguna regla del proyecto.

---

## Requisitos previos (ya cumplidos)

| Requisito | Estado |
|-----------|--------|
| Extensión OpenCode Browse instalada en Chrome | ✅ v0.1.5 |
| Relay de browse conectado (127.0.0.1:19988) | ✅ Verificado |
| Pestaña de ChatGPT abierta | ✅ Tab 496366543 (último uso) |
| Python 3.12.10 | ✅ |
| PowerShell | ✅ |

---

## Flujo de trabajo (4 pasos)

### Paso 1 — Leer la pestaña de ChatGPT (desde OpenCode)

Desde una sesión de OpenCode (Code Mode), ejecuta:

```javascript
const snap = await tools["browse"].snapshot({ tab: <TAB_ID>, scope: "body" });
const texto = typeof snap === "string" ? snap : JSON.stringify(snap);
```

O usa `eval` para obtener el texto plano:

```javascript
const texto = await tools["browse"].eval({ tab: <TAB_ID>, expression: `document.body.innerText` });
```

Guarda ese texto en un archivo, por ejemplo:

```
C:\Users\Usuario\AppData\Local\Temp\opencode\chatgpt-latest.txt
```

### Paso 2 — Extraer directivas con el parser

Ejecuta en PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\scripts\chatgpt-directive-parser.ps1" -InputFile "C:\Users\Usuario\AppData\Local\Temp\opencode\chatgpt-latest.txt"
```

El parser:
- Detecta directivas (DIRECTIVA N.º, Fase, Autorizo, etc.)
- Extrae el código de comprobación (ej. `CHROME-BRIDGE-READ-ONLY-73164`)
- Evalúa si es ejecutable localmente (sin push, sin red, sin Git write)
- Genera un plan de acción
- Guarda el estado para no reprocesar la misma directiva

### Paso 3 — Ejecutar acciones locales permitidas

Según el plan del parser, ejecuta solo acciones que cumplan REGLAS.md:

| ✅ Permitido | ❌ Prohibido |
|-------------|-------------|
| Leer archivos del checkout | `git push`, `git commit`, `git merge` |
| Ejecutar suites de prueba (pytest, unittest) | Operaciones de red (curl, fetch, APIs externas) |
| Escribir nuevos archivos en `fractal-film/scripts/` | Modificar archivos de código del checkout |
| Registrar en `BITACORA_VIVA.md` via `registrar.ps1` | Despliegues, instalaciones, credenciales |
| Ejecutar `verify_receipt.py` para validar receipts | Acceso a sesiones de navegador以外 de lectura |

Ejemplo de ejecución segura:

```powershell
# Registrar en bitácora
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\scripts\registrar.ps1" -Tipo avance -Mensaje "Directiva ChatGPT procesada: <hash>"

# Ejecutar verificación de receipt
python "C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check\verify_receipt.py" mission_pack.json mission_pack.receipt.json
```

### Paso 4 — Devolver evidencia a ChatGPT

Desde OpenCode (Code Mode), escribe el informe en la pestaña de ChatGPT:

```javascript
const msg = `INFORME DE EJECUCIÓN — Directiva C-1\n\nEstado: COMPLETADO\nArchivos procesados: ...\nEvidencia: ...\nCheckout intacto: HEAD 4cae5f6\n`;

const snap = await tools["browse"].snapshot({ tab: <TAB_ID>, scope: "body" });
const s = typeof snap === "string" ? snap : JSON.stringify(snap);
const m = s.match(/textbox "Pregunta a ChatGPT" \[ref=(e\d+)\]/);
if (m) {
    await tools["browse"].fill({ tab: <TAB_ID>, ref: m[1], value: msg });
    await tools["browse"].press({ tab: <TAB_ID>, ref: m[1], key: "Enter" });
}
```

---

## Archivos del puente

| Archivo | Propósito |
|---------|-----------|
| `scripts/chatgpt-directive-parser.ps1` | Extrae directivas del texto de ChatGPT, valida permisos, genera plan |
| `scripts/chatgpt-state-tracker.ps1` | Gestiona estado de directivas procesadas (evita duplicados) |
| `scripts/chatgpt-bridge.md` | Este documento (procedimiento) |
| `scripts/registrar.ps1` | Registra todo en BITACORA_VIVA.md (regla 7) |

---

## Ejemplo completo de uso

```powershell
# 1. OpenCode lee la pestaña de ChatGPT y guarda el texto en chatgpt-latest.txt
# 2. Ejecutar el parser:
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "scripts/chatgpt-directive-parser.ps1" -InputFile "Temp\opencode\chatgpt-latest.txt"

# 3. Según el plan, ejecutar acciones locales (ej. verificar receipt):
python "C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check\verify_receipt.py" mission_pack.json mission_pack.receipt.json

# 4. Registrar en bitácora:
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "scripts\registrar.ps1" -Tipo avance -Mensaje "Directiva de ChatGPT procesada mediante puente"

# 5. OpenCode escribe el informe de vuelta en la pestaña de ChatGPT
```

---

## Reglas de seguridad (no negociables)

1. **Sin push/merge/despliegue** — nunca.
2. **Sin credenciales ni `.env`** — nunca.
3. **Sin operaciones de red** — el parser rechaza cualquier directiva que mencione `curl`, `wget`, `http`, `red`, `network`.
4. **Sin modificar archivos de código existentes** — solo crear archivos nuevos en `fractal-film/scripts/`.
5. **Sin modificar los 3 tracked M** (`swarm_proto.py`, `swarm_sync.py`, `tests/test_swarm_sync.py`).
6. **Todo se registra en BITACORA_VIVA.md** vía `registrar.ps1` (regla 7).

---

## Limitaciones conocidas

- La extensión browse solo está disponible durante turnos activos de OpenCode (no hay temporizador nativo de LLM despierto entre turnos).
- La lectura de la pestaña requiere que el usuario tenga la pestaña de ChatGPT abierta en Chrome.
- Las directivas que requieran push, Git write o despliegue deben ser rechazadas por el parser y reportadas al usuario.

---

## Siguiente paso recomendado

1. Prueba el flujo completo una vez: lee la pestaña actual de ChatGPT, ejecuta el parser, y devuelve el informe a la pestaña.
2. Si funciona, el puente quedará listo para usar en cada sesión sin depender de copiar-pegar manual.
