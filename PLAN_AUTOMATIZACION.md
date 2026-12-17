# PLAN DE AUTOMATIZACIÓN CONTINUA — fractal-film / opencode-sandbox

## Objetivo
Lograr que OpenCode (yo) interactúe con ChatGPT de forma autónoma:
1. Un bridge expone ChatGPT como API local
2. Ralph ejecuta OpenCode en loop automático
3. Cada iteración de OpenCode lee el estado de ChatGPT vía el bridge y ejecuta tareas
4. El usuario solo detiene cuando quiera

---

## PASO 1 — Instalar Node.js y Go (si no los tenés)

```powershell
# Node.js (para el bridge)
winget install OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements

# Go (para Ralph)
winget install Golang.Go --silent --accept-package-agreements --accept-source-agreements
```

Reiniciá la terminal después de instalar.

---

## PASO 2 — Instalar el ChatGPT Bridge

Ejecutá este script (ya lo creé):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\scripts\install-chatgpt-bridge.ps1"
```

Luego (vos lo hacés manualmente):
1. Abrí Chrome y asegurate de estar logueado en https://chatgpt.com
2. Abrí `chrome://extensions`, habilitá "Modo desarrollador"
3. Hacé clic en "Cargar descomprimida" y seleccioná: `C:\Users\Usuario\chatgpt-bridge\chatgpt-bridge\extension`
4. En la pestaña de ChatGPT, pegá el BRIDGE_TOKEN que muestra el bridge panel
5. Ejecutá el bridge:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Usuario\chatgpt-bridge\start-bridge.ps1"
```

6. Verificá que funcione:

```powershell
curl http://127.0.0.1:8080/health
```

Deberías ver: `{"ok":true,"page_url":"https://chatgpt.com/"}`

---

## PASO 3 — Instalar Ralph (loop autónomo)

Ejecutá este script (ya lo creé):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\scripts\install-ralph.ps1"
```

Luego agregá el bin de Go a tu PATH (típicamente `%USERPROFILE%\go\bin`).

Verificá:

```powershell
ralph version
```

---

## PASO 4 — Configurar OpenCode para usar el bridge (cuando esté listo)

Cuando el bridge esté corriendo en `http://127.0.0.1:8080`, configuro `opencode.json` para agregar un provider que apunte al bridge:

```json
{
  "providers": {
    "chatgpt-bridge": {
      "type": "openai-compatible",
      "baseURL": "http://127.0.0.1:8080/v1",
      "model": "chatgpt",
      "env": "CHATGPT_BRIDGE_TOKEN"
    }
  }
}
```

Esto lo hago yo (desde mi turno activo) una vez que me digas que el bridge está funcionando.

---

## PASO 5 — Crear el PRD con las tareas

Ejecutá en el directorio del sandbox:

```powershell
cd "C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check"
ralph init
ralph add -t "Subir bitácora a GitHub" -p 1 -a "commit BITACORA_VIVA.md" -a "push a main"
ralph add -t "Configurar bridge como provider en opencode.json" -p 2 -a "editar opencode.json" -a "verificar conexión"
ralph add -t "Loop autónomo con Ralph + OpenCode" -p 3 -a "ejecutar ralph run --agent opencode"
```

---

## PASO 6 — Ejecutar el loop autónomo

```powershell
cd "C:\Users\Usuario\Documents\opencode-sandbox-execution-hardening-2026-11-16-check"
ralph run --agent opencode
```

Ralph ejecutará OpenCode repetidamente. Cada vez que OpenCode se active:
1. Yo (el modelo) leo el PRD y el progreso
2. Leo el estado de ChatGPT vía el bridge API
3. Ejecuto las tareas pendientes
4. Reporte de vuelta a Ralph

El loop continúa hasta completar todas las tareas o hasta que vos lo detengas con `Ctrl+C` o `ralph stop`.

---

## ¿Qué hago yo vs. qué hacés vos?

| Vos hacés | Yo hago (cuando me actúes) |
|-----------|---------------------------|
| Ejecutar scripts de instalación | Leer PRD y progreso |
| Loguearte en ChatGPT en Chrome | Leer estado de ChatGPT vía bridge |
| Instalar extensión del bridge | Ejecutar tareas del PRD |
| Ejecutar el bridge (`start-bridge.ps1`) | Commit local de cambios |
| Decirme cuándo el bridge está listo | Reportar resultados |
| Ejecutar `ralph run` | Detenerme si hay error o ambigüedad |
| Detener el loop cuando quieras | Registrar todo en BITACORA_VIVA.md |

---

## Archivos creados (listos para usar)

| Archivo | Descripción |
|---------|-------------|
| `scripts/install-chatgpt-bridge.ps1` | Instala Node.js, clona el bridge, instala dependencias |
| `scripts/install-ralph.ps1` | Instala Go, compila Ralph, inicializa en el sandbox |
| `scripts/monitor-chatgpt.ps1` | Monitoreo cada 5 min (ya activo como automatización) |
| `BITACORA_VIVA.md` | Registro perpetuo de todo lo realizado |

---

## Estado actual (2026-11-27)

- ✅ Fase I (integración verify_receipt.py): COMPLETADA, commit `4cae5f6`
- ✅ Automatización cada 5 min: ACTIVA (ID `aut_21e2ec0b2001zi3KitTo0Orn71`)
- ✅ Scripts de instalación: CREADOS
- ⏳ Bridge de ChatGPT: PENDIENTE (vos debés instalarlo)
- ⏳ Ralph: PENDIENTE (vos debés instalarlo)
- ⏳ Loop autónomo: PENDIENTE (vos debés ejecutar `ralph run`)

---

**Cuando tengas el bridge funcionando, avisame y configuro OpenCode para usarlo como provider.**
